"""Revision analyses (Stage 4) answering the Stage 3 review roadmap.

    python -m paper.scripts.revision_analysis            # main analyses
    python -m paper.scripts.revision_analysis --quick    # fewer permutations / draws

Uses data/processed/features.csv and data/processed/weather_seasonal.csv (run
`make features` first). Writes paper/results/revision/*.

Design
* Train 2010-2021, test 2022-2025; choices made by rolling-origin CV on 2016-2021,
  as in the main pipeline. Test-year predictions may use observed yields of earlier
  test years (one step ahead).
* No-weather bases: persistence (P), P + season drift (mean annual change of the
  season over the training years), P + district-season trend slope, the trend line,
  and a persistence/trend blend.
* Weather models are fitted to the residual of the selected base after removing its
  training mean per season, so they cannot learn a level offset (the drift found in
  the review). Inputs: weather anomalies from the district-season training
  climatology (flood index also as an anomaly; no season indicators). Variant "lag"
  adds the change in anomaly from the previous season of the same district.
* Inference: season-year block bootstrap of the loss difference (10 cells),
  year-clustered t, and a permutation test that shuffles weather across districts
  within each test season-year.
"""
import argparse
import json
import os

import numpy as np
import pandas as pd
from sklearn.linear_model import RidgeCV
from sklearn.preprocessing import StandardScaler
from xgboost import XGBRegressor

from paper.scripts.original_spec import ANOMALY_FEATURES, XGB_PARAMS

FEATURES = "data/processed/features.csv"
WEATHER = "data/processed/weather_seasonal.csv"
OUT = "paper/results/revision"
TRAIN_END, FIRST_CV = 2021, 2016
SEASONS = ("Aus", "Aman", "Boro")
WEIGHTS = (0.0, 0.25, 0.5, 0.75, 1.0)
KEYS = ["district", "season"]
LOOKBACK = 3
SEED = 20261211


def rmse(y, p):
    return float(np.sqrt(np.mean((np.asarray(y) - np.asarray(p)) ** 2)))


# ---------------------------------------------------------------- bases

class Bases:
    """No-weather predictions for target rows from observations `obs` (dict keyed by
    (district, season, year)) restricted to years before each target year, with drift
    and slopes estimated on `train` only."""

    def __init__(self, train):
        self.train = train
        g = train.sort_values(["district", "season", "year"]).copy()
        g["dy"] = g.groupby(KEYS)["yield_mtha"].diff() / g.groupby(KEYS)["year"].diff()
        self.drift = g.groupby("season")["dy"].mean().to_dict()
        self.slope, self.icpt = {}, {}
        for k, d in train.groupby(KEYS):
            if len(d) >= 3:
                b, a = np.polyfit(d["year"], d["yield_mtha"], 1)
            else:
                b, a = 0.0, d["yield_mtha"].mean()
            self.slope[k], self.icpt[k] = b, a

    def trend(self, d, s, y):
        return self.icpt.get((d, s), np.nan) + self.slope.get((d, s), 0.0) * y

    def predict(self, target, obs, kind, alpha=None, lag=1):
        out = np.empty(len(target))
        for i, (d, s, y) in enumerate(zip(target["district"], target["season"], target["year"])):
            prev = next(((y - k, obs[(d, s, y - k)]) for k in range(lag, LOOKBACK + lag)
                         if (d, s, y - k) in obs), None)
            tr = self.trend(d, s, y)
            if kind == "trend" or prev is None:
                out[i] = tr
                continue
            last, v = prev
            gap = y - last
            if kind == "persistence":          # the paper's original base
                out[i] = v + self.slope.get((d, s), 0.0) * (gap - 1)
            elif kind == "persistence_drift":   # + season mean annual change
                out[i] = v + self.drift[s] * gap
            elif kind == "persistence_slope":   # + district-season trend slope
                out[i] = v + self.slope.get((d, s), 0.0) * gap
            elif kind == "blend":
                out[i] = alpha * (v + self.drift[s] * gap) + (1 - alpha) * tr
            else:
                raise ValueError(kind)
        return out


BASE_KINDS = ["persistence", "persistence_drift", "persistence_slope", "trend"] + \
             [f"blend_{a}" for a in (0.25, 0.5, 0.75)]


def base_pred(bases, target, obs, kind, lag=1):
    if kind.startswith("blend_"):
        return bases.predict(target, obs, "blend", alpha=float(kind.split("_")[1]), lag=lag)
    return bases.predict(target, obs, kind, lag=lag)


# ---------------------------------------------------------------- weather design

