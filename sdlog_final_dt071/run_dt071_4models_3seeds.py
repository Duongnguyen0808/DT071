"""
DT071 Fair 4-Method x 3-Seed Benchmark on 700 Unseen Structured JSON App Logs:
  1. Regex Baseline (deterministic)
  2. DistilRoBERTa (distilroberta-base, ~82M params, CrossEntropy) — seeds {11, 22, 33}
  3. CodeBERT Baseline / Vanilla SDLog (microsoft/codebert-base, ~124M params, CrossEntropy) — seeds {11, 22, 33}
  4. Modified SDLog (CodeBERT + Residual BiLSTM 256x2 fp32 + LayerNorm + Class-Weighted Focal Loss, ~126.6M params) — seeds {11, 22, 33}

Outputs:
  - slide_assets/dt071_4models_3seeds.json
  - slide_assets/fig9_seed_stability_overhead.png
"""

import gc
import json
import sys
import tempfile
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch
from transformers import (
    AutoConfig,
    AutoModelForTokenClassification,
    AutoTokenizer,
    DataCollatorForTokenClassification,
    Trainer,
    TrainingArguments,
    set_seed,
)

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

from common_eval import load_conll, tokenize_samples
from dt071_secret_experiment import DT071_LABELS, eval_regex_on_app_logs
from modified_model import SDLogModifiedConfig, SDLogModifiedForTokenClassification

SEEDS = [11, 22, 33]
DATA_DIR = BASE_DIR / "dt071_app_data"
ASSETS_DIR = BASE_DIR / "slide_assets"
ASSETS_DIR.mkdir(parents=True, exist_ok=True)


def evaluate_predictions(test_samples, pred_ids_per_sample, id2lb):
    tp = fp = fn = 0
    sec_tp = sec_fn = 0
    o_total = o_fp = 0
    for (tokens, gt_labels), pred_ids in zip(test_samples, pred_ids_per_sample):
        for gt, pid in zip(gt_labels, pred_ids):
            pr = id2lb[int(pid)]
            if gt == "O":
                o_total += 1
                if pr != "O":
                    fp += 1
                    o_fp += 1
            else:
                if pr == gt:
                    tp += 1
                    if gt == "B-SECRET":
                        sec_tp += 1
                else:
                    fn += 1
                    if gt == "B-SECRET":
                        sec_fn += 1
    p = tp / (tp + fp) if (tp + fp) else 0.0
    r = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * p * r / (p + r) if (p + r) else 0.0
    sec_r = sec_tp / (sec_tp + sec_fn) if (sec_tp + sec_fn) else 0.0
    frr = o_fp / o_total if o_total else 0.0
    return {
        "precision_pct": round(p * 100.0, 2),
        "recall_pct": round(r * 100.0, 2),
        "f1_pct": round(f1 * 100.0, 2),
        "secret_recall_pct": round(sec_r * 100.0, 2),
        "frr_pct": round(frr * 100.0, 4),
        "tp": tp,
        "fp": fp,
        "fn": fn,
    }


def predict_and_time(model, tokenizer, test_samples, device):
    model.eval()
    model.to(device)
    if device.type == "cuda":
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats(device)

    # Warmup 10 logs
    with torch.no_grad():
        for tokens, _ in test_samples[:10]:
            enc = tokenizer(tokens, is_split_into_words=True, return_tensors="pt", truncation=True, max_length=256)
            enc = {k: v.to(device) for k, v in enc.items()}
            _ = model(**enc)
    if device.type == "cuda":
        torch.cuda.synchronize(device)

    preds_all = []
    t0 = time.perf_counter()
    with torch.no_grad():
        for tokens, _ in test_samples:
            enc = tokenizer(tokens, is_split_into_words=True, return_tensors="pt", truncation=True, max_length=256)
            word_ids = enc.word_ids(batch_index=0)
            enc_gpu = {k: v.to(device) for k, v in enc.items()}
            logits = model(**enc_gpu).logits[0]
            pred_sub = logits.argmax(dim=-1).cpu().tolist()
            # Map first subword of each word
            word_preds = []
            prev_w = None
            for w_idx, pid in zip(word_ids, pred_sub):
                if w_idx is None or w_idx == prev_w:
                    continue
                word_preds.append(pid)
                prev_w = w_idx
            # Pad if truncated
            while len(word_preds) < len(tokens):
                word_preds.append(len(DT071_LABELS) - 1)
            preds_all.append(word_preds[: len(tokens)])

    if device.type == "cuda":
        torch.cuda.synchronize(device)
        peak_vram_mb = round(torch.cuda.max_memory_allocated(device) / (1024 ** 2), 1)
    else:
        peak_vram_mb = 0.0

    dt_ms = (time.perf_counter() - t0) * 1000.0
    ms_per_log = round(dt_ms / len(test_samples), 3)
    return preds_all, ms_per_log, peak_vram_mb


