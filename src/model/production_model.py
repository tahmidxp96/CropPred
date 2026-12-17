"""Production = forecast area x forecast yield.

About 85% of the year-to-year change in district rice production is a change in
planted area, not yield. Area is forecast from last year's area: in the out-of-sample
tests in src/model/factor_study.py nothing beat it (paddy, jute and rabi-crop prices,
the 2020 COVID year, HYV/hybrid share, competing rabi crops, last year's change,
reversion to the recent average, and a 3-year median were all tried).

* area_forecast: the most recent observed area of the district-season, at most
  AREA_LOOKBACK years back.
* production_forecast: area_forecast x yield prediction.
* Intervals: the 10th-90th percentile of held-out log errors (log actual / predicted)
  for each season, widened with sqrt(horizon) like the yield intervals.
"""
import numpy as np
import pandas as pd

AREA_LOOKBACK = 3
KEYS = ["district", "season", "year"]


def area_lookup(*frames):
    obs = {}
    for f in frames:
        if f is not None:
            obs.update(f.set_index(KEYS)["area_ha"].dropna().to_dict())
    return obs


def area_forecast(target, *history):
    """Last observed area before each target row's year (NaN if none in the lookback)."""
    obs = area_lookup(*history)
    out = np.full(len(target), np.nan)
    last_year = np.full(len(target), np.nan)
    for i, (d, s, y) in enumerate(zip(target["district"], target["season"], target["year"])):
        for k in range(1, AREA_LOOKBACK + 1):
            if (d, s, y - k) in obs:
                out[i] = obs[(d, s, y - k)]
                last_year[i] = y - k
                break
    return out, last_year


def production_scores(actual, pred):
    a, p = np.asarray(actual, float), np.asarray(pred, float)
    ok = np.isfinite(a) & np.isfinite(p)
    a, p = a[ok], p[ok]
    err = a - p
    ss = ((a - a.mean()) ** 2).sum()
    return {
        "n": int(ok.sum()),
        "r2": round(float(1 - (err ** 2).sum() / ss) * 100, 2),
        "rmse_t": round(float(np.sqrt((err ** 2).mean()))),
        "mae_t": round(float(np.abs(err).mean())),
        # share of total production missed, summed over district-seasons
        "wape_pct": round(float(np.abs(err).sum() / a.sum() * 100), 2),
        "log_rmse": round(float(np.sqrt(np.mean(np.log(a / p) ** 2))), 4),
    }


def national_errors(df, pred_col):
    """Season x year totals: percentage error of the predicted national production."""
    g = df.dropna(subset=["production_mt", pred_col]).groupby(["season", "year"])
    tot = g[["production_mt", pred_col]].sum()
    pct = (tot[pred_col] / tot["production_mt"] - 1) * 100
    return [{"season": s, "year": int(y), "actual_t": round(float(tot.loc[(s, y), "production_mt"])),
             "pred_t": round(float(tot.loc[(s, y), pred_col])), "error_pct": round(float(v), 2)}
            for (s, y), v in pct.items()]


def log_residuals_by_season(df, pred_col):
    d = df.dropna(subset=["production_mt", pred_col])
    d = d[(d["production_mt"] > 0) & (d[pred_col] > 0)]
    r = np.log(d["production_mt"] / d[pred_col])
    return r.groupby(d["season"]).apply(list).to_dict()


def evaluate(train, test, heldout, test_pred):
    """Score production on the held-out test years and gather out-of-fold log errors.

    train/test: feature frames (with area_ha, production_mt). heldout: out-of-fold yield
    predictions for CV and test years (district, season, year, pred). test_pred: yield
    predictions for `test`, in its row order.
    """
    full = pd.concat([train, test])
    t = test[KEYS + ["area_ha", "production_mt", "yield_mtha"]].copy()
    t["pred_yield"] = np.asarray(test_pred)
    t["pred_area"], _ = area_forecast(t, full)
    t["pred_production"] = t["pred_area"] * t["pred_yield"]
    prev = full.set_index(KEYS)
    t["last_production"] = [prev["production_mt"].get((d, s, y - 1), np.nan) for d, s, y in zip(t["district"], t["season"], t["year"])]
    # the site's earlier rule: median area of the last 3 observed years
    med = []
    for d, s, y in zip(t["district"], t["season"], t["year"]):
        vals = [prev["area_ha"].get((d, s, y - k), np.nan) for k in (1, 2, 3)]
        vals = [v for v in vals if np.isfinite(v)]
        med.append(np.median(vals) if vals else np.nan)
    t["median3_production"] = np.array(med) * t["pred_yield"]
    ok = t[["pred_production", "last_production", "median3_production"]].notna().all(axis=1)
    s = t[ok]
    comparison = [
        {"name": "CropPred (last year's area x CropPred yield)", **production_scores(s["production_mt"], s["pred_production"])},
        {"name": "Last year's production", **production_scores(s["production_mt"], s["last_production"])},
        {"name": "3-year median area x CropPred yield", **production_scores(s["production_mt"], s["median3_production"])},
    ]
    from src.model.train_model import block_bootstrap_gain  # local import: train_model imports this module
    gain_vs_last = block_bootstrap_gain(s, s["production_mt"] - s["pred_production"],
                                        s["production_mt"] - s["last_production"], kind="wape")
    area = production_scores(s["area_ha"], s["pred_area"])
    by_season = {k: production_scores(g["production_mt"], g["pred_production"])["wape_pct"] for k, g in s.groupby("season")}

    # out-of-fold production errors (CV years + test years) for intervals
    h = heldout.merge(full[KEYS + ["area_ha", "production_mt"]], on=KEYS, how="left")
    h["pred_area"], _ = area_forecast(h, full)
    h["pred_production"] = h["pred_area"] * h["pred"]
    metrics = {
        "method": "Production = last observed area x CropPred yield",
        "test_years": [int(test["year"].min()), int(test["year"].max())],
        "baselines": comparison,
        "test": comparison[0],
        "test_gain_vs_last_production": gain_vs_last,
        "area_test": {k: area[k] for k in ("n", "r2", "wape_pct", "log_rmse")},
        "test_wape_by_season": by_season,
        "national_test": national_errors(s, "pred_production"),
    }
    return metrics, log_residuals_by_season(h, "pred_production")
