"""Clean, resample, filter and scale the logger records.

Assignment steps
----------------
1. Denoise     : a median filter removes isolated spikes, then a centred moving
                 average smooths the remaining noise.
2. Normalise   : temperature, humidity and soil moisture are min-max scaled to
                 the [0, 1] interval.

The stage is idempotent: each run rebuilds ``data/soil_moisture_processed.csv``
from the raw logger file.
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
# 1. Load and validate
# --------------------------------------------------------------------------- #
def load_raw(path: Path = cfg.RAW_CSV) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(
            f"{path} not found - run `python -m src.simulate_data` "
            "or copy your logger CSV there first."
        )
    frame = pd.read_csv(path)
    frame.columns = [col.strip().lower() for col in frame.columns]
    return frame


def clean(frame: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Parse the timestamp, drop duplicate rows, coerce dtypes and mark impossible readings."""
    report: dict[str, int] = {"rows_in": len(frame)}

    frame[cfg.COL_TIME] = pd.to_datetime(frame[cfg.COL_TIME], errors="coerce", utc=True)
    frame = frame.dropna(subset=[cfg.COL_TIME])
    report["bad_timestamps"] = report["rows_in"] - len(frame)

    before = len(frame)
    frame = (
        frame.sort_values(cfg.COL_TIME)
        .drop_duplicates(subset=[cfg.COL_TIME], keep="first")
        .reset_index(drop=True)
    )
    report["duplicate_timestamps"] = before - len(frame)

    for channel in cfg.VALUE_COLS:
        frame[channel] = pd.to_numeric(frame[channel], errors="coerce")
    for channel in cfg.VALUE_COLS:
        lower, upper = {
            cfg.COL_TEMP: (-10.0, 60.0),
            cfg.COL_HUM: (0.0, 100.0),
            cfg.COL_SOIL: (0.0, 100.0),
        }[channel]
        invalid = ~frame[channel].between(lower, upper) & frame[channel].notna()
        report[f"out_of_range_{channel}"] = int(invalid.sum())
        frame.loc[invalid, channel] = np.nan

    frame = frame.set_index(cfg.COL_TIME).sort_index()
    return frame, report


# --------------------------------------------------------------------------- #
# 2. Regular grid and gap filling
# --------------------------------------------------------------------------- #
def resample(frame: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    grid = pd.date_range(frame.index.min(), frame.index.max(), freq=cfg.RESAMPLE_RULE, tz=frame.index.tz)
    frame = frame.reindex(grid)
    frame.index.name = cfg.COL_TIME
    missing_before = int(frame[cfg.VALUE_COLS].isna().any(axis=1).sum())
    for channel in cfg.VALUE_COLS:
        frame[channel] = frame[channel].interpolate(
            method="time", limit=cfg.INTERP_LIMIT, limit_direction="both"
        )
    report = {
        "grid_points": len(grid),
        "missing_slots": missing_before,
        "remaining_nan": int(frame[cfg.VALUE_COLS].isna().sum().sum()),
    }
    return frame, report


# --------------------------------------------------------------------------- #
# 3. Spike removal and smoothing
# --------------------------------------------------------------------------- #
def denoise(frame: pd.DataFrame) -> pd.DataFrame:
    """Apply the median filter first, then the centred moving average to each channel."""
    out = frame.copy()
    for channel in cfg.VALUE_COLS:
        median = (
            out[channel]
            .rolling(cfg.MEDIAN_WINDOW, center=True, min_periods=1)
            .median()
        )
        smooth = (
            median.rolling(cfg.MA_WINDOW, center=True, min_periods=1)
            .mean()
        )
        out[f"{channel}_smooth"] = smooth
    return out


# --------------------------------------------------------------------------- #
# 4. Min-max scaling
# --------------------------------------------------------------------------- #
def normalise(frame: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Scale the smoothed channels into [0, 1] and record the per-channel bounds."""
    params: dict[str, dict[str, float]] = {}
    out = frame.copy()
    for channel in cfg.VALUE_COLS:
        smooth_col = f"{channel}_smooth"
        low, high = float(out[smooth_col].min()), float(out[smooth_col].max())
        span = high - low if high > low else 1.0
        out[f"{channel}_norm"] = (out[smooth_col] - low) / span
        params[channel] = {"min": low, "max": high}
    return out, params


def transform_with_params(frame: pd.DataFrame, params: dict) -> pd.DataFrame:
    """Re-apply the training-set bounds to new records to avoid scaler leakage."""
    out = frame.copy()
    for channel in cfg.VALUE_COLS:
        low = params[channel]["min"]
        high = params[channel]["max"]
        span = high - low if high > low else 1.0
        out[f"{channel}_norm"] = (out[f"{channel}_smooth"] - low) / span
    return out


def inverse_target(values: np.ndarray | pd.Series, params: dict,
                  channel: str = cfg.TARGET) -> np.ndarray:
    low, high = params[channel]["min"], params[channel]["max"]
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
