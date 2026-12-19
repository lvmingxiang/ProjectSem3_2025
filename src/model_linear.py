"""Linear-regression baseline: 12-hour (24-step) humidity forecast.

A multi-output Ridge regression is trained on lag, rolling-statistic and
calendar features.  It is deliberately simple and interpretable, which makes
it the reference point for the LSTM.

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
    X_train, X_test = X.iloc[:split], X.iloc[split:]
    Y_train, Y_test = Y.iloc[:split], Y.iloc[split:]
    origins_test = origins[split:]

    model = build_model()
    model.fit(X_train, Y_train)
    pred = model.predict(X_test)

    baseline = features.persistence(df, origins_test)
    actual = Y_test.to_numpy()

    metrics = {
        "model": "Ridge multi-output (direct 24-step)",
        "features": int(X.shape[1]),
        "train_samples": int(len(X_train)),
        "test_samples": int(len(X_test)),
        "overall": utils.regression_metrics(actual, pred),
        "persistence": utils.regression_metrics(actual, baseline),
        "per_horizon": {
            f"h{step + 1}": utils.regression_metrics(actual[:, step], pred[:, step])
            for step in range(actual.shape[1])
        },
    }

    cfg.MODEL_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(
        {"pipeline": model, "features": list(X.columns), "horizon": cfg.HORIZON_STEPS},
        cfg.LINEAR_MODEL,
    )
    pred_df = features.prediction_frame(origins_test, actual, pred)
    pred_df.to_csv(cfg.OUTPUT_DIR / "pred_linear.csv", index=False)
    utils.save_json(metrics, cfg.OUTPUT_DIR / "metrics_linear.json")

    # coefficient ranking: which lags drive the forecast?
    ridge = model.named_steps["ridge"]
    importance = pd.DataFrame(
        {
            "feature": X.columns,
            "abs_coef_mean": np.abs(ridge.coef_).mean(axis=0),
        }
    ).sort_values("abs_coef_mean", ascending=False)
    importance.to_csv(cfg.OUTPUT_DIR / "linear_feature_importance.csv", index=False)

    print(f"[linear] trained on {len(X_train)} samples, tested on {len(X_test)}")
    print(f"[linear] overall   : {metrics['overall']}")
    print(f"[linear] persistence: {metrics['persistence']}")
    print(f"[linear] model saved: {cfg.LINEAR_MODEL}")

    # figure: one representative 12-hour forecast in the test period
    sample = min(len(origins_test) - 1, int(len(origins_test) * 0.6))
    index = [origins_test[sample] + pd.Timedelta(minutes=cfg.SAMPLE_INTERVAL_MIN * (s + 1))
             for s in range(cfg.HORIZON_STEPS)]
    utils.plot_forecast(
        pd.DatetimeIndex(index),
        actual[sample],
        {"Ridge forecast": pred[sample], "persistence": baseline[sample]},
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
