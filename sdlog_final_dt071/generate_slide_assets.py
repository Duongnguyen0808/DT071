"""
Generate 7 high-resolution (300 DPI) Vietnamese charts & architecture diagrams
for the DT071 final presentation slides under `sdlog_final_dt071/slide_assets/`.
"""

import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

BASE_DIR = Path(__file__).resolve().parent
OUT_DIR = BASE_DIR / "slide_assets"
OUT_DIR.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "axes.edgecolor": "#CBD5E1",
    "axes.linewidth": 0.9,
    "grid.color": "#E2E8F0",
    "grid.linestyle": "--",
    "grid.alpha": 0.7,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
})

C_NAVY = "#1E3A5F"
C_BLUE = "#2563EB"
C_TEAL = "#0D9488"
C_AMBER = "#D97706"
C_RED = "#DC2626"
C_SLATE = "#64748B"
C_LIGHT_BLUE = "#EFF6FF"
C_LIGHT_TEAL = "#F0FDFA"
C_LIGHT_AMBER = "#FFFBEB"
C_LIGHT_RED = "#FEF2F2"


def save_fig(fig, name: str):
    path = OUT_DIR / name
    fig.savefig(path, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"[OK] Saved {path}")


def fig1_survey_trend():
    labels = [
        "Regex (Config)\nBảng 4",
        "Regex (ID)\nBảng 4",
        "Regex 8 mẫu\n(Android, 500 runs)",
        "Regex (Username)\nBảng 4",
        "SDLog 0-shot\n(16 tập, TOSEM'26)",
        "SDLog 100-shot\n(15 tập, TOSEM'26)",
        "Modified SDLog\n(DT071 + B-SECRET)",
    ]
    values = [16.3, 38.0, 42.45, 48.5, 92.9, 98.4, 98.26]
    colors = [C_SLATE, C_SLATE, C_AMBER, C_SLATE, C_BLUE, C_NAVY, C_TEAL]

    fig, ax = plt.subplots(figsize=(10.5, 4.8))
    x = np.arange(len(labels))
    bars = ax.bar(x, values, color=colors, width=0.58, edgecolor="none", zorder=3)
    ax.grid(axis="y", zorder=0)
    ax.set_ylim(0, 112)
    ax.set_ylabel("F1-score (%)", fontsize=11, fontweight="bold", color="#1E293B")
    ax.set_title(
        "Xu hướng hiệu năng (F1) từ Regex truyền thống đến Deep Learning (SDLog & DT071)",
        fontsize=12.5, fontweight="bold", color="#0F172A", pad=12,
    )
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8.8)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    for b, v in zip(bars, values):
        ax.text(
            b.get_x() + b.get_width() / 2, v + 2.0, f"{v:.1f}%",
            ha="center", va="bottom", fontsize=9.5, fontweight="bold", color="#0F172A",
        )

    save_fig(fig, "fig1_survey_trend.png")


