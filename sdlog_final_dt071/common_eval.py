"""
Shared dataset splitting, tokenization, and SDLog official evaluation utilities
for DT071 multi-dataset benchmarking (Baseline vs Modified SDLog vs RQ3 Fine-tuning).
"""

import contextlib
import io
import os
import random
import sys
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
from datasets import Dataset
from sklearn.metrics import classification_report

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SDLOG_REPO_ROOT = Path(os.environ.get("SDLOG_REPO_ROOT", str(PROJECT_ROOT / "SDLog"))).resolve()
ANNOTATED_MAIN_DIR = SDLOG_REPO_ROOT / "annotated_data" / "main"
if str(SDLOG_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(SDLOG_REPO_ROOT))

try:
    from utils.eval import compute_metrics_entity, _get_bin_lbs  # noqa: E402
except ModuleNotFoundError as exc:
    raise ModuleNotFoundError(
        f"Cannot import SDLog utilities from '{SDLOG_REPO_ROOT}'. "
        "Clone https://github.com/mooselab/SDLog into './SDLog' or set SDLOG_REPO_ROOT."
    ) from exc

LABEL_LIST = ["B-CONFIG", "B-ID", "B-MAC", "B-NET", "B-PATH", "B-URL", "B-USER", "O"]


def load_conll(path: Path) -> List[Tuple[List[str], List[str]]]:
    """Load tab-separated CoNLL log sentences (tokens, label strings)."""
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