def add_lagged(df, weather):
    w = weather.set_index(["district", "season", "year"])
    cols = ANOMALY_FEATURES + ["flood_index", "drought_index"]
    prev = w[cols].reindex(pd.MultiIndex.from_arrays([df["district"], df["season"], df["year"] - 1]))
    prev.columns = [f"{c}_prev" for c in cols]
    return pd.concat([df.reset_index(drop=True), prev.reset_index(drop=True)], axis=1)


class WeatherTerm:
    def __init__(self, kind="xgb", lag=False, drop_boro_drought=True):
        self.kind, self.lag, self.drop_boro_drought = kind, lag, drop_boro_drought

    def _design(self, df):
        clim = self.clim_.reindex(pd.MultiIndex.from_frame(df[KEYS])).fillna(self.clim_.mean())
        X = pd.DataFrame(index=df.index)
        cols = ANOMALY_FEATURES + ["flood_index", "drought_index"]
        for c in cols:
            X[c] = df[c].to_numpy() - clim[c].to_numpy()
            if self.lag:
                X[f"d_{c}"] = df[c].to_numpy() - df[f"{c}_prev"].to_numpy()
        if self.drop_boro_drought:
            X.loc[(df["season"] == "Boro").to_numpy(), [c for c in X.columns if "drought" in c]] = 0.0
        return X

    def fit(self, train, resid):
        cols = ANOMALY_FEATURES + ["flood_index", "drought_index"]
        self.clim_ = train.groupby(KEYS)[cols].mean()
        # remove the season mean so the term cannot carry a level offset
        r = pd.Series(resid, index=train.index)
        self.offset_ = r.groupby(train["season"]).transform("mean")
        target = (r - self.offset_).to_numpy()
        X = self._design(train)
        if self.kind == "xgb":
            self.m_ = XGBRegressor(**XGB_PARAMS).fit(X, target)
        else:
            self.sc_ = StandardScaler().fit(X)
            self.m_ = RidgeCV(alphas=np.logspace(-1, 4, 30), fit_intercept=False).fit(self.sc_.transform(X), target)
        return self

    def predict(self, df):
        X = self._design(df)
        if self.kind == "xgb":
            return self.m_.predict(X)
        return self.m_.predict(self.sc_.transform(X))


# ---------------------------------------------------------------- fitting helpers

def obs_dict(df):
    return df.set_index(["district", "season", "year"])["yield_mtha"].to_dict()


def in_sample_base(bases, train, kind):
    """One-step base for training rows (uses only earlier training years)."""
    return base_pred(bases, train, obs_dict(train), kind)


def cv_bases(df):
    """Out-of-fold RMSE of each no-weather base on 2016-2021."""
    rows = []
    for v in range(FIRST_CV, TRAIN_END + 1):
        tr, va = df[df["year"] < v], df[df["year"] == v]
        b = Bases(tr)
        for k in BASE_KINDS:
            p = base_pred(b, va, obs_dict(tr), k)
            for yy, pp in zip(va["yield_mtha"], p):
                rows.append((k, v, yy, pp))
    t = pd.DataFrame(rows, columns=["kind", "year", "y", "p"]).dropna()
    return t.groupby("kind").apply(lambda g: rmse(g["y"], g["p"]), include_groups=False).to_dict()


def cv_weather(df, base_kind, wkind, lag):
    """Out-of-fold base and weather-term predictions on 2016-2021."""
    parts = []
    for v in range(FIRST_CV, TRAIN_END + 1):
        tr, va = df[df["year"] < v], df[df["year"] == v]
        b = Bases(tr)
        bt = in_sample_base(b, tr, base_kind)
        ok = ~np.isnan(bt)
        if lag:
            ok = ok & tr[[c for c in tr.columns if c.endswith("_prev")]].notna().all(axis=1).to_numpy()
        term = WeatherTerm(wkind, lag).fit(tr[ok], tr["yield_mtha"].to_numpy()[ok] - bt[ok])
        pv = base_pred(b, va, obs_dict(tr), base_kind)
        parts.append(pd.DataFrame({"y": va["yield_mtha"].to_numpy(), "base": pv, "eff": term.predict(va)}))
    o = pd.concat(parts).dropna()
    return {w: rmse(o["y"], o["base"] + w * o["eff"]) for w in WEIGHTS}


