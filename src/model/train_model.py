"""Train and evaluate the trend + weather-anomaly yield model.

Steps
1. Rolling-origin cross-validation (validate on 2016, 2017, ... up to TRAIN_END_YEAR,
   training only on earlier years) picks the base (district trend line or persistence,
   see yield_model.py) and how much weight the weather effect gets, and checks whether
   the optional error-feedback (Kalman-style) correction helps.
2. A model trained on years <= TRAIN_END_YEAR is scored on the held-out later years and
   compared with simple baselines that use no weather.
3. The final model is refit on every observed year and saved for export.

Reads  data/processed/features.csv
Writes model/yield_model.joblib and the `model_metrics` block of public/data/summary.json
(including `model_metrics.production`: production = last observed area x yield, scored
on the same held-out years; see production_model.py)

Usage: python -m src.model.train_model
"""
import datetime
import json
import os

import joblib
import numpy as np
import pandas as pd

from src.features import SEASONS
from src.model import production_model
from src.model.yield_model import BASES, BLEND_ALPHAS, TrendAnomalyModel

FEATURES = "data/processed/features.csv"
MODEL_PATH = "model/yield_model.joblib"
SUMMARY_PATH = "public/data/summary.json"

BASE_NAMES = {
    "trend": "Linear trend per district and season",
    "persistence": "Persistence (last observed yield, trend drift beyond one year)",
    "persistence_drift": "Persistence with drift (last observed yield + season mean annual change)",
    "persistence_slope": "Persistence with district slope (last observed yield + district trend slope)",
    **{f"blend_{a}": f"Blend: {a:g} x persistence with drift + {1 - a:g} x trend line" for a in BLEND_ALPHAS},
    "reverting": "Persistence with bounce-back (last observed yield + season average gain - a share of last year's change)",
    "smoothed": "Smoothed level with drift (exponential smoothing, gain per season fitted on training years)",
}

TRAIN_END_YEAR = 2021   # later observed years (2022-2025) are the held-out test set
FIRST_CV_YEAR = 2016    # CV folds validate on FIRST_CV_YEAR .. TRAIN_END_YEAR (>= 6 training years each)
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
    out["Last year's yield + season drift"] = (
        TrendAnomalyModel(weather_weight=0.0, base="persistence_drift").fit_trend(history).predict_base(target, history=target))
    return out


def block_bootstrap_gain(frame, err_model, err_ref, n=2000, seed=0, kind="rmse"):
    """Relative gain of a model over a reference with a 90% interval, resampling whole
    season-year cells and districts (errors within a season-year are correlated, so the
    rows are not independent). kind: "rmse" (squared errors) or "wape" (absolute errors,
    weights in frame["weight"])."""
    rng = np.random.default_rng(seed)
    f = frame.assign(_a=np.asarray(err_model, float), _b=np.asarray(err_ref, float)).dropna(subset=["_a", "_b"])
    cells = [g for _, g in f.groupby(["season", "year"])]
    districts = f["district"].unique()

    def gain(sub):
        if kind == "rmse":
            return 1 - np.sqrt((sub["_a"] ** 2 * sub["_w"]).sum() / (sub["_b"] ** 2 * sub["_w"]).sum())
        return 1 - (sub["_a"].abs() * sub["_w"]).sum() / (sub["_b"].abs() * sub["_w"]).sum()

    point = gain(f.assign(_w=1.0))
    draws = []
    for _ in range(n):
        w = pd.Series(rng.choice(districts, len(districts))).value_counts()
        sub = pd.concat([cells[i] for i in rng.integers(0, len(cells), len(cells))])
        draws.append(gain(sub.assign(_w=sub["district"].map(w).fillna(0.0))))
    lo, hi = np.percentile(draws, [5, 95])
    return {"gain_pct": round(float(point) * 100, 2), "ci90_pct": [round(float(lo) * 100, 2), round(float(hi) * 100, 2)],
            "cells": len(cells)}


# ---------------------------------------------------------------- cross-validation

