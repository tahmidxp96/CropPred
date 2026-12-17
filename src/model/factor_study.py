"""Out-of-sample tests of the candidate drivers of rice area and yield.

Every factor is something a forecaster would know before the season is planted, and is
judged the same way as the yield model: rolling-origin cross-validation (each year
2016-2021 predicted from earlier years only) decides what is kept, and the held-out
years 2022-2025 are reported for every candidate. A factor is kept only if it lowers
the CV error by at least 1% (MIN_GAIN; smaller gains are within the noise of six
folds); the test years are shown so a lucky or unlucky selection is visible.

Targets (district x season, districts with at least 500 ha, as in the yield model):
* area:  log(area_t / area_t-1). Prediction 0 = last year's area.
* yield: log(yield_t / yield_t-1), on top of a season intercept and last year's change
  (the "bounce-back" base the yield model uses).

Candidate blocks (built from data/raw; prices from the BBS yearbook price tables, see
src/fetch/fetch_bbs_factors.py):
* lags         last year's change, and last year's level vs the 3 years before
* prices       log change of the own paddy price at the last harvest before planting
               (Aus: Aman paddy of the previous winter; Aman: Boro paddy harvested in
               May of the same year; Boro: Boro paddy) and of the competing crop
               (Aus: jute; Boro: mean of wheat, maize, potato, mustard)
* covid        planting decisions in 2020 (Aus, Aman 2020; Boro harvest 2021)
* variety      last year's HYV (Aus, Aman) / hybrid (Boro) share of area and its change
* competition  Boro only: last year's change in the district's wheat + maize + potato +
               tobacco + mustard area, and their share of rabi land
* area_change  (yield only) last year's area change

Each block enters a ridge regression with its own coefficient per season. Same-year
correlations, which a forecast cannot use but which say what moves together, are also
reported (competing crops vs Boro area; variety share vs yield).

Reads  data/raw/bbs_crop_yield.csv, data/raw/bbs_district_factors.csv,
       data/raw/bbs_national_prices.csv
Writes public/data/factor_tests.json

Usage: python -m src.model.factor_study
"""
import json
import os

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge

from src.fetch.fetch_bbs_factors import price_changes
from src.process.build_features import MIN_AREA_HA

LABELS = "data/raw/bbs_crop_yield.csv"
FACTORS = "data/raw/bbs_district_factors.csv"
PRICES = "data/raw/bbs_national_prices.csv"
OUT = "public/data/factor_tests.json"

SEASONS = ["Aus", "Aman", "Boro"]
CV_YEARS = range(2016, 2022)
TEST_YEARS = range(2022, 2026)
FIRST_YEAR = 2011
ALPHA = 10.0
MIN_GAIN = 0.01  # a factor is kept only if it lowers the CV error by at least 1%
RABI_CROPS = ["wheat", "maize", "potato", "tobacco", "mustard"]
MODERN = {"Aus": "aus_hyv", "Aman": "aman_hyv", "Boro": "boro_hybrid"}

AREA_BLOCKS = {
    "lags": ["lag_dA", "revert"],
    "prices": ["p_own", "p_comp"],
    "covid": ["covid"],
    "variety": ["d_mod_share_lag", "mod_share1"],
    "competition": ["comp_dA_lag", "comp_share1"],
}
YIELD_BLOCKS = {
    "prices": ["p_own", "p_comp"],
    "covid": ["covid"],
    "variety": ["d_mod_share_lag", "mod_share1"],
    "competition": ["comp_dA_lag", "comp_share1"],
    "area_change": ["lag_dA"],
}
BLOCK_NAMES = {
    "lags": "Last year's change and distance from the 3-year average",
    "prices": "Last harvest's paddy price change and competing-crop price change",
    "covid": "2020 (COVID) planting season",
    "variety": "Last year's HYV/hybrid share and its change",
    "competition": "Last year's change in wheat, maize, potato, tobacco and mustard area (Boro)",
    "area_change": "Last year's area change",
}


# ---------------------------------------------------------------- features

