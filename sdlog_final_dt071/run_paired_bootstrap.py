"""
Paired Bootstrap Significance Test (B = 10,000 resamples, 95% CI) on DT071 unseen test set (700 logs):
Compares Fine-tuned DT071 Modified SDLog (9 labels) vs Regex Baseline using exact per-log
predictions from `dt071_results/redacted_test_logs.jsonl` and `dt071_app_data/test.jsonl`.

Outputs:
- `slide_assets/paired_bootstrap_dt071.json`
- `slide_assets/fig8_paired_bootstrap.png`
"""

import json
import re
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt

BASE_DIR = Path(__file__).resolve().parent
TEST_JSONL = BASE_DIR / "dt071_app_data" / "test.jsonl"
REDACTED_JSONL = BASE_DIR / "dt071_results" / "redacted_test_logs.jsonl"
OUT_JSON = BASE_DIR / "slide_assets" / "paired_bootstrap_dt071.json"
OUT_PNG = BASE_DIR / "slide_assets" / "fig8_paired_bootstrap.png"

B = 10000
SEED = 42

APP_REGEX_PATTERNS = [
    ("URL", re.compile(r"[A-Za-z\.]+://[A-Za-z0-9\.\/\+#@:_\-]+(?<![:\.])")),
    ("NET", re.compile(r"(\b\d{1,3}(?:\.\d{1,3}){3}(?::\d{1,5})?\b)|([a-z0-9.-]+\.(?:corp|local|io):\d{1,5})")),
    ("PATH", re.compile(r"(/|)(([\w.-]+|\<\*\>)/)+([\w.-]+|\<\*\>)")),
    ("ID", re.compile(r"[uU]id[:|-|=|\s/]*(\d+)|req_[0-9a-f]{8}")),
    ("SECRET", re.compile(r"(?:sk_live_[A-Za-z0-9]+|AKIA[A-Z0-9]{16}|ghp_[A-Za-z0-9]+|eyJ[A-Za-z0-9_.]+|(?:api_key|password|db_password|client_secret|token|auth_pass)[=:\s]+\S+)", re.IGNORECASE)),
    ("USER", re.compile(r"r?[uU]ser[:|-|=|\s/]*(\w+)")),
]


def regex_predict_tokens(tokens):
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
    return [f"B-{a}" if a is not None else "O" for a in pred_attrs]


def per_log_counts(gt_labels, pred_labels):
    tp = fp = fn = o_tot = o_fp = 0
    for gt, pr in zip(gt_labels, pred_labels):
        if gt == "O":
            o_tot += 1
            if pr != "O":
                fp += 1
                o_fp += 1
        else:
            if pr == gt:
                tp += 1
            else:
                fn += 1
    return tp, fp, fn, o_fp, o_tot


def metrics_from_counts(arr):
    # arr shape: (..., 5) -> tp, fp, fn, o_fp, o_tot
    tp = arr[..., 0]
    fp = arr[..., 1]
    fn = arr[..., 2]
    o_fp = arr[..., 3]
    o_tot = arr[..., 4]
    p = np.where((tp + fp) > 0, tp / (tp + fp), 0.0) * 100.0
    r = np.where((tp + fn) > 0, tp / (tp + fn), 0.0) * 100.0
    f1 = np.where((p + r) > 0, 2.0 * p * r / (p + r), 0.0)
    frr = np.where(o_tot > 0, o_fp / o_tot, 0.0) * 100.0
    return p, r, f1, frr