def fit_test(df, base_kind, wkind, lag, train_end=TRAIN_END):
    tr, te = df[df["year"] <= train_end], df[df["year"] > train_end].copy()
    b = Bases(tr)
    bt = in_sample_base(b, tr, base_kind)
    ok = ~np.isnan(bt)
    if lag:
        ok = ok & tr[[c for c in tr.columns if c.endswith("_prev")]].notna().all(axis=1).to_numpy()
    term = WeatherTerm(wkind, lag).fit(tr[ok], tr["yield_mtha"].to_numpy()[ok] - bt[ok])
    te["base"] = base_pred(b, te, obs_dict(df), base_kind)
    te["eff"] = term.predict(te)
    return te, term


# ---------------------------------------------------------------- inference

def block_bootstrap(t, d, n, rng):
    cells = t.groupby(["season", "year"]).indices
    keys = list(cells)
    sums = np.array([d[cells[k]].sum() for k in keys])
    cnt = np.array([len(cells[k]) for k in keys])
    idx = rng.integers(0, len(keys), size=(n, len(keys)))
    draws = sums[idx].sum(1) / cnt[idx].sum(1)
    return float(np.percentile(draws, 2.5)), float(np.percentile(draws, 97.5)), float((draws <= 0).mean())


def year_clustered_t(t, d):
    per = pd.Series(d).groupby(t["year"].to_numpy()).mean()
    if len(per) < 2:
        return float("nan")
    return float(per.mean() / (per.std(ddof=1) / np.sqrt(len(per))))


def permutation_test(te, term, w, n, rng):
    """Shuffle the weather-anomaly design rows across districts within each test
    season-year (the model is not refitted). Tests whether matching each district to
    its own weather matters, holding the distribution of anomalies fixed."""
    X = term._design(te).to_numpy()
    obs = rmse(te["yield_mtha"], te["base"] + w * te["eff"])
    groups = list(te.groupby(["season", "year"]).indices.values())
    null = np.empty(n)
    for i in range(n):
        Xp = X.copy()
        for g in groups:
            Xp[g] = X[rng.permutation(g)]
        eff = term.m_.predict(Xp) if term.kind == "xgb" else term.m_.predict(term.sc_.transform(Xp))
        null[i] = rmse(te["yield_mtha"], te["base"] + w * eff)
    return obs, float(np.mean(null)), float((null <= obs).mean())


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    args = ap.parse_args()
    n_boot, n_perm = (2000, 100) if args.quick else (10000, 1000)
    rng = np.random.default_rng(SEED)
    os.makedirs(OUT, exist_ok=True)

    df = pd.read_csv(FEATURES)
    weather = pd.read_csv(WEATHER)
    df = add_lagged(df, weather)
    out = {}

    # 1. no-weather bases: CV and test
    cvb = cv_bases(df)
    train, test = df[df["year"] <= TRAIN_END], df[df["year"] > TRAIN_END].copy()
    b = Bases(train)
    test_b = {k: base_pred(b, test, obs_dict(df), k) for k in BASE_KINDS}
    out["drift_by_season"] = {k: round(v, 4) for k, v in b.drift.items()}
    out["bases"] = [{"base": k, "cv_rmse": round(cvb[k], 4), "test_rmse": round(rmse(test["yield_mtha"], test_b[k]), 4),
                     "test_r2": round(1 - np.mean((test["yield_mtha"] - test_b[k]) ** 2) / np.var(test["yield_mtha"]), 4)}
                    for k in BASE_KINDS]
    best_base = min(cvb, key=cvb.get)
    out["best_base_by_cv"] = best_base
    print("bases:", pd.DataFrame(out["bases"]).to_string(index=False), "\nbest by CV:", best_base)

    # 2. weather terms on the selected base (and on plain persistence for reference)
    rows, saved = [], {}
    for base_kind in dict.fromkeys([best_base, "persistence_drift"]):
        for wkind in ("xgb", "ridge"):
            for lag in (False, True):
                cvw = cv_weather(df, base_kind, wkind, lag)
                w = min(WEIGHTS, key=lambda x: (round(cvw[x], 6), x))
                te, term = fit_test(df, base_kind, wkind, lag)
                ok = te["base"].notna().to_numpy()
                y = te["yield_mtha"].to_numpy()
                d1 = (y - te["base"]) ** 2 - (y - (te["base"] + 1.0 * te["eff"])) ** 2   # full weather term
                lo, hi, p_le0 = block_bootstrap(te, d1.to_numpy(), n_boot, rng)
                name = f"{base_kind}+{wkind}{'+lag' if lag else ''}"
                rows.append({"model": name, "cv_rmse_by_w": {str(k): round(v, 4) for k, v in cvw.items()},
                             "w_chosen": w,
                             "test_rmse_base": round(rmse(y[ok], te["base"][ok]), 4),
                             "test_rmse_w_chosen": round(rmse(y[ok], (te["base"] + w * te["eff"])[ok]), 4),
                             "test_rmse_w1": round(rmse(y[ok], (te["base"] + te["eff"])[ok]), 4),
                             "w1_mse_gain": round(float(d1.mean()), 5),
                             "w1_gain_ci95_seasonyear_block": [round(lo, 5), round(hi, 5)],
                             "w1_gain_boot_share_le0": round(p_le0, 3),
                             "w1_year_clustered_t": round(year_clustered_t(te, d1.to_numpy()), 2),
                             "mean_effect": round(float(te["eff"].mean()), 4)})
                saved[name] = (te, term, w)
                print(name, rows[-1])
    out["weather_models"] = rows

    # 3. permutation test for each weather model at w = 1 (strongest use of weather)
    perms = {}
    for name, (te, term, w) in saved.items():
        o, nm, p = permutation_test(te, term, 1.0, n_perm, rng)
        perms[name] = {"test_rmse_w1": round(o, 4), "null_mean_rmse": round(nm, 4), "p_value": round(p, 3)}
        print("perm", name, perms[name])
    out["permutation_tests_w1"] = perms

    # 4. timeline / transfer: first-estimate persistence and two-year-lag persistence
    out["timeline"] = timeline_checks(df, b, test)

    # 5. district groups and season-year cells for the best base and best weather model
    # pre-specified comparison: the weather model with the lowest CV error on the CV-best base
    on_best = [r for r in rows if r["model"].startswith(best_base + "+")]
    best_w = min(on_best, key=lambda r: min(r["cv_rmse_by_w"].values()))["model"]
    out["group_comparison_model"] = best_w
    te, term, w = saved[best_w]
    te["pred_w"] = te["base"] + 1.0 * te["eff"]   # full weather term, to show where weather would act
    out["groups"] = group_breakdown(te, test_b)
    rows_out = te[["district", "season", "year", "yield_mtha"]].copy()
    for k in BASE_KINDS:
        rows_out[k] = test_b[k]
    rows_out["weather_effect"] = te["eff"].to_numpy()
    rows_out["selected_plus_weather_w_chosen"] = (te["base"] + w * te["eff"]).to_numpy()
    rows_out.to_csv(f"{OUT}/test_predictions_revision.csv", index=False)
    out["calendar_sensitivity"] = calendar_sensitivity(best_base, n_perm, rng)
    with open(f"{OUT}/revision_numbers.json", "w") as f:
        json.dump(out, f, indent=2, default=float)
    print("wrote", f"{OUT}/revision_numbers.json")


