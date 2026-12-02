"""Train and evaluate the trend + weather-anomaly yield model.

Steps
1. Rolling-origin cross-validation (validate on 2018, 2019, ... up to TRAIN_END_YEAR,
   training only on earlier years) picks how much weight the weather effect gets and
   checks whether the optional error-feedback (Kalman-style) correction helps.
2. A model trained on years <= TRAIN_END_YEAR is scored on the held-out later years and
   compared with simple baselines that use no weather.
3. The final model is refit on every observed year and saved for export.

Reads  data/processed/features.csv
Writes model/yield_model.joblib and the `model_metrics` block of public/data/summary.json

Usage: python -m src.model.train_model
"""
import datetime
import json
import os

import joblib
import numpy as np
import pandas as pd

from src.features import SEASONS
from src.model.yield_model import TrendAnomalyModel

FEATURES = "data/processed/features.csv"
MODEL_PATH = "model/yield_model.joblib"
SUMMARY_PATH = "public/data/summary.json"

TRAIN_END_YEAR = 2021   # later observed years are the held-out test set
FIRST_CV_YEAR = 2018    # CV folds validate on FIRST_CV_YEAR .. TRAIN_END_YEAR
WEIGHT_GRID = (0.0, 0.25, 0.5, 0.75, 1.0)
KALMAN_GAIN = 0.35
KALMAN_CLIP = 0.6


# ---------------------------------------------------------------- scoring helpers

def scores(y, p):
    y, p = np.asarray(y, float), np.asarray(p, float)
    err = y - p
    ss_tot = ((y - y.mean()) ** 2).sum()
    return {
        "r2": float(1 - (err ** 2).sum() / ss_tot) if ss_tot > 0 else float("nan"),
        "rmse": float(np.sqrt((err ** 2).mean())),
        "mae": float(np.abs(err).mean()),
    }


def fmt(s):
    """R² as a percentage (2 dp), errors in t/ha (4 dp)."""
    return {"r2": round(s["r2"] * 100, 2), "rmse": round(s["rmse"], 4), "mae": round(s["mae"], 4)}


def baseline_predictions(history, target):
    """Predictions that use no weather, for rows in `target`, from rows in `history`."""
    keys = ["district", "season"]
    out = pd.DataFrame(index=target.index)
    ds_mean = history.groupby(keys)["yield_mtha"].mean()
    out["District-season average"] = ds_mean.reindex(pd.MultiIndex.from_frame(target[keys])).to_numpy()
    out["Trend only (no weather)"] = TrendAnomalyModel(weather_weight=0.0).fit_trend(history).predict_trend(target)
    # Last year's yield, from whatever was observed before each target year
    full = pd.concat([history, target])
    lag = full.set_index(["district", "season", "year"])["yield_mtha"]
    prev = [lag.get((d, s, y - 1), np.nan) for d, s, y in zip(target["district"], target["season"], target["year"])]
    out["Last year's yield"] = prev
    return out


# ---------------------------------------------------------------- cross-validation

def cross_validate(df, last_year=TRAIN_END_YEAR, first_year=FIRST_CV_YEAR):
    """Out-of-fold trend and weather-effect predictions for each validation year."""
    parts = []
    for val_year in range(first_year, last_year + 1):
        train, val = df[df["year"] < val_year], df[df["year"] == val_year]
        model = TrendAnomalyModel().fit(train)
        part = val[["district", "season", "year", "yield_mtha"]].copy()
        part["trend"] = model.predict_trend(val)
        part["weather"] = model.predict_weather_effect(val)
        parts.append(part)
    return pd.concat(parts)


def choose_weight(oof):
    rmse = {w: scores(oof["yield_mtha"], oof["trend"] + w * oof["weather"])["rmse"] for w in WEIGHT_GRID}
    best = min(rmse, key=lambda w: (round(rmse[w], 6), w))
    return best, rmse


def kalman_correct(pred, prev_error, gain=KALMAN_GAIN):
    return pred + gain * np.clip(prev_error, -KALMAN_CLIP, KALMAN_CLIP)


def evaluate_kalman(oof):
    """Compare out-of-fold RMSE with and without the error-feedback correction.

    The correction for year t uses the out-of-fold error of year t-1, i.e. the error the
    model really made when that year was unseen.
    """
    oof = oof.sort_values(["district", "season", "year"]).copy()
    oof["error"] = oof["yield_mtha"] - oof["pred"]
    oof["prev_error"] = oof.groupby(["district", "season"])["error"].shift(1)
    scored = oof.dropna(subset=["prev_error"])
    without = scores(scored["yield_mtha"], scored["pred"])["rmse"]
    with_k = scores(scored["yield_mtha"], kalman_correct(scored["pred"], scored["prev_error"]))["rmse"]
    return {
        "gain": KALMAN_GAIN,
        "cv_rmse_without": round(without, 4),
        "cv_rmse_with": round(with_k, 4),
        "applied": bool(with_k < without),
    }


