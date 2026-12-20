"""Feature construction shared by the Ridge baseline and the LSTM model."""
from __future__ import annotations

import numpy as np
import pandas as pd

import config as cfg


def calendar_features(index: pd.DatetimeIndex) -> pd.DataFrame:
    """Sin/cos encodings of the hour of day for the supplied timestamp index."""
    hour_of_day = index.hour + index.minute / 60.0
    return pd.DataFrame(
        {
            "hour_sin": np.sin(2 * np.pi * hour_of_day / 24.0),
            "hour_cos": np.cos(2 * np.pi * hour_of_day / 24.0),
        },
        index=index,
    )


def linear_features(df: pd.DataFrame, target: str = cfg.TARGET) -> pd.DataFrame:
    """Lag, rolling-statistic and cross-channel columns used by the Ridge model."""
    target_series = df[f"{target}_smooth"]
    feat = pd.DataFrame(index=df.index)

    for lag in cfg.LAGS:
        feat[f"{target}_lag{lag}"] = target_series.shift(lag)
    for window in cfg.ROLL_WINDOWS:
        feat[f"{target}_mean{window}"] = target_series.rolling(window, min_periods=2).mean()
        feat[f"{target}_std{window}"] = target_series.rolling(window, min_periods=2).std()
    feat[f"{target}_diff1"] = target_series.diff(1)
    feat[f"{target}_diff24"] = target_series.diff(24)

    for channel in cfg.VALUE_COLS:
        if channel == target:
            continue
        feat[f"{channel}_now"] = df[f"{channel}_smooth"]
        feat[f"{channel}_lag24"] = df[f"{channel}_smooth"].shift(24)
        feat[f"{channel}_diff24"] = df[f"{channel}_smooth"].diff(24)

    feat = feat.join(calendar_features(df.index))
    return feat


def direct_target(df: pd.DataFrame, target: str = cfg.TARGET,
                  horizon: int = cfg.HORIZON_STEPS) -> pd.DataFrame:
    """Future target values at offsets t+1 ... t+horizon from the smoothed series."""
    target_series = df[f"{target}_smooth"]
    return pd.DataFrame(
        {f"h{step}": target_series.shift(-step) for step in range(1, horizon + 1)},
        index=df.index,
    )


def supervised(df: pd.DataFrame, target: str = cfg.TARGET,
               horizon: int = cfg.HORIZON_STEPS) -> tuple[pd.DataFrame, pd.DataFrame, pd.DatetimeIndex]:
    """Build aligned X/Y matrices and drop rows that still need warm-up or tail look-ahead."""
    feat_mat = linear_features(df, target)
    tgt_mat = direct_target(df, target, horizon)
    keep_mask = feat_mat.notna().all(axis=1) & tgt_mat.notna().all(axis=1)
    return feat_mat.loc[keep_mask], tgt_mat.loc[keep_mask], feat_mat.index[keep_mask]


def windowed_arrays(df: pd.DataFrame, window: int = cfg.WINDOW_STEPS,
                   horizon: int = cfg.HORIZON_STEPS,
                   target: str = cfg.TARGET) -> tuple[np.ndarray, np.ndarray, pd.DatetimeIndex]:
    """Sliding windows of the normalised channels fed to the LSTM.

    Feature array shape (samples, window, channels); target array (samples, horizon).
    """
    chan_cols = [f"{channel}_norm" for channel in cfg.VALUE_COLS]
    chan_array = df[chan_cols].to_numpy(dtype=np.float32)
    tgt_array = df[f"{target}_norm"].to_numpy(dtype=np.float32)
    origin_list, feat_win, tgt_win = [], [], []
    for end in range(window, len(df) - horizon + 1):
        origin = end - 1
        feat_win.append(chan_array[origin - window + 1 : origin + 1])
        tgt_win.append(tgt_array[origin + 1 : origin + 1 + horizon])
        origin_list.append(df.index[origin])
    return (
        np.asarray(feat_win, dtype=np.float32),
        np.asarray(tgt_win, dtype=np.float32),
        pd.DatetimeIndex(origin_list),
    )


def persistence(df: pd.DataFrame, origins: pd.DatetimeIndex,
                horizon: int = cfg.HORIZON_STEPS, target: str = cfg.TARGET) -> np.ndarray:
    """Naive reference: hold the most recent observed value constant across every future step."""
    last_val = df.loc[origins, f"{target}_smooth"].to_numpy()
    return np.repeat(last_val[:, None], horizon, axis=1)


def prediction_frame(origins: pd.DatetimeIndex, actual: np.ndarray,
                     pred: np.ndarray) -> pd.DataFrame:
    """Long-format table of actual versus predicted value at each forecast origin and step."""
    out_rows = []
    for row_i, origin in enumerate(origins):
        for horizon_step in range(actual.shape[1]):
            out_rows.append(
                {
                    "origin_time": origin.isoformat(),
                    "step": horizon_step + 1,
                    "target_time": (origin + pd.Timedelta(minutes=cfg.SAMPLE_INTERVAL_MIN * (horizon_step + 1))).isoformat(),
                    "actual": float(actual[row_i, horizon_step]),
                    "pred": float(pred[row_i, horizon_step]),
                }
            )
    return pd.DataFrame(out_rows)
