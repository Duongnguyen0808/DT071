import os
import sys
import time
import json
import torch
from transformers import (
    AutoTokenizer,
    AutoModelForTokenClassification,
    Trainer,
    TrainingArguments,
    DataCollatorForTokenClassification,
    set_seed,
)

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(OUT_DIR)
REPO_ROOT = os.path.abspath(os.environ.get("SDLOG_REPO_ROOT", os.path.join(PROJECT_ROOT, "SDLog")))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)
try:
    from utils.dataloader import construct_dataset, construct_dataset_wo_train, _load_ner_log_data
    from utils.specialTokenHandler import tokenize_and_align_labels
    from utils.eval import compute_metrics_entity
except ModuleNotFoundError as exc:
    raise ModuleNotFoundError(
        f"Cannot import SDLog utilities from '{REPO_ROOT}'. "
        "Clone https://github.com/mooselab/SDLog into './SDLog' or set SDLOG_REPO_ROOT."
    ) from exc

os.makedirs(OUT_DIR, exist_ok=True)


def extract_tp_fp_fn(labels_flat, preds_flat, id2lb, lb2id, p_match=True):
    """Mirror utils/eval.py::_calc_matrics exactly and also return TP, FP, FN, Support."""
    from sklearn.metrics import classification_report, confusion_matrix
    import io, contextlib

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        res = compute_metrics_entity(
            (preds_flat, labels_flat), id2lb, lb2id, p_match=p_match, cross_val=False
        )
    stdout_text = buf.getvalue()
    # Parse precision, recall, f1 printed by compute_metrics_entity
    prec = rec = f1 = None
    for line in stdout_text.splitlines():
        if "Precision (TP/TP+FP):" in line:
            prec = float(line.split(":")[-1].strip())
        elif "Recall (TP/TP+FN):" in line:
            rec = float(line.split(":")[-1].strip())
        elif "F1 score" in line and ":" in line:
            f1 = float(line.split(":")[-1].strip())
    return res, prec, rec, f1, stdout_text


def main():
    set_seed(42)
    print("CUDA available:", torch.cuda.is_available())
    if torch.cuda.is_available():
        print("Device:", torch.cuda.get_device_name(0))

    # 1. Smoke test public SDLog_main checkpoint on 100 lines of Android_2k
    android_path = os.path.join(REPO_ROOT, "annotated_data", "main", "Android_2k.log_structured.txt")
    smoke_test_path = os.path.join(OUT_DIR, "smoke_android_100.txt")
    data = _load_ner_log_data(android_path)
    with open(smoke_test_path, "w", encoding="utf-8") as f:
        for toks, tags in zip(data["tokens"][:100], data["ner_tags"][:100]):
            for t, g in zip(toks, tags):
                f.write(f"{t}\t{g}\n")
            f.write("\n")

    print("\n--- Smoke Test 1: Public LogSensitiveResearcher/SDLog_main on 100 Android lines ---")
    t0 = time.time()
    pub_model = AutoModelForTokenClassification.from_pretrained("LogSensitiveResearcher/SDLog_main")
    tokenizer = AutoTokenizer.from_pretrained("microsoft/codebert-base", add_prefix_space=True)
    ds_pub, _ = construct_dataset_wo_train(pub_model.config.to_dict(), smoke_test_path)
    tok_pub = ds_pub.map(lambda ex: tokenize_and_align_labels(ex, tokenizer), batched=True)
    lb2id = pub_model.config.to_dict()["label2id"]
    id2lb = pub_model.config.to_dict()["id2label"]

    trainer_pub = Trainer(
        model=pub_model,
        eval_dataset=tok_pub["test"],
        args=TrainingArguments(output_dir=os.path.join(OUT_DIR, "smoke_tmp"), per_device_eval_batch_size=32, report_to="none"),
        data_collator=DataCollatorForTokenClassification(tokenizer),
        compute_metrics=lambda p: compute_metrics_entity(p, id2lb, lb2id, p_match=True),
    )
    pub_metrics = trainer_pub.evaluate()
    print(f"Smoke Test 1 done in {time.time() - t0:.2f}s | eval_loss={pub_metrics.get('eval_loss'):.4f}")

    # 2. Smoke test training from microsoft/codebert-base (200 train lines, 50 val lines, 20 steps)
    print("\n--- Smoke Test 2: Train microsoft/codebert-base (50 steps) to benchmark GPU speed ---")
    apache_path = os.path.join(REPO_ROOT, "annotated_data", "main", "Apache_2k.log_structured.txt")
    ap_data = _load_ner_log_data(apache_path)
    smoke_train = os.path.join(OUT_DIR, "smoke_train_200.txt")
    with open(smoke_train, "w", encoding="utf-8") as f:
        for toks, tags in zip(ap_data["tokens"][:200], ap_data["ner_tags"][:200]):
            for t, g in zip(toks, tags):
                f.write(f"{t}\t{g}\n")
            f.write("\n")

    ds_train, label_list = construct_dataset(smoke_train, smoke_test_path)
    l2i = {l: i for i, l in enumerate(label_list)}
    i2l = {i: l for i, l in enumerate(label_list)}
    tok_tr = ds_train.map(lambda ex: tokenize_and_align_labels(ex, tokenizer), batched=True)
    base_model = AutoModelForTokenClassification.from_pretrained(
        "microsoft/codebert-base", num_labels=len(label_list), id2label=i2l, label2id=l2i
    )
    t1 = time.time()
    tr_args = TrainingArguments(
        output_dir=os.path.join(OUT_DIR, "smoke_train_out"),
        max_steps=50,
        per_device_train_batch_size=2,
        per_device_eval_batch_size=32,
        eval_strategy="steps",
        eval_steps=25,
        save_strategy="no",
        learning_rate=5e-5,
        weight_decay=0.01,
        seed=42,
        report_to="none",
        logging_steps=25,
    )
    trainer_tr = Trainer(
        model=base_model,
        args=tr_args,
        train_dataset=tok_tr["train"],
        eval_dataset=tok_tr["test"],
        processing_class=tokenizer,
        data_collator=DataCollatorForTokenClassification(tokenizer),
    )
    trainer_tr.train()
    dt = time.time() - t1
    print(f"Smoke Test 2 (50 steps, bs=2) done in {dt:.2f}s ({50/dt:.2f} steps/s)")
    if torch.cuda.is_available():
        print(f"Peak GPU memory allocated: {torch.cuda.max_memory_allocated() / 1024**2:.1f} MB")


if __name__ == "__main__":
    main()
