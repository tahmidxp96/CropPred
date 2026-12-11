"""Analyses reported in the paper (paper/manuscript.md, Sections 5-6).

Re-uses the pipeline's own training code, so every number here comes from the same model
and split as public/data/summary.json. Run from the repository root after `make features`:

    python -m paper.scripts.paper_analysis

Writes paper/results/*.csv and paper/results/paper_numbers.json, and figures to
paper/figures/ (matplotlib needed only for the figures).

What it computes
1. Headline table: the model and the three no-weather baselines on 2022-2025.
2. The weather gain: the model against its own persistence base without the weather
   term, on identical rows. Mean squared-error reduction with
   a. a district-block bootstrap (resample the 64 districts, 10,000 draws),
   b. a year-block view (gain in each test year separately),
   c. a Diebold-Mariano-style test on district-mean loss differences,
   d. the share of districts whose test MSE falls.
3. Gain by season and by year, and sensitivity to the weather weight w (the gain the
   other grid values would have given on the test years, for transparency only; w is
   chosen on training years).
4. The older 2005-2014 greater-district table (src.model.evaluate_historical).
"""
import json
import os

import numpy as np
import pandas as pd

from src.model.train_model import (FEATURES, TRAIN_END_YEAR, WEIGHT_GRID, baseline_predictions,
                                   scores, train_and_evaluate)
from src.model.yield_model import TrendAnomalyModel

OUT = "paper/results"
FIG = "paper/figures"
N_BOOT = 10_000
SEED = 20261211


def weather_gain_table(test, base_pred, full_pred):
    t = test[["district", "season", "year", "yield_mtha"]].copy()
    t["base"] = base_pred
    t["model"] = full_pred
    t["se_base"] = (t["yield_mtha"] - t["base"]) ** 2
    t["se_model"] = (t["yield_mtha"] - t["model"]) ** 2
    t["d"] = t["se_base"] - t["se_model"]  # > 0: weather helped
    return t


def district_bootstrap(t, n=N_BOOT, seed=SEED):
    rng = np.random.default_rng(seed)
    g = t.groupby("district")["d"].agg(["sum", "count"])
    sums, counts = g["sum"].to_numpy(), g["count"].to_numpy()
    k = len(g)
    idx = rng.integers(0, k, size=(n, k))
    draws = sums[idx].sum(1) / counts[idx].sum(1)
    return float(np.percentile(draws, 2.5)), float(np.percentile(draws, 97.5))


def dm_test(t):
    """Diebold-Mariano-style t-test on per-district mean loss differences (districts as
    independent units; serial and cross-season correlation within a district is absorbed
    by averaging)."""
    from math import erf, sqrt
    per = t.groupby("district")["d"].mean()
    stat = per.mean() / (per.std(ddof=1) / np.sqrt(len(per)))
    p = 2 * (1 - 0.5 * (1 + erf(abs(stat) / sqrt(2))))
    return float(stat), float(p)


def summarise_gain(t):
    mse_b, mse_m = t["se_base"].mean(), t["se_model"].mean()
    lo, hi = district_bootstrap(t)
    dm, p = dm_test(t)
    per_d = t.groupby("district")[["se_base", "se_model"]].mean()
    return {
        "n_rows": int(len(t)),
        "rmse_base": round(float(np.sqrt(mse_b)), 4),
        "rmse_model": round(float(np.sqrt(mse_m)), 4),
        "rmse_change_pct": round(float((np.sqrt(mse_m) / np.sqrt(mse_b) - 1) * 100), 2),
        "mse_reduction": round(float(mse_b - mse_m), 5),
        "mse_reduction_ci95_district_bootstrap": [round(lo, 5), round(hi, 5)],
        "dm_stat": round(dm, 2),
        "dm_p": float(f"{p:.2g}"),
        "share_districts_improved": round(float((per_d["se_model"] < per_d["se_base"]).mean()), 3),
        "share_rows_improved": round(float((t["d"] > 0).mean()), 3),
    }


def by_group(t, col):
    rows = []
    for k, g in t.groupby(col):
        rows.append({col: k, "n": len(g),
                     "rmse_base": round(float(np.sqrt(g["se_base"].mean())), 4),
                     "rmse_model": round(float(np.sqrt(g["se_model"].mean())), 4),
                     "rmse_change_pct": round(float((np.sqrt(g["se_model"].mean()) / np.sqrt(g["se_base"].mean()) - 1) * 100), 2),
                     "share_rows_improved": round(float((g["d"] > 0).mean()), 3)})
    return pd.DataFrame(rows)