def anomaly_r2(y, p, normal):
    """R² of the deviation from each district-season's training average."""
    a, pa = np.asarray(y) - normal, np.asarray(p) - normal
    return float(1 - ((a - pa) ** 2).sum() / ((a - a.mean()) ** 2).sum())


# ---------------------------------------------------------------- main

def train_and_evaluate(df, train_end_year=TRAIN_END_YEAR, first_cv_year=FIRST_CV_YEAR):
    observed_years = sorted(df["year"].unique())
    train = df[df["year"] <= train_end_year]
    test = df[df["year"] > train_end_year]

    # 1. Cross-validation on training years only
    oof = cross_validate(train, train_end_year, first_cv_year)
    weight, weight_rmse = choose_weight(oof)
    oof["pred"] = oof["trend"] + weight * oof["weather"]
    kalman = evaluate_kalman(oof)
    folds = []
    for i, (year, g) in enumerate(oof.groupby("year"), 1):
        folds.append({"fold": f"Fold {i} ({year})", "val_year": int(year), **fmt(scores(g["yield_mtha"], g["pred"]))})

    # 2. Held-out test years
    model = TrendAnomalyModel(weather_weight=weight).fit(train)
    test_pred = model.predict(test)
    base = baseline_predictions(train, test)
    normal = base["District-season average"].to_numpy()
    comparison = [{"name": "CropPred model", **fmt(scores(test["yield_mtha"], test_pred))}]
    for name in base.columns:
        ok = base[name].notna().to_numpy()
        comparison.append({"name": name, **fmt(scores(test["yield_mtha"][ok], base[name][ok]))})
    per_season = {
        s: round(scores(test["yield_mtha"][m], test_pred[m])["r2"] * 100, 2)
        for s in SEASONS for m in [(test["season"] == s).to_numpy()]
    }

    # 3. Out-of-fold residuals (CV years + test years) give the forecast intervals
    test_oof = test[["district", "season", "year", "yield_mtha"]].copy()
    test_oof["pred"] = test_pred
    heldout = pd.concat([oof, test_oof])[["district", "season", "year", "yield_mtha", "pred"]]
    residuals = (heldout["yield_mtha"] - heldout["pred"]).groupby(heldout["season"]).apply(list).to_dict()

    final = TrendAnomalyModel(weather_weight=weight).fit(df)

    metrics = {
        "source": "src/model/train_model.py",
        "generated_at": datetime.date.today().isoformat(),
        "model": "Linear trend per district and season + XGBoost on weather anomalies",
        "observed_years": [int(observed_years[0]), int(observed_years[-1])],
        "train_years": [int(observed_years[0]), train_end_year],
        "test_years": [train_end_year + 1, int(observed_years[-1])],
        "train": fmt(scores(train["yield_mtha"], model.predict(train))),
        "test": comparison[0] | {},
        "cv": {
            "mean_r2": round(float(np.mean([f["r2"] for f in folds])), 2),
            "folds": folds,
        },
        "baselines": comparison,
        "test_r2_by_season": per_season,
        "test_anomaly_r2": round(anomaly_r2(test["yield_mtha"], test_pred, normal) * 100, 2),
        "weather_weight": weight,
        "weather_weight_cv_rmse": {str(k): round(v, 4) for k, v in weight_rmse.items()},
        "kalman": kalman,
    }
    metrics["test"].pop("name")
    return final, metrics, residuals, heldout.reset_index(drop=True)


def write_metrics(metrics, path=SUMMARY_PATH):
    summary = {}
    if os.path.exists(path):
        with open(path) as f:
            summary = json.load(f)
    summary["model_metrics"] = metrics
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(summary, f, indent=2)
        f.write("\n")


def main():
    if not os.path.exists(FEATURES):
        raise FileNotFoundError(f"{FEATURES} not found. Run python -m src.process.build_features first.")
    df = pd.read_csv(FEATURES)
    final, metrics, residuals, heldout = train_and_evaluate(df)

    print(f"Weather weight chosen by CV: {metrics['weather_weight']}  (CV RMSE by weight: {metrics['weather_weight_cv_rmse']})")
    print(f"Mean CV R²: {metrics['cv']['mean_r2']}%")
    print("Held-out test years", metrics["test_years"])
    for row in metrics["baselines"]:
        print(f"  {row['name']:<28} R² {row['r2']:6.2f}%  RMSE {row['rmse']:.4f}  MAE {row['mae']:.4f}")
    print(f"  R² by season: {metrics['test_r2_by_season']}  anomaly R²: {metrics['test_anomaly_r2']}%")
    print(f"Kalman correction: {metrics['kalman']}")

    os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)
    joblib.dump({
        "model": final,
        "residuals_by_season": residuals,
        "heldout_predictions": heldout,
        "train_end_year": TRAIN_END_YEAR,
        "kalman": metrics["kalman"],
        "last_observed_year": int(df["year"].max()),
    }, MODEL_PATH)
    write_metrics(metrics)
    print(f"Saved {MODEL_PATH} and updated {SUMMARY_PATH}")


if __name__ == "__main__":
    main()
