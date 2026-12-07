"""
Audit DT071 data splits (deduplication, label balance), extract exact error analysis
from `dt071_results/redacted_test_logs.jsonl`, compute exact model parameter counts,
and collect best_val_loss across all runs.
"""

import json
import random
import sys
from collections import Counter
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent
sys.path.insert(0, str(BASE_DIR))

from dt071_generate_app_logs import SEED, _gen_record


def audit_dt071_data_and_errors():
    rng = random.Random(SEED)
    splits = {}
    for split_name, count in [("train", 200), ("val", 100), ("test", 700)]:
        recs = []
        for i in range(count):
            _, obj = _gen_record(rng, split_name, i)
            recs.append(obj)
        splits[split_name] = recs

    # 1. Deduplication check
    msg_sets = {k: {r["message"] for r in v} for k, v in splits.items()}
    dedup = {
        "counts": {k: len(v) for k, v in splits.items()},
        "unique_messages": {k: len(msg_sets[k]) for k in splits},
        "within_split_duplicates": {k: len(splits[k]) - len(msg_sets[k]) for k in splits},
        "overlap_train_val": len(msg_sets["train"] & msg_sets["val"]),
        "overlap_train_test": len(msg_sets["train"] & msg_sets["test"]),
        "overlap_val_test": len(msg_sets["val"] & msg_sets["test"]),
    }

    # 2. Label distribution per split
    label_dist = {}
    for split_name, recs in splits.items():
        c = Counter()
        for r in recs:
            c.update(r["labels"])
        total = sum(c.values())
        o_cnt = c["O"]
        label_dist[split_name] = {
            "total_tokens": total,
            "o_tokens": o_cnt,
            "o_pct": round(o_cnt / total * 100.0, 2),
            "sensitive_tokens": total - o_cnt,
            "sensitive_pct": round((total - o_cnt) / total * 100.0, 2),
            "per_label": dict(sorted(c.items())),
        }

    # 3. Exact error analysis comparing redacted_test_logs.jsonl vs test ground truth
    redacted_path = BASE_DIR / "dt071_results" / "redacted_test_logs.jsonl"
    redacted_recs = [
        json.loads(line)
        for line in redacted_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert len(redacted_recs) == len(splits["test"])

    fp_tokens = Counter()
    fn_by_label = Counter()
    fn_examples = []
    fp_examples = []

    for idx, (gt, red) in enumerate(zip(splits["test"], redacted_recs)):
        pred_map = {e["token_index"]: e["label"] for e in red["redacted_entities"]}
        for t_idx, (tok, gt_lb) in enumerate(zip(gt["tokens"], gt["labels"])):
            pr_lb = pred_map.get(t_idx, "O")
            if gt_lb == "O" and pr_lb != "O":
                key = f"{tok} -> {pr_lb}"
                fp_tokens[key] += 1
                if len(fp_examples) < 5:
                    fp_examples.append({"log_idx": idx, "token": tok, "pred": pr_lb, "message": gt["message"]})
            elif gt_lb != "O" and pr_lb != gt_lb:
                fn_by_label[f"{gt_lb} -> {pr_lb}"] += 1
                if len(fn_examples) < 10 or gt_lb == "B-SECRET":
                    fn_examples.append({"log_idx": idx, "token": tok, "gt": gt_lb, "pred": pr_lb, "message": gt["message"]})

    # 4. Exact parameter counts for RoBERTa/CodeBERT-base (vocab=50265, hidden=768, 12 layers, max_pos=514)
    # RoBERTaModel (add_pooling_layer=False) exact parameter count:
    # Embeddings: word(50265*768) + pos(514*768) + token_type(1*768) + LayerNorm(2*768) = 39,000,576
    # 12 Transformer layers: each = self_attn(4*(768*768 + 768)) + ln1(2*768) + ffn(768*3072+3072 + 3072*768+768) + ln2(2*768) = 7,087,872
    # Total encoder = 39,000,576 + 12 * 7,087,872 = 124,055,040
    encoder_params = 124_055_040
    # Baseline head: Linear(768, 8) = 768*8 + 8 = 6,152
    baseline_8_params = encoder_params + (768 * 8 + 8)
    # Modified head:
    # BiLSTM(input=768, hidden=256, num_layers=1, bidirectional=True):
    #   per direction: 4 * ((768*256 + 256*256) + 2*256) = 4 * (196608 + 65536 + 512) = 1,050,624
    #   2 directions: 2,101,248
    # Proj Linear(512, 768) = 512*768 + 768 = 393,984
    # LayerNorm(768) = 2*768 = 1,536
    # Classifier Linear(768, C)
    bilstm_block = 2 * (4 * (768 * 256 + 256 * 256 + 2 * 256)) + (512 * 768 + 768) + (2 * 768)
    modified_8_params = encoder_params + bilstm_block + (768 * 8 + 8)
    modified_9_params = encoder_params + bilstm_block + (768 * 9 + 9)

    params_summary = {
        "encoder_codebert_base": encoder_params,
        "baseline_sdlog_8": baseline_8_params,
        "modified_sdlog_8": modified_8_params,
        "modified_sdlog_9_dt071": modified_9_params,
        "added_head_params": bilstm_block,
        "added_head_pct": round(bilstm_block / baseline_8_params * 100.0, 2),
    }

    # 5. Collect best_val_loss from all runs
    val_losses = {}
    rc_path = PROJECT_ROOT / "sdlog_rq2_android" / "run_config.json"
    if rc_path.exists():
        rc = json.loads(rc_path.read_text(encoding="utf-8"))
        val_losses["Android_baseline"] = {
            "best_val_loss": rc.get("best_val_loss"),
            "peak_gpu_memory_mb": rc.get("environment", {}).get("peak_gpu_memory_mb"),
        }
    for res_file in sorted((BASE_DIR / "runs").glob("*/results.json")):
        d = json.loads(res_file.read_text(encoding="utf-8"))
        val_losses[res_file.parent.name] = {
            "best_val_loss": d.get("best_val_loss"),
            "peak_gpu_memory_mb": d.get("peak_gpu_memory_mb"),
            "elapsed_sec": d.get("elapsed_sec"),
        }

    out = {
        "dedup": dedup,
        "label_dist": label_dist,
        "error_analysis": {
            "total_fp": sum(fp_tokens.values()),
            "fp_top_patterns": fp_tokens.most_common(15),
            "total_fn": sum(fn_by_label.values()),
            "fn_breakdown": dict(fn_by_label),
            "secret_fn_examples": [e for e in fn_examples if e["gt"] == "B-SECRET"],
            "sample_fp_examples": fp_examples,
        },
        "params_summary": params_summary,
        "val_losses": val_losses,
    }

    out_dir = BASE_DIR / "slide_assets"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "data_audit_summary.json"
    out_path.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    audit_dt071_data_and_errors()
