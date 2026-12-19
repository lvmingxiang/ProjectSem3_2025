"""Lightweight LSTM forecaster for soil-moisture / humidity trends.

Input : the last 24 h (48 steps) of normalised temperature, humidity and soil
        moisture.
Output: the next 12 h (24 steps) of humidity - a direct multi-step forecast,
        which avoids the error accumulation of recursive prediction.

The network is intentionally small (one 32-unit LSTM layer, ~7k parameters) so
that it trains in seconds on a laptop and still runs on a Raspberry Pi 4.

    python -m src.model_lstm
    python -m src.model_lstm --export-tflite
"""
from __future__ import annotations

import argparse
import json
import os

import numpy as np
import pandas as pd

import config as cfg
from src import features, utils


def load_scaler_params() -> dict:
    payload = json.loads(cfg.SCALER_JSON.read_text(encoding="utf-8"))
    return payload["params"]


def build_model(window: int = cfg.WINDOW_STEPS, channels: int = len(cfg.VALUE_COLS),
                horizon: int = cfg.HORIZON_STEPS):
    os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")
    from tensorflow import keras
    from tensorflow.keras import layers

    model = keras.Sequential(
        [
            keras.Input(shape=(window, channels), name="sensor_window"),
            layers.LSTM(
                cfg.LSTM_UNITS,
                dropout=cfg.LSTM_DROPOUT,
                unroll=cfg.LSTM_UNROLL,
            ),
            layers.Dense(32, activation="relu"),
            layers.Dropout(cfg.LSTM_DROPOUT),
            layers.Dense(horizon, name="humidity_forecast"),
        ],
        name="plant_lstm",
    )
    model.compile(
        optimizer=keras.optimizers.Adam(learning_rate=3e-3),
        loss="mse",
        metrics=["mae"],
    )
    return model


def run(processed_path=None, export_tflite: bool = False) -> dict:
    os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")
    from tensorflow import keras

    keras.utils.set_random_seed(cfg.RANDOM_SEED)

    df = utils.load_processed(processed_path or cfg.PROCESSED_CSV)
    X, Y, origins = features.windowed_arrays(df)
    split = utils.chrono_split(len(X))
    X_train, X_test = X[:split], X[split:]
    Y_train, Y_test = Y[:split], Y[split:]
    origins_test = origins[split:]

    # last 15 % of the training block is used for early stopping only
    val_cut = int(len(X_train) * 0.85)
    X_fit, X_val = X_train[:val_cut], X_train[val_cut:]
    Y_fit, Y_val = Y_train[:val_cut], Y_train[val_cut:]

    model = build_model()
    model.summary(print_fn=lambda line: None)

    callbacks = [
        keras.callbacks.EarlyStopping(
            monitor="val_loss", patience=cfg.LSTM_PATIENCE,
            restore_best_weights=True, verbose=1,
        ),
        keras.callbacks.ReduceLROnPlateau(
            monitor="val_loss", factor=0.5, patience=6, min_lr=1e-5, verbose=0,
        ),
    ]
    history = model.fit(
        X_fit, Y_fit,
        validation_data=(X_val, Y_val),
        epochs=cfg.LSTM_EPOCHS,
        batch_size=cfg.LSTM_BATCH,
        shuffle=False,                # never shuffle time series
        callbacks=callbacks,
        verbose=2,
    )

    pred_scaled = model.predict(X_test, verbose=0)
    scaler = load_scaler_params()
    low, high = scaler[cfg.TARGET]["min"], scaler[cfg.TARGET]["max"]
    pred = pred_scaled * (high - low) + low
    actual = Y_test * (high - low) + low

    metrics = {
        "model": f"LSTM({cfg.LSTM_UNITS}) direct {cfg.HORIZON_STEPS}-step",
        "parameters": int(model.count_params()),
        "epochs_ran": int(len(history.history["loss"])),
        "window_steps": cfg.WINDOW_STEPS,
        "train_samples": int(len(X_fit)),
        "validation_samples": int(len(X_val)),
        "test_samples": int(len(X_test)),
        "overall": utils.regression_metrics(actual, pred),
        "per_horizon": {
            f"h{step + 1}": utils.regression_metrics(actual[:, step], pred[:, step])
            for step in range(actual.shape[1])
        },
    }

    cfg.MODEL_DIR.mkdir(parents=True, exist_ok=True)
    model.save(cfg.LSTM_MODEL)
    pred_df = features.prediction_frame(origins_test, actual, pred)
    pred_df.to_csv(cfg.OUTPUT_DIR / "pred_lstm.csv", index=False)
    utils.save_json(metrics, cfg.OUTPUT_DIR / "metrics_lstm.json")

    pd.DataFrame(history.history).to_csv(cfg.OUTPUT_DIR / "lstm_training_log.csv", index=False)
    _plot_training(history)

    print(f"[lstm] parameters : {metrics['parameters']:,}")
    print(f"[lstm] epochs     : {metrics['epochs_ran']}")
    print(f"[lstm] overall    : {metrics['overall']}")
    print(f"[lstm] model saved: {cfg.LSTM_MODEL}")

    sample = min(len(origins_test) - 1, int(len(origins_test) * 0.6))
    index = [origins_test[sample] + pd.Timedelta(minutes=cfg.SAMPLE_INTERVAL_MIN * (s + 1))
             for s in range(cfg.HORIZON_STEPS)]
    utils.plot_forecast(
        pd.DatetimeIndex(index),
        actual[sample],
        {"LSTM forecast": pred[sample]},
        cfg.FIGURE_DIR / "07_lstm_forecast.png",
        "LSTM 12-hour forecast (test window)",
    )

    if export_tflite:
        _export_tflite(model)
    return metrics


def _plot_training(history) -> None:
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(7, 3.6))
    ax.plot(history.history["loss"], label="train")
    ax.plot(history.history["val_loss"], label="validation")
    ax.set_yscale("log")
    ax.set_xlabel("epoch")
    ax.set_ylabel("MSE (normalised)")
    ax.set_title("LSTM training curve")
    ax.legend()
    fig.savefig(cfg.FIGURE_DIR / "08_lstm_training_curve.png")
    plt.close(fig)
    print(f"[figure] {cfg.FIGURE_DIR / '08_lstm_training_curve.png'}")


def _export_tflite(model) -> None:
    import tensorflow as tf

    converter = tf.lite.TFLiteConverter.from_keras_model(model)
    converter.optimizations = [tf.lite.Optimize.DEFAULT]
    cfg.LSTM_TFLITE.write_bytes(converter.convert())
    print(f"[lstm] TFLite model -> {cfg.LSTM_TFLITE} "
          f"({cfg.LSTM_TFLITE.stat().st_size / 1024:.1f} KiB)")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--processed", default=None)
    parser.add_argument("--export-tflite", action="store_true")
    args = parser.parse_args()
    run(args.processed, args.export_tflite)


if __name__ == "__main__":
    main()