def write_conll(path: Path, samples: List[Tuple[List[str], List[str]]]) -> None:
    """Write CoNLL log sentences to disk."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for tokens, labels in samples:
            for tok, lb in zip(tokens, labels):
                f.write(f"{tok}\t{lb}\n")
            f.write("\n")


def prepare_loocv_splits(
    target_name: str,
    out_dir: Path,
    val_ratio: float = 0.10,
    seed: int = 42,
) -> Dict[str, Path]:
    """Prepare strict LOOCV train/val/test CoNLL files for `target_name`.

    `target_name` (e.g. 'Android', 'Mac', 'Spark', 'OpenSSH', 'HPC') is strictly
    held out as `test.txt`. The remaining 15 datasets are split 90/10 per dataset
    with `seed` into `train.txt` (27,000) and `val.txt` (3,000).
    """
    target_filename = f"{target_name}_2k.log_structured.txt"
    files = sorted(ANNOTATED_MAIN_DIR.glob("*_2k.log_structured.txt"))
    assert len(files) == 16, f"Expected 16 annotated files, found {len(files)}"

    train_samples: List[Tuple[List[str], List[str]]] = []
    val_samples: List[Tuple[List[str], List[str]]] = []
    test_samples: List[Tuple[List[str], List[str]]] = []

    rng = random.Random(seed)
    for fp in files:
        samples = load_conll(fp)
        if fp.name == target_filename:
            test_samples.extend(samples)
        else:
            idxs = list(range(len(samples)))
            rng.shuffle(idxs)
            n_val = int(len(samples) * val_ratio)
            val_idx = set(idxs[:n_val])
            for i, item in enumerate(samples):
                if i in val_idx:
                    val_samples.append(item)
                else:
                    train_samples.append(item)

    assert len(test_samples) == 2000, f"Missing target dataset {target_filename}"
    rng.shuffle(train_samples)

    paths = {
        "train": out_dir / "train.txt",
        "val": out_dir / "val.txt",
        "test": out_dir / "test.txt",
    }
    write_conll(paths["train"], train_samples)
    write_conll(paths["val"], val_samples)
    write_conll(paths["test"], test_samples)
    return paths


def prepare_rq3_fewshot_splits(
    target_name: str,
    out_dir: Path,
) -> Dict[str, object]:
    """Build exact paper Section 4.3.2 RQ3 splits on target dataset:

    Reserve the first 100 logs containing >=1 sensitive attribute as fine-tuning pool
    (20, 50, 100 nested prefixes) and use the remaining 1,900 logs as the fixed test set.
    """
    target_path = ANNOTATED_MAIN_DIR / f"{target_name}_2k.log_structured.txt"
    samples = load_conll(target_path)
    sens_indices = [i for i, (_, lbs) in enumerate(samples) if any(lb != "O" for lb in lbs)]
    assert len(sens_indices) >= 100, f"{target_name} has < 100 sensitive logs ({len(sens_indices)})"

    ft_pool_idx = sens_indices[:100]
    ft_pool_set = set(ft_pool_idx)
    ft_pool = [samples[i] for i in ft_pool_idx]
    fixed_test = [s for i, s in enumerate(samples) if i not in ft_pool_set]
    assert len(fixed_test) == 1900

    fixed_test_path = out_dir / "rq3_test_1900.txt"
    write_conll(fixed_test_path, fixed_test)

    shot_paths = {}
    for k in (20, 50, 100):
        p = out_dir / f"rq3_ft_{k}.txt"
        write_conll(p, ft_pool[:k])
        shot_paths[k] = p

    return {"shot_paths": shot_paths, "test_path": fixed_test_path}


def tokenize_samples(
    samples: List[Tuple[List[str], List[str]]],
    tokenizer,
    lb2id: Dict[str, int],
    max_length: int = 160,
) -> Dataset:
    """Convert CoNLL samples to tokenized HF Dataset aligned to word boundaries."""
    tokens_col = [s[0] for s in samples]
    tags_col = [[lb2id[lb] for lb in s[1]] for s in samples]

    raw_ds = Dataset.from_dict({"tokens": tokens_col, "ner_tags": tags_col})

    def _tok(examples):
        tok_in = tokenizer(
            examples["tokens"],
            truncation=True,
            max_length=max_length,
            is_split_into_words=True,
        )
        aligned_labels = []
        for idx, labels in enumerate(examples["ner_tags"]):
            word_ids = tok_in.word_ids(batch_index=idx)
            prev_wid = None
            label_ids = []
            for wid in word_ids:
                if wid is None:
                    label_ids.append(-100)
                elif wid != prev_wid:
                    label_ids.append(labels[wid])
                else:
                    label_ids.append(-100)
                prev_wid = wid
            aligned_labels.append(label_ids)
        tok_in["labels"] = aligned_labels
        return tok_in

    return raw_ds.map(_tok, batched=True, remove_columns=["tokens", "ner_tags"])


def detailed_sdlog_eval(
    predictions: np.ndarray,
    label_ids: np.ndarray,
    id2lb: Dict[int, str],
    lb2id: Dict[str, int],
    p_match: bool = True,
) -> Dict[str, object]:
    """Run SDLog's exact utils/eval.py entity evaluation and return full stats (TP/FP/FN)."""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        official = compute_metrics_entity((predictions, label_ids), id2lb, lb2id, p_match=p_match)
    eval_stdout = buf.getvalue()

    o_label_id = lb2id.get("O")
    preds_flat = np.argmax(predictions, axis=2).flatten()
    labels_flat = label_ids.flatten()

    gt_tags, pre_tags = [], []
    cnt_pos = 0
    idx = 0
    while idx < len(labels_flat):
        if labels_flat[idx] == -100:
            idx += 1
            continue
        if labels_flat[idx] == o_label_id:
            gt_tags.append("O")
            if preds_flat[idx] == o_label_id:
                pre_tags.append("O")
            else:
                pred_tag = id2lb.get(int(preds_flat[idx]), "UNKNOWN")
                pre_tags.append(
                    pred_tag[2:] if len(pred_tag) > 2 and pred_tag[0] in ("B", "I") else "O"
                )
            idx += 1
            continue

        bio_tag = id2lb[int(labels_flat[idx])]
        c_start = bio_tag[0]
        cur_type = bio_tag[2:]
        if c_start == "B":
            gt_tags.append(cur_type)
            cnt_pos += 1
            exact = True
            t_idx = idx
            if labels_flat[t_idx] != preds_flat[t_idx]:
                exact = False
            t_idx += 1
            while (
                t_idx < len(labels_flat)
                and labels_flat[t_idx] != -100
                and id2lb.get(int(labels_flat[t_idx]), "")[:1] == "I"
            ):
                if labels_flat[t_idx] != preds_flat[t_idx]:
                    exact = False
                t_idx += 1

            if exact:
                pre_tags.append(cur_type)
            elif p_match and id2lb.get(int(preds_flat[idx]), "")[2:] == cur_type:
                pre_tags.append(cur_type)
            else:
                pre_tags.append("O")
            idx = t_idx
        else:
            idx += 1

    bin_gt, bin_pre = _get_bin_lbs(gt_tags, pre_tags)
    tp = sum(1 for g, p in zip(bin_gt, bin_pre) if g and p)
    fp = sum(1 for g, p in zip(bin_gt, bin_pre) if (not g) and p)
    fn = sum(1 for g, p in zip(bin_gt, bin_pre) if g and (not p))
    bin_rep = classification_report(bin_gt, bin_pre, zero_division=0, digits=6, output_dict=True)

    target_names = sorted(set(gt_tags + pre_tags) - {"O"})
    per_attr = (
        classification_report(gt_tags, pre_tags, labels=target_names, zero_division=0, digits=6, output_dict=True)
        if target_names
        else {}
    )

    p_val = float(bin_rep["True"]["precision"]) if "True" in bin_rep else 0.0
    r_val = float(bin_rep["True"]["recall"]) if "True" in bin_rep else 0.0
    f1_val = float(bin_rep["True"]["f1-score"]) if "True" in bin_rep else 0.0

    return {
        "p_match": p_match,
        "precision_pct": round(p_val * 100.0, 2),
        "recall_pct": round(r_val * 100.0, 2),
        "f1_pct": round(f1_val * 100.0, 2),
        "tp": int(tp),
        "fp": int(fp),
        "fn": int(fn),
        "gt_sensitive_entities": int(cnt_pos),
        "support": int(len(bin_gt)),
        "official_accuracy": float(official.get("accuracy", 0.0)),
        "per_attribute": {
            k: {
                "precision_pct": round(v["precision"] * 100.0, 2),
                "recall_pct": round(v["recall"] * 100.0, 2),
                "f1_pct": round(v["f1-score"] * 100.0, 2),
                "support": int(v["support"]),
            }
            for k, v in per_attr.items()
            if k not in ("micro avg", "macro avg", "weighted avg")
        },
        "eval_stdout": eval_stdout,
    }
