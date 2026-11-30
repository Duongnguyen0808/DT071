"""
DT071 Application Extension:
1. Evaluate Regex Baseline vs Zero-shot Modified SDLog vs Fine-tuned DT071 Modified SDLog
   on `dt071_app_data/test.txt` (700 unseen structured JSON app logs with API keys, JWTs,
   DB passwords, client secrets, and non-sensitive keyword decoys).
2. Run end-to-end Structured JSON Redaction Pipeline (`test.jsonl` -> `redacted_sample.jsonl`),
   measuring Precision, Recall, F1, Secret Recall, False Redaction Rate, and Latency (ms/log).
"""

import argparse
import json
import re
import sys
import time
from pathlib import Path

import numpy as np
import torch
from transformers import (
    AutoTokenizer,
    DataCollatorForTokenClassification,
    Trainer,
    TrainingArguments,
    set_seed,
)

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

from common_eval import LABEL_LIST, detailed_sdlog_eval, load_conll, tokenize_samples  # noqa: E402
from modified_model import SDLogModifiedConfig, SDLogModifiedForTokenClassification  # noqa: E402

DT071_LABELS = [
    "B-CONFIG",
    "B-ID",
    "B-MAC",
    "B-NET",
    "B-PATH",
    "B-SECRET",
    "B-URL",
    "B-USER",
    "O",
]

# Typical naive regexes for app logs (Table 4 regexes + standard secret/key patterns)
APP_REGEX_PATTERNS = [
    ("URL", re.compile(r"[A-Za-z\.]+://[A-Za-z0-9\.\/\+#@:_\-]+(?<![:\.])")),
    ("NET", re.compile(r"(\b\d{1,3}(?:\.\d{1,3}){3}(?::\d{1,5})?\b)|([a-z0-9.-]+\.(?:corp|local|io):\d{1,5})")),
    ("PATH", re.compile(r"(/|)(([\w.-]+|\<\*\>)/)+([\w.-]+|\<\*\>)")),
    ("ID", re.compile(r"[uU]id[:|-|=|\s/]*(\d+)|req_[0-9a-f]{8}")),
    ("SECRET", re.compile(r"(?:sk_live_[A-Za-z0-9]+|AKIA[A-Z0-9]{16}|ghp_[A-Za-z0-9]+|eyJ[A-Za-z0-9_.]+|(?:api_key|password|db_password|client_secret|token|auth_pass)[=:\s]+\S+)", re.IGNORECASE)),
    ("USER", re.compile(r"r?[uU]ser[:|-|=|\s/]*(\w+)")),
]


def eval_regex_on_app_logs(samples):
    """Evaluate naive regex baseline on DT071 app logs under token-level rules."""
    t0 = time.perf_counter()
    tp = fp = fn = 0
    sec_tp = sec_fn = 0
    o_total = o_false_redacted = 0

    for tokens, gt_labels in samples:
        line = " ".join(tokens)
        chars_to_tok = []
        for idx, tok in enumerate(tokens):
            if idx > 0:
                chars_to_tok.append(-1)
            chars_to_tok.extend([idx] * len(tok))

        pred_attrs = [None] * len(tokens)
        cur = line
        cur_map = list(chars_to_tok)
        for attr, pat in APP_REGEX_PATTERNS:
            matches = list(pat.finditer(cur))
            if not matches:
                continue
            new_s, new_m, pos = [], [], 0
            for m in matches:
                s, e = m.start(), m.end()
                if s == e:
                    continue
                new_s.append(cur[pos:s])
                new_m.extend(cur_map[pos:s])
                for t in {x for x in cur_map[s:e] if x != -1}:
                    if pred_attrs[t] is None:
                        pred_attrs[t] = attr
                ph = f"${attr}"
                new_s.append(ph)
                new_m.extend([-1] * len(ph))
                pos = e
            new_s.append(cur[pos:])
            new_m.extend(cur_map[pos:])
            cur = "".join(new_s)
            cur_map = new_m

        for gt, pr in zip(gt_labels, pred_attrs):
            if gt == "O":
                o_total += 1
                if pr is not None:
                    fp += 1
                    o_false_redacted += 1
            else:
                gt_cat = gt[2:]
                if pr == gt_cat:
                    tp += 1
                    if gt == "B-SECRET":
                        sec_tp += 1
                else:
                    fn += 1
                    if gt == "B-SECRET":
                        sec_fn += 1

    dt_ms = (time.perf_counter() - t0) * 1000.0
    p = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    r = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = 2 * p * r / (p + r) if (p + r) > 0 else 0.0
    return {
        "precision_pct": round(p * 100.0, 2),
        "recall_pct": round(r * 100.0, 2),
        "f1_pct": round(f1 * 100.0, 2),
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "support": tp + fp + fn,
        "secret_recall_pct": round(sec_tp / (sec_tp + sec_fn) * 100.0, 2) if (sec_tp + sec_fn) else 0.0,
        "false_redaction_rate_pct": round(o_false_redacted / o_total * 100.0, 4) if o_total else 0.0,
        "latency_ms_per_log": round(dt_ms / len(samples), 4),
    }