def build_model(method_key, lb2id, id2lb):
    if method_key == "distilroberta":
        cfg = AutoConfig.from_pretrained(
            "distilroberta-base", num_labels=len(DT071_LABELS), id2label=id2lb, label2id=lb2id
        )
        return AutoModelForTokenClassification.from_pretrained("distilroberta-base", config=cfg, use_kernels=False)
    elif method_key == "codebert_vanilla":
        cfg = AutoConfig.from_pretrained(
            "microsoft/codebert-base", num_labels=len(DT071_LABELS), id2label=id2lb, label2id=lb2id
        )
        return AutoModelForTokenClassification.from_pretrained("microsoft/codebert-base", config=cfg, use_kernels=False)
    elif method_key == "modified_sdlog":
        base_cfg = AutoConfig.from_pretrained("microsoft/codebert-base")
        weights_vec = [2.5] * len(DT071_LABELS)
        weights_vec[lb2id["O"]] = 1.0
        weights_vec[lb2id["B-SECRET"]] = 3.0
        cfg = SDLogModifiedConfig(
            **{
                **base_cfg.to_dict(),
                "num_labels": len(DT071_LABELS),
                "id2label": id2lb,
                "label2id": lb2id,
                "o_label_id": lb2id["O"],
                "class_weights": weights_vec,
                "focal_gamma": 1.5,
                "lstm_hidden": 256,
                "lstm_dropout": 0.1,
            }
        )
        return SDLogModifiedForTokenClassification.from_pretrained("microsoft/codebert-base", config=cfg, use_kernels=False)
    else:
        raise ValueError(method_key)


def run_one(method_key, model_name, seed, train_samples, val_samples, test_samples, lb2id, id2lb, device):
    set_seed(seed)
    tokenizer = AutoTokenizer.from_pretrained(model_name, add_prefix_space=True)
    train_ds = tokenize_samples(train_samples, tokenizer, lb2id, max_length=256)
    val_ds = tokenize_samples(val_samples, tokenizer, lb2id, max_length=256)
    model = build_model(method_key, lb2id, id2lb)
    n_params_m = round(sum(p.numel() for p in model.parameters()) / 1e6, 2)

    with tempfile.TemporaryDirectory() as tmpdir:
        args = TrainingArguments(
            output_dir=tmpdir,
            num_train_epochs=8,
            per_device_train_batch_size=4,
            per_device_eval_batch_size=8,
            learning_rate=5e-5,
            weight_decay=0.01,
            eval_strategy="epoch",
            save_strategy="epoch",
            load_best_model_at_end=True,
            metric_for_best_model="eval_loss",
            greater_is_better=False,
            save_total_limit=1,
            fp16=(device.type == "cuda"),
            seed=seed,
            logging_strategy="no",
            report_to="none",
        )
        trainer = Trainer(
            model=model,
            args=args,
            train_dataset=train_ds,
            eval_dataset=val_ds,
            data_collator=DataCollatorForTokenClassification(tokenizer),
        )
        if device.type == "cuda":
            torch.cuda.reset_peak_memory_stats(device)
        trainer.train()
        train_vram_mb = round(torch.cuda.max_memory_allocated(device) / (1024 ** 2), 1) if device.type == "cuda" else 0.0
        best_val_loss = round(float(trainer.state.best_metric), 5) if trainer.state.best_metric is not None else None

        preds_all, ms_per_log, infer_vram_mb = predict_and_time(trainer.model, tokenizer, test_samples, device)
        metrics = evaluate_predictions(test_samples, preds_all, id2lb)
        metrics.update(
            {
                "seed": seed,
                "params_m": n_params_m,
                "best_val_loss": best_val_loss,
                "latency_ms_per_log": ms_per_log,
                "infer_vram_mb": infer_vram_mb,
                "train_vram_mb": train_vram_mb,
            }
        )

    del model, trainer
    gc.collect()
    if device.type == "cuda":
        torch.cuda.empty_cache()
    return metrics