def fig2_data_distribution():
    audit = json.loads((OUT_DIR / "data_audit_summary.json").read_text(encoding="utf-8"))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.8))

    # Left: 4 LogHub domains (GT sensitive entities & templates from paper Table 2 & runs)
    domains = ["Android\n(Mobile)", "Mac\n(OS)", "Spark\n(Distributed)", "OpenSSH\n(Server)"]
    gt_entities = [257, 439, 1557, 4968]
    templates = [166, 341, 36, 27]

    x1 = np.arange(len(domains))
    b1 = ax1.bar(x1 - 0.18, gt_entities, width=0.35, color=C_BLUE, label="Số thực thể nhạy cảm (GT)", zorder=3)
    ax1.set_yscale("log")
    ax1.set_ylim(10, 15000)
    ax1.set_ylabel("Số lượng (thang log)", fontsize=10, fontweight="bold")
    ax1.set_title("A. Đặc điểm 4 miền LogHub (2.000 log/miền)\n(Mất cân bằng: ~87% token là lớp O)", fontsize=10.5, fontweight="bold")
    ax1.set_xticks(x1)
    ax1.set_xticklabels(domains, fontsize=9)
    ax1.grid(axis="y", zorder=0)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    b2 = ax1.bar(x1 + 0.18, templates, width=0.35, color=C_AMBER, label="Số mẫu câu (Templates)", zorder=3)
    for bar in list(b1) + list(b2):
        h = bar.get_height()
        ax1.text(bar.get_x() + bar.get_width() / 2, h * 1.12, f"{int(h)}", ha="center", va="bottom", fontsize=8.5, fontweight="bold")
    ax1.legend(loc="upper left", fontsize=8.5, frameon=True)

    # Right: DT071 label counts across Train / Val / Test
    lbls = ["B-SECRET", "B-ID", "B-PATH", "B-NET", "B-URL", "B-USER", "B-CONFIG"]
    tr_v = [audit["label_dist"]["train"]["per_label"][k] for k in lbls]
    va_v = [audit["label_dist"]["val"]["per_label"][k] for k in lbls]
    te_v = [audit["label_dist"]["test"]["per_label"][k] for k in lbls]

    y2 = np.arange(len(lbls))
    ax2.barh(y2, tr_v, color=C_NAVY, label="Train (200 log, 20%)", zorder=3)
    ax2.barh(y2, va_v, left=tr_v, color=C_AMBER, label="Val (100 log, 10%)", zorder=3)
    ax2.barh(y2, te_v, left=np.array(tr_v) + np.array(va_v), color=C_TEAL, label="Test (700 log, 70%)", zorder=3)
    ax2.set_yticks(y2)
    ax2.set_yticklabels(lbls, fontsize=9.2, fontweight="bold")
    ax2.invert_yaxis()
    ax2.set_xlabel("Số thực thể (token)", fontsize=10, fontweight="bold")
    ax2.set_title("B. Phân bố 7 lớp nhạy cảm trên bộ DT071 (1.000 JSON logs)\n(0 trùng lặp Train/Val vs Test; ~68% token là O)", fontsize=10.5, fontweight="bold")
    ax2.grid(axis="x", zorder=0)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    for i, tot in enumerate(np.array(tr_v) + np.array(va_v) + np.array(te_v)):
        ax2.text(tot + 18, i, f"{int(tot)}", va="center", fontsize=8.8, fontweight="bold", color="#0F172A")
    ax2.set_xlim(0, max(np.array(tr_v) + np.array(va_v) + np.array(te_v)) * 1.15)
    ax2.legend(loc="lower right", fontsize=8.5, frameon=True)

    fig.tight_layout(w_pad=2.5)
    save_fig(fig, "fig2_data_distribution.png")


def _box(ax, x, y, w, h, text, fc, ec, tc="#0F172A", fontsize=9.2, bold=True, ls="-"):
    p = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.02,rounding_size=0.08",
        facecolor=fc, edgecolor=ec, linewidth=1.6, linestyle=ls, zorder=3,
    )
    ax.add_patch(p)
    ax.text(
        x + w / 2, y + h / 2, text,
        ha="center", va="center", fontsize=fontsize,
        fontweight="bold" if bold else "normal", color=tc, zorder=4,
    )


def _arrow(ax, x1, y1, x2, y2, color="#334155"):
    ax.annotate(
        "", xy=(x2, y2), xytext=(x1, y1),
        arrowprops=dict(arrowstyle="-|>,head_width=0.25,head_length=0.4", color=color, lw=1.6),
        zorder=5,
    )


