"""On-device forecast: the next 12 hours from the most recent 48 samples.

Runs on the Raspberry Pi once the logger has collected at least 24 hours of
records. The Keras model is the default; the quantised TFLite copy (smaller and
faster) is used when ``--tflite`` points at it.

    python -m src.predict_realtime
    python -m src.predict_realtime --tflite models/lstm_humidity.tflite
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

import config as cfg


def load_scaler() -> dict:
    return json.loads(cfg.SCALER_JSON.read_text(encoding="utf-8"))["params"]


def last_window(df: pd.DataFrame, window: int = cfg.WINDOW_STEPS) -> np.ndarray:
    norm_cols = [f"{column}_norm" for column in cfg.VALUE_COLS]
    if len(df) < window:
        raise ValueError(f"need at least {window} samples, got {len(df)}")
    return df[norm_cols].to_numpy(dtype=np.float32)[-window:][None, :, :]


def forecast_keras(window: np.ndarray) -> np.ndarray:
    import os

    os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")
    from tensorflow import keras

    model = keras.models.load_model(cfg.LSTM_MODEL)
    return model.predict(window, verbose=0)[0]


def forecast_tflite(window: np.ndarray, path: Path) -> np.ndarray:
    import tensorflow as tf

    interpreter = tf.lite.Interpreter(model_path=str(path))
    interpreter.allocate_tensors()
    input_detail = interpreter.get_input_details()[0]
    output_detail = interpreter.get_output_details()[0]
    interpreter.set_tensor(input_detail["index"], window)
    interpreter.invoke()
    return interpreter.get_tensor(output_detail["index"])[0]


def run(tflite: Path | None = None, processed: Path = cfg.PROCESSED_CSV) -> pd.DataFrame:
    df = pd.read_csv(processed, parse_dates=[cfg.COL_TIME], index_col=cfg.COL_TIME)
    window = last_window(df)

    if tflite is not None:
        scaled = forecast_tflite(window, tflite)
    else:
        scaled = forecast_keras(window)

    scaler = load_scaler()
    low, high = scaler[cfg.TARGET]["min"], scaler[cfg.TARGET]["max"]
    values = np.clip(scaled, 0.0, 1.0) * (high - low) + low

    origin = df.index[-1]
    times = [origin + pd.Timedelta(minutes=cfg.SAMPLE_INTERVAL_MIN * (step + 1))
             for step in range(len(values))]
    result = pd.DataFrame({"target_time": times, "predicted_humidity_pct": np.round(values, 2)})
    result["target_time"] = pd.to_datetime(
        result["target_time"], utc=True
    ).dt.tz_convert("Asia/Shanghai")

    latest = df.iloc[-1]
    local_origin = origin.tz_convert("Asia/Shanghai") if origin.tz is not None else origin
    print(f"[predict] last sample {local_origin}  "
          f"T={latest[cfg.COL_TEMP]:.1f}C  RH={latest[cfg.COL_HUM]:.1f}%  "
          f"soil={latest[cfg.COL_SOIL]:.1f}%")
    print(result.to_string(index=False))
    out = cfg.OUTPUT_DIR / "realtime_forecast.csv"
    result.to_csv(out, index=False)
    print(f"[predict] saved -> {out}")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tflite", type=Path, default=None)
    parser.add_argument("--processed", type=Path, default=cfg.PROCESSED_CSV)
    args = parser.parse_args()
    run(args.tflite, args.processed)


if __name__ == "__main__":
    main()
