"""Pre-processing: clean, resample, denoise and normalise the logger data.

Steps required by the assignment
--------------------------------
1. Denoising   : median filter (spike removal) + centred moving average
2. Normalising : min-max scaling of temperature, humidity and soil moisture
                 to the [0, 1] range

The script is idempotent: re-running it always rebuilds
``data/soil_moisture_processed.csv`` from the raw logger file.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

import config as cfg
from src import utils


# --------------------------------------------------------------------------- #
# 1. Load + clean
# --------------------------------------------------------------------------- #
def load_raw(path: Path = cfg.RAW_CSV) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(
            f"{path} not found - run `python -m src.simulate_data` "
            "or copy your logger CSV there first."
        )
    df = pd.read_csv(path)
    df.columns = [c.strip().lower() for c in df.columns]
    return df


def clean(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Parse time, drop duplicates, coerce dtypes and flag impossible values."""
    report: dict[str, int] = {"rows_in": len(df)}

    df[cfg.COL_TIME] = pd.to_datetime(df[cfg.COL_TIME], errors="coerce", utc=True)
    df = df.dropna(subset=[cfg.COL_TIME])
    report["bad_timestamps"] = report["rows_in"] - len(df)

    before = len(df)
    df = (
        df.sort_values(cfg.COL_TIME)
        .drop_duplicates(subset=[cfg.COL_TIME], keep="first")
        .reset_index(drop=True)
    )
    report["duplicate_timestamps"] = before - len(df)

    for column in cfg.VALUE_COLS:
        df[column] = pd.to_numeric(df[column], errors="coerce")
    for column in cfg.VALUE_COLS:
        lower, upper = {
            cfg.COL_TEMP: (-10.0, 60.0),
            cfg.COL_HUM: (0.0, 100.0),
            cfg.COL_SOIL: (0.0, 100.0),
        }[column]
        invalid = ~df[column].between(lower, upper) & df[column].notna()
        report[f"out_of_range_{column}"] = int(invalid.sum())
        df.loc[invalid, column] = np.nan

    df = df.set_index(cfg.COL_TIME).sort_index()
    return df, report


# --------------------------------------------------------------------------- #
# 2. Regular time grid + gaps
# --------------------------------------------------------------------------- #
def resample(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    grid = pd.date_range(df.index.min(), df.index.max(), freq=cfg.RESAMPLE_RULE, tz=df.index.tz)
    df = df.reindex(grid)
    df.index.name = cfg.COL_TIME
    missing_before = int(df[cfg.VALUE_COLS].isna().any(axis=1).sum())
    for column in cfg.VALUE_COLS:
        df[column] = df[column].interpolate(
            method="time", limit=cfg.INTERP_LIMIT, limit_direction="both"
        )
    report = {
        "grid_points": len(grid),
        "missing_slots": missing_before,
        "remaining_nan": int(df[cfg.VALUE_COLS].isna().sum().sum()),
    }
    return df, report


# --------------------------------------------------------------------------- #
# 3. Denoising
# --------------------------------------------------------------------------- #
def denoise(df: pd.DataFrame) -> pd.DataFrame:
    """Median filter first (removes spikes) then moving average (smooths noise)."""
    out = df.copy()
    for column in cfg.VALUE_COLS:
        median = (
            out[column]
            .rolling(cfg.MEDIAN_WINDOW, center=True, min_periods=1)
            .median()
        )
        smooth = (
            median.rolling(cfg.MA_WINDOW, center=True, min_periods=1)
            .mean()
        )
        out[f"{column}_smooth"] = smooth
    return out


# --------------------------------------------------------------------------- #
# 4. Normalisation
# --------------------------------------------------------------------------- #
def normalise(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Min-max scale the smoothed channels to [0, 1] and remember the bounds."""
    params: dict[str, dict[str, float]] = {}
    out = df.copy()
    for column in cfg.VALUE_COLS:
        smooth_col = f"{column}_smooth"
        low, high = float(out[smooth_col].min()), float(out[smooth_col].max())
        span = high - low if high > low else 1.0
        out[f"{column}_norm"] = (out[smooth_col] - low) / span
        params[column] = {"min": low, "max": high}
    return out, params


def transform_with_params(df: pd.DataFrame, params: dict) -> pd.DataFrame:
    """Apply stored training bounds to new data (prevents scaler leakage)."""
    out = df.copy()
    for column in cfg.VALUE_COLS:
        low = params[column]["min"]
        high = params[column]["max"]
        span = high - low if high > low else 1.0
        out[f"{column}_norm"] = (out[f"{column}_smooth"] - low) / span
    return out


def inverse_target(values: np.ndarray | pd.Series, params: dict,
                   column: str = cfg.TARGET) -> np.ndarray:
    low, high = params[column]["min"], params[column]["max"]
    return np.asarray(values) * (high - low) + low


# --------------------------------------------------------------------------- #
# Pipeline
# --------------------------------------------------------------------------- #
def run(raw_path: Path = cfg.RAW_CSV, out_path: Path = cfg.PROCESSED_CSV,
        make_plot: bool = True) -> pd.DataFrame:
    raw = load_raw(raw_path)
    cleaned, report_clean = clean(raw)
    grid, report_grid = resample(cleaned)
    smooth = denoise(grid)
    processed, scaler = normalise(smooth)

    report = {
        "clean": report_clean,
        "resample": report_grid,
        "denoise": {
            "median_window": cfg.MEDIAN_WINDOW,
            "moving_average_window": cfg.MA_WINDOW,
        },
        "normalisation": scaler,
    }

    out_path.parent.mkdir(parents=True, exist_ok=True)
    processed.to_csv(out_path, float_format="%.6f")
    cfg.SCALER_JSON.parent.mkdir(parents=True, exist_ok=True)
    cfg.SCALER_JSON.write_text(json.dumps({"report": report, "params": scaler}, indent=2),
                               encoding="utf-8")

    print(f"[preprocess] raw rows        : {report_clean['rows_in']}")
    print(f"[preprocess] duplicates      : {report_clean['duplicate_timestamps']}")
    print(f"[preprocess] missing slots   : {report_grid['missing_slots']}")
    print(f"[preprocess] remaining NaN   : {report_grid['remaining_nan']}")
    print(f"[preprocess] grid rows       : {len(processed)}")
    print(f"[preprocess] saved           : {out_path}")
    print(f"[preprocess] scaler bounds   : "
          + ", ".join(f"{k} [{v['min']:.2f}, {v['max']:.2f}]" for k, v in scaler.items()))

    if make_plot:
        utils.plot_denoising(processed)
    return processed


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=cfg.RAW_CSV)
    parser.add_argument("--out", type=Path, default=cfg.PROCESSED_CSV)
    parser.add_argument("--no-plot", action="store_true")
    args = parser.parse_args()
    run(args.raw, args.out, make_plot=not args.no_plot)


if __name__ == "__main__":
    main()