def build_panel(labels, factors, prices):
    df = labels[["district", "season", "year", "area_ha", "production_mt", "yield_mtha"]].copy()
    df["crop_year"] = df["year"] - (df["season"] == "Boro").astype(int)
    area = df.set_index(["district", "season", "year"])["area_ha"].to_dict()
    yld = df.set_index(["district", "season", "year"])["yield_mtha"].to_dict()
    get = lambda m, d, s, y: m.get((d, s, y), np.nan)  # noqa: E731
    for k in (1, 2, 3, 4):
        df[f"A{k}"] = [get(area, d, s, y - k) for d, s, y in zip(df["district"], df["season"], df["year"])]
    for k in (1, 2):
        df[f"Y{k}"] = [get(yld, d, s, y - k) for d, s, y in zip(df["district"], df["season"], df["year"])]
    df["dA"] = np.log(df["area_ha"] / df["A1"])
    df["lag_dA"] = np.log(df["A1"] / df["A2"])
    df["revert"] = np.log(df["A1"]) - np.log(df[["A2", "A3", "A4"]].mean(axis=1))
    df["dY"] = np.log(df["yield_mtha"] / df["Y1"])
    df["lag_dY"] = np.log(df["Y1"] / df["Y2"])

    # prices: change at the last harvest before planting (crop year of the season - 1)
    ch = price_changes(prices).pivot(index="crop_year", columns="crop", values="dlog_price")
    p = lambda c, y: ch[c].get(y, np.nan) if c in ch else np.nan  # noqa: E731
    own, comp = [], []
    for s, cy in zip(df["season"], df["crop_year"]):
        if s == "Aus":
            own.append(p("aman_paddy", cy - 1))
            comp.append(p("jute", cy - 1))
        elif s == "Aman":
            # the Boro harvest (May of the planting year) is the latest known at planting
            own.append(p("boro_paddy", cy - 1))
            comp.append(np.nan)
        else:
            own.append(p("boro_paddy", cy - 1))
            vals = [p(c, cy - 1) for c in ("wheat", "maize", "potato", "mustard")]
            vals = [v for v in vals if np.isfinite(v)]
            comp.append(np.mean(vals) if vals else np.nan)
    df["p_own"], df["p_comp"] = own, comp
    df["covid"] = (((df["season"] != "Boro") & (df["year"] == 2020))
                   | ((df["season"] == "Boro") & (df["year"] == 2021))).astype(float)

    # variety share of area, by crop year
    fa = factors.set_index(["crop", "district", "crop_year"])["area_ha"].to_dict()
    tot = df.set_index(["season", "district", "crop_year"])["area_ha"].to_dict()

    def share(s, d, cy):
        t = tot.get((s, d, cy), np.nan)
        v = fa.get((MODERN[s], d, cy), np.nan)
        return min(v / t, 1.0) if t and t > 0 and np.isfinite(v) else np.nan

    for k, col in ((0, "mod_share_now"), (1, "mod_share1"), (2, "mod_share2")):
        df[col] = [share(s, d, cy - k) for s, d, cy in zip(df["season"], df["district"], df["crop_year"])]
    df["d_mod_share_lag"] = df["mod_share1"] - df["mod_share2"]
    df["d_mod_share_now"] = df["mod_share_now"] - df["mod_share1"]

    # competing rabi crops (same crop year as Boro), change over crops reported both years
    def comp_change(d, cy, crops=RABI_CROPS):
        a0 = a1 = 0.0
        for c in crops:
            x, y = fa.get((c, d, cy), np.nan), fa.get((c, d, cy - 1), np.nan)
            if np.isfinite(x) and np.isfinite(y):
                a0, a1 = a0 + x, a1 + y
        return np.log(a0 / a1) if a0 > 0 and a1 > 0 else np.nan

    def comp_level(d, cy):
        v = [fa.get((c, d, cy), np.nan) for c in RABI_CROPS]
        v = [x for x in v if np.isfinite(x)]
        return sum(v) if v else np.nan

    boro = df["season"] == "Boro"
    for col in ("comp_dA_now", "comp_dA_lag", "comp_share1"):
        df[col] = np.nan
    bd, bc = df.loc[boro, "district"], df.loc[boro, "crop_year"]
    df.loc[boro, "comp_dA_now"] = [comp_change(d, cy) for d, cy in zip(bd, bc)]
    df.loc[boro, "comp_dA_lag"] = [comp_change(d, cy - 1) for d, cy in zip(bd, bc)]
    lvl = np.array([comp_level(d, cy - 1) for d, cy in zip(bd, bc)])
    df.loc[boro, "comp_share1"] = lvl / (lvl + df.loc[boro, "A1"].to_numpy())
    for c in RABI_CROPS:
        df.loc[boro, f"{c}_dA_now"] = [comp_change(d, cy, [c]) for d, cy in zip(bd, bc)]
    return df


