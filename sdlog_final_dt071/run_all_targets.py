"""
Sequential, restart-safe multi-dataset benchmark runner for DT071.
Skips any (target, model_type) pair whose `runs/<target>_<model_type>/results.json`
already exists, and prints/saves an aggregated multi-dataset summary after each run.
"""

import subprocess
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
PYTHON_EXE = Path(r"c:\Users\duong\Hoc\ATTTVBM\.venv_sdlog\Scripts\python.exe")
RUNNER = BASE_DIR / "run_multidataset_benchmark.py"

JOBS = [
    ("Mac", "modified"),
    ("Spark", "modified"),
    ("OpenSSH", "modified"),
    ("Mac", "baseline"),
    ("Spark", "baseline"),
    ("OpenSSH", "baseline"),
]


def main():
    for target, model_type in JOBS:
        res_file = BASE_DIR / "runs" / f"{target}_{model_type}" / "results.json"
        if res_file.exists():
            print(f"[SKIP] {target}_{model_type} already has {res_file}")
            continue

        log_path = BASE_DIR / f"{target}_{model_type}.log"
        cmd = [
            str(PYTHON_EXE),
            "-u",
            str(RUNNER),
            "--target",
            target,
            "--model-type",
            model_type,
            "--run-rq3",
            "--auto-resume",
        ]
        print(f"[RUN] {' '.join(cmd)} -> {log_path}")
        with log_path.open("a", encoding="utf-8") as lf:
            proc = subprocess.run(cmd, stdout=lf, stderr=subprocess.STDOUT)
        if proc.returncode != 0 and not res_file.exists():
            print(f"[ERROR] {target}_{model_type} exited with code {proc.returncode}")
            sys.exit(proc.returncode)
        print(f"[DONE] {target}_{model_type} -> {res_file}")


if __name__ == "__main__":
    main()
