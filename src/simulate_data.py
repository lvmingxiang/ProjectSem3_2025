"""Generate a reproducible two-week stand-in for the Pi logger records.

Real field collection can be difficult, so this module produces a physically
plausible dataset: the pot dries through evapotranspiration, the room follows a
day/night cycle, and the probes add noise, occasional spikes and short dropouts.

Usage
-----
    python -m src.simulate_data --days 7 --out data/soil_moisture_raw.csv
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

import config as cfg


def simulate(days: int = 7, seed: int = cfg.RANDOM_SEED) -> pd.DataFrame:
    gen = np.random.default_rng(seed)
    n_steps = int(days * 24 * 60 / cfg.SAMPLE_INTERVAL_MIN) + 1
    stamps = pd.date_range(
        end=pd.Timestamp.now(tz="Asia/Shanghai").floor("30min"),
        periods=n_steps,
        freq=cfg.RESAMPLE_RULE,
    )
    elapsed_h = np.arange(n_steps) * cfg.SAMPLE_INTERVAL_MIN / 60.0
    hod = (stamps.hour + stamps.minute / 60.0).to_numpy()

    # ---- indoor temperature: daily cycle + slow drift + small noise ------- #
    temp_series = (
        22.5
        + 3.2 * np.sin(2 * np.pi * (hod - 9.0) / 24.0)
        + 0.015 * elapsed_h
        + gen.normal(0.0, 0.18, n_steps)
    )

    # ---- soil moisture: exponential drying, stronger around midday -------- #
    # Evapotranspiration peaks near noon, so a varying rate is integrated over time.
    dt_hours = cfg.SAMPLE_INTERVAL_MIN / 60.0
    drying_rate = 1.0 + 0.8 * np.clip(
        np.sin(2 * np.pi * (hod - 8.0) / 24.0), 0.0, None
    )
    drying_progress = np.cumsum(drying_rate) * dt_hours
    soil_series = 4.0 + 58.0 * np.exp(-0.0065 * drying_progress)
    soil_series += 0.6 * np.sin(2 * np.pi * (hod - 12.0) / 24.0)
    soil_series += gen.normal(0.0, 0.35, n_steps)

    # ---- unobserved room disturbances (draughts, door, weather) ----------- #
    def _ar1(phi: float, sigma: float) -> np.ndarray:
        values = np.zeros(n_steps)
        for i in range(1, n_steps):
            values[i] = phi * values[i - 1] + gen.normal(0.0, sigma)
        return values

    room_series = _ar1(phi=0.92, sigma=0.55)

    # ---- relative humidity: higher at night, lower as the pot dries -------- #
    hum_series = (
        66.0
        - 0.10 * elapsed_h
        - 0.45 * (soil_series - soil_series.mean())
        - 7.5 * np.sin(2 * np.pi * (hod - 9.0) / 24.0)
        + room_series
        + gen.normal(0.0, 0.7, n_steps)
    )

    frame = pd.DataFrame(
        {
            cfg.COL_TIME: stamps,
            cfg.COL_TEMP: np.round(temp_series, 2),
            cfg.COL_HUM: np.round(np.clip(hum_series, 20, 95), 2),
            cfg.COL_SOIL: np.round(np.clip(soil_series, 3, 70), 2),
        }
    )

    # ---- faults a real logger tends to produce ---------------------------- #
    # 1) three short gaps (Pi reboot / Wi-Fi loss)
    for start in (55, 130, 240):
        if start + 3 < len(frame):
            frame.loc[start : start + 3, [cfg.COL_TEMP, cfg.COL_HUM, cfg.COL_SOIL]] = np.nan
    # 2) two impossible spikes (loose jumper wire)
    for idx, col, value in ((80, cfg.COL_SOIL, 99.5), (200, cfg.COL_HUM, 12.0)):
        if idx < len(frame):
            frame.loc[idx, col] = value
    # 3) one duplicated timestamp (clock resync)
    frame = pd.concat([frame, frame.iloc[[150]]], ignore_index=True)
    return frame.sort_values(cfg.COL_TIME).reset_index(drop=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--days", type=int, default=7)
    parser.add_argument("--seed", type=int, default=cfg.RANDOM_SEED)
    parser.add_argument("--out", type=Path, default=cfg.RAW_CSV)
    args = parser.parse_args()

    frame = simulate(args.days, args.seed)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(args.out, index=False, float_format="%.2f")
    print(f"[simulate] wrote {len(frame)} rows -> {args.out}")
    print(frame.describe().round(2).to_string())


if __name__ == "__main__":
    main()