def fig3_arch_modified_sdlog():
    fig, ax = plt.subplots(figsize=(11.5, 5.6))
    ax.set_xlim(0, 11.5)
    ax.set_ylim(0, 6.2)
    ax.axis("off")

    ax.text(
        5.75, 5.9,
        "So sánh kiến trúc: Baseline SDLog (Gốc) vs Modified SDLog (Đề xuất DT071)",
        ha="center", va="center", fontsize=13, fontweight="bold", color="#0F172A",
    )

    # Left column: Baseline SDLog
    ax.add_patch(FancyBboxPatch((0.2, 0.25), 4.65, 5.2, boxstyle="round,pad=0.05,rounding_size=0.15",
                                facecolor="#F8FAFC", edgecolor="#94A3B8", lw=1.3, ls="--"))
    ax.text(2.52, 5.2, "A. Baseline SDLog (Gốc — 124.06M params)", ha="center", fontsize=9.2, fontweight="bold", color=C_SLATE)

    _box(ax, 0.55, 4.15, 3.95, 0.65, "Input Log Tokens (Whitespace + BPE)\n[t1, t2, ..., tn]", "#FFFFFF", C_SLATE, fontsize=8.4)
    _box(ax, 0.55, 3.05, 3.95, 0.72, "CodeBERT Encoder (12 Transformer Layers)\nHidden size = 768", C_LIGHT_BLUE, C_BLUE, fontsize=8.4)
    _box(ax, 0.55, 1.95, 3.95, 0.65, "Dropout + Linear Classifier\n(768 → 8 nhãn IOB)", "#FFFFFF", C_SLATE, fontsize=8.6)
    _box(ax, 0.55, 0.65, 3.95, 0.80, "Cross-Entropy Loss (đồng đều)\n→ Nhạy cảm mất cân bằng ~87% lớp O", C_LIGHT_RED, C_RED, fontsize=8.2)

    _arrow(ax, 2.52, 4.15, 2.52, 3.77)
    _arrow(ax, 2.52, 3.05, 2.52, 2.60)
    _arrow(ax, 2.52, 1.95, 2.52, 1.45)

    # Right column: Modified SDLog
    ax.add_patch(FancyBboxPatch((5.15, 0.25), 6.15, 5.2, boxstyle="round,pad=0.05,rounding_size=0.15",
                                facecolor="#F0FDFA", edgecolor=C_TEAL, lw=1.6, ls="--"))
    ax.text(8.22, 5.2, "B. Modified SDLog (DT071 — 126.56M params, +2.01%)", ha="center", fontsize=9.2, fontweight="bold", color=C_TEAL)

    _box(ax, 5.55, 4.35, 4.85, 0.55, "Input Log Tokens (LogHub hoặc JSON App Log)", "#FFFFFF", C_TEAL, fontsize=8.4)
    _box(ax, 5.55, 3.45, 4.85, 0.60, "CodeBERT Encoder (12 layers, 768-dim)  [seq_out]", C_LIGHT_BLUE, C_BLUE, fontsize=8.4)
    _box(ax, 5.55, 2.45, 4.85, 0.68, "Residual BiLSTM (256×2, fp32 pack_padded)\n+ Linear Projection (512 → 768)", C_LIGHT_AMBER, C_AMBER, fontsize=8.3)
    _box(ax, 5.55, 1.62, 4.85, 0.52, "Residual Add + LayerNorm(seq_out + proj(h))", "#DCFCE7", C_TEAL, fontsize=8.3)
    _box(ax, 5.55, 0.50, 4.85, 0.80, "Linear Classifier (8 → 9 nhãn: + B-SECRET)\nClass-Weighted Focal Loss (γ=1.5, w_O=1, w_sens=2.5, w_sec=3.0)", C_LIGHT_TEAL, C_NAVY, fontsize=7.6)

    _arrow(ax, 7.98, 4.35, 7.98, 4.05)
    _arrow(ax, 7.98, 3.45, 7.98, 3.13)
    _arrow(ax, 7.98, 2.45, 7.98, 2.14)
    _arrow(ax, 7.98, 1.62, 7.98, 1.30)

    # Residual skip connection arrow on the right side
    ax.annotate(
        "", xy=(10.4, 1.88), xytext=(10.4, 3.75),
        arrowprops=dict(arrowstyle="-|>,head_width=0.25,head_length=0.4", color=C_BLUE, lw=1.8,
                        connectionstyle="arc3,rad=-0.45"),
        zorder=5,
    )
    ax.text(10.85, 2.82, "Residual\nSkip", ha="center", va="center", fontsize=8.0, fontweight="bold", color=C_BLUE)

    save_fig(fig, "fig3_arch_modified_sdlog.png")


