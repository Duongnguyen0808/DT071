"""
Evaluate the Table 4 8-regex anonymization baseline (500 random permutations)
on the held-out Android_2k test set (`data/test_android.txt`).

Two metrics are reported across the 500 sampled permutations (seed=42):
1. category_aware (SDLog utils/eval.py exact rule): predicted tag `B-<ATTR>` must match
   the ground-truth attribute type (so e.g. matching a `B-PATH` token as `$URL` counts
   as FN for PATH / miss in Table-5-style `eval.py`, matching Section 4.2.2.1 behavior).
2. binary_any (overlap-only): any regex match overlapping a ground-truth sensitive token
   counts as TP regardless of predicted attribute label.
"""

import json
import random
import re
from pathlib import Path
from statistics import mean

BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "data" / "test_android.txt"
OUT_PATH = BASE_DIR / "regex_android_results.json"

SEED = 42
NUM_PERMUTATIONS = 500

# Best regex per attribute from SDLog paper Table 4 (p. 18) & Section 4.1.3 (p. 15).
# Note: in PDF Table 4 typeset, MAC lost `\b` and Port lost `{1,5}` braces; we use
# the exact Python regex forms validated in p. 15 / Table 3.
REGEX_SPECS = [
    ("NET", "$IP", "IP", re.compile(r"(\b\d{1,3}(?:\.\d{1,3}){3}\b)")),
    ("MAC", "$MAC", "MAC", re.compile(r"\b([0-9A-Fa-f]{2}[:-]){5}([0-9A-Fa-f]{2})\b")),
    ("PATH", "$PATH", "File path", re.compile(r"(/|)(([\w.-]+|\<\*\>)/)+([\w.-]+|\<\*\>)")),
    ("ID", "$ID", "ID", re.compile(r"[uU]id[:|-|=|\s/]*(\d+)")),
    ("URL", "$URL", "URL", re.compile(r"[A-Za-z\.]+://[A-Za-z0-9\.\/\+#@:_\-]+(?<![:\.])")),
    ("USER", "$USER", "Username", re.compile(r"r?[uU]ser[:|-|=|\s/]*<(\w+)>|r?[uU]ser[:|-|=|\s/]*(\w+)")),
    ("NET", "$PORT", "Port", re.compile(r"[pP]ort[=: |:|=|: |\s/]*(\d{1,5})")),
    ("CONFIG", "$CONFIG", "Configuration", re.compile(r"size\s+(\d+)")),
]


def load_conll(path: Path):
    samples = []
    tokens, labels = [], []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if not line:
                if tokens:
                    samples.append((tokens, labels))
                    tokens, labels = [], []
            else:
                tok, lb = line.split("\t")
                tokens.append(tok)
                labels.append(lb)
    if tokens:
        samples.append((tokens, labels))
    return samples


def apply_pipeline_to_tokens(tokens, ordered_specs):
    """Apply ordered regexes with placeholder substitution to `" ".join(tokens)`.

    Returns a list `pred_attrs` of length len(tokens), where each item is either
    None (no regex match overlapped that token) or the attribute string (e.g. 'ID',
    'PATH', 'URL') of the first regex whose match overlapped characters of that token.
    """
    chars = []
    char_to_tok = []
    for tok_idx, tok in enumerate(tokens):
        if tok_idx > 0:
            chars.append(" ")
            char_to_tok.append(-1)
        for ch in tok:
            chars.append(ch)
            char_to_tok.append(tok_idx)

    cur_str = "".join(chars)
    pred_attrs = [None] * len(tokens)

    for attr_cat, placeholder, _display_name, pattern in ordered_specs:
        matches = list(pattern.finditer(cur_str))
        if not matches:
            continue
        new_chars = []
        new_map = []
        pos = 0
        for m in matches:
            s, e = m.start(), m.end()
            if s == e:
                continue
            new_chars.append(cur_str[pos:s])
            new_map.extend(char_to_tok[pos:s])

            # Record token overlap using original token indices still unmasked
            hit_toks = {t for t in char_to_tok[s:e] if t != -1}
            for t in hit_toks:
                if pred_attrs[t] is None:
                    pred_attrs[t] = attr_cat

            # Replace matched span with placeholder whose chars do not map to tokens
            new_chars.append(placeholder)
            new_map.extend([-1] * len(placeholder))
            pos = e

        new_chars.append(cur_str[pos:])
        new_map.extend(char_to_tok[pos:])
        cur_str = "".join(new_chars)
        char_to_tok = new_map

    return pred_attrs


