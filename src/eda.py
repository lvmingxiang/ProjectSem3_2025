"""Exploratory data analysis for the plant-sensor dataset.

Produces the descriptive-statistics table and the figures used in the report:
time-series trends, distributions, correlation matrix and the daily cycle.

    python -m src.eda
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

import config as cfg
from src import utils


def describe(df: pd.DataFrame) -> pd.DataFrame:
    rows = {}
    for column in cfg.VALUE_COLS:
        series = df[f"{column}_smooth"]
        rows[column] = {
            "mean": series.mean(),
            "std": series.std(),
            "min": series.min(),
            "q1": series.quantile(0.25),
            "median": series.median(),
            "q3": series.quantile(0.75),
            "max": series.max(),
            "range": series.max() - series.min(),
            "cv_pct": series.std() / series.mean() * 100,
        }
    table = pd.DataFrame(rows).T
    return table.round(3)


def trend_report(df: pd.DataFrame) -> pd.DataFrame:
    """Start-to-end drift per channel, useful for the 'drying' narrative."""
    rows = {}
    for column in cfg.VALUE_COLS:
        series = df[f"{column}_smooth"].dropna()
        hours = (series.index[-1] - series.index[0]).total_seconds() / 3600
        slope = np.polyfit(np.arange(len(series)) * (hours / max(len(series) - 1, 1)),
                           series.to_numpy(), 1)[0]
        rows[column] = {
            "first": series.iloc[0],
            "last": series.iloc[-1],
            "delta": series.iloc[-1] - series.iloc[0],
            "slope_per_hour": slope,
        }
    return pd.DataFrame(rows).T.round(3)


def correlate(df: pd.DataFrame) -> pd.DataFrame:
    columns = [f"{c}_smooth" for c in cfg.VALUE_COLS]
    return df[columns].corr().round(3)


def run(processed_path: Path = cfg.PROCESSED_CSV) -> dict:
    df = utils.load_processed(processed_path)
    stats = describe(df)
    trends = trend_report(df)
    corr = correlate(df)

    stats.to_csv(cfg.OUTPUT_DIR / "descriptive_statistics.csv")
    trends.to_csv(cfg.OUTPUT_DIR / "trend_summary.csv")
    corr.to_csv(cfg.OUTPUT_DIR / "correlation_matrix.csv")

    utils.plot_time_series(df)
    utils.plot_distributions(df)
    utils.plot_correlation(df)
    utils.plot_daily_profile(df)

    print("\n[eda] descriptive statistics")
    print(stats.to_string())
    print("\n[eda] start/end trend")
    print(trends.to_string())
    print("\n[eda] correlation")
    print(corr.to_string())

    return {"stats": stats, "trends": trends, "corr": corr}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--processed", type=Path, default=cfg.PROCESSED_CSV)
    args = parser.parse_args()
    run(args.processed)


if __name__ == "__main__":
    main()