def fig4_pipeline_redaction():
    fig, ax = plt.subplots(figsize=(11.8, 4.3))
    ax.set_xlim(0, 11.8)
    ax.set_ylim(0, 4.6)
    ax.axis("off")

    ax.text(
        5.9, 4.3,
        "Luồng xử lý đầu cuối: Structured JSON Redaction Pipeline (DT071)",
        ha="center", va="center", fontsize=13, fontweight="bold", color="#0F172A",
    )

    _box(ax, 0.25, 2.35, 2.1, 1.25, "1. Raw JSON Log\n(.jsonl)\nservice, actor,\ntrace_id, message", "#F8FAFC", C_SLATE, fontsize=8.6)
    _box(ax, 2.75, 2.35, 2.1, 1.25, "2. Pre-tokenize\n& Subword Align\n(is_split_into_words,\nfirst subword)", C_LIGHT_BLUE, C_BLUE, fontsize=8.5)
    _box(ax, 5.25, 2.35, 2.3, 1.25, "3. Modified SDLog\n(9 nhãn + B-SECRET)\nGPU inference:\n15.92 ms/log", C_LIGHT_AMBER, C_AMBER, fontsize=8.6)
    _box(ax, 7.95, 2.35, 1.8, 1.25, "4. Smart Masking\nGiữ cấu trúc key=\nChe actor/trace_id\nGiữ trường debug", C_LIGHT_TEAL, C_TEAL, fontsize=8.3)
    _box(ax, 10.1, 2.35, 1.5, 1.25, "5. Redacted\nJSON Log\n+ Audit\nEntities", "#DCFCE7", C_NAVY, fontsize=8.6)

    _arrow(ax, 2.35, 2.98, 2.75, 2.98)
    _arrow(ax, 4.85, 2.98, 5.25, 2.98)
    _arrow(ax, 7.55, 2.98, 7.95, 2.98)
    _arrow(ax, 9.75, 2.98, 10.1, 2.98)

    # Concrete Before / After Example Box
    _box(
        ax, 0.25, 0.35, 11.35, 1.55,
        "VÍ DỤ THỰC TẾ TRONG redacted_test_logs.jsonl:\n"
        "• Trước che:  Authenticate failed for user duong_prod from 172.20.88.14:9090 with api_key=sk_live_9xK2... status=401 token_ttl=300\n"
        "• Sau che:    Authenticate failed for user <REDACTED_USER> from <REDACTED_NET> with api_key=<REDACTED_SECRET> status=401 token_ttl=300\n"
        "  → Che trọn vẹn USER, NET, API key & đồng bộ actor=<REDACTED_USER>; giữ nguyên 100% trường debug (status=401, token_ttl=300).",
        "#F8FAFC", C_NAVY, tc="#0F172A", fontsize=7.6, bold=False,
    )

    save_fig(fig, "fig4_pipeline_redaction.png")


