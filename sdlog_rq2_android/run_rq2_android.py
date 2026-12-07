import os
import sys
import argparse
import glob
import json
import time
import random
import platform
import contextlib
import io
import numpy as np
import torch
from sklearn.metrics import confusion_matrix, classification_report
from datasets import Dataset, DatasetDict, Features, ClassLabel, Sequence, Value
from transformers import (
    AutoTokenizer,
    AutoModelForTokenClassification,
    Trainer,
    TrainingArguments,
    DataCollatorForTokenClassification,
    set_seed,
)

OUT_ROOT = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(OUT_ROOT)
REPO_ROOT = os.path.abspath(os.environ.get("SDLOG_REPO_ROOT", os.path.join(PROJECT_ROOT, "SDLog")))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

try:
    from utils.dataloader import _load_ner_log_data, _encode_labels
    from utils.specialTokenHandler import tokenize_and_align_labels
    from utils.eval import compute_metrics_entity, _get_bin_lbs
except ModuleNotFoundError as exc:
    raise ModuleNotFoundError(
        f"Cannot import SDLog utilities from '{REPO_ROOT}'. "
        "Clone https://github.com/mooselab/SDLog into './SDLog' or set SDLOG_REPO_ROOT."
    ) from exc


SEED = 42
VAL_RATIO = 0.10  # 10% per source dataset (200/2000) -> 27,000 train, 3,000 val; Android 100% held out
BASE_MODEL = "microsoft/codebert-base"


def write_conll(tokens_list, tags_list, out_path):
    with open(out_path, "w", encoding="utf-8") as f:
        for toks, tags in zip(tokens_list, tags_list):
            for t, g in zip(toks, tags):
                f.write(f"{t}\t{g}\n")
            f.write("\n")


def prepare_loocv_android_splits(data_dir):
    os.makedirs(data_dir, exist_ok=True)
    main_dir = os.path.join(REPO_ROOT, "annotated_data", "main")
    all_files = sorted(glob.glob(os.path.join(main_dir, "*.txt")))
    assert len(all_files) == 16, f"Expected 16 datasets, found {len(all_files)}"

    rng = random.Random(SEED)
    train_tokens, train_tags = [], []
    val_tokens, val_tags = [], []
    test_tokens, test_tags = [], []
    split_summary = {}

    for fp in all_files:
        name = os.path.basename(fp)
        d = _load_ner_log_data(fp)
        n = len(d["tokens"])
        assert n == 2000, f"{name} has {n} logs, expected 2000"

        if name == "Android_2k.log_structured.txt":
            test_tokens = d["tokens"]
            test_tags = d["ner_tags"]
            split_summary[name] = {"role": "test", "count": n}
        else:
            indices = list(range(n))
            rng.shuffle(indices)
            n_val = int(round(n * VAL_RATIO))
            val_idx = sorted(indices[:n_val])
            tr_idx = sorted(indices[n_val:])
            for idx in tr_idx:
                train_tokens.append(d["tokens"][idx])
                train_tags.append(d["ner_tags"][idx])
            for idx in val_idx:
                val_tokens.append(d["tokens"][idx])
                val_tags.append(d["ner_tags"][idx])
            split_summary[name] = {"role": "train+val", "train": len(tr_idx), "val": len(val_idx)}

    # Shuffle combined train set deterministically
    tr_order = list(range(len(train_tokens)))
    rng.shuffle(tr_order)
    train_tokens = [train_tokens[i] for i in tr_order]
    train_tags = [train_tags[i] for i in tr_order]

    train_path = os.path.join(data_dir, "train.txt")
    val_path = os.path.join(data_dir, "val.txt")
    test_path = os.path.join(data_dir, "test_android.txt")

    write_conll(train_tokens, train_tags, train_path)
    write_conll(val_tokens, val_tags, val_path)
    write_conll(test_tokens, test_tags, test_path)

    return train_path, val_path, test_path, split_summary


def build_datasets(train_path, val_path, test_path):
    tr_raw = _load_ner_log_data(train_path)
    va_raw = _load_ner_log_data(val_path)
    te_raw = _load_ner_log_data(test_path)

    label_list = sorted({tag for tags in tr_raw["ner_tags"] for tag in tags})
    label_to_id = {l: i for i, l in enumerate(label_list)}
    id_to_label = {i: l for i, l in enumerate(label_list)}

    tr_enc = _encode_labels(tr_raw, label_to_id)
    va_enc = _encode_labels(va_raw, label_to_id)
    te_enc = _encode_labels(te_raw, label_to_id)

    features = Features({
        "tokens": Sequence(feature=Value("string")),
        "ner_tags": Sequence(feature=ClassLabel(names=label_list)),
    })
    ds = DatasetDict({
        "train": Dataset.from_dict(tr_enc, features=features),
        "validation": Dataset.from_dict(va_enc, features=features),
        "test": Dataset.from_dict(te_enc, features=features),
    })
    return ds, label_list, label_to_id, id_to_label


