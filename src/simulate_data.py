"""Generate a realistic, two-week soil-moisture / humidity dataset.

The assignment notes that real collection can be hard, so this module provides
a reproducible stand-in for the Raspberry Pi logger.  It is intentionally
physical: the pot dries out through evapotranspiration, the room follows a
day/night cycle and the probes add sensor noise, spikes and dropouts.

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
    rng = np.random.default_rng(seed)
    n = int(days * 24 * 60 / cfg.SAMPLE_INTERVAL_MIN) + 1
    timestamps = pd.date_range(
        end=pd.Timestamp.now(tz="Asia/Shanghai").floor("30min"),
        periods=n,
        freq=cfg.RESAMPLE_RULE,
    )
    t_hours = np.arange(n) * cfg.SAMPLE_INTERVAL_MIN / 60.0
    hour_of_day = (timestamps.hour + timestamps.minute / 60.0).to_numpy()

    # ---- room temperature: daily cycle + slow drift + noise ---------------- #
    temperature = (
        22.5
        + 3.2 * np.sin(2 * np.pi * (hour_of_day - 9.0) / 24.0)
        + 0.015 * t_hours
        + rng.normal(0.0, 0.18, n)
    )

    # ---- soil moisture: exponential drying, faster during the day --------- #
    # evapotranspiration runs faster around midday, so integrate a varying rate
    dt_hours = cfg.SAMPLE_INTERVAL_MIN / 60.0
    drying_rate = 1.0 + 0.8 * np.clip(
        np.sin(2 * np.pi * (hour_of_day - 8.0) / 24.0), 0.0, None
    )
    drying_progress = np.cumsum(drying_rate) * dt_hours
    soil = 4.0 + 58.0 * np.exp(-0.0065 * drying_progress)
    soil += 0.6 * np.sin(2 * np.pi * (hour_of_day - 12.0) / 24.0)
    soil += rng.normal(0.0, 0.35, n)

    # ---- unobserved room effects (draughts, door opening, weather) --------- #
    def ar1(phi: float, sigma: float) -> np.ndarray:
        values = np.zeros(n)
        for i in range(1, n):
            values[i] = phi * values[i - 1] + rng.normal(0.0, sigma)
        return values

    room_draught = ar1(phi=0.92, sigma=0.55)

    # ---- relative humidity: rises at night, falls as the pot dries --------- #
    humidity = (
        66.0
        - 0.10 * t_hours
        - 0.45 * (soil - soil.mean())
        - 7.5 * np.sin(2 * np.pi * (hour_of_day - 9.0) / 24.0)
        + room_draught
        + rng.normal(0.0, 0.7, n)
    )

    df = pd.DataFrame(
        {
            cfg.COL_TIME: timestamps,
            cfg.COL_TEMP: np.round(temperature, 2),
            cfg.COL_HUM: np.round(np.clip(humidity, 20, 95), 2),
            cfg.COL_SOIL: np.round(np.clip(soil, 3, 70), 2),
        }
    )

    # ---- inject the kind of faults a real logger produces ----------------- #
    # 1) three short gaps (Pi reboot / Wi-Fi loss)
    for start in (55, 130, 240):
        if start + 3 < len(df):
            df.loc[start : start + 3, [cfg.COL_TEMP, cfg.COL_HUM, cfg.COL_SOIL]] = np.nan
    # 2) two impossible spikes (loose jumper wire)
    for idx, col, value in ((80, cfg.COL_SOIL, 99.5), (200, cfg.COL_HUM, 12.0)):
        if idx < len(df):
            df.loc[idx, col] = value
    # 3) duplicated timestamp (clock resync)
    df = pd.concat([df, df.iloc[[150]]], ignore_index=True)
    return df.sort_values(cfg.COL_TIME).reset_index(drop=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--days", type=int, default=7)
    parser.add_argument("--seed", type=int, default=cfg.RANDOM_SEED)
    parser.add_argument("--out", type=Path, default=cfg.RAW_CSV)
    args = parser.parse_args()

    df = simulate(args.days, args.seed)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(args.out, index=False, float_format="%.2f")
    print(f"[simulate] wrote {len(df)} rows -> {args.out}")
    print(df.describe().round(2).to_string())


if __name__ == "__main__":
    main()