# ---------------------------------------------------------------- models

def _design(d, cols, stats, base_cols=()):
    X = {}
    for s in SEASONS:
        m = (d["season"] == s).to_numpy(float)
        X[f"i_{s}"] = m
        for c in list(base_cols) + list(cols):
            mu, sd = stats[c]
            X[f"{s}:{c}"] = m * ((d[c] - mu) / sd).fillna(0).to_numpy()
    return pd.DataFrame(X, index=d.index)


def _predict(train, target, cols, y, base_cols=(), intercept=True):
    if not intercept and not cols:
        return np.zeros(len(target))
    allc = list(base_cols) + list(cols)
    stats = {c: (train[c].mean(), train[c].std() if train[c].std() > 0 else 1.0) for c in allc}
    stats = {c: (0.0 if np.isnan(m) else m, 1.0 if np.isnan(s) else s) for c, (m, s) in stats.items()}
    model = Ridge(alpha=ALPHA).fit(_design(train, cols, stats, base_cols), train[y].clip(-1, 1))
    return model.predict(_design(target, cols, stats, base_cols))


def _run(df, years, cols, y, base_cols=(), intercept=True):
    parts = []
    for yr in years:
        tr, te = df[df["year"] < yr], df[df["year"] == yr]
        if te.empty:
            continue
        parts.append(te.assign(pred=_predict(tr, te, cols, y, base_cols, intercept)))
    return pd.concat(parts)


def area_score(o):
    pa = o["A1"] * np.exp(o["pred"])
    return {"log_rmse": round(float(np.sqrt(((o["dA"] - o["pred"]) ** 2).mean())), 4),
            "area_wape_pct": round(float((o["area_ha"] - pa).abs().sum() / o["area_ha"].sum() * 100), 2)}


def yield_score(o):
    py = o["Y1"] * np.exp(o["pred"])
    return {"rmse_tha": round(float(np.sqrt(((o["yield_mtha"] - py) ** 2).mean())), 4)}


def forward_select(df, blocks, y, score, key, base_cols=(), intercept=True, start=None):
    """Add blocks one at a time while the CV error falls by MIN_GAIN; `start` is the CV
    error to beat (default: the base model with no blocks)."""
    chosen, cols = [], []
    best = start if start is not None else score(_run(df, CV_YEARS, cols, y, base_cols, intercept))[key]
    remaining = list(blocks)
    while remaining:
        trial = {b: score(_run(df, CV_YEARS, cols + blocks[b], y, base_cols, intercept))[key] for b in remaining}
        b = min(trial, key=trial.get)
        if trial[b] > best * (1 - MIN_GAIN):
            break
        chosen.append(b)
        cols += blocks[b]
        best = trial[b]
        remaining.remove(b)
    return chosen