def detailed_sdlog_eval(logits, label_ids, id2lb, lb2id, p_match=True):
    """Run exact SDLog eval.py logic and extract TP, FP, FN, Precision, Recall, F1."""
    preds_flat = logits.argmax(axis=2).reshape(-1)
    labels_flat = label_ids.reshape(-1)

    # Capture official compute_metrics_entity output
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        official_out = compute_metrics_entity(
            (logits, label_ids), id2lb, lb2id, p_match=p_match, cross_val=False
        )
    eval_stdout = buf.getvalue()

    # Re-run span aggregation identically to utils/eval.py to extract exact TP, FP, FN
    index = 0
    cnt_pos = 0
    acc_correct = 0
    gt_tags = []
    pre_tags = []
    o_label_id = lb2id.get("O")

    while index < len(labels_flat):
        if labels_flat[index] == -100:
            index += 1
            continue
        elif o_label_id is not None and labels_flat[index] == o_label_id:
            gt_tags.append("O")
            if preds_flat[index] == o_label_id:
                pre_tags.append("O")
            else:
                predicted_tag = id2lb.get(int(preds_flat[index]), "UNKNOWN")
                pre_tags.append(
                    predicted_tag[2:]
                    if len(predicted_tag) > 2 and predicted_tag[0] in ["B", "I"]
                    else "O"
                )
            index += 1
            continue

        BIO_tag = id2lb[int(labels_flat[index])]
        c_start = BIO_tag[0]
        cur_entity_type = BIO_tag[2:]
        if c_start == "B":
            gt_tags.append(cur_entity_type)
            cnt_pos += 1
            current_entity_match_correct = True
            temp_index = index
            if labels_flat[temp_index] != preds_flat[temp_index]:
                current_entity_match_correct = False
            temp_index += 1
            while (
                temp_index < len(labels_flat)
                and labels_flat[temp_index] != -100
                and id2lb.get(int(labels_flat[temp_index]), "")[:1] == "I"
            ):
                if labels_flat[temp_index] != preds_flat[temp_index]:
                    current_entity_match_correct = False
                temp_index += 1

            if current_entity_match_correct:
                pre_tags.append(cur_entity_type)
                acc_correct += 1
            elif p_match:
                predicted_b_tag = id2lb.get(int(preds_flat[index]), "")
                if predicted_b_tag[2:] == cur_entity_type:
                    pre_tags.append(cur_entity_type)
                    acc_correct += 1
                else:
                    pre_tags.append("O")
            else:
                pre_tags.append("O")
            index = temp_index
        else:
            index += 1

    bin_gt, bin_pre = _get_bin_lbs(gt_tags, pre_tags)
    tp = sum(1 for g, p in zip(bin_gt, bin_pre) if g and p)
    fp = sum(1 for g, p in zip(bin_gt, bin_pre) if (not g) and p)
    fn = sum(1 for g, p in zip(bin_gt, bin_pre) if g and (not p))
    bin_rep = classification_report(bin_gt, bin_pre, zero_division=0, digits=6, output_dict=True)

    unique_gt = sorted(list(set(gt_tags) - {"O"}))
    unique_pre = sorted(list(set(pre_tags) - {"O"}))
    target_names = sorted(list(set(unique_gt + unique_pre)))
    per_attr_rep = classification_report(
        gt_tags, pre_tags, labels=target_names, zero_division=0, digits=6, output_dict=True
    )

    return {
        "p_match": p_match,
        "precision": float(bin_rep["True"]["precision"]),
        "recall": float(bin_rep["True"]["recall"]),
        "f1": float(bin_rep["True"]["f1-score"]),
        "tp": int(tp),
        "fp": int(fp),
        "fn": int(fn),
        "gt_sensitive_entities": int(cnt_pos),
        "support_non_OO": int(len(bin_gt)),
        "exact_or_pmatch_entity_acc": float(official_out["accuracy"]),
        "per_attribute_report": per_attr_rep,
        "eval_stdout": eval_stdout,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--resume-from-checkpoint", type=str, default=None)
    args = parser.parse_args()

    t_start = time.time()
    set_seed(SEED)

    data_dir = os.path.join(OUT_ROOT, "data")
    ckpt_dir = os.path.join(OUT_ROOT, "checkpoints")
    best_model_dir = os.path.join(OUT_ROOT, "best_model")
    log_dir = os.path.join(OUT_ROOT, "logs")
    os.makedirs(ckpt_dir, exist_ok=True)
    os.makedirs(best_model_dir, exist_ok=True)
    os.makedirs(log_dir, exist_ok=True)

    print("1. Preparing LOOCV Android split (15 datasets train/val, Android_2k test)...")
    train_path, val_path, test_path, split_summary = prepare_loocv_android_splits(data_dir)
    ds, label_list, lb2id, id2lb = build_datasets(train_path, val_path, test_path)
    print(f"Labels ({len(label_list)}): {label_list}")
    print(f"Dataset sizes -> train: {len(ds['train'])}, val: {len(ds['validation'])}, test(Android): {len(ds['test'])}")

    tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL, add_prefix_space=True)
    tokenized_ds = ds.map(lambda ex: tokenize_and_align_labels(ex, tokenizer), batched=True)

    model = AutoModelForTokenClassification.from_pretrained(
        BASE_MODEL, num_labels=len(label_list), id2label=id2lb, label2id=lb2id
    )

    training_args = TrainingArguments(
        output_dir=ckpt_dir,
        eval_strategy="steps",
        eval_steps=300,
        save_strategy="steps",
        save_steps=300,
        logging_dir=log_dir,
        logging_steps=300,
        per_device_train_batch_size=2,
        per_device_eval_batch_size=32,
        num_train_epochs=2,
        learning_rate=5e-5,
        weight_decay=0.01,
        lr_scheduler_type="linear",
        load_best_model_at_end=True,
        metric_for_best_model="eval_loss",
        greater_is_better=False,
        save_total_limit=3,
        seed=SEED,
        report_to="none",
    )

    data_collator = DataCollatorForTokenClassification(tokenizer)

    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=tokenized_ds["train"],
        eval_dataset=tokenized_ds["validation"],
        processing_class=tokenizer,
        data_collator=data_collator,
    )

    resume_ckpt = args.resume_from_checkpoint
    if resume_ckpt:
        print(f"2. Resuming 2-epoch training on 15 datasets from {resume_ckpt}...")
    else:
        print("2. Starting full 2-epoch training on 15 datasets...")
    train_output = trainer.train(resume_from_checkpoint=resume_ckpt)
    trainer.save_model(best_model_dir)
    tokenizer.save_pretrained(best_model_dir)

    print("3. Best checkpoint info:", trainer.state.best_model_checkpoint, "best eval_loss:", trainer.state.best_metric)

    print("4. Evaluating best checkpoint on held-out Android_2k (2,000 logs)...")
    pred_out = trainer.predict(tokenized_ds["test"])
    eval_pmatch_true = detailed_sdlog_eval(pred_out.predictions, pred_out.label_ids, id2lb, lb2id, p_match=True)
    eval_pmatch_false = detailed_sdlog_eval(pred_out.predictions, pred_out.label_ids, id2lb, lb2id, p_match=False)

    print("\n=== OFFICIAL SDLog EVALUATOR (p_match=True, matches Table 5 logic) ===")
    print(eval_pmatch_true["eval_stdout"])
    print(f"TP={eval_pmatch_true['tp']}, FP={eval_pmatch_true['fp']}, FN={eval_pmatch_true['fn']}, Support={eval_pmatch_true['support_non_OO']}")

    elapsed = time.time() - t_start
    print(f"Total elapsed time: {elapsed:.1f}s ({elapsed/60:.1f} min)")

    # Save configuration & results
    config_record = {
        "base_model": BASE_MODEL,
        "seed": SEED,
        "val_ratio_per_train_dataset": VAL_RATIO,
        "split_summary": split_summary,
        "label_list": label_list,
        "training_args": {
            "loss": "CrossEntropyLoss (AutoModelForTokenClassification)",
            "optimizer": "AdamW",
            "learning_rate": 5e-5,
            "weight_decay": 0.01,
            "num_train_epochs": 2,
            "lr_scheduler_type": "linear",
            "eval_strategy": "steps",
            "eval_steps": 300,
            "save_strategy": "steps",
            "save_steps": 300,
            "load_best_model_at_end": True,
            "metric_for_best_model": "eval_loss",
            "per_device_train_batch_size": 2,
            "per_device_eval_batch_size": 32,
        },
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "torch": torch.__version__,
            "cuda_available": torch.cuda.is_available(),
            "gpu_name": torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
            "peak_gpu_memory_mb": round(torch.cuda.max_memory_allocated() / 1024**2, 2) if torch.cuda.is_available() else None,
        },
        "train_runtime_sec": train_output.metrics.get("train_runtime"),
        "total_wall_time_sec": round(elapsed, 2),
        "best_model_checkpoint": trainer.state.best_model_checkpoint,
        "best_val_loss": trainer.state.best_metric,
        "resumed_from_checkpoint": resume_ckpt,
    }
    with open(os.path.join(OUT_ROOT, "run_config.json"), "w", encoding="utf-8") as f:
        json.dump(config_record, f, indent=2)

    with open(os.path.join(OUT_ROOT, "trainer_state.json"), "w", encoding="utf-8") as f:
        json.dump(trainer.state.log_history, f, indent=2)

    results_record = {
        "paper_table5_android": {"precision_pct": 80.5, "recall_pct": 89.9, "f1_pct": 84.9, "support": 313},
        "reproduced_pmatch_true": eval_pmatch_true,
        "reproduced_pmatch_false_strict": eval_pmatch_false,
    }
    with open(os.path.join(OUT_ROOT, "android_eval_results.json"), "w", encoding="utf-8") as f:
        json.dump(results_record, f, indent=2)


if __name__ == "__main__":
    main()
