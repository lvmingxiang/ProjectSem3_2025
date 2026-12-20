"""Benchmark the Ridge baseline, the LSTM and the persistence baseline.

Reads the prediction files produced by ``model_linear`` and ``model_lstm``,
aligns them on the same forecast origins, and renders the evaluation figures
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
    frame = pd.read_csv(path)
    frame["origin_time"] = pd.to_datetime(frame["origin_time"], utc=True)
    frame["target_time"] = pd.to_datetime(frame["target_time"], utc=True)
    return frame.rename(columns={"pred": name})


def run(processed_path: Path = cfg.PROCESSED_CSV) -> dict:
    pred_frames = {"linear": load_predictions("linear"), "lstm": load_predictions("lstm")}
    common_keys = None
    for frame in pred_frames.values():
        keys = frame[["origin_time", "step"]].drop_duplicates()
        common_keys = keys if common_keys is None else common_keys.merge(
            keys, on=["origin_time", "step"], how="inner"
        )
    common_keys = common_keys.sort_values(["origin_time", "step"]).reset_index(drop=True)

    aligned = common_keys.merge(pred_frames["linear"], on=["origin_time", "step"], how="left")
    aligned = aligned.merge(
        pred_frames["lstm"].drop(columns=["target_time", "actual"]),
        on=["origin_time", "step"],
        how="left",
    )

    df = utils.load_processed(processed_path)
    origins = pd.DatetimeIndex(sorted(aligned["origin_time"].unique()))
    persistence_base = features.persistence(df, origins)
    persistence_rows = []
    for i, origin in enumerate(origins):
        for step in range(persistence_base.shape[1]):
            persistence_rows.append(
                {"origin_time": origin, "step": step + 1,
                 "persistence": float(persistence_base[i, step])}
            )
    aligned = aligned.merge(pd.DataFrame(persistence_rows), on=["origin_time", "step"], how="left")

    models = ["linear", "lstm", "persistence"]
    y_true = aligned["actual"].to_numpy()
    result_metrics = {
        "aligned_origins": int(len(origins)),
        "rows": int(len(aligned)),
        "overall": {m: utils.regression_metrics(y_true, aligned[m].to_numpy()) for m in models},
        "per_horizon": {
            m: {
                step: utils.regression_metrics(
                    aligned.loc[aligned["step"] == step, "actual"],
                    aligned.loc[aligned["step"] == step, m],
                )
                for step in range(1, cfg.HORIZON_STEPS + 1)
            }
            for m in models
        },
    }

    rows_out = []
    for m in models:
        for step in range(1, cfg.HORIZON_STEPS + 1):
            entry = result_metrics["per_horizon"][m][step]
            rows_out.append({"model": m, "step": step, **entry})
    horizon_table = pd.DataFrame(rows_out)
    horizon_table.to_csv(cfg.OUTPUT_DIR / "metrics_per_horizon.csv", index=False)

    summary_table = pd.DataFrame(
        [
            {"model": m, **{k: v for k, v in result_metrics["overall"][m].items()}}
            for m in models
        ]
    ).set_index("model")
    summary_table.to_csv(cfg.OUTPUT_DIR / "metrics_comparison.csv")
    cfg.METRICS_JSON.write_text(json.dumps(result_metrics, indent=2), encoding="utf-8")

    print("\n[evaluate] overall metrics (real units, %RH)")
    print(summary_table.round(3).to_string())

    # ---- figures ---------------------------------------------------------- #
    utils.plot_metric_comparison(
        {m: result_metrics["overall"][m] for m in models},
        cfg.FIGURE_DIR / "09_model_comparison.png",
    )

    sample_origin = origins[int(len(origins) * 0.6)]
    window = aligned[aligned["origin_time"] == sample_origin].sort_values("step")
    utils.plot_forecast(
        pd.DatetimeIndex(window["target_time"]),
        window["actual"].to_numpy(),
        {m: window[m].to_numpy() for m in models},
        cfg.FIGURE_DIR / "10_forecast_comparison.png",
        "12-hour forecast comparison on an aligned test origin",
    )

    utils.plot_scatter(
        y_true,
        {m: aligned[m].to_numpy() for m in ("linear", "lstm")},
        cfg.FIGURE_DIR / "11_prediction_scatter.png",
    )

    _plot_error_by_horizon(horizon_table)
    return result_metrics


def _plot_error_by_horizon(horizon_table: pd.DataFrame) -> None:
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(8, 3.8))
    for model, group in horizon_table.groupby("model"):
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
