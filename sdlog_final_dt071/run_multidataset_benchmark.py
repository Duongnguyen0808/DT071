"""
Run LOOCV (RQ2) + Few-Shot Adaptation (RQ3) for Baseline or Modified SDLog on any LogHub target.
"""

import argparse
import copy
import json
import sys
import time
from pathlib import Path

import torch
from transformers import (
    AutoModelForTokenClassification,
    AutoTokenizer,
    DataCollatorForTokenClassification,
    Trainer,
    TrainingArguments,
    set_seed,
)

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

from common_eval import (  # noqa: E402
    LABEL_LIST,
    detailed_sdlog_eval,
    load_conll,
    prepare_loocv_splits,
    prepare_rq3_fewshot_splits,
    tokenize_samples,
)
from modified_model import (  # noqa: E402
    SDLogModifiedConfig,
    SDLogModifiedForTokenClassification,
)

BASE_MODEL = "microsoft/codebert-base"


def build_model(model_type: str, lb2id: dict, id2lb: dict, args):
    if model_type == "baseline":
        return AutoModelForTokenClassification.from_pretrained(
            BASE_MODEL,
            num_labels=len(LABEL_LIST),
            id2label=id2lb,
            label2id=lb2id,
        )
    if model_type == "modified":
        cfg = SDLogModifiedConfig.from_pretrained(
            BASE_MODEL,
            num_labels=len(LABEL_LIST),
            id2label=id2lb,
            label2id=lb2id,
            bilstm_hidden=args.bilstm_hidden,
            focal_gamma=args.focal_gamma,
            sensitive_weight=args.sensitive_weight,
            o_label_id=lb2id["O"],
        )
        return SDLogModifiedForTokenClassification.from_pretrained(BASE_MODEL, config=cfg)
    raise ValueError(f"Unknown model_type: {model_type}")


def load_saved_model(model_type: str, model_dir: Path):
    if model_type == "baseline":
        return AutoModelForTokenClassification.from_pretrained(str(model_dir))
    return SDLogModifiedForTokenClassification.from_pretrained(str(model_dir))