def score_run(samples, ordered_specs):
    # Track both category-aware (SDLog eval.py rule) and binary overlap-only
    cat_tp = cat_fp = cat_fn = 0
    bin_tp = bin_fp = bin_fn = 0

    for tokens, gt_labels in samples:
        pred_attrs = apply_pipeline_to_tokens(tokens, ordered_specs)
        for gt_lb, pred_attr in zip(gt_labels, pred_attrs):
            if gt_lb == "O":
                if pred_attr is not None:
                    cat_fp += 1
                    bin_fp += 1
            else:
                gt_cat = gt_lb[2:]  # e.g., B-ID -> ID, B-PATH -> PATH
                # Binary overlap: any match is TP
                if pred_attr is not None:
                    bin_tp += 1
                else:
                    bin_fn += 1
                # Category-aware (mirrors SDLog utils/eval.py exact entity rule)
                if pred_attr == gt_cat:
                    cat_tp += 1
                else:
                    cat_fn += 1

    def calc(tp, fp, fn):
        p = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        r = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = 2 * p * r / (p + r) if (p + r) > 0 else 0.0
        return {
            "precision_pct": round(p * 100.0, 4),
            "recall_pct": round(r * 100.0, 4),
            "f1_pct": round(f1 * 100.0, 4),
            "tp": tp,
            "fp": fp,
            "fn": fn,
            "support": tp + fp + fn,
        }

    return calc(cat_tp, cat_fp, cat_fn), calc(bin_tp, bin_fp, bin_fn)


def summarize(records):
    best = max(records, key=lambda r: (r["f1_pct"], r["precision_pct"]))
    worst = min(records, key=lambda r: (r["f1_pct"], r["precision_pct"]))
    return {
        "min": {
            "precision_pct": round(min(r["precision_pct"] for r in records), 2),
            "recall_pct": round(min(r["recall_pct"] for r in records), 2),
            "f1_pct": round(min(r["f1_pct"] for r in records), 2),
            "worst_order_example": worst,
        },
        "max": {
            "precision_pct": round(max(r["precision_pct"] for r in records), 2),
            "recall_pct": round(max(r["recall_pct"] for r in records), 2),
            "f1_pct": round(max(r["f1_pct"] for r in records), 2),
            "best_order_example": best,
        },
        "mean": {
            "precision_pct": round(mean(r["precision_pct"] for r in records), 2),
            "recall_pct": round(mean(r["recall_pct"] for r in records), 2),
            "f1_pct": round(mean(r["f1_pct"] for r in records), 2),
        },
    }


def main():
    samples = load_conll(DATA_PATH)
    rng = random.Random(SEED)

    cat_records = []
    bin_records = []
    seen_orders = []

    for run_idx in range(NUM_PERMUTATIONS):
        order = list(REGEX_SPECS)
        rng.shuffle(order)
        order_names = [spec[2] for spec in order]
        cat_m, bin_m = score_run(samples, order)
        cat_m["order"] = order_names
        bin_m["order"] = order_names
        cat_records.append(cat_m)
        bin_records.append(bin_m)
        seen_orders.append(tuple(order_names))

    # Also compute single-regex-at-a-time breakdown on Android_2k for diagnostic clarity
    per_regex = {}
    for spec in REGEX_SPECS:
        cat_m, bin_m = score_run(samples, [spec])
        per_regex[spec[2]] = {
            "pattern": spec[3].pattern,
            "target_category": spec[0],
            "category_aware": cat_m,
            "binary_any": bin_m,
        }

    out = {
        "dataset": "Android_2k",
        "num_logs": len(samples),
        "ground_truth_sensitive_tokens": sum(
            1 for _, lbs in samples for lb in lbs if lb != "O"
        ),
        "seed": SEED,
        "num_permutations": NUM_PERMUTATIONS,
        "unique_permutations": len(set(seen_orders)),
        "category_aware_eval_py_rule": summarize(cat_records),
        "binary_any_overlap": summarize(bin_records),
        "individual_regex_on_android": per_regex,
    }
    OUT_PATH.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("Saved:", OUT_PATH)
    print("Category-aware (eval.py rule):", json.dumps(out["category_aware_eval_py_rule"], indent=2))
    print("Binary overlap-only:", json.dumps(out["binary_any_overlap"], indent=2))


if __name__ == "__main__":
    main()
