"""Re-run only Modified SDLog (3 seeds: 11, 22, 33) in stable fp32 (lr=3e-5, warmup=0.1)
and update slide_assets/dt071_4models_3seeds.json + fig9_seed_stability_overhead.png."""

import gc
import json
import sys
import tempfile
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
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

from common_eval import load_conll, tokenize_samples
from dt071_secret_experiment import DT071_LABELS
from run_dt071_4models_3seeds import (
    ASSETS_DIR,
    DATA_DIR,
    SEEDS,
    build_model,
    evaluate_predictions,
    predict_and_time,
    summarize,
)


def plot_fig9_clean(results):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 5.1), dpi=220)
    plt.rcParams["font.sans-serif"] = ["DejaVu Sans", "Segoe UI", "Arial"]

    methods = [
        ("regex", "Regex\nBaseline", "#64748B"),
        ("distilroberta", "DistilRoBERTa\n(81.5M)", "#0284C7"),
        ("codebert_vanilla", "CodeBERT gốc\n(124.1M)", "#D97706"),
        ("modified_sdlog", "Modified SDLog\n(126.6M)", "#15803D"),
    ]

    # Panel A: F1 & Secret Recall with 3-seed std error bars
    x = np.arange(len(methods))
    w = 0.35
    f1_means = [results[k]["f1_pct_mean"] for k, _, _ in methods]
    f1_stds = [results[k]["f1_pct_std"] for k, _, _ in methods]
    sr_means = [results[k]["secret_recall_pct_mean"] for k, _, _ in methods]
    sr_stds = [results[k]["secret_recall_pct_std"] for k, _, _ in methods]

    b1 = ax1.bar(x - w / 2, f1_means, w, yerr=f1_stds, capsize=4, label="F1-Score (%)", color="#1D4ED8", alpha=0.92)
    b2 = ax1.bar(x + w / 2, sr_means, w, yerr=sr_stds, capsize=4, label="Secret Recall (%)", color="#15803D", alpha=0.88)

    for bar, m, s in zip(b1, f1_means, f1_stds):
        lbl = f"{m:.2f}±{s:.2f}" if s > 0 else f"{m:.2f}"
        ax1.text(bar.get_x() + bar.get_width() / 2, m + s + 0.6, lbl, ha="center", va="bottom", fontsize=7.6, fontweight="bold", color="#0F172A")
    for bar, m, s in zip(b2, sr_means, sr_stds):
        lbl = f"{m:.2f}±{s:.2f}" if s > 0 else f"{m:.2f}"
        ax1.text(bar.get_x() + bar.get_width() / 2, m + s + 0.6, lbl, ha="center", va="bottom", fontsize=7.6, fontweight="bold", color="#15803D")

    ax1.set_xticks(x)
    ax1.set_xticklabels([lbl for _, lbl, _ in methods], fontsize=8.8, fontweight="bold")
    ax1.set_ylim(72, 105.5)
    ax1.set_ylabel("Score (%)", fontsize=10, fontweight="bold")
    ax1.set_title("A. Ổn định qua 3 Seeds {11, 22, 33} (Mean ± Std)", fontsize=11, fontweight="bold", color="#0F172A", pad=10)
    ax1.grid(axis="y", linestyle="--", alpha=0.35)
    ax1.legend(loc="lower right", fontsize=8.8)

    # Panel B: F1 vs Latency (ms/log) trade-off
    offsets = {
        "regex": (2.5, 1.4),
        "distilroberta": (-3.0, 2.2),
        "codebert_vanilla": (-14.0, -3.5),
        "modified_sdlog": (-22.0, 2.0),
    }
    for k, lbl, col in methods:
        lat = results[k]["latency_ms_per_log_mean"]
        f1 = results[k]["f1_pct_mean"]
        frr = results[k]["frr_pct_mean"]
        size = 150 if k == "regex" else (results[k]["params_m"] * 2.2)
        ax2.scatter(lat, f1, s=size, color=col, alpha=0.9, edgecolors="#0F172A", linewidth=1.2, zorder=4)
        short = lbl.replace("\n", " ")
        dx, dy = offsets[k]
        ax2.annotate(
            f"{short}\nF1={f1:.2f}% | FRR={frr:.2f}%\n({lat:.2f} ms/log)",
            xy=(lat, f1),
            xytext=(lat + dx, f1 + dy),
            fontsize=8.0,
            fontweight="bold",
            color="#0F172A",
            arrowprops=dict(arrowstyle="-", color=col, lw=1.0),
            bbox=dict(boxstyle="round,pad=0.25", fc="#F8FAFC", ec=col, alpha=0.95),
        )

    ax2.set_xlabel("Độ trễ suy luận (ms / log — càng thấp càng nhanh)", fontsize=10, fontweight="bold")
    ax2.set_ylabel("F1-Score trung bình (%)", fontsize=10, fontweight="bold")
    ax2.set_ylim(82, 103.5)
    max_lat = max(results[k]["latency_ms_per_log_mean"] for k, _, _ in methods)
    ax2.set_xlim(-3.0, max_lat + 14.0)
    ax2.set_title("B. Đánh đổi Hiệu năng (F1) vs Tốc độ (ms/log) trên RTX 3050", fontsize=11, fontweight="bold", color="#0F172A", pad=10)
    ax2.grid(True, linestyle="--", alpha=0.35)

    fig.tight_layout()
    out_png = ASSETS_DIR / "fig9_seed_stability_overhead.png"
    fig.savefig(out_png, dpi=220)
    plt.close(fig)
    print("Saved clean chart:", out_png)