def mask_token(token: str, pred_label: str) -> str:
    """Redact predicted sensitive token while preserving `key=` structure (never splits IP:port/MAC on `:`)."""
    if pred_label == "O":
        return token
    tag = f"<REDACTED_{pred_label[2:]}>"
    m = re.match(r"^([A-Za-z_][A-Za-z0-9_.\-]*)=(.+)$", token)
    if m and not token.startswith("/"):
        return f"{m.group(1)}={tag}"
    return tag


def expand_modified_model_for_dt071(src_dir: Path, dst_lb2id: dict, dst_id2lb: dict):
    """Load LogHub-trained Modified SDLog (8 labels) and expand classifier head to 9 labels (+B-SECRET)."""
    src_model = SDLogModifiedForTokenClassification.from_pretrained(str(src_dir))
    src_cfg = src_model.config

    weights_vec = [2.5] * len(DT071_LABELS)
    weights_vec[dst_lb2id["O"]] = 1.0
    weights_vec[dst_lb2id["B-SECRET"]] = 3.0

    new_cfg = SDLogModifiedConfig(
        **{
            **src_cfg.to_dict(),
            "num_labels": len(DT071_LABELS),
            "id2label": dst_id2lb,
            "label2id": dst_lb2id,
            "o_label_id": dst_lb2id["O"],
            "class_weights": weights_vec,
        }
    )
    new_model = SDLogModifiedForTokenClassification(new_cfg)
    # Copy encoder + BiLSTM + projection + norm
    new_model.roberta.load_state_dict(src_model.roberta.state_dict())
    new_model.bilstm.load_state_dict(src_model.bilstm.state_dict())
    new_model.proj.load_state_dict(src_model.proj.state_dict())
    new_model.norm.load_state_dict(src_model.norm.state_dict())

    with torch.no_grad():
        torch.nn.init.normal_(new_model.classifier.weight, mean=0.0, std=0.02)
        torch.nn.init.zeros_(new_model.classifier.bias)
        src_lb2id = src_cfg.label2id
        for lb_name, src_idx in src_lb2id.items():
            if lb_name in dst_lb2id:
                dst_idx = dst_lb2id[lb_name]
                new_model.classifier.weight[dst_idx].copy_(src_model.classifier.weight[src_idx])
                new_model.classifier.bias[dst_idx].copy_(src_model.classifier.bias[src_idx])

    return new_model


def compute_security_rates(preds, label_ids, id2lb, o_id):
    """Compute Secret Recall (B-SECRET) and False Redaction Rate (O tokens masked)."""
    pred_flat = np.argmax(preds, axis=2)
    sec_tp = sec_fn = o_tot = o_fp = 0
    for row_p, row_l in zip(pred_flat, label_ids):
        for p, l in zip(row_p, row_l):
            if l == -100:
                continue
            if l == o_id:
                o_tot += 1
                if p != o_id:
                    o_fp += 1
            elif id2lb[int(l)] == "B-SECRET":
                if p == l:
                    sec_tp += 1
                else:
                    sec_fn += 1
    return {
        "secret_recall_pct": round(sec_tp / (sec_tp + sec_fn) * 100.0, 2) if (sec_tp + sec_fn) else 0.0,
        "secret_leakage_pct": round(sec_fn / (sec_tp + sec_fn) * 100.0, 2) if (sec_tp + sec_fn) else 0.0,
        "false_redaction_rate_pct": round(o_fp / o_tot * 100.0, 4) if o_tot else 0.0,
        "o_false_positives": int(o_fp),
        "o_total": int(o_tot),
    }


