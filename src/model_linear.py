"""Linear-regression baseline: 12-hour (24-step) humidity forecast.

A multi-output Ridge regression is trained on lag, rolling-statistic and
calendar features. It is deliberately simple and interpretable, which makes it
the reference point for the LSTM.

    python -m src.model_linear
"""
from __future__ import annotations

import argparse

import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

import config as cfg
from src import features, utils


def build_model() -> Pipeline:
    return Pipeline(
        [
            ("scale", StandardScaler()),
            ("ridge", Ridge(alpha=cfg.RIDGE_ALPHA)),
        ]
    )


def run(processed_path=None) -> dict:
    df = utils.load_processed(processed_path or cfg.PROCESSED_CSV)
    X, Y, origins = features.supervised(df)
    split = utils.chrono_split(len(X))
    X_tr, X_te = X.iloc[:split], X.iloc[split:]
    Y_tr, Y_te = Y.iloc[:split], Y.iloc[split:]
    origins_te = origins[split:]

    pipeline = build_model()
    pipeline.fit(X_tr, Y_tr)
    pred_te = pipeline.predict(X_te)

    persist_base = features.persistence(df, origins_te)
    y_true = Y_te.to_numpy()

    metrics = {
        "model": "Ridge multi-output (direct 24-step)",
        "features": int(X.shape[1]),
        "train_samples": int(len(X_tr)),
        "test_samples": int(len(X_te)),
        "overall": utils.regression_metrics(y_true, pred_te),
        "persistence": utils.regression_metrics(y_true, persist_base),
        "per_horizon": {
            f"h{step + 1}": utils.regression_metrics(y_true[:, step], pred_te[:, step])
            for step in range(y_true.shape[1])
        },
    }

    cfg.MODEL_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(
        {"pipeline": pipeline, "features": list(X.columns), "horizon": cfg.HORIZON_STEPS},
        cfg.LINEAR_MODEL,
    )
    pred_df = features.prediction_frame(origins_te, y_true, pred_te)
    pred_df.to_csv(cfg.OUTPUT_DIR / "pred_linear.csv", index=False)
    utils.save_json(metrics, cfg.OUTPUT_DIR / "metrics_linear.json")

    # coefficient ranking: which lags drive the forecast?
    ridge = pipeline.named_steps["ridge"]
    coef_table = pd.DataFrame(
        {
            "feature": X.columns,
            "abs_coef_mean": np.abs(ridge.coef_).mean(axis=0),
        }
    ).sort_values("abs_coef_mean", ascending=False)
    coef_table.to_csv(cfg.OUTPUT_DIR / "linear_feature_importance.csv", index=False)

    print(f"[linear] trained on {len(X_tr)} samples, tested on {len(X_te)}")
    print(f"[linear] overall   : {metrics['overall']}")
    print(f"[linear] persistence: {metrics['persistence']}")
    print(f"[linear] model saved: {cfg.LINEAR_MODEL}")

    # figure: one representative 12-hour forecast in the test period
    sample_idx = min(len(origins_te) - 1, int(len(origins_te) * 0.6))
    index = [origins_te[sample_idx] + pd.Timedelta(minutes=cfg.SAMPLE_INTERVAL_MIN * (s + 1))
             for s in range(cfg.HORIZON_STEPS)]
    utils.plot_forecast(
        pd.DatetimeIndex(index),
        y_true[sample_idx],
        {"Ridge forecast": pred_te[sample_idx], "persistence": persist_base[sample_idx]},
        cfg.FIGURE_DIR / "06_linear_forecast.png",
        "Linear-regression 12-hour forecast (test window)",
    )
    return metrics


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--processed", default=None)
    args = parser.parse_args()
    run(args.processed)


if __name__ == "__main__":
    main()