def main():
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    json_path = ASSETS_DIR / "dt071_4models_3seeds.json"
    results = json.loads(json_path.read_text(encoding="utf-8"))

    train_samples = load_conll(DATA_DIR / "train.txt")
    val_samples = load_conll(DATA_DIR / "val.txt")
    test_samples = load_conll(DATA_DIR / "test.txt")
    lb2id = {lb: i for i, lb in enumerate(DT071_LABELS)}
    id2lb = {i: lb for i, lb in enumerate(DT071_LABELS)}

    runs = []
    for seed in SEEDS:
        print(f"\n--- Re-running modified_sdlog in fp32 (seed={seed}) ---")
        set_seed(seed)
        tokenizer = AutoTokenizer.from_pretrained("microsoft/codebert-base", add_prefix_space=True)
        train_ds = tokenize_samples(train_samples, tokenizer, lb2id, max_length=256)
        val_ds = tokenize_samples(val_samples, tokenizer, lb2id, max_length=256)
        model = build_model("modified_sdlog", lb2id, id2lb)
        with torch.no_grad():
            model.loss_weights.copy_(torch.tensor(model.config.class_weights, dtype=torch.float32))
        n_params_m = round(sum(p.numel() for p in model.parameters()) / 1e6, 2)

        with tempfile.TemporaryDirectory() as tmpdir:
            args = TrainingArguments(
                output_dir=tmpdir,
                num_train_epochs=8,
                per_device_train_batch_size=4,
                per_device_eval_batch_size=8,
                learning_rate=3e-5,
                max_grad_norm=1.0,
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
            print(f"  Result: F1={metrics['f1_pct']}% | P={metrics['precision_pct']}% | R={metrics['recall_pct']}% | SecR={metrics['secret_recall_pct']}% | FRR={metrics['frr_pct']}% | {metrics['latency_ms_per_log']} ms/log | VRAM={metrics['train_vram_mb']} MB")
            runs.append(metrics)

        del model, trainer
        gc.collect()
        if device.type == "cuda":
            torch.cuda.empty_cache()

    results["modified_sdlog"] = summarize(runs)
    json_path.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print("Updated JSON:", json_path)
    plot_fig9_clean(results)


if __name__ == "__main__":
    main()
