"""Feature engineering shared by the regression and the LSTM models."""
from __future__ import annotations

import numpy as np
import pandas as pd

import config as cfg


def calendar_features(index: pd.DatetimeIndex) -> pd.DataFrame:
    hour = index.hour + index.minute / 60.0
    return pd.DataFrame(
        {
            "hour_sin": np.sin(2 * np.pi * hour / 24.0),
            "hour_cos": np.cos(2 * np.pi * hour / 24.0),
        },
        index=index,
    )


def linear_features(df: pd.DataFrame, target: str = cfg.TARGET) -> pd.DataFrame:
    """Lag / rolling / cross-channel features for the linear baseline."""
    y = df[f"{target}_smooth"]
    features = pd.DataFrame(index=df.index)

    for lag in cfg.LAGS:
        features[f"{target}_lag{lag}"] = y.shift(lag)
    for window in cfg.ROLL_WINDOWS:
        features[f"{target}_mean{window}"] = y.rolling(window, min_periods=2).mean()
        features[f"{target}_std{window}"] = y.rolling(window, min_periods=2).std()
    features[f"{target}_diff1"] = y.diff(1)
    features[f"{target}_diff24"] = y.diff(24)

    for column in cfg.VALUE_COLS:
        if column == target:
            continue
        features[f"{column}_now"] = df[f"{column}_smooth"]
        features[f"{column}_lag24"] = df[f"{column}_smooth"].shift(24)
        features[f"{column}_diff24"] = df[f"{column}_smooth"].diff(24)

    features = features.join(calendar_features(df.index))
    return features


def direct_target(df: pd.DataFrame, target: str = cfg.TARGET,
                  horizon: int = cfg.HORIZON_STEPS) -> pd.DataFrame:
    """Columns ``t+1 ... t+horizon`` of the smoothed target."""
    y = df[f"{target}_smooth"]
    return pd.DataFrame(
        {f"h{step}": y.shift(-step) for step in range(1, horizon + 1)},
        index=df.index,
    )


def supervised(df: pd.DataFrame, target: str = cfg.TARGET,
               horizon: int = cfg.HORIZON_STEPS) -> tuple[pd.DataFrame, pd.DataFrame, pd.DatetimeIndex]:
    """Return ``X, Y, origins`` with warm-up and tail rows removed."""
    X = linear_features(df, target)
    Y = direct_target(df, target, horizon)
    valid = X.notna().all(axis=1) & Y.notna().all(axis=1)
    return X.loc[valid], Y.loc[valid], X.index[valid]


def windowed_arrays(df: pd.DataFrame, window: int = cfg.WINDOW_STEPS,
                    horizon: int = cfg.HORIZON_STEPS,
                    target: str = cfg.TARGET) -> tuple[np.ndarray, np.ndarray, pd.DatetimeIndex]:
    """Sliding windows of normalised channels for the LSTM.

    X shape (samples, window, channels), Y shape (samples, horizon).
    """
    columns = [f"{column}_norm" for column in cfg.VALUE_COLS]
    values = df[columns].to_numpy(dtype=np.float32)
    target_values = df[f"{target}_norm"].to_numpy(dtype=np.float32)
    origins, X, Y = [], [], []
    for end in range(window, len(df) - horizon + 1):
        origin = end - 1
        X.append(values[origin - window + 1 : origin + 1])
        Y.append(target_values[origin + 1 : origin + 1 + horizon])
        origins.append(df.index[origin])
    return (
        np.asarray(X, dtype=np.float32),
        np.asarray(Y, dtype=np.float32),
        pd.DatetimeIndex(origins),
    )


def persistence(df: pd.DataFrame, origins: pd.DatetimeIndex,
                horizon: int = cfg.HORIZON_STEPS, target: str = cfg.TARGET) -> np.ndarray:
    """Naive baseline: repeat the last observed value for every future step."""
    last = df.loc[origins, f"{target}_smooth"].to_numpy()
    return np.repeat(last[:, None], horizon, axis=1)


def prediction_frame(origins: pd.DatetimeIndex, actual: np.ndarray,
                     pred: np.ndarray) -> pd.DataFrame:
    rows = []
    for i, origin in enumerate(origins):
        for step in range(actual.shape[1]):
            rows.append(
                {
                    "origin_time": origin.isoformat(),
                    "step": step + 1,
                    "target_time": (origin + pd.Timedelta(minutes=cfg.SAMPLE_INTERVAL_MIN * (step + 1))).isoformat(),
                    "actual": float(actual[i, step]),
                    "pred": float(pred[i, step]),
                }
            )
    return pd.DataFrame(rows)