def study(df):
    df = df[df["year"] >= FIRST_YEAR]
    # Area: select on last year's area only, so a district whose area collapsed this
    # year stays in (filtering on this year's area would drop the largest falls).
    area_df = df[df["A1"].notna() & (df["A1"] >= MIN_AREA_HA) & (df["area_ha"] > 0)]
    # Yield: this year's area must be large enough for a reliable crop-cut yield.
    yield_df = df[(df["area_ha"] >= MIN_AREA_HA) & df["Y1"].notna() & df["Y2"].notna()]

    area_rows = [{"factor": "Last year's area (no factors)", "block": "persistence",
                  "cv": area_score(_run(area_df, CV_YEARS, [], "dA", intercept=False)),
                  "test": area_score(_run(area_df, TEST_YEARS, [], "dA", intercept=False))},
                 {"factor": "Last year's area + season average change", "block": "drift",
                  "cv": area_score(_run(area_df, CV_YEARS, [], "dA")),
                  "test": area_score(_run(area_df, TEST_YEARS, [], "dA"))}]
    for b, cols in AREA_BLOCKS.items():
        area_rows.append({"factor": BLOCK_NAMES[b], "block": b,
                          "cv": area_score(_run(area_df, CV_YEARS, cols, "dA")),
                          "test": area_score(_run(area_df, TEST_YEARS, cols, "dA"))})
    base_cv = area_rows[0]["cv"]["log_rmse"]
    for r in area_rows:
        r["kept"] = r["block"] == "persistence" or r["cv"]["log_rmse"] <= base_cv * (1 - MIN_GAIN)
    area_sel = forward_select(area_df, AREA_BLOCKS, "dA", area_score, "log_rmse", start=base_cv)

    yd = yield_df
    yield_rows = [{"factor": "Last year's yield (no factors)", "block": "persistence",
                   "cv": yield_score(_run(yd, CV_YEARS, [], "dY", intercept=False)),
                   "test": yield_score(_run(yd, TEST_YEARS, [], "dY", intercept=False))},
                  {"factor": "Bounce-back base: season average gain + share of last year's change",
                   "block": "reverting",
                   "cv": yield_score(_run(yd, CV_YEARS, ["lag_dY"], "dY")),
                   "test": yield_score(_run(yd, TEST_YEARS, ["lag_dY"], "dY"))}]
    for b, cols in YIELD_BLOCKS.items():
        yield_rows.append({"factor": BLOCK_NAMES[b] + " (on the bounce-back base)", "block": b,
                           "cv": yield_score(_run(yd, CV_YEARS, cols, "dY", base_cols=["lag_dY"])),
                           "test": yield_score(_run(yd, TEST_YEARS, cols, "dY", base_cols=["lag_dY"]))})
    base_cv = yield_rows[1]["cv"]["rmse_tha"]
    for r in yield_rows:
        r["kept"] = r["block"] == "reverting" or (r["block"] != "persistence" and r["cv"]["rmse_tha"] <= base_cv * (1 - MIN_GAIN))
    yield_sel = forward_select(yd, YIELD_BLOCKS, "dY", yield_score, "rmse_tha", base_cols=["lag_dY"])

    # same-year (explanatory) correlations
    b = area_df[area_df["season"] == "Boro"]
    comp_corr = {}
    for c in ["comp_dA_now"] + [f"{x}_dA_now" for x in RABI_CROPS]:
        g = b[["dA", c]].dropna()
        comp_corr[c.replace("_dA_now", "").replace("comp", "all rabi crops")] = {
            "n": int(len(g)), "r": round(float(g.corr().iloc[0, 1]), 3) if len(g) > 10 else None}
    var_corr = {}
    for s in SEASONS:
        g = yd[yd["season"] == s][["dY", "d_mod_share_now"]].dropna()
        var_corr[s] = {"n": int(len(g)), "r": round(float(g.corr().iloc[0, 1]), 3)}
    return {
        "source": "src/model/factor_study.py",
        "cv_years": [CV_YEARS[0], CV_YEARS[-1]],
        "min_cv_gain_pct": MIN_GAIN * 100,
        "test_years": [TEST_YEARS[0], TEST_YEARS[-1]],
        "area": {"rows": area_rows, "forward_selection": area_sel},
        "yield": {"rows": yield_rows, "forward_selection": yield_sel},
        "same_year": {
            "boro_area_vs_rabi_crop_area": comp_corr,
            "yield_change_vs_modern_variety_share_change": var_corr,
        },
    }


def national_rabi(labels, factors):
    boro = labels[labels["season"] == "Boro"].groupby("year")["area_ha"].sum()
    boro.index = boro.index - 1  # crop year
    full = labels[labels["season"] == "Boro"].groupby("year")["district"].nunique()
    full.index = full.index - 1
    rabi = factors[factors["crop"].isin(RABI_CROPS)].pivot_table(index="crop_year", columns="crop",
                                                                   values="area_ha", aggfunc="sum")
    t = pd.concat([boro.rename("boro"), rabi], axis=1)
    t = t[full.reindex(t.index).fillna(0) >= 60]
    return [{"crop_year": int(y), **{k: (None if pd.isna(v) else round(float(v))) for k, v in row.items()}}
            for y, row in t.iterrows()]


def main():
    labels = pd.read_csv(LABELS)
    factors = pd.read_csv(FACTORS)
    prices = pd.read_csv(PRICES)
    result = study(build_panel(labels, factors, prices))
    result["national_rabi_area_ha"] = national_rabi(labels, factors)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(result, f, indent=2)
        f.write("\n")
    for target, key in (("area", "log_rmse"), ("yield", "rmse_tha")):
        print(f"{target}: CV / test {key}")
        for r in result[target]["rows"]:
            print(f"  {'KEPT ' if r['kept'] else '     '}{r['factor'][:70]:<70} {r['cv'][key]:.4f} / {r['test'][key]:.4f}")
        print(f"  forward selection on CV: {result[target]['forward_selection'] or 'nothing'}")
    print("same-year:", json.dumps(result["same_year"]))
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    main()
