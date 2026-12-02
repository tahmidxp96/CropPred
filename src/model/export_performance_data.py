"""Build public/data/performance_metrics.json for the Performance page.

Uses only held-out predictions for the test years (from yield_data.json) and the
cross-validation folds and baseline comparison written by train_model.py.

Usage: python -m src.model.export_performance_data
"""
import json
import os

import numpy as np

DATA = "public/data"


def main():
    with open(os.path.join(DATA, "summary.json")) as f:
        summary = json.load(f)
    metrics = summary["model_metrics"]
    first_test, last_test = metrics["test_years"]
    with open(os.path.join(DATA, "yield_data.json")) as f:
        records = json.load(f)

    test = [
        r for r in records
        if r["observed"] and first_test <= r["year"] <= last_test and r["pred_kind"] == "out_of_sample"
    ]
    actual = np.array([r["yield_mtha"] for r in test])
    pred = np.array([r["pred_yield_mtha"] for r in test])
    err = actual - pred

    counts, edges = np.histogram(err, bins=15, range=(-0.45, 0.45))
    district_errors = {}
    for r, e in zip(test, err):
        district_errors.setdefault(r["district"], []).append(abs(e))

    payload = {
        "test_years": [first_test, last_test],
        "scatter_points": [
            {"actual": r["yield_mtha"], "predicted": r["pred_yield_mtha"], "district": r["district"],
             "season": r["season"], "year": r["year"]}
            for r in test
        ],
        "residual_distribution": [
            {"bin": round(float((edges[i] + edges[i + 1]) / 2), 3), "count": int(c)} for i, c in enumerate(counts)
        ],
        "district_mae": sorted(
            ({"district": d, "mae": round(float(np.mean(v)), 4)} for d, v in district_errors.items()),
            key=lambda x: x["mae"],
        ),
        "cv_folds": metrics["cv"]["folds"],
        "baselines": metrics["baselines"],
        "test_r2_by_season": metrics["test_r2_by_season"],
        "test_anomaly_r2": metrics["test_anomaly_r2"],
        "weather_weight": metrics["weather_weight"],
        "kalman": metrics["kalman"],
        "global_metrics": {
            "r2": round(float((1 - (err ** 2).sum() / ((actual - actual.mean()) ** 2).sum()) * 100), 2),
            "rmse": round(float(np.sqrt((err ** 2).mean())), 4),
            "mae": round(float(np.abs(err).mean()), 4),
            "mape": round(float(np.mean(np.abs(err / actual)) * 100), 2),
        },
    }
    with open(os.path.join(DATA, "performance_metrics.json"), "w") as f:
        json.dump(payload, f, separators=(",", ":"))
    print(f"Exported performance_metrics.json ({len(test)} held-out test rows)")


if __name__ == "__main__":
    main()
