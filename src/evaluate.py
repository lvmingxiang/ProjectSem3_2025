"""Compare the linear baseline, the LSTM and a persistence baseline.

Reads the prediction files written by ``model_linear`` / ``model_lstm``,
aligns them on the same forecast origins and produces the evaluation figures
plus ``outputs/metrics_comparison.{json,csv}``.

    python -m src.evaluate
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

import config as cfg
from src import features, utils


def load_predictions(name: str) -> pd.DataFrame:
    path = cfg.OUTPUT_DIR / f"pred_{name}.csv"
    if not path.exists():
        raise FileNotFoundError(f"{path} missing - run the {name} model first")
    df = pd.read_csv(path)
    df["origin_time"] = pd.to_datetime(df["origin_time"], utc=True)
    df["target_time"] = pd.to_datetime(df["target_time"], utc=True)
    return df.rename(columns={"pred": name})


def run(processed_path: Path = cfg.PROCESSED_CSV) -> dict:
    frames = {"linear": load_predictions("linear"), "lstm": load_predictions("lstm")}
    common = None
    for frame in frames.values():
        keys = frame[["origin_time", "step"]].drop_duplicates()
        common = keys if common is None else common.merge(keys, on=["origin_time", "step"], how="inner")
    common = common.sort_values(["origin_time", "step"]).reset_index(drop=True)

    merged = common.merge(frames["linear"], on=["origin_time", "step"], how="left")
    merged = merged.merge(
        frames["lstm"].drop(columns=["target_time", "actual"]),
        on=["origin_time", "step"],
        how="left",
    )

    df = utils.load_processed(processed_path)
    origins = pd.DatetimeIndex(sorted(merged["origin_time"].unique()))
    baseline = features.persistence(df, origins)
    baseline_rows = []
    for i, origin in enumerate(origins):
        for step in range(baseline.shape[1]):
            baseline_rows.append(
                {"origin_time": origin, "step": step + 1, "persistence": float(baseline[i, step])}
            )
    merged = merged.merge(pd.DataFrame(baseline_rows), on=["origin_time", "step"], how="left")

    models = ["linear", "lstm", "persistence"]
    actual = merged["actual"].to_numpy()
    metrics = {
        "aligned_origins": int(len(origins)),
        "rows": int(len(merged)),
        "overall": {m: utils.regression_metrics(actual, merged[m].to_numpy()) for m in models},
        "per_horizon": {
            m: {
                step: utils.regression_metrics(
                    merged.loc[merged["step"] == step, "actual"],
                    merged.loc[merged["step"] == step, m],
                )
                for step in range(1, cfg.HORIZON_STEPS + 1)
            }
            for m in models
        },
    }

    rows = []
    for m in models:
        for step in range(1, cfg.HORIZON_STEPS + 1):
            entry = metrics["per_horizon"][m][step]
            rows.append({"model": m, "step": step, **entry})
    per_horizon = pd.DataFrame(rows)
    per_horizon.to_csv(cfg.OUTPUT_DIR / "metrics_per_horizon.csv", index=False)

    summary = pd.DataFrame(
        [
            {"model": m, **{k: v for k, v in metrics["overall"][m].items()}}
            for m in models
        ]
    ).set_index("model")
    summary.to_csv(cfg.OUTPUT_DIR / "metrics_comparison.csv")
    cfg.METRICS_JSON.write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    print("\n[evaluate] overall metrics (real units, %RH)")
    print(summary.round(3).to_string())

    # ---- figures ---------------------------------------------------------- #
    utils.plot_metric_comparison(
        {m: metrics["overall"][m] for m in models},
        cfg.FIGURE_DIR / "09_model_comparison.png",
    )

    sample_origin = origins[int(len(origins) * 0.6)]
    window = merged[merged["origin_time"] == sample_origin].sort_values("step")
    utils.plot_forecast(
        pd.DatetimeIndex(window["target_time"]),
        window["actual"].to_numpy(),
        {m: window[m].to_numpy() for m in models},
        cfg.FIGURE_DIR / "10_forecast_comparison.png",
        "12-hour forecast comparison on an aligned test origin",
    )

    utils.plot_scatter(
        actual,
        {m: merged[m].to_numpy() for m in ("linear", "lstm")},
        cfg.FIGURE_DIR / "11_prediction_scatter.png",
    )

    _plot_error_by_horizon(per_horizon)
    return metrics


def _plot_error_by_horizon(per_horizon: pd.DataFrame) -> None:
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(8, 3.8))
    for model, group in per_horizon.groupby("model"):
        ax.plot(group["step"], group["rmse"], marker="o", ms=3, label=f"{model} RMSE")
    ax.set_xlabel("forecast horizon (30-min steps)")
    ax.set_ylabel("RMSE (%RH)")
    ax.set_title("Error growth with forecast horizon")
    ax.legend()
    fig.savefig(cfg.FIGURE_DIR / "12_error_vs_horizon.png")
    plt.close(fig)
    print(f"[figure] {cfg.FIGURE_DIR / '12_error_vs_horizon.png'}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--processed", type=Path, default=cfg.PROCESSED_CSV)
    args = parser.parse_args()
    run(args.processed)


if __name__ == "__main__":
    main()