def main():
    os.makedirs(OUT, exist_ok=True)
    df = pd.read_csv(FEATURES)
    _, metrics, _, _ = train_and_evaluate(df)
    train, test = df[df["year"] <= TRAIN_END_YEAR], df[df["year"] > TRAIN_END_YEAR].copy()
    w = metrics["weather_weight"]
    model = TrendAnomalyModel(weather_weight=w, base=metrics["base"]).fit(train)
    base_pred = model.predict_base(test, history=test)
    effect = model.predict_weather_effect(test)
    full_pred = base_pred + w * effect

    # check: identical to the pipeline's headline
    assert abs(scores(test["yield_mtha"], full_pred)["rmse"] - metrics["test"]["rmse"]) < 1e-4

    t = weather_gain_table(test, base_pred, full_pred)
    gain_all = summarise_gain(t)
    # the same rows as the "last year's yield" baseline (needs y-1 observed)
    lag = baseline_predictions(train, test)["Last year's yield"].notna().to_numpy()
    gain_lag = summarise_gain(t[lag])

    seas = by_group(t, "season")
    year = by_group(t, "year")
    seas.to_csv(f"{OUT}/weather_gain_by_season.csv", index=False)
    year.to_csv(f"{OUT}/weather_gain_by_year.csv", index=False)

    # sensitivity: test-period RMSE for every w on the grid (w itself is chosen on CV)
    sens = [{"w": ww, "test_rmse": round(scores(test["yield_mtha"], base_pred + ww * effect)["rmse"], 4),
             "cv_rmse": metrics["weather_weight_cv_rmse"][str(ww)]} for ww in WEIGHT_GRID]
    pd.DataFrame(sens).to_csv(f"{OUT}/weight_sensitivity.csv", index=False)

    pd.DataFrame(metrics["baselines"]).to_csv(f"{OUT}/headline_table.csv", index=False)
    t.to_csv(f"{OUT}/test_predictions.csv", index=False)

    hist = None
    if os.path.exists("public/data/historical_evaluation.json"):
        with open("public/data/historical_evaluation.json") as f:
            hist = json.load(f)

    numbers = {
        "pipeline_metrics": {k: metrics[k] for k in ("base", "cv_rmse_by_base", "weather_weight",
                                                      "weather_weight_cv_rmse", "test", "baselines",
                                                      "test_r2_by_season", "test_anomaly_r2", "cv", "kalman")},
        "weather_gain_all_rows": gain_all,
        "weather_gain_lag_rows": gain_lag,
        "weather_gain_by_season": seas.to_dict("records"),
        "weather_gain_by_year": year.to_dict("records"),
        "weight_sensitivity": sens,
        "n_train_rows": int(len(train)),
        "n_test_rows": int(len(test)),
        "historical_2005_2014": hist,
    }
    with open(f"{OUT}/paper_numbers.json", "w") as f:
        json.dump(numbers, f, indent=2, default=float)
        f.write("\n")
    print(json.dumps({k: numbers[k] for k in ("weather_gain_all_rows", "weather_gain_lag_rows",
                                              "weather_gain_by_season", "weather_gain_by_year",
                                              "weight_sensitivity")}, indent=1, default=float))

    try:
        make_figures(df, t, year, seas)
    except ImportError:
        print("matplotlib not installed; figures skipped")


def make_figures(df, t, year, seas):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    os.makedirs(FIG, exist_ok=True)
    colors = {"Aus": "#2a78b5", "Aman": "#3a9a5b", "Boro": "#c9772b"}

    # Fig 1: national area-weighted yield by season (modelled panel)
    raw = pd.read_csv("data/raw/bbs_crop_yield.csv")
    nat = raw.groupby(["season", "year"]).apply(
        lambda g: g["production_mt"].sum() / g["area_ha"].sum(), include_groups=False).rename("y").reset_index()
    fig, ax = plt.subplots(figsize=(6.5, 3.6))
    for s in ("Aus", "Aman", "Boro"):
        g = nat[nat["season"] == s]
        ax.plot(g["year"], g["y"], marker="o", ms=3.5, lw=1.8, color=colors[s], label=s)
    ax.axvspan(TRAIN_END_YEAR + 0.5, 2025.5, color="0.9", zorder=0)
    ax.text(2023.5, ax.get_ylim()[0] + 0.05, "test", ha="center", va="bottom", fontsize=9, color="0.35")
    ax.set_xlabel("Harvest year")
    ax.set_ylabel("Yield (t/ha)")
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, ncol=3, loc="upper left")
    fig.tight_layout()
    fig.savefig(f"{FIG}/fig1_national_yield.png", dpi=300)
    plt.close(fig)

    # Fig 2: per-district MSE change from adding weather
    per = t.groupby("district")[["se_base", "se_model"]].mean()
    per["pct"] = (per["se_model"] / per["se_base"] - 1) * 100
    per = per.sort_values("pct")
    fig, ax = plt.subplots(figsize=(6.5, 3.6))
    ax.bar(range(len(per)), per["pct"], color=np.where(per["pct"] < 0, "#3a9a5b", "#b5483a"), width=0.8)
    ax.axhline(0, color="0.2", lw=0.8)
    ax.set_xticks([])
    ax.set_xlabel("District (sorted)")
    ax.set_ylabel("Change in test MSE from weather (%)")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(f"{FIG}/fig2_district_gain.png", dpi=300)
    plt.close(fig)


if __name__ == "__main__":
    main()