def cross_validate(df, last_year=TRAIN_END_YEAR, first_year=FIRST_CV_YEAR, base="trend"):
    """Out-of-fold base ("trend" column) and weather-effect predictions for each validation year."""
    parts = []
    for val_year in range(first_year, last_year + 1):
        train, val = df[df["year"] < val_year], df[df["year"] == val_year]
        model = TrendAnomalyModel(base=base).fit(train)
        part = val[["district", "season", "year", "yield_mtha"]].copy()
        part["trend"] = model.predict_base(val)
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

    # 1. Cross-validation on training years only: base and weather weight
    cv_by_base = {}
    for b in BASES:
        o = cross_validate(train, train_end_year, first_cv_year, base=b)
        w, r = choose_weight(o)
        cv_by_base[b] = (r[w], w, r, o)
    base = min(cv_by_base, key=lambda b: (round(cv_by_base[b][0], 6), BASES.index(b)))
    _, weight, weight_rmse, oof = cv_by_base[base]
    oof["pred"] = oof["trend"] + weight * oof["weather"]
    kalman = evaluate_kalman(oof)
    folds = []
    for i, (year, g) in enumerate(oof.groupby("year"), 1):
        folds.append({"fold": f"Fold {i} ({year})", "val_year": int(year), **fmt(scores(g["yield_mtha"], g["pred"]))})

    # 2. Held-out test years. Each test year may use the observed yields of earlier test
    # years (one-step-ahead, the same information "last year's yield" uses); a trend
    # base ignores them.
    model = TrendAnomalyModel(weather_weight=weight, base=base).fit(train)
    test_pred = model.predict(test, history=test)
    base_pred = baseline_predictions(train, test)
    normal = base_pred["District-season average"].to_numpy()
    comparison = [{"name": "CropPred model", **fmt(scores(test["yield_mtha"], test_pred))}]
    for name in base_pred.columns:
        ok = base_pred[name].notna().to_numpy()
        comparison.append({"name": name, **fmt(scores(test["yield_mtha"][ok], base_pred[name][ok]))})
    drift_col = "Last year's yield + season drift"
    ok = base_pred[drift_col].notna().to_numpy()
    tt = test[ok]
    uncertainty = {
        "method": "season-year and district block bootstrap, 2,000 draws, 90% interval",
        "vs_last_year": block_bootstrap_gain(
            tt, tt["yield_mtha"] - test_pred[ok], tt["yield_mtha"] - base_pred["Last year's yield"][ok]),
        "vs_persistence_drift": block_bootstrap_gain(
            tt, tt["yield_mtha"] - test_pred[ok], tt["yield_mtha"] - base_pred[drift_col][ok]),
    }
    per_season = {
        s: round(scores(test["yield_mtha"][m], test_pred[m])["r2"] * 100, 2)
        for s in SEASONS for m in [(test["season"] == s).to_numpy()]
    }

    # 3. Out-of-fold residuals (CV years + test years) give the forecast intervals
    test_oof = test[["district", "season", "year", "yield_mtha"]].copy()
    test_oof["pred"] = test_pred
    heldout = pd.concat([oof, test_oof])[["district", "season", "year", "yield_mtha", "pred"]]
    residuals = (heldout["yield_mtha"] - heldout["pred"]).groupby(heldout["season"]).apply(list).to_dict()

    final = TrendAnomalyModel(weather_weight=weight, base=base).fit(df)

    metrics = {
        "source": "src/model/train_model.py",
        "generated_at": datetime.date.today().isoformat(),
        "model": BASE_NAMES[base] + " + XGBoost on weather anomalies",
        "base": base,
        "cv_rmse_by_base": {b: round(v[0], 4) for b, v in cv_by_base.items()},
        "observed_years": [int(observed_years[0]), int(observed_years[-1])],
        "train_years": [int(observed_years[0]), train_end_year],
        "test_years": [train_end_year + 1, int(observed_years[-1])],
        "train": fmt(scores(train["yield_mtha"], model.predict(train))),  # in-sample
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
        "test_gain_uncertainty": uncertainty,
    }
    metrics["test"].pop("name")
    metrics["production"], prod_residuals = production_model.evaluate(train, test, heldout, test_pred)
    return final, metrics, (residuals, prod_residuals), heldout.reset_index(drop=True)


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
    final, metrics, (residuals, prod_residuals), heldout = train_and_evaluate(df)

    print(f"Base chosen by CV: {metrics['base']} {metrics['cv_rmse_by_base']}")
    print(f"Weather weight chosen by CV: {metrics['weather_weight']}  (CV RMSE by weight: {metrics['weather_weight_cv_rmse']})")
    print(f"Mean CV R²: {metrics['cv']['mean_r2']}%")
    print("Held-out test years", metrics["test_years"])
    for row in metrics["baselines"]:
        print(f"  {row['name']:<28} R² {row['r2']:6.2f}%  RMSE {row['rmse']:.4f}  MAE {row['mae']:.4f}")
    print(f"  R² by season: {metrics['test_r2_by_season']}  anomaly R²: {metrics['test_anomaly_r2']}%")
    print(f"Kalman correction: {metrics['kalman']}")
    print("Production, held-out test years (district-season tonnes):")
    for row in metrics["production"]["baselines"]:
        print(f"  {row['name']:<46} R² {row['r2']:6.2f}%  WAPE {row['wape_pct']:5.2f}%  RMSE {row['rmse_t']:>7,} t")
    print(f"  Area (last observed year): WAPE {metrics['production']['area_test']['wape_pct']}%")

    os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)
    joblib.dump({
        "model": final,
        "residuals_by_season": residuals,
        "production_log_residuals_by_season": prod_residuals,
        "heldout_predictions": heldout,
        "train_end_year": TRAIN_END_YEAR,
        "kalman": metrics["kalman"],
        # last harvest year with all three seasons observed (2025 has Boro only)
        "last_observed_year": int(df.groupby("year")["season"].nunique().loc[lambda s: s == 3].index.max()),
    }, MODEL_PATH)
    write_metrics(metrics)
    print(f"Saved {MODEL_PATH} and updated {SUMMARY_PATH}")


if __name__ == "__main__":
    main()
