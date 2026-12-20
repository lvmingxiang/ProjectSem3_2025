"""Render the system data-flow diagram in a report-slide style.

    python tools/make_data_flow.py

Writes ``figures/15_data_flow.png``.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patheffects as pe  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
FIGURES = ROOT / "figures"

GREEN = "#cbe7d5"
PURPLE = "#d8c6ef"
LAVENDER = "#e7d8f7"
BLUE = "#c9ddf3"
YELLOW = "#f6d8a4"
SALMON = "#f3b4a5"
TEAL = "#cfe8e1"
EDGE = "#2b2b2b"
ARROW = "#3d3d52"


def box(ax, x, y, w, h, text, fc, fs=8.6):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                                facecolor=fc, edgecolor=EDGE, linewidth=1.0, zorder=2))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs,
            color="#1f1f1f", zorder=3, linespacing=1.15)


def band(ax, x, y, w, h, text, fc, fs=10.5, bold=True):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                                facecolor=fc, edgecolor=EDGE, linewidth=1.0, zorder=2))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs,
            fontweight="bold" if bold else "normal", color="#1f1f1f", zorder=3)


def region(ax, x, y, w, h, label):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.12",
                                facecolor="none", edgecolor=EDGE, linewidth=1.1,
                                linestyle=(0, (4, 3)), zorder=1))
    ax.text(x + 0.15, y + h - 0.2, label, ha="left", va="center", fontsize=9.2,
            fontweight="bold", color="#1f1f1f", zorder=3)


def arrow(ax, start, end):
    ax.add_patch(FancyArrowPatch(start, end, arrowstyle="-|>", mutation_scale=10,
                                 linewidth=1.4, color=ARROW, shrinkA=0, shrinkB=0, zorder=4))


def build() -> Path:
    fig, ax = plt.subplots(figsize=(14, 9))
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 9)
    ax.axis("off")

    # title and part bands
    band(ax, 0.35, 8.0, 13.3, 0.75, "", LAVENDER)
    ax.text(7.0, 8.47, "Plant Moisture and Humidity Forecasting Pipeline", ha="center",
            va="center", fontsize=16, fontweight="bold", color="#1f1f1f")
    ax.text(7.0, 8.18, "COSMOS-UK 30-minute data (Alice Holt) + Raspberry Pi FC-28 validation  ·  "
                       "target humidity_pct  ·  24-step (12 h) forecast",
            ha="center", va="center", fontsize=8.8, color="#2d2d2d")
    band(ax, 0.45, 7.35, 6.15, 0.5, "Part 1: Data acquisition", BLUE)
    band(ax, 6.85, 7.35, 6.7, 0.5, "Part 2: Processing, modelling & evaluation", SALMON)

    # ---------------------------------------------------------- task 1
    region(ax, 0.45, 4.55, 6.15, 2.55, "Task 1: Hardware validation (evidence only)")
    box(ax, 0.85, 6.2, 5.35, 0.45, "FC-28 soil probe  ·  DO on GPIO17 (wet = 0, dry = 1)", GREEN, 8.8)
    box(ax, 0.85, 5.48, 5.35, 0.48, "Raspberry Pi 5  ·  src/sensor_logger.py --digital-soil", GREEN, 8.8)
    box(ax, 0.85, 4.76, 5.35, 0.45, "data/pi_collected.csv  ·  dry 0 / wet 100", GREEN, 8.8)
    arrow(ax, (3.525, 6.2), (3.525, 5.98))
    arrow(ax, (3.525, 5.48), (3.525, 5.23))

    # ---------------------------------------------------------- task 2
    region(ax, 0.45, 1.3, 6.15, 3.0, "Task 2: COSMOS-UK public data")
    box(ax, 0.85, 3.35, 5.35, 0.5, "COSMOS-UK API  ·  Alice Holt (ALIC1), 2025-05-01 to 07-01", BLUE, 8.6)
    box(ax, 0.85, 2.55, 5.35, 0.5, "src/fetch_cosmos.py  ·  ta, rh, tdt1_vwc + provenance", BLUE, 8.6)
    box(ax, 0.85, 1.75, 5.35, 0.5, "data/soil_moisture_raw.csv  ·  2,929 rows x 3 channels", BLUE, 8.6)
    arrow(ax, (3.525, 3.35), (3.525, 3.07))
    arrow(ax, (3.525, 2.55), (3.525, 2.27))

    # ---------------------------------------------------------- task 3
    region(ax, 6.85, 4.55, 6.7, 2.55, "Task 3: Preprocessing and exploratory analysis")
    box(ax, 7.0, 5.4, 1.95, 0.95,
        "preprocess.py\n30-min grid\nmedian + moving\naverage, min-max", PURPLE, 8.2)
    box(ax, 9.25, 5.4, 1.95, 0.95,
        "processed data\nsoil_moisture_processed.csv\n+ scaler_params.json", PURPLE, 7.0)
    box(ax, 11.5, 5.4, 1.85, 0.95, "EDA\nstatistics + figures 02-05", PURPLE, 8.2)
    arrow(ax, (8.95, 5.875), (9.23, 5.875))
    arrow(ax, (11.2, 5.875), (11.48, 5.875))
    box(ax, 9.25, 4.68, 1.95, 0.55, "Chronological split\n80% train / 20% test", LAVENDER, 8.0)
    arrow(ax, (10.225, 5.4), (10.225, 5.25))

    # ---------------------------------------------------------- task 4
    region(ax, 6.85, 1.3, 6.7, 3.0, "Task 4: Forecasting, evaluation and deployment")
    box(ax, 7.0, 3.0, 1.95, 0.7, "Ridge regression\n24-step (12 h) forecast", YELLOW, 8.2)
    box(ax, 9.15, 3.0, 1.95, 0.7, "LSTM forecaster\n48x3, 32 units\nearly stopping", YELLOW, 7.8)
    box(ax, 11.3, 3.0, 2.05, 0.7, "evaluate.py\nRMSE / MAE / MAPE / R2\nvs persistence", YELLOW, 8.0)

    # split -> Ridge and LSTM
    ax.plot([10.225, 10.225], [4.68, 4.38], color=ARROW, linewidth=1.4, zorder=4)
    ax.plot([7.975, 10.225], [4.38, 4.38], color=ARROW, linewidth=1.4, zorder=4)
    arrow(ax, (7.975, 4.38), (7.975, 3.72))
    arrow(ax, (10.225, 4.38), (10.225, 3.72))

    # Ridge output runs above the LSTM box and drops into evaluate.py
    halo = [pe.Stroke(linewidth=3.8, foreground="white"), pe.Normal()]
    ax.plot([8.6, 8.6], [3.7, 3.88], color=ARROW, linewidth=1.4, zorder=4, path_effects=halo)
    ax.plot([8.6, 12.325], [3.88, 3.88], color=ARROW, linewidth=1.4, zorder=4, path_effects=halo)
    arrow(ax, (12.325, 3.88), (12.325, 3.72))
    arrow(ax, (11.1, 3.35), (11.28, 3.35))

    box(ax, 9.15, 1.65, 1.95, 0.62, "TFLite model\nlstm_humidity.tflite", PURPLE, 8.2)
    box(ax, 11.3, 1.65, 2.05, 0.62, "predict_realtime.py\nlast 48 samples -> 12 h", PURPLE, 8.0)
    arrow(ax, (10.125, 3.0), (10.125, 2.29))
    arrow(ax, (11.1, 1.96), (11.28, 1.96))

    # result band
    band(ax, 0.45, 0.35, 13.1, 0.65,
         "Part 3: Result output  —  metrics.json, predictions, figures 01-15, "
         "hardware photos and Sprint workbook", SALMON, 10.2)

    out = FIGURES / "15_data_flow.png"
    fig.savefig(out, dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"[figure] {out}")
    return out


if __name__ == "__main__":
    build()
