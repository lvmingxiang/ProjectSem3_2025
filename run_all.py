"""End-to-end pipeline: simulate/collect -> preprocess -> EDA -> models -> report.

    python run_all.py             # full run with the simulated dataset
    python run_all.py --real      # use the CSV already in data/ (skip simulation)

Each stage is a separate module, so any step can also be run on its own
(see README.md).
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import time

import config as cfg


STEPS = [
    ("simulate", ["-m", "src.simulate_data", "--days", "7"]),
    ("preprocess", ["-m", "src.preprocess"]),
    ("eda", ["-m", "src.eda"]),
    ("linear", ["-m", "src.model_linear"]),
    ("lstm", ["-m", "src.model_lstm", "--export-tflite"]),
    ("evaluate", ["-m", "src.evaluate"]),
    ("realtime", ["-m", "src.predict_realtime"]),
]


def run_step(name: str, args: list[str]) -> None:
    print(f"\n{'=' * 70}\n>> {name}\n{'=' * 70}")
    started = time.perf_counter()
    result = subprocess.run([sys.executable, *args], cwd=cfg.PROJECT_ROOT)
    if result.returncode != 0:
        raise SystemExit(f"step '{name}' failed with exit code {result.returncode}")
    print(f">> {name} finished in {time.perf_counter() - started:.1f}s")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--real", action="store_true", help="skip data simulation")
    args = parser.parse_args()
    for name, command in STEPS:
        if args.real and name == "simulate":
            continue
        run_step(name, command)
    print("\nAll stages complete. Figures -> figures/, metrics -> outputs/")


if __name__ == "__main__":
    main()
