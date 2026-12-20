"""Shared helpers: plot styling, evaluation metrics and reusable figures."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # headless: works on the Pi and in CI
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import config as cfg  # noqa: E402

COLORS = {
    cfg.COL_TEMP: "#e4572e",
    cfg.COL_HUM: "#1f77b4",
    cfg.COL_SOIL: "#2a9d8f",
}
LABELS = {
    cfg.COL_TEMP: "Temperature (°C)",
    cfg.COL_HUM: "Relative humidity (%)",
    cfg.COL_SOIL: "Soil moisture (%)",
}


def setup_style() -> None:
    plt.rcParams.update(
        {
            "figure.dpi": 130,
            "savefig.dpi": 150,
            "savefig.bbox": "tight",
            "font.size": 10,
            "axes.titlesize": 12,
            "axes.titleweight": "bold",
            "axes.labelsize": 10,
            "axes.grid": True,
            "grid.alpha": 0.25,
            "grid.linestyle": "--",
            "axes.spines.top": False,
            "axes.spines.right": False,
            "legend.frameon": False,
            "figure.facecolor": "white",
        }
    )


setup_style()


# --------------------------------------------------------------------------- #
# Evaluation metrics
# --------------------------------------------------------------------------- #
def regression_metrics(y_true, y_pred) -> dict[str, float]:
    y_true = np.asarray(y_true, dtype=float).ravel()
    y_pred = np.asarray(y_pred, dtype=float).ravel()
    mask = np.isfinite(y_true) & np.isfinite(y_pred)
    y_true, y_pred = y_true[mask], y_pred[mask]
    if y_true.size == 0:
        return {"n": 0}
    error = y_pred - y_true
    ss_res = float(np.sum(error ** 2))
    ss_tot = float(np.sum((y_true - y_true.mean()) ** 2))
    denominator = np.where(np.abs(y_true) < 1e-9, np.nan, y_true)
    return {
        "n": int(y_true.size),
        "rmse": float(np.sqrt(np.mean(error ** 2))),
        "mae": float(np.mean(np.abs(error))),
        "mape": float(np.nanmean(np.abs(error / denominator)) * 100.0),
        "r2": float(1.0 - ss_res / ss_tot) if ss_tot > 0 else float("nan"),
        "bias": float(np.mean(error)),
    }


def save_json(payload: dict, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


# --------------------------------------------------------------------------- #
# Data loading helpers
# --------------------------------------------------------------------------- #
def load_processed(path: Path = cfg.PROCESSED_CSV) -> pd.DataFrame:
    frame = pd.read_csv(path, parse_dates=[cfg.COL_TIME], index_col=cfg.COL_TIME)
    if frame.index.tz is None:
        frame.index = frame.index.tz_localize("UTC")
    return frame


def chrono_split(n: int, ratio: float = cfg.TRAIN_RATIO) -> int:
    return int(n * ratio)


# --------------------------------------------------------------------------- #
# Reusable figures
# --------------------------------------------------------------------------- #
def _format_time_axis(ax) -> None:
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b\n%H:%M"))
    ax.xaxis.set_major_locator(mdates.AutoDateLocator(minticks=4, maxticks=8))


def plot_denoising(df: pd.DataFrame, path: Path | None = None) -> Path:
    path = path or cfg.FIGURE_DIR / "01_denoising.png"
    fig, axes = plt.subplots(3, 1, figsize=(11, 8), sharex=True)
    for ax, channel in zip(axes, cfg.VALUE_COLS):
        ax.plot(df.index, df[channel], color="#b0b0b0", lw=0.8, label="raw (cleaned)")
        ax.plot(df.index, df[f"{channel}_smooth"], color=COLORS[channel], lw=1.8,
                label="median + moving average")
        ax.set_ylabel(LABELS[channel])
        ax.legend(loc="upper right", ncol=2, fontsize=8)
    axes[0].set_title("Denoising: raw signal vs filtered signal (30-min grid)")
    _format_time_axis(axes[-1])
    fig.autofmt_xdate()
    fig.savefig(path)
    plt.close(fig)
    print(f"[figure] {path}")
    return path


def plot_time_series(df: pd.DataFrame, path: Path | None = None) -> Path:
    path = path or cfg.FIGURE_DIR / "02_time_series.png"
    fig, axes = plt.subplots(3, 1, figsize=(11, 8), sharex=True)
    for ax, channel in zip(axes, cfg.VALUE_COLS):
        ax.plot(df.index, df[f"{channel}_smooth"], color=COLORS[channel], lw=1.6)
        ax.set_ylabel(LABELS[channel])
    axes[0].set_title("Sensor trends over the analysis period")
    axes[-1].set_xlabel("Time")
    _format_time_axis(axes[-1])
    fig.autofmt_xdate()
    fig.savefig(path)
    plt.close(fig)
    print(f"[figure] {path}")
    return path


def plot_distributions(df: pd.DataFrame, path: Path | None = None) -> Path:
    path = path or cfg.FIGURE_DIR / "03_distributions.png"
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.4))
    for ax, channel in zip(axes, cfg.VALUE_COLS):
        channel_data = df[f"{channel}_smooth"].dropna()
        ax.hist(channel_data, bins=24, color=COLORS[channel], alpha=0.75, edgecolor="white")
        ax.axvline(channel_data.mean(), color="black", ls="--", lw=1.2,
                   label=f"mean {channel_data.mean():.1f}")
        ax.set_title(LABELS[channel])
        ax.set_ylabel("count")
        ax.legend(fontsize=8)
    fig.suptitle("Distribution of the three channels after denoising", fontweight="bold", y=1.02)
    fig.savefig(path)
    plt.close(fig)
    print(f"[figure] {path}")
    return path


def plot_correlation(df: pd.DataFrame, path: Path | None = None) -> Path:
    path = path or cfg.FIGURE_DIR / "04_correlation.png"
    smooth_cols = [f"{c}_smooth" for c in cfg.VALUE_COLS]
    corr = df[smooth_cols].corr()
    fig, ax = plt.subplots(figsize=(4.6, 4))
    image = ax.imshow(corr, cmap="RdBu_r", vmin=-1, vmax=1)
    ax.set_xticks(range(len(smooth_cols)))
    ax.set_yticks(range(len(smooth_cols)))
    ax.set_xticklabels([c.replace("_smooth", "") for c in smooth_cols], rotation=30, ha="right")
    ax.set_yticklabels([c.replace("_smooth", "") for c in smooth_cols])
    for i in range(len(smooth_cols)):
        for j in range(len(smooth_cols)):
            ax.text(j, i, f"{corr.iloc[i, j]:.2f}", ha="center", va="center",
                    color="white" if abs(corr.iloc[i, j]) > 0.6 else "black", fontsize=9)
    ax.set_title("Pearson correlation (denoised)")
    ax.grid(False)
    fig.colorbar(image, ax=ax, fraction=0.046, pad=0.04)
    fig.savefig(path)
    plt.close(fig)
    print(f"[figure] {path}")
    return path


def plot_daily_profile(df: pd.DataFrame, path: Path | None = None) -> Path:
    path = path or cfg.FIGURE_DIR / "05_daily_profile.png"
    local = df.copy()
    local.index = local.index.tz_convert("Asia/Shanghai")
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.4), sharex=True)
    for ax, channel in zip(axes, cfg.VALUE_COLS):
        profile = local[f"{channel}_smooth"].groupby(local.index.hour).agg(["mean", "std"])
        ax.plot(profile.index, profile["mean"], color=COLORS[channel], marker="o", ms=3)
        ax.fill_between(profile.index, profile["mean"] - profile["std"],
                        profile["mean"] + profile["std"], color=COLORS[channel], alpha=0.18)
        ax.set_title(LABELS[channel])
        ax.set_xlabel("hour of day")
    axes[0].set_ylabel("mean ± 1 sd")
    fig.suptitle("Average daily cycle (local time)", fontweight="bold", y=1.02)
    fig.savefig(path)
    plt.close(fig)
    print(f"[figure] {path}")
    return path


def plot_forecast(index: pd.DatetimeIndex, actual: np.ndarray, predictions: dict[str, np.ndarray],
                  path: Path, title: str) -> Path:
    fig, ax = plt.subplots(figsize=(11, 4.4))
    ax.plot(index, actual, color="black", lw=1.6, label="actual")
    for label, values in predictions.items():
        ax.plot(index, values, lw=1.4, ls="--", label=label)
    ax.set_title(title)
    ax.set_ylabel(LABELS[cfg.TARGET])
    ax.set_xlabel("Time")
    ax.legend(loc="best", ncol=2)
    _format_time_axis(ax)
    fig.autofmt_xdate()
    fig.savefig(path)
    plt.close(fig)
    print(f"[figure] {path}")
    return path


def plot_scatter(actual: np.ndarray, predictions: dict[str, np.ndarray], path: Path) -> Path:
    fig, axes = plt.subplots(1, len(predictions), figsize=(4.4 * len(predictions), 3.8),
                             squeeze=False)
    actual = np.asarray(actual).ravel()
    for ax, (label, values) in zip(axes[0], predictions.items()):
        values = np.asarray(values).ravel()
        ax.scatter(actual, values, s=12, alpha=0.65, color="#1f77b4", edgecolor="none")
        limits = [min(actual.min(), values.min()), max(actual.max(), values.max())]
        ax.plot(limits, limits, color="black", ls="--", lw=1)
        ax.set_title(label)
        ax.set_xlabel("actual humidity (%)")
        ax.set_ylabel("predicted humidity (%)")
    fig.suptitle("Prediction vs ground truth", fontweight="bold", y=1.02)
    fig.savefig(path)
    plt.close(fig)
    print(f"[figure] {path}")
    return path


def plot_metric_comparison(metrics: dict[str, dict], path: Path) -> Path:
    names = list(metrics)
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.6))
    for ax, metric in zip(axes, ("rmse", "mae", "r2")):
        values = [metrics[n].get(metric, np.nan) for n in names]
        bars = ax.bar(names, values, color=["#1f77b4", "#2a9d8f", "#e4572e"][: len(names)])
        ax.set_title(metric.upper())
        ax.bar_label(bars, fmt="%.2f", fontsize=8)
        ax.tick_params(axis="x", rotation=15)
    fig.suptitle("Model comparison on the held-out test set", fontweight="bold", y=1.02)
    fig.savefig(path)
    plt.close(fig)
    print(f"[figure] {path}")
    return path