ALT_CALENDAR = {
    # Aus sown from March, harvested by July; Aman ends in November (harvest); Boro ends in April
    "Aus": [(0, 3), (0, 4), (0, 5), (0, 6), (0, 7)],
    "Aman": [(0, 7), (0, 8), (0, 9), (0, 10), (0, 11)],
    "Boro": [(-1, 12), (0, 1), (0, 2), (0, 3), (0, 4)],
}


def calendar_sensitivity(base_kind, n_perm, rng):
    """Re-run the weather test with an alternative season calendar (R-7)."""
    import src.features as F
    nasa = pd.read_csv("data/raw/nasa_weather.csv")
    nasa["district"] = nasa["district"].map(F.normalize_district_name)
    saved = F.SEASON_MONTHS
    try:
        F.SEASON_MONTHS = ALT_CALENDAR
        weather = F.seasonal_weather(nasa)
    finally:
        F.SEASON_MONTHS = saved
    base = pd.read_csv(FEATURES)[["district", "year", "season", "area_ha", "production_mt", "yield_mtha"]]
    df = base.merge(weather, on=["district", "year", "season"], how="inner")
    df = add_lagged(df, weather)
    res = {}
    for wkind in ("xgb", "ridge"):
        for lag in (False, True):
            cvw = cv_weather(df, base_kind, wkind, lag)
            w = min(WEIGHTS, key=lambda x: (round(cvw[x], 6), x))
            te, term = fit_test(df, base_kind, wkind, lag)
            y = te["yield_mtha"]
            o, nm, p = permutation_test(te, term, 1.0, n_perm, rng)
            res[f"{base_kind}+{wkind}{'+lag' if lag else ''}"] = {
                "w_chosen": w, "test_rmse_base": round(rmse(y, te["base"]), 4),
                "test_rmse_w_chosen": round(rmse(y, te["base"] + w * te["eff"]), 4),
                "test_rmse_w1": round(o, 4), "perm_null_mean_w1": round(nm, 4), "perm_p_w1": round(p, 3)}
            print("alt calendar", res)
    return res