def summarize(runs):
    keys = ["precision_pct", "recall_pct", "f1_pct", "secret_recall_pct", "frr_pct", "latency_ms_per_log", "infer_vram_mb", "train_vram_mb"]
    out = {"params_m": runs[0]["params_m"], "runs": runs}
    for k in keys:
        vals = [r[k] for r in runs]
        out[f"{k}_mean"] = round(float(np.mean(vals)), 3)
        out[f"{k}_std"] = round(float(np.std(vals, ddof=1)) if len(vals) > 1 else 0.0, 3)
    return out


def plot_fig9(results):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.0, 5.0), dpi=220)
    plt.rcParams["font.sans-serif"] = ["DejaVu Sans", "Segoe UI", "Arial"]

    methods = [
        ("regex", "Regex\nBaseline", "#64748B"),
        ("distilroberta", "DistilRoBERTa\n(82M)", "#0284C7"),
        ("codebert_vanilla", "CodeBERT gốc\n(124M)", "#D97706"),
        ("modified_sdlog", "Modified SDLog\n(126.6M)", "#15803D"),
    ]

    # Panel A: F1 & Secret Recall with 3-seed std error bars
    x = np.arange(len(methods))
    w = 0.34
    f1_means = [results[k]["f1_pct_mean"] for k, _, _ in methods]
    f1_stds = [results[k]["f1_pct_std"] for k, _, _ in methods]
    sr_means = [results[k]["secret_recall_pct_mean"] for k, _, _ in methods]
    sr_stds = [results[k]["secret_recall_pct_std"] for k, _, _ in methods]

    b1 = ax1.bar(x - w / 2, f1_means, w, yerr=f1_stds, capsize=4, label="F1-Score (%)", color="#1D4ED8", alpha=0.9)
    b2 = ax1.bar(x + w / 2, sr_means, w, yerr=sr_stds, capsize=4, label="Secret Recall (%)", color="#15803D", alpha=0.88)

    for bar, m, s in zip(b1, f1_means, f1_stds):
        lbl = f"{m:.2f}±{s:.2f}" if s > 0 else f"{m:.2f}"
        ax1.text(bar.get_x() + bar.get_width() / 2, m + s + 0.5, lbl, ha="center", va="bottom", fontsize=7.8, fontweight="bold", color="#0F172A")
    for bar, m, s in zip(b2, sr_means, sr_stds):
        lbl = f"{m:.2f}±{s:.2f}" if s > 0 else f"{m:.2f}"
        ax1.text(bar.get_x() + bar.get_width() / 2, m + s + 0.5, lbl, ha="center", va="bottom", fontsize=7.8, fontweight="bold", color="#15803D")

    ax1.set_xticks(x)
    ax1.set_xticklabels([lbl for _, lbl, _ in methods], fontsize=9, fontweight="bold")
    ax1.set_ylim(78, 104.5)
    ax1.set_ylabel("Score (%)", fontsize=10, fontweight="bold")
    ax1.set_title("A. Ổn định qua 3 Seeds {11, 22, 33} (Mean ± Std)", fontsize=11, fontweight="bold", color="#0F172A", pad=10)
    ax1.grid(axis="y", linestyle="--", alpha=0.35)
    ax1.legend(loc="lower right", fontsize=8.8)

    # Panel B: F1 vs Latency (ms/log) trade-off
    for k, lbl, col in methods:
        lat = results[k]["latency_ms_per_log_mean"]
        f1 = results[k]["f1_pct_mean"]
        frr = results[k]["frr_pct_mean"]
        size = 140 if k == "regex" else (results[k]["params_m"] * 2.2)
        ax2.scatter(lat, f1, s=size, color=col, alpha=0.88, edgecolors="#0F172A", linewidth=1.2, zorder=4)
        short = lbl.replace("\n", " ")
        offset_y = -2.1 if k == "codebert_vanilla" else 1.2
        ax2.annotate(
            f"{short}\nF1={f1:.2f}% | FRR={frr:.2f}%\n({lat:.2f} ms/log)",
            xy=(lat, f1),
            xytext=(lat + 0.4, f1 + offset_y),
            fontsize=8.2,
            fontweight="bold",
            color="#0F172A",
            bbox=dict(boxstyle="round,pad=0.25", fc="#F8FAFC", ec=col, alpha=0.92),
        )

    ax2.set_xlabel("Độ trễ suy luận (ms / log — càng thấp càng nhanh)", fontsize=10, fontweight="bold")
    ax2.set_ylabel("F1-Score trung bình (%)", fontsize=10, fontweight="bold")
    ax2.set_ylim(82, 102.5)
    max_lat = max(results[k]["latency_ms_per_log_mean"] for k, _, _ in methods)
    ax2.set_xlim(-1.0, max_lat + 6.5)
    ax2.set_title("B. Đánh đổi Hiệu năng (F1) vs Tốc độ (ms/log) trên RTX 3050", fontsize=11, fontweight="bold", color="#0F172A", pad=10)
    ax2.grid(True, linestyle="--", alpha=0.35)

    fig.tight_layout()
    out_png = ASSETS_DIR / "fig9_seed_stability_overhead.png"
    fig.savefig(out_png, dpi=220)
    plt.close(fig)
    print("Saved chart:", out_png)