def fig5_rq2_4domains():
    domains = ["Android", "Mac", "Spark", "OpenSSH", "TB Macro\n(4 miền)"]
    author_f1 = [84.90, 55.40, 63.20, 91.80, 73.83]
    base_f1 = [81.90, 55.81, 19.58, 83.59, 60.22]
    mod_f1 = [83.16, 63.86, 48.52, 85.42, 70.24]

    author_r = [89.90, 49.90, 64.20, 91.60, 73.90]
    base_r = [73.93, 61.28, 14.32, 71.80, 55.33]
    mod_r = [94.16, 64.01, 33.20, 75.14, 66.63]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.6, 4.9))
    x = np.arange(len(domains))
    w = 0.26

    for ax, a_v, b_v, m_v, metric in [
        (ax1, author_f1, base_f1, mod_f1, "F1-score (%)"),
        (ax2, author_r, base_r, mod_r, "Recall (%)"),
    ]:
        r1 = ax.bar(x - w, a_v, w, color="#94A3B8", label="Tác giả (Bảng 5 TOSEM'26)", zorder=3)
        r2 = ax.bar(x, b_v, w, color=C_AMBER, label="Baseline SDLog (Chạy trên máy)", zorder=3)
        r3 = ax.bar(x + w, m_v, w, color=C_TEAL, label="Modified SDLog (BiLSTM + Focal)", zorder=3)
        ax.set_ylim(0, 108)
        ax.set_ylabel(metric, fontsize=10, fontweight="bold")
        ax.set_title(f"RQ2 (0-shot Unseen) — So sánh {metric}", fontsize=11, fontweight="bold")
        ax.set_xticks(x)
        ax.set_xticklabels(domains, fontsize=9.2)
        ax.grid(axis="y", zorder=0)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        for bars in (r1, r2, r3):
            for b in bars:
                h = b.get_height()
                ax.text(b.get_x() + b.get_width() / 2, h + 1.3, f"{h:.1f}", ha="center", va="bottom", fontsize=7.6, fontweight="bold")
        ax.legend(loc="upper left", fontsize=8.2, frameon=True)

    fig.tight_layout(w_pad=2.0)
    save_fig(fig, "fig5_rq2_4domains.png")


def fig6_rq3_fewshot():
    shots = [0, 20, 50, 100]
    data = {
        "Android (Mobile)": {
            "mod": [86.73, 93.33, 93.84, 96.71],
            "base": None,
            "author_100": 92.9,
        },
        "Mac (OS)": {
            "mod": [62.31, 59.14, 81.73, 82.15],
            "base": [52.45, 71.74, 79.41, 88.13],
            "author_100": 93.6,
        },
        "Spark (Distributed)": {
            "mod": [47.27, 88.22, 99.33, 98.11],
            "base": [20.27, 68.99, 97.86, 96.65],
            "author_100": 97.5,
        },
        "OpenSSH (Server)": {
            "mod": [85.43, 95.85, 98.05, 98.96],
            "base": [83.46, 88.23, 98.09, 97.88],
            "author_100": 99.9,
        },
    }

    fig, axes = plt.subplots(2, 2, figsize=(11.5, 7.2), sharex=True)
    for ax, (title, d) in zip(axes.flat, data.items()):
        ax.plot(shots, d["mod"], marker="o", lw=2.3, color=C_TEAL, label="Modified SDLog (BiLSTM + Focal)")
        for sx, sy in zip(shots, d["mod"]):
            ax.text(sx, sy + 2.2, f"{sy:.1f}", ha="center", fontsize=8.2, fontweight="bold", color=C_TEAL)
        if d["base"] is not None:
            ax.plot(shots, d["base"], marker="s", lw=2.0, ls="--", color=C_AMBER, label="Baseline SDLog (Cùng máy)")
        ax.axhline(d["author_100"], color=C_SLATE, ls=":", lw=1.6, label=f"Mốc tác giả 100-shot ({d['author_100']}%)")
        ax.set_title(title, fontsize=10.5, fontweight="bold")
        ax.set_ylim(15, 108)
        ax.set_xticks(shots)
        ax.set_ylabel("F1-score (%)", fontsize=9.2, fontweight="bold")
        ax.grid(True)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.legend(loc="lower right", fontsize=7.8, frameon=True)

    axes[1, 0].set_xlabel("Số mẫu fine-tune tập đích (shots)", fontsize=10, fontweight="bold")
    axes[1, 1].set_xlabel("Số mẫu fine-tune tập đích (shots)", fontsize=10, fontweight="bold")
    fig.suptitle("RQ3: Đường cong thích nghi Few-Shot (0 → 20 → 50 → 100 log) trên 1.900 log test cố định",
                 fontsize=12.5, fontweight="bold", y=1.01)
    fig.tight_layout()
    save_fig(fig, "fig6_rq3_fewshot.png")