def run_json_redaction_pipeline(model, tokenizer, jsonl_path: Path, out_jsonl: Path, id2lb: dict):
    """Run per-log Structured JSON Redaction Pipeline and benchmark end-to-end latency."""
    records = [json.loads(line) for line in jsonl_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model.to(device).eval()

    # Warmup 5 logs
    for rec in records[:5]:
        enc = tokenizer(rec["tokens"], truncation=True, max_length=256, is_split_into_words=True, return_tensors="pt").to(device)
        with torch.no_grad():
            _ = model(**enc)
    if device == "cuda":
        torch.cuda.synchronize()

    t0 = time.perf_counter()
    redacted_records = []
    for rec in records:
        toks = rec["tokens"]
        enc = tokenizer(toks, truncation=True, max_length=256, is_split_into_words=True, return_tensors="pt").to(device)
        with torch.no_grad():
            logits = model(**enc).logits[0].argmax(-1).cpu().tolist()
        word_ids = enc.word_ids(batch_index=0)
        word_preds = ["O"] * len(toks)
        seen = set()
        for pos, wid in enumerate(word_ids):
            if wid is None or wid in seen:
                continue
            seen.add(wid)
            word_preds[wid] = id2lb[int(logits[pos])]

        masked_toks = [mask_token(t, p) for t, p in zip(toks, word_preds)]
        entities = [
            {"token_index": i, "label": p, "masked": m}
            for i, (p, m) in enumerate(zip(word_preds, masked_toks))
            if p != "O"
        ]
        actor = rec.get("actor", "system")
        if actor != "system":
            for t, p in zip(toks, word_preds):
                if t == actor and p != "O":
                    actor = f"<REDACTED_{p[2:]}>"
                    break

        redacted_records.append(
            {
                "timestamp": rec["timestamp"],
                "level": rec["level"],
                "service": rec["service"],
                "trace_id": "<REDACTED_ID>" if any(p == "B-ID" and t == rec["trace_id"] for t, p in zip(toks, word_preds)) else rec["trace_id"],
                "actor": actor,
                "message": " ".join(masked_toks),
                "redacted_count": len(entities),
                "redacted_entities": entities,
            }
        )
    if device == "cuda":
        torch.cuda.synchronize()
    total_ms = (time.perf_counter() - t0) * 1000.0

    with out_jsonl.open("w", encoding="utf-8") as f:
        for obj in redacted_records:
            f.write(json.dumps(obj, ensure_ascii=False) + "\n")

    return {
        "num_logs": len(records),
        "total_pipeline_ms": round(total_ms, 2),
        "latency_ms_per_log_bs1": round(total_ms / len(records), 3),
        "throughput_logs_per_sec": round(len(records) / (total_ms / 1000.0), 2),
        "output_jsonl": str(out_jsonl),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--source-modified-dir",
        type=str,
        default=str(BASE_DIR / "runs" / "Android_modified" / "best_model"),
    )
    parser.add_argument("--epochs", type=int, default=6)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    set_seed(args.seed)
    data_dir = BASE_DIR / "dt071_app_data"
    out_dir = BASE_DIR / "dt071_results"
    out_dir.mkdir(parents=True, exist_ok=True)

    train_samples = load_conll(data_dir / "train.txt")
    val_samples = load_conll(data_dir / "val.txt")
    test_samples = load_conll(data_dir / "test.txt")

    # 1. Naive regex baseline on DT071 unseen test set
    regex_metrics = eval_regex_on_app_logs(test_samples)
    print("Regex baseline on DT071 test (700 logs):", regex_metrics)

    # 2. Zero-shot LogHub-only Modified SDLog on DT071 unseen test set
    src_dir = Path(args.source_modified_dir)
    tokenizer = AutoTokenizer.from_pretrained(str(src_dir), add_prefix_space=True)
    lb2id_8 = {lb: i for i, lb in enumerate(LABEL_LIST)}
    id2lb_8 = {i: lb for i, lb in enumerate(LABEL_LIST)}
    lb2id_9 = {lb: i for i, lb in enumerate(DT071_LABELS)}
    id2lb_9 = {i: lb for i, lb in enumerate(DT071_LABELS)}

    collator = DataCollatorForTokenClassification(tokenizer)
    test_ds_9 = tokenize_samples(test_samples, tokenizer, lb2id_9, max_length=256)

    # Map B-SECRET -> O when evaluating 8-class zero-shot? Keep true 9-class GT so missed B-SECRET properly counts as FN!
    src_model = SDLogModifiedForTokenClassification.from_pretrained(str(src_dir))
    eval_args = TrainingArguments(
        output_dir=str(out_dir / "eval_tmp"),
        per_device_eval_batch_size=32,
        fp16=True,
        report_to="none",
    )
    z_trainer = Trainer(model=src_model, args=eval_args, data_collator=collator)
    z_pred = z_trainer.predict(test_ds_9.remove_columns(["labels"]))
    # Pad logits from 8->9 classes at B-SECRET position so detailed_sdlog_eval works cleanly on 9-class GT
    pad_logits = np.full(
        (z_pred.predictions.shape[0], z_pred.predictions.shape[1], len(DT071_LABELS)),
        -1e9,
        dtype=z_pred.predictions.dtype,
    )
    for lb_name, src_i in lb2id_8.items():
        pad_logits[:, :, lb2id_9[lb_name]] = z_pred.predictions[:, :, src_i]
    max_seq = pad_logits.shape[1]
    true_label_ids = np.full((len(test_ds_9), max_seq), -100, dtype=np.int64)
    for row_idx, row_lbs in enumerate(test_ds_9["labels"]):
        true_label_ids[row_idx, : len(row_lbs)] = row_lbs
    zero_metrics = detailed_sdlog_eval(pad_logits, true_label_ids, id2lb_9, lb2id_9, p_match=True)
    zero_sec = compute_security_rates(pad_logits, true_label_ids, id2lb_9, lb2id_9["O"])
    print("Zero-shot Modified SDLog on DT071 test:", zero_metrics["precision_pct"], zero_metrics["recall_pct"], zero_metrics["f1_pct"], zero_sec)

    # 3. Fine-tuned DT071 Secret-Aware Modified SDLog
    train_ds_9 = tokenize_samples(train_samples, tokenizer, lb2id_9, max_length=256)
    val_ds_9 = tokenize_samples(val_samples, tokenizer, lb2id_9, max_length=256)
    ft_model = expand_modified_model_for_dt071(src_dir, lb2id_9, id2lb_9)

    ft_args = TrainingArguments(
        output_dir=str(out_dir / "checkpoints"),
        eval_strategy="epoch",
        save_strategy="epoch",
        logging_steps=50,
        per_device_train_batch_size=4,
        per_device_eval_batch_size=32,
        num_train_epochs=args.epochs,
        learning_rate=5e-5,
        weight_decay=0.01,
        lr_scheduler_type="linear",
        fp16=True,
        load_best_model_at_end=True,
        metric_for_best_model="eval_loss",
        greater_is_better=False,
        save_total_limit=2,
        seed=args.seed,
        report_to="none",
    )
    ft_trainer = Trainer(
        model=ft_model,
        args=ft_args,
        train_dataset=train_ds_9,
        eval_dataset=val_ds_9,
        processing_class=tokenizer,
        data_collator=collator,
    )
    ft_trainer.train()

    best_dt071_dir = out_dir / "best_dt071_model"
    ft_trainer.save_model(str(best_dt071_dir))
    tokenizer.save_pretrained(str(best_dt071_dir))

    ft_pred = ft_trainer.predict(test_ds_9)
    ft_metrics = detailed_sdlog_eval(ft_pred.predictions, ft_pred.label_ids, id2lb_9, lb2id_9, p_match=True)
    ft_sec = compute_security_rates(ft_pred.predictions, ft_pred.label_ids, id2lb_9, lb2id_9["O"])
    print("Fine-tuned DT071 Modified SDLog on test:", ft_metrics["precision_pct"], ft_metrics["recall_pct"], ft_metrics["f1_pct"], ft_sec)

    # 4. Run end-to-end Structured JSON Redaction Pipeline
    redaction_stats = run_json_redaction_pipeline(
        ft_trainer.model,
        tokenizer,
        data_dir / "test.jsonl",
        out_dir / "redacted_test_logs.jsonl",
        id2lb_9,
    )
    print("JSON Redaction Pipeline stats:", redaction_stats)

    summary = {
        "dataset": "DT071 Structured JSON App Logs (train=200, val=100, unseen test=700)",
        "source_checkpoint": str(src_dir),
        "regex_baseline": regex_metrics,
        "zero_shot_modified_sdlog": {**zero_metrics, **zero_sec},
        "finetuned_dt071_modified_sdlog": {**ft_metrics, **ft_sec},
        "json_redaction_pipeline": redaction_stats,
    }
    (out_dir / "dt071_results.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("Saved DT071 results to", out_dir / "dt071_results.json")


if __name__ == "__main__":
    main()