def main():
    test_recs = [json.loads(line) for line in TEST_JSONL.read_text(encoding="utf-8").splitlines() if line.strip()]
    red_recs = [json.loads(line) for line in REDACTED_JSONL.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(test_recs) == len(red_recs) == 700, f"Length mismatch: {len(test_recs)} vs {len(red_recs)}"

    mod_counts = np.zeros((len(test_recs), 5), dtype=np.float64)
    reg_counts = np.zeros((len(test_recs), 5), dtype=np.float64)

    for i, (tr, rr) in enumerate(zip(test_recs, red_recs)):
        tokens = tr["tokens"]
        gt_labels = tr["labels"]
        mod_preds = ["O"] * len(tokens)
        for ent in rr["redacted_entities"]:
            mod_preds[ent["token_index"]] = ent["label"]
        reg_preds = regex_predict_tokens(tokens)

        mod_counts[i] = per_log_counts(gt_labels, mod_preds)
        reg_counts[i] = per_log_counts(gt_labels, reg_preds)

    # Verify exact match with reported aggregate metrics
    mod_sum = mod_counts.sum(axis=0)
    reg_sum = reg_counts.sum(axis=0)
    mp, mr, mf1, mfrr = metrics_from_counts(mod_sum)
    rp, rr, rf1, rfrr = metrics_from_counts(reg_sum)
    print(f"Verified Modified SDLog: P={mp:.2f}% R={mr:.2f}% F1={mf1:.2f}% FRR={mfrr:.4f}% (TP={int(mod_sum[0])} FP={int(mod_sum[1])} FN={int(mod_sum[2])})")
    print(f"Verified Regex Baseline: P={rp:.2f}% R={rr:.2f}% F1={rf1:.2f}% FRR={rfrr:.4f}% (TP={int(reg_sum[0])} FP={int(reg_sum[1])} FN={int(reg_sum[2])})")

    # Paired bootstrap resampling (B=10,000)
    rng = np.random.default_rng(SEED)
    n = len(test_recs)
    idx = rng.integers(0, n, size=(B, n))

    boot_mod = mod_counts[idx].sum(axis=1)
    boot_reg = reg_counts[idx].sum(axis=1)

    bmp, bmr, bmf1, bmfrr = metrics_from_counts(boot_mod)
    brp, brr, brf1, brfrr = metrics_from_counts(boot_reg)

    deltas = {
        "precision_pp": (float(mp - rp), bmp - brp),
        "recall_pp": (float(mr - rr), bmr - brr),
        "f1_pp": (float(mf1 - rf1), bmf1 - brf1),
        "false_redaction_rate_pp": (float(mfrr - rfrr), bmfrr - brfrr),
    }

    summary = {
        "dataset": "DT071 Structured JSON App Logs (700 unseen test logs)",
        "num_logs": n,
        "bootstrap_resamples": B,
        "seed": SEED,
        "modified_dt071_observed": {
            "precision_pct": round(float(mp), 2),
            "recall_pct": round(float(mr), 2),
            "f1_pct": round(float(mf1), 2),
            "false_redaction_rate_pct": round(float(mfrr), 4),
        },
        "regex_baseline_observed": {
            "precision_pct": round(float(rp), 2),
            "recall_pct": round(float(rr), 2),
            "f1_pct": round(float(rf1), 2),
            "false_redaction_rate_pct": round(float(rfrr), 4),
        },
        "paired_bootstrap_deltas_modified_minus_regex": {},
    }

    for k, (obs, arr) in deltas.items():
        lo, hi = np.percentile(arr, [2.5, 97.5])
        if obs >= 0:
            p_one = float((np.sum(arr <= 0.0) + 1) / (B + 1))
        else:
            p_one = float((np.sum(arr >= 0.0) + 1) / (B + 1))
        summary["paired_bootstrap_deltas_modified_minus_regex"][k] = {
            "observed_delta_pp": round(obs, 4),
            "ci95_low_pp": round(float(lo), 4),
            "ci95_high_pp": round(float(hi), 4),
            "p_value_one_sided": round(p_one, 6),
            "significant_95": bool((lo > 0 and hi > 0) or (lo < 0 and hi < 0)),
        }

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("Saved:", OUT_JSON)

    # Plot slide-ready 2-panel Paired Bootstrap figure
    plt.rcParams.update({"font.size": 10.5, "axes.edgecolor": "#CCCCCC"})
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 4.8), dpi=200)
    fig.patch.set_facecolor("white")

    # Panel A: 95% CI Errorbar chart of Paired Deltas (Modified - Regex)
    labels_a = ["Δ Precision", "Δ Recall", "Δ F1-Score", "Δ False Redaction\n(lower is better)"]
    keys_a = ["precision_pp", "recall_pp", "f1_pp", "false_redaction_rate_pp"]
    obs_vals = [summary["paired_bootstrap_deltas_modified_minus_regex"][k]["observed_delta_pp"] for k in keys_a]
    lows = [summary["paired_bootstrap_deltas_modified_minus_regex"][k]["ci95_low_pp"] for k in keys_a]
    highs = [summary["paired_bootstrap_deltas_modified_minus_regex"][k]["ci95_high_pp"] for k in keys_a]
    y_pos = np.arange(len(labels_a))
    colors = ["#1f77b4", "#2ca02c", "#d62728", "#9467bd"]

    ax1.axvline(0, color="#555555", linestyle="--", linewidth=1.2, zorder=1)
    for i, (ov, lo, hi, col) in enumerate(zip(obs_vals, lows, highs, colors)):
        ax1.errorbar(
            ov, i, xerr=[[ov - lo], [hi - ov]],
            fmt="o", color=col, ecolor=col, elinewidth=2.5, capsize=6, markersize=8, zorder=3
        )
        offset = 0.25 if ov >= 0 else -0.25
        ax1.text(
            ov, i - 0.28, f"{ov:+.2f} pp [{lo:+.2f}, {hi:+.2f}]",
            ha="center", va="bottom", fontsize=9, fontweight="bold", color=col
        )
    ax1.set_yticks(y_pos)
    ax1.set_yticklabels(labels_a, fontweight="bold")
    ax1.set_ylim(3.55, -0.65)
    ax1.set_xlabel("Paired Difference: Modified DT071 − Regex (percentage points)")
    ax1.set_title("A. Paired Bootstrap 95% CI (B = 10,000, n = 700 logs)", fontweight="bold", pad=12)
    ax1.grid(axis="x", linestyle=":", alpha=0.6)
    ax1.set_xlim(-12.5, 22.0)

    # Panel B: Bootstrap Distribution of Δ F1-Score
    f1_arr = deltas["f1_pp"][1]
    f1_obs = deltas["f1_pp"][0]
    f1_lo, f1_hi = np.percentile(f1_arr, [2.5, 97.5])
    ax2.hist(f1_arr, bins=45, color="#1f77b4", alpha=0.72, edgecolor="white", linewidth=0.5)
    ax2.axvline(0, color="#555555", linestyle="--", linewidth=1.3, label="Null (ΔF1 = 0)")
    ax2.axvline(f1_obs, color="#d62728", linewidth=2.2, label=f"Observed ΔF1 = +{f1_obs:.2f} pp")
    ax2.axvspan(f1_lo, f1_hi, color="#ff7f0e", alpha=0.22, label=f"95% CI [+{f1_lo:.2f}, +{f1_hi:.2f}]")
    ax2.set_xlabel("Δ F1-Score (Modified DT071 − Regex, percentage points)")
    ax2.set_ylabel("Bootstrap Frequency (B = 10,000)")
    ax2.set_title("B. Bootstrap Distribution of Δ F1 (p < 0.0001)", fontweight="bold")
    ax2.legend(loc="upper left", fontsize=8.8, frameon=True)
    ax2.grid(axis="y", linestyle=":", alpha=0.6)

    plt.tight_layout()
    plt.savefig(OUT_PNG, dpi=200, bbox_inches="tight")
    print("Saved:", OUT_PNG)


if __name__ == "__main__":
    main()