def fig7_dt071_results():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.7), gridspec_kw={"width_ratios": [1.45, 1.0]})

    # Left: Precision, Recall, F1, Secret Recall
    metrics = ["Precision", "Recall", "F1-score", "Secret Recall\n(B-SECRET)"]
    regex_v = [82.46, 90.15, 86.13, 100.00]
    zero_v = [100.00, 45.07, 62.14, 0.00]
    ft_v = [98.18, 98.34, 98.26, 99.79]

    x = np.arange(len(metrics))
    w = 0.25
    b1 = ax1.bar(x - w, regex_v, w, color=C_AMBER, label="Regex Baseline (0.072 ms/log)", zorder=3)
    b2 = ax1.bar(x, zero_v, w, color="#94A3B8", label="Zero-shot Modified SDLog (8 nhãn)", zorder=3)
    b3 = ax1.bar(x + w, ft_v, w, color=C_TEAL, label="Fine-tuned DT071 Modified SDLog (9 nhãn)", zorder=3)
    ax1.set_ylim(0, 114)
    ax1.set_ylabel("Tỷ lệ (%)", fontsize=10, fontweight="bold")
    ax1.set_title("A. Hiệu năng phát hiện trên 700 log JSON DT071", fontsize=11, fontweight="bold")
    ax1.set_xticks(x)
    ax1.set_xticklabels(metrics, fontsize=9.2)
    ax1.grid(axis="y", zorder=0)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    for bars in (b1, b2, b3):
        for b in bars:
            h = b.get_height()
            ax1.text(b.get_x() + b.get_width() / 2, h + 1.5, f"{h:.1f}%", ha="center", va="bottom", fontsize=7.1, fontweight="bold")
    ax1.legend(loc="lower left", fontsize=8.0, frameon=True)

    # Right: False Redaction Rate (Lower is better) + Leakage
    methods = ["Regex\nBaseline", "Fine-tuned DT071\n(9 nhãn)"]
    fr_rates = [9.4657, 0.9005]
    fps = [473, 45]
    bars = ax2.bar(methods, fr_rates, width=0.45, color=[C_RED, C_TEAL], zorder=3)
    ax2.set_ylim(0, 11.8)
    ax2.set_ylabel("False Redaction Rate (%)", fontsize=10, fontweight="bold")
    ax2.set_title("B. Tỷ lệ che nhầm trên 4.997 token thường (O)\n(Giảm hơn 10 lần so với Regex!)", fontsize=11, fontweight="bold")
    ax2.grid(axis="y", zorder=0)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    for b, r, fp in zip(bars, fr_rates, fps):
        ax2.text(
            b.get_x() + b.get_width() / 2, r + 0.35,
            f"{r:.2f}%\n({fp} FP)", ha="center", va="bottom", fontsize=9.5, fontweight="bold", color="#0F172A",
        )
    ax2.text(
        0.72, 0.62,
        "Overhead (GPU BS=1):\n15.921 ms/log\n(62.81 logs/s)",
        transform=ax2.transAxes, ha="center", va="center", fontsize=8.6, fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.45", facecolor=C_LIGHT_BLUE, edgecolor=C_BLUE),
    )

    fig.tight_layout(w_pad=2.2)
    save_fig(fig, "fig7_dt071_results.png")


def main():
    fig1_survey_trend()
    fig2_data_distribution()
    fig3_arch_modified_sdlog()
    fig4_pipeline_redaction()
    fig5_rq2_4domains()
    fig6_rq3_fewshot()
    fig7_dt071_results()
    print("\nAll 7 slide figures generated successfully!")


if __name__ == "__main__":
    main()