def run_rq3(
    target_name: str,
    model_type: str,
    base_ckpt_dir: Path,
    run_dir: Path,
    tokenizer,
    lb2id: dict,
    id2lb: dict,
    args,
):
    print(f"\n=== Running RQ3 Few-Shot Fine-tuning on {target_name} ({model_type}) ===")
    rq3_data_dir = run_dir / "rq3_data"
    splits = prepare_rq3_fewshot_splits(target_name, rq3_data_dir)
    test_samples = load_conll(splits["test_path"])
    test_ds = tokenize_samples(test_samples, tokenizer, lb2id, max_length=args.max_length)

    collator = DataCollatorForTokenClassification(tokenizer)
    rq3_results = {}

    # Also evaluate 0-shot RQ2 model on the exact same 1,900 fixed test logs for direct RQ2 -> RQ3 delta
    zero_model = load_saved_model(model_type, base_ckpt_dir)
    eval_args = TrainingArguments(
        output_dir=str(run_dir / "rq3_eval_tmp"),
        per_device_eval_batch_size=args.eval_batch_size,
        fp16=True,
        report_to="none",
    )
    zero_trainer = Trainer(model=zero_model, args=eval_args, data_collator=collator)
    z_pred = zero_trainer.predict(test_ds)
    rq3_results["0_shot_on_1900"] = detailed_sdlog_eval(
        z_pred.predictions, z_pred.label_ids, id2lb, lb2id, p_match=True
    )

    for k in (20, 50, 100):
        set_seed(args.seed)
        ft_samples = load_conll(splits["shot_paths"][k])
        ft_ds = tokenize_samples(ft_samples, tokenizer, lb2id, max_length=args.max_length)
        ft_model = load_saved_model(model_type, base_ckpt_dir)
        ft_out = run_dir / f"rq3_ft_{k}"

        ft_args = TrainingArguments(
            output_dir=str(ft_out),
            per_device_train_batch_size=2,
            per_device_eval_batch_size=args.eval_batch_size,
            num_train_epochs=args.rq3_epochs,
            learning_rate=args.rq3_lr,
            weight_decay=0.01,
            lr_scheduler_type="linear",
            fp16=True,
            save_strategy="no",
            logging_steps=50,
            seed=args.seed,
            report_to="none",
        )
        ft_trainer = Trainer(
            model=ft_model,
            args=ft_args,
            train_dataset=ft_ds,
            processing_class=tokenizer,
            data_collator=collator,
        )
        ft_trainer.train()
        if k == 100:
            best_100_dir = run_dir / "rq3_best_100"
            ft_trainer.save_model(str(best_100_dir))
            tokenizer.save_pretrained(str(best_100_dir))

        pred = ft_trainer.predict(test_ds)
        res = detailed_sdlog_eval(pred.predictions, pred.label_ids, id2lb, lb2id, p_match=True)
        rq3_results[f"{k}_shot_on_1900"] = res
        print(
            f"[RQ3 {target_name} | {model_type} | {k}-shot] "
            f"P={res['precision_pct']}% R={res['recall_pct']}% F1={res['f1_pct']}% "
            f"(TP={res['tp']} FP={res['fp']} FN={res['fn']})"
        )

    return rq3_results


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--target", type=str, required=True)
    parser.add_argument("--model-type", type=str, choices=["baseline", "modified"], required=True)
    parser.add_argument("--epochs", type=float, default=2.0)
    parser.add_argument("--rq3-epochs", type=int, default=2)
    parser.add_argument("--rq3-lr", type=float, default=2e-5)
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--eval-batch-size", type=int, default=32)
    parser.add_argument("--lr", type=float, default=5e-5)
    parser.add_argument("--eval-steps", type=int, default=1000)
    parser.add_argument("--max-length", type=int, default=256)
    parser.add_argument("--sensitive-weight", type=float, default=2.5)
    parser.add_argument("--focal-gamma", type=float, default=1.5)
    parser.add_argument("--bilstm-hidden", type=int, default=256)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--run-rq3", action="store_true")
    parser.add_argument("--eval-only", action="store_true")
    parser.add_argument("--auto-resume", action="store_true")
    args = parser.parse_args()

    t0 = time.time()
    set_seed(args.seed)

    lb2id = {lb: i for i, lb in enumerate(LABEL_LIST)}
    id2lb = {i: lb for i, lb in enumerate(LABEL_LIST)}

    run_dir = BASE_DIR / "runs" / f"{args.target}_{args.model_type}"
    data_dir = run_dir / "data"
    ckpt_dir = run_dir / "checkpoints"
    best_dir = run_dir / "best_model"
    run_dir.mkdir(parents=True, exist_ok=True)

    splits = prepare_loocv_splits(args.target, data_dir, val_ratio=0.10, seed=args.seed)
    tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL, add_prefix_space=True)

    train_samples = load_conll(splits["train"])
    val_samples = load_conll(splits["val"])
    test_samples = load_conll(splits["test"])

    test_ds = tokenize_samples(test_samples, tokenizer, lb2id, max_length=args.max_length)
    collator = DataCollatorForTokenClassification(tokenizer)

    if not args.eval_only:
        train_ds = tokenize_samples(train_samples, tokenizer, lb2id, max_length=args.max_length)
        val_ds = tokenize_samples(val_samples, tokenizer, lb2id, max_length=args.max_length)
        model = build_model(args.model_type, lb2id, id2lb, args)

        train_args = TrainingArguments(
            output_dir=str(ckpt_dir),
            eval_strategy="steps",
            eval_steps=args.eval_steps,
            save_strategy="steps",
            save_steps=args.eval_steps,
            logging_steps=args.eval_steps,
            per_device_train_batch_size=args.batch_size,
            per_device_eval_batch_size=args.eval_batch_size,
            num_train_epochs=args.epochs,
            learning_rate=args.lr,
            weight_decay=0.01,
            lr_scheduler_type="linear",
            fp16=True,
            group_by_length=True,
            load_best_model_at_end=True,
            metric_for_best_model="eval_loss",
            greater_is_better=False,
            save_total_limit=2,
            seed=args.seed,
            report_to="none",
        )
        trainer = Trainer(
            model=model,
            args=train_args,
            train_dataset=train_ds,
            eval_dataset=val_ds,
            processing_class=tokenizer,
            data_collator=collator,
        )
        resume_ckpt = None
        if args.auto_resume and ckpt_dir.exists():
            ckpts = sorted(
                ckpt_dir.glob("checkpoint-*"),
                key=lambda p: int(p.name.split("-")[-1]) if p.name.split("-")[-1].isdigit() else -1,
            )
            if ckpts:
                resume_ckpt = str(ckpts[-1])
                print(f"Resuming RQ2 LOOCV training from {resume_ckpt}: target={args.target}, model={args.model_type}")
        if not resume_ckpt:
            print(f"Starting RQ2 LOOCV training: target={args.target}, model={args.model_type}")
        trainer.train(resume_from_checkpoint=resume_ckpt)
        trainer.save_model(str(best_dir))
        tokenizer.save_pretrained(str(best_dir))
        best_ckpt = trainer.state.best_model_checkpoint
        best_val_loss = trainer.state.best_metric
    else:
        model = load_saved_model(args.model_type, best_dir)
        eval_args = TrainingArguments(
            output_dir=str(run_dir / "eval_tmp"),
            per_device_eval_batch_size=args.eval_batch_size,
            fp16=True,
            report_to="none",
        )
        trainer = Trainer(model=model, args=eval_args, data_collator=collator)
        best_ckpt = str(best_dir)
        best_val_loss = None

    pred_out = trainer.predict(test_ds)
    rq2_pmatch_true = detailed_sdlog_eval(
        pred_out.predictions, pred_out.label_ids, id2lb, lb2id, p_match=True
    )
    rq2_pmatch_false = detailed_sdlog_eval(
        pred_out.predictions, pred_out.label_ids, id2lb, lb2id, p_match=False
    )

    print(
        f"\n[RQ2 {args.target} | {args.model_type}] "
        f"P={rq2_pmatch_true['precision_pct']}% "
        f"R={rq2_pmatch_true['recall_pct']}% "
        f"F1={rq2_pmatch_true['f1_pct']}% "
        f"(TP={rq2_pmatch_true['tp']} FP={rq2_pmatch_true['fp']} FN={rq2_pmatch_true['fn']} "
        f"Support={rq2_pmatch_true['support']})"
    )

    rq3_results = None
    if args.run_rq3:
        rq3_results = run_rq3(
            args.target, args.model_type, best_dir, run_dir, tokenizer, lb2id, id2lb, args
        )

    elapsed = round(time.time() - t0, 2)
    out_record = {
        "target": args.target,
        "model_type": args.model_type,
        "config": vars(args),
        "best_checkpoint": best_ckpt,
        "best_val_loss": best_val_loss,
        "peak_gpu_memory_mb": round(torch.cuda.max_memory_allocated() / 1024**2, 2)
        if torch.cuda.is_available()
        else None,
        "elapsed_sec": elapsed,
        "rq2_pmatch_true": rq2_pmatch_true,
        "rq2_pmatch_false": rq2_pmatch_false,
        "rq3": rq3_results,
    }
    res_path = run_dir / "results.json"
    res_path.write_text(json.dumps(out_record, indent=2), encoding="utf-8")
    print(f"Saved results to {res_path} in {elapsed}s")


if __name__ == "__main__":
    main()