def main():
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    gpu_name = torch.cuda.get_device_name(0) if device.type == "cuda" else "CPU"
    print(f"Device: {device} ({gpu_name})")

    train_samples = load_conll(DATA_DIR / "train.txt")
    val_samples = load_conll(DATA_DIR / "val.txt")
    test_samples = load_conll(DATA_DIR / "test.txt")
    print(f"Loaded DT071: train={len(train_samples)}, val={len(val_samples)}, test={len(test_samples)}")

    lb2id = {lb: i for i, lb in enumerate(DT071_LABELS)}
    id2lb = {i: lb for i, lb in enumerate(DT071_LABELS)}

    # 1. Regex Baseline
    reg = eval_regex_on_app_logs(test_samples)
    results = {
        "device": gpu_name,
        "seeds": SEEDS,
        "n_test": len(test_samples),
        "regex": {
            "params_m": 0.0,
            "precision_pct_mean": reg["precision_pct"], "precision_pct_std": 0.0,
            "recall_pct_mean": reg["recall_pct"], "recall_pct_std": 0.0,
            "f1_pct_mean": reg["f1_pct"], "f1_pct_std": 0.0,
            "secret_recall_pct_mean": reg["secret_recall_pct"], "secret_recall_pct_std": 0.0,
            "frr_pct_mean": reg["false_redaction_rate_pct"], "frr_pct_std": 0.0,
            "latency_ms_per_log_mean": reg["latency_ms_per_log"], "latency_ms_per_log_std": 0.0,
            "infer_vram_mb_mean": 0.0, "infer_vram_mb_std": 0.0,
            "train_vram_mb_mean": 0.0, "train_vram_mb_std": 0.0,
            "runs": [reg],
        },
    }
    print("Regex:", reg)

    # 2, 3, 4: Neural models x 3 seeds
    specs = [
        ("distilroberta", "distilroberta-base"),
        ("codebert_vanilla", "microsoft/codebert-base"),
        ("modified_sdlog", "microsoft/codebert-base"),
    ]
    for mkey, mname in specs:
        runs = []
        for s in SEEDS:
            print(f"\n--- Running {mkey} (seed={s}) ---")
            r = run_one(mkey, mname, s, train_samples, val_samples, test_samples, lb2id, id2lb, device)
            print(f"  Result: F1={r['f1_pct']}% | P={r['precision_pct']}% | R={r['recall_pct']}% | SecR={r['secret_recall_pct']}% | FRR={r['frr_pct']}% | {r['latency_ms_per_log']} ms/log | VRAM={r['train_vram_mb']} MB")
            runs.append(r)
        results[mkey] = summarize(runs)

    out_json = ASSETS_DIR / "dt071_4models_3seeds.json"
    out_json.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print("\nSaved JSON:", out_json)
    plot_fig9(results)


if __name__ == "__main__":
    main()