GROUPS = {
    "haor": ["Sunamganj", "Habiganj", "Kishoreganj", "Netrokona", "Sylhet", "Moulvibazar", "Brahmanbaria"],
    "hill": ["Bandarban", "Rangamati", "Khagrachhari"],
    "coastal": ["Satkhira", "Khulna", "Bagerhat", "Pirojpur", "Jhalokathi", "Barguna", "Patuakhali", "Bhola",
                "Barishal", "Lakshmipur", "Noakhali", "Feni", "Chattogram", "Cox's Bazar", "Chandpur",
                "Shariatpur", "Gopalganj", "Narail", "Jashore"],
}


def group_of(d):
    for g, ds in GROUPS.items():
        if d in ds:
            return g
    return "other"


def group_breakdown(te, test_b):
    t = te.copy()
    t["group"] = t["district"].map(group_of)
    for k in ("persistence", "persistence_drift"):
        t[k] = test_b[k]
    t["sel_base"] = t["base"]
    res = []
    for g, d in t.groupby("group"):
        res.append({"group": g, "n": len(d), "rmse_persistence": round(rmse(d["yield_mtha"], d["persistence"]), 4),
                    "rmse_persistence_drift": round(rmse(d["yield_mtha"], d["persistence_drift"]), 4),
                    "rmse_selected_base": round(rmse(d["yield_mtha"], d["sel_base"]), 4),
                    "rmse_selected_base_plus_weather_w1": round(rmse(d["yield_mtha"], d["pred_w"]), 4)})
    cells = []
    for (s, y), d in t.groupby(["season", "year"]):
        cells.append({"season": s, "year": int(y), "n": len(d),
                      "mean_error_persistence": round(float((d["yield_mtha"] - d["persistence"]).mean()), 4),
                      "rmse_persistence": round(rmse(d["yield_mtha"], d["persistence"]), 4),
                      "rmse_persistence_drift": round(rmse(d["yield_mtha"], d["persistence_drift"]), 4),
                      "rmse_selected_base": round(rmse(d["yield_mtha"], d["sel_base"]), 4),
                      "rmse_selected_base_plus_weather_w1": round(rmse(d["yield_mtha"], d["pred_w"]), 4)})
    # worst decile of persistence errors (shock-like rows)
    t["abs_err_p"] = (t["yield_mtha"] - t["sel_base"]).abs()
    worst = t[t["abs_err_p"] >= t["abs_err_p"].quantile(0.9)]
    return {"by_group": res, "by_season_year": cells,
            "worst_decile": {"n": len(worst), "rmse_selected_base": round(rmse(worst["yield_mtha"], worst["sel_base"]), 4),
                             "rmse_selected_base_plus_weather_w1": round(rmse(worst["yield_mtha"], worst["pred_w"]), 4)}}


def timeline_checks(df, b, test):
    """Persistence-with-drift using (a) the first published estimate of last season instead of
    the revised figure, (b) the value two seasons back (a two-year reporting lag)."""
    ext = pd.read_csv("data/raw/bbs_yearbook_district_rice.csv")
    from src.features import normalize_district_name
    ext["district"] = ext["district"].map(normalize_district_name)
    ext = ext[ext["valid"] & (ext["column"] == "current")]
    ext["year"] = ext["crop_year"] + np.where(ext["season"] == "Boro", 1, 0)
    first = ext.groupby(["district", "season", "year"])["yield_tha"].first().to_dict()
    obs = obs_dict(df)
    obs_first = {k: first.get(k, v) for k, v in obs.items()}
    y = test["yield_mtha"].to_numpy()
    p_rev = base_pred(b, test, obs, "persistence_drift")
    p_first = base_pred(b, test, obs_first, "persistence_drift")
    p_lag2 = base_pred(b, test, obs, "persistence_drift", lag=2)
    tr_lag2 = base_pred(b, test, obs, "trend")
    return {"persistence_drift_revised": round(rmse(y, p_rev), 4),
            "persistence_drift_first_estimate": round(rmse(y, p_first), 4),
            "persistence_drift_two_year_lag": round(rmse(y, p_lag2), 4),
            "trend": round(rmse(y, tr_lag2), 4),
            "share_lag1_first_differs_from_revised": round(float(np.mean([obs_first[k] != obs[k] for k in obs])), 3)}


if __name__ == "__main__":
    main()
