"""Do flood, cyclone or remote-sensing indicators explain the year-to-year yield changes
that persistence + trend leaves unexplained?  Same out-of-sample design as the v0.4
revision analysis (paper/scripts/revision_analysis.py):

* base = the CV-selected no-weather benchmark (blend of persistence+drift and trend),
  train 2010-2021, test 2022-2025 (one step ahead), choices by rolling-origin CV 2016-2021;
* an indicator term is fitted to the base residual (season mean removed, so it cannot
  carry a level offset), on anomalies from the district-season training climatology;
* the weight w in {0, .25, .5, .75, 1} on the term is chosen by CV; the test reports
  RMSE at the chosen w and at w = 1, a season-year block bootstrap of the MSE gain,
  and a permutation test that shuffles indicators across districts within each
  test season-year.

    python -m paper.shocks.build_indicators && python -m paper.shocks.shock_analysis [--quick]

Writes paper/results/shocks/shock_numbers.json and supporting CSVs.
"""
import argparse
import json
import os

import numpy as np
import pandas as pd
from sklearn.linear_model import RidgeCV
from sklearn.preprocessing import StandardScaler
from xgboost import XGBRegressor

from paper.scripts.original_spec import XGB_PARAMS
from paper.scripts.revision_analysis import (Bases, base_pred, obs_dict, in_sample_base, cv_bases, block_bootstrap,
                                             year_clustered_t, rmse, GROUPS, WEIGHTS, KEYS, TRAIN_END, FIRST_CV, SEED)

FEATURES = "data/processed/features.csv"
SHOCKS = "data/processed/shock_indicators.csv"
SHOCKS_COMMITTED = "paper/results/shocks/shock_indicators.csv"  # used when the indicators were not rebuilt
OUT = "paper/results/shocks"

HAOR = set(GROUPS["haor"])
COASTAL = set(GROUPS["coastal"])

# indicator sets: (columns, rows where active)
SETS = {
    "haor_flash_flood": (["haor_up_rain", "haor_up_max5d", "local_preharvest_max3d", "water_frac_max"],
                         lambda df: (df["season"] == "Boro") & df["district"].isin(HAOR)),
    "inundation": (["river_up_rain", "river_up_max5d", "local_flood_max5d", "rain_max3d", "rain_days_gt50",
                    "water_frac_max", "water_frac_mean"],
                   lambda df: df["season"].isin(["Aus", "Aman"])),
    "cyclone": (["wind_max", "wind_days_strong"],
                lambda df: df["district"].isin(COASTAL)),
    "vegetation_ndvi": (["ndvi_peak", "ndvi_mean", "ndvi_late"], lambda df: pd.Series(True, index=df.index)),
}
SATELLITE_COLS = ["ndvi_peak", "ndvi_mean", "ndvi_late", "water_frac_max", "water_frac_mean"]
ALL_COLS = sorted({c for cols, _ in SETS.values() for c in cols})


class ShockTerm:
    """Residual model on indicator anomalies; inactive rows get zeros."""

    def __init__(self, set_name, kind):
        self.set_name, self.kind = set_name, kind
        if set_name == "all":
            self.parts = [(f"{n}:{c}", c, act) for n, (cols, act) in SETS.items() for c in cols]
        else:
            cols, act = SETS[set_name]
            self.parts = [(f"{set_name}:{c}", c, act) for c in cols]

    def _design(self, df):
        X = pd.DataFrame(index=df.index)
        for name, c, act in self.parts:
            clim = self.clim_[c].reindex(pd.MultiIndex.from_frame(df[KEYS])).to_numpy()
            v = df[c].to_numpy() - clim
            v = np.where(np.isfinite(v), v, 0.0)            # missing (e.g. no clear NDVI) = normal
            X[name] = np.where(act(df).to_numpy(), v, 0.0)
        return X

    def fit(self, train, resid):
        self.clim_ = train.groupby(KEYS)[ALL_COLS].mean()
        r = pd.Series(resid, index=train.index)
        target = (r - r.groupby(train["season"]).transform("mean")).to_numpy()
        X = self._design(train)
        if self.kind == "xgb":
            self.m_ = XGBRegressor(**XGB_PARAMS).fit(X, target)
        else:
            self.sc_ = StandardScaler().fit(X)
            self.m_ = RidgeCV(alphas=np.logspace(-1, 4, 30), fit_intercept=False).fit(self.sc_.transform(X), target)
        return self

    def predict_X(self, X):
        X = np.asarray(X, dtype=float)
        if self.kind == "xgb":
            return self.m_.predict(X)
        return self.m_.predict(self.sc_.transform(X))

    def predict(self, df):
        return self.predict_X(self._design(df))


def cv_term(df, base_kind, set_name, kind):
    parts = []
    for v in range(FIRST_CV, TRAIN_END + 1):
        tr, va = df[df["year"] < v], df[df["year"] == v]
        b = Bases(tr)
        bt = in_sample_base(b, tr, base_kind)
        ok = ~np.isnan(bt)
        term = ShockTerm(set_name, kind).fit(tr[ok], tr["yield_mtha"].to_numpy()[ok] - bt[ok])
        pv = base_pred(b, va, obs_dict(tr), base_kind)
        parts.append(pd.DataFrame({"y": va["yield_mtha"].to_numpy(), "base": pv, "eff": term.predict(va)}))
    o = pd.concat(parts).dropna()
    return {w: rmse(o["y"], o["base"] + w * o["eff"]) for w in WEIGHTS}


def fit_test(df, base_kind, set_name, kind):
    tr, te = df[df["year"] <= TRAIN_END], df[df["year"] > TRAIN_END].copy()
    b = Bases(tr)
    bt = in_sample_base(b, tr, base_kind)
    ok = ~np.isnan(bt)
    term = ShockTerm(set_name, kind).fit(tr[ok], tr["yield_mtha"].to_numpy()[ok] - bt[ok])
    te["base"] = base_pred(b, te, obs_dict(df), base_kind)
    te["eff"] = term.predict(te)
    return te, term


def permutation_test(te, term, n, rng):
    X = term._design(te).to_numpy()
    y = te["yield_mtha"].to_numpy()
    obs = rmse(y, te["base"] + te["eff"])
    groups = list(te.groupby(["season", "year"]).indices.values())
    null = np.empty(n)
    for i in range(n):
        Xp = X.copy()
        for g in groups:
            Xp[g] = X[rng.permutation(g)]
        null[i] = rmse(y, te["base"] + term.predict_X(Xp))
    return obs, float(null.mean()), float((null <= obs).mean())


def subgroup(te, mask):
    d = te[mask]
    if len(d) == 0:
        return None
    return {"n": int(len(d)), "rmse_base": round(rmse(d["yield_mtha"], d["base"]), 4),
            "rmse_base_plus_term_w1": round(rmse(d["yield_mtha"], d["base"] + d["eff"]), 4)}


def explanatory_check(df, base_kind):
    """Not a forecast test. One-step base residuals for 2013-2025 (base refitted each year on
    earlier years); then leave-one-year-out ridge of the residual on each indicator set.
    Reports the share of residual variance the indicators account for (R2_LOYO), i.e. an
    upper-end 'can it explain' number that is still out-of-year."""
    parts = []
    for y in range(2013, 2026):
        tr, te = df[df["year"] < y], df[df["year"] == y].copy()
        b = Bases(tr)
        te["base"] = base_pred(b, te, obs_dict(tr), base_kind)
        parts.append(te)
    r = pd.concat(parts).dropna(subset=["base"]).copy()
    r["resid"] = r["yield_mtha"] - r["base"]
    r["resid"] -= r.groupby(["season"])["resid"].transform("mean")
    res = {}
    for name in list(SETS) + ["all"]:
        st = ShockTerm(name, "ridge")
        pred = np.zeros(len(r))
        for y in sorted(r["year"].unique()):
            trm, tem = (r["year"] != y).to_numpy(), (r["year"] == y).to_numpy()
            st.fit(r[trm], r["resid"].to_numpy()[trm])
            pred[tem] = st.predict(r[tem])
        out = {"r2_loyo_all_rows": round(1 - np.mean((r["resid"] - pred) ** 2) / np.mean(r["resid"] ** 2), 4)}
        _, act = SETS.get(name, (None, lambda d: pd.Series(True, index=d.index)))
        a = act(r).to_numpy()
        out["r2_loyo_active_rows"] = round(1 - np.mean((r["resid"][a] - pred[a]) ** 2) / np.mean(r["resid"][a] ** 2), 4)
        out["n_active"] = int(a.sum())
        res[name] = out
    # simple correlations for the pre-specified hypotheses
    cor = {}
    def c(mask, col):
        d = r[mask][["resid", col]].dropna()
        return {"n": int(len(d)), "pearson_r": round(float(d.corr().iloc[0, 1]), 3)} if len(d) > 5 else None
    hb = (r["season"] == "Boro") & r["district"].isin(HAOR)
    for col in ["haor_up_rain", "haor_up_max5d", "local_preharvest_max3d", "water_frac_max", "ndvi_late"]:
        cor[f"haor_boro:{col}"] = c(hb, col)
    am = r["season"] == "Aman"
    for col in ["river_up_max5d", "local_flood_max5d", "water_frac_max", "ndvi_peak", "ndvi_late"]:
        cor[f"aman:{col}"] = c(am, col)
    co = r["district"].isin(COASTAL)
    for col in ["wind_max", "wind_days_strong"]:
        cor[f"coastal_all:{col}"] = c(co, col)
    for col in ["ndvi_peak", "ndvi_mean", "ndvi_late"]:
        cor[f"all:{col}"] = c(pd.Series(True, index=r.index), col)
    return res, cor, r


def area_check(df_full, n_boot, rng):
    """Secondary: BBS yield is production per *harvested* area, so a crop wiped out by a flood
    can leave yield unchanged and show up as lost area and production instead (Sunamganj Boro
    2017: area -71%, yield unchanged). Test the indicators on the log change of harvested area
    and of production from the previous season, against a no-change baseline (plus the
    training mean change of the season), with the same train/test split."""
    res = {}
    for target in ("area_ha", "production_mt"):
        d = df_full.sort_values(["district", "season", "year"]).copy()
        prev = d.groupby(KEYS)[target].shift(1)
        gap = d["year"] - d.groupby(KEYS)["year"].shift(1)
        d["chg"] = np.where(gap == 1, np.log(d[target]) - np.log(prev), np.nan)
        d = d.dropna(subset=["chg"])
        tr, te = d[d["year"] <= TRAIN_END].copy(), d[d["year"] > TRAIN_END].copy()
        mu = tr.groupby("season")["chg"].mean()
        tr_base, te_base = tr["season"].map(mu).to_numpy(), te["season"].map(mu).to_numpy()
        out = {"train_sd": round(float(tr["chg"].std()), 4), "test_sd": round(float(te["chg"].std()), 4),
               "test_rmse_no_change": round(rmse(te["chg"], te_base), 4)}
        for name in list(SETS) + ["all"]:
            for kind in ("ridge", "xgb"):
                st = ShockTerm(name, kind).fit(tr, tr["chg"].to_numpy() - tr_base)
                eff = st.predict(te)
                dd = (te["chg"].to_numpy() - te_base) ** 2 - (te["chg"].to_numpy() - te_base - eff) ** 2
                lo, hi, _ = block_bootstrap(te, dd, n_boot, rng)
                act = SETS[name][1](te).to_numpy() if name in SETS else np.ones(len(te), bool)
                # in-sample fit on training rows (explanatory, not a forecast)
                fit_tr = st.predict(tr)
                r2_in = 1 - np.mean((tr["chg"] - tr_base - fit_tr) ** 2) / np.mean((tr["chg"] - tr_base) ** 2)
                out[f"{name}+{kind}"] = {"test_rmse": round(rmse(te["chg"], te_base + eff), 4),
                                         "mse_gain_ci95": [round(lo, 5), round(hi, 5)],
                                         "test_rmse_active_rows_base": round(rmse(te["chg"][act], te_base[act]), 4),
                                         "test_rmse_active_rows_term": round(rmse(te["chg"][act], te_base[act] + eff[act]), 4),
                                         "train_in_sample_r2": round(float(r2_in), 3)}
        # leave-one-year-out explanatory R2 over all years (ridge)
        loyo = {}
        for name in list(SETS) + ["all"]:
            pred = np.zeros(len(d))
            base = np.zeros(len(d))
            for y in sorted(d["year"].unique()):
                m_tr, m_te = (d["year"] != y).to_numpy(), (d["year"] == y).to_numpy()
                mu_y = d[m_tr].groupby("season")["chg"].mean()
                b_tr = d[m_tr]["season"].map(mu_y).to_numpy()
                st = ShockTerm(name, "ridge").fit(d[m_tr], d["chg"].to_numpy()[m_tr] - b_tr)
                base[m_te] = d[m_te]["season"].map(mu_y).to_numpy()
                pred[m_te] = base[m_te] + st.predict(d[m_te])
            act = SETS[name][1](d).to_numpy() if name in SETS else np.ones(len(d), bool)
            y_ = d["chg"].to_numpy()
            loyo[name] = {"r2_loyo_active_rows": round(1 - np.mean((y_[act] - pred[act]) ** 2) / np.mean((y_[act] - base[act]) ** 2), 4),
                          "n_active": int(act.sum())}
        out["explanatory_loyo_ridge"] = loyo
        res[target] = out
        print(target, json.dumps(out, indent=1))
    return res


def residual_structure(r, df):
    """What the unexplained part looks like: common vs district-specific, and whether yield
    changes reverse the next year (a transitory component)."""
    r = r.sort_values(["district", "season", "year"]).copy()
    tot = r["resid"].var()
    sy = r.groupby(["season", "year"])["resid"].transform("mean")
    f = df.sort_values(["district", "season", "year"]).copy()
    g = f.groupby(KEYS)
    f["dy"] = g["yield_mtha"].diff().where(g["year"].diff() == 1)
    f["dy_prev"] = f.groupby(KEYS)["dy"].shift(1)
    f["dlogA"] = np.log(f["area_ha"]).groupby([f["district"], f["season"]]).diff().where(g["year"].diff() == 1)
    rho = float(f[["dy", "dy_prev"]].dropna().corr().iloc[0, 1])
    big = f[f["dlogA"] < -0.3]
    return {"share_resid_var_common_to_season_year": round(float(sy.var() / tot), 3),
            "lag1_autocorr_yield_changes": round(rho, 3),
            # random walk + white noise: rho = -s_n^2/(s_w^2 + 2 s_n^2); transitory share of change variance = -2 rho
            "implied_transitory_share_of_change_variance": round(-2 * rho, 3),
            "corr_yield_change_vs_log_area_change": round(float(f[["dy", "dlogA"]].dropna().corr().iloc[0, 1]), 3),
            "rows_area_drop_over_26pct": int(len(big)),
            "mean_yield_change_in_those_rows": round(float(big["dy"].mean()), 3),
            "mean_yield_change_all_rows": round(float(f["dy"].mean()), 3)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    a = ap.parse_args()
    n_boot, n_perm = (2000, 100) if a.quick else (10000, 1000)
    rng = np.random.default_rng(SEED)
    os.makedirs(OUT, exist_ok=True)

    df = pd.read_csv(FEATURES)[["district", "year", "season", "yield_mtha", "area_ha", "production_mt"]]
    shocks = pd.read_csv(SHOCKS if os.path.exists(SHOCKS) else SHOCKS_COMMITTED)
    df = df.merge(shocks, on=["district", "year", "season"], how="left")
    missing = df[ALL_COLS].isna().mean().round(3).to_dict()
    # The NDVI record changes sensor (AVHRR to 2013, VIIRS S-NPP 2014-22, VIIRS NOAA-20 2023-).
    # Sensor offsets are near-uniform across the country (+0.15 NDVI at 2014), so satellite
    # indicators are used as cross-sectional anomalies: minus the all-district mean of the
    # same season and year (known at prediction time; removes the offsets, and with them any
    # nationwide signal).
    for c in SATELLITE_COLS:
        df[c] = df[c] - df.groupby(["season", "year"])[c].transform("mean")

    cvb = cv_bases(df)
    base_kind = min(cvb, key=cvb.get)
    tr, te0 = df[df["year"] <= TRAIN_END], df[df["year"] > TRAIN_END]
    base_test = rmse(te0["yield_mtha"], base_pred(Bases(tr), te0, obs_dict(df), base_kind))
    out = {"base": base_kind, "base_cv_rmse": round(cvb[base_kind], 4), "base_test_rmse": round(base_test, 4),
           "indicator_missing_share": missing, "models": [], "permutation_w1": {}, "subgroups": {}}
    print("base", base_kind, out["base_test_rmse"])

    preds = te0[["district", "season", "year", "yield_mtha"]].copy()
    for set_name in list(SETS) + ["all"]:
        for kind in ("ridge", "xgb"):
            cvw = cv_term(df, base_kind, set_name, kind)
            w = min(WEIGHTS, key=lambda x: (round(cvw[x], 6), x))
            te, term = fit_test(df, base_kind, set_name, kind)
            y = te["yield_mtha"].to_numpy()
            d1 = (y - te["base"]) ** 2 - (y - (te["base"] + te["eff"])) ** 2
            lo, hi, p_le0 = block_bootstrap(te, d1.to_numpy(), n_boot, rng)
            name = f"{set_name}+{kind}"
            row = {"model": name, "cv_rmse_by_w": {str(k): round(v, 4) for k, v in cvw.items()}, "w_chosen": w,
                   "test_rmse_base": round(rmse(y, te["base"]), 4),
                   "test_rmse_w_chosen": round(rmse(y, te["base"] + w * te["eff"]), 4),
                   "test_rmse_w1": round(rmse(y, te["base"] + te["eff"]), 4),
                   "w1_mse_gain": round(float(d1.mean()), 5),
                   "w1_gain_ci95_seasonyear_block": [round(lo, 5), round(hi, 5)],
                   "w1_gain_boot_share_le0": round(p_le0, 3),
                   "w1_year_clustered_t": round(year_clustered_t(te, d1.to_numpy()), 2)}
            out["models"].append(row)
            o, nm, p = permutation_test(te, term, n_perm, rng)
            out["permutation_w1"][name] = {"test_rmse_w1": round(o, 4), "null_mean_rmse": round(nm, 4), "p_value": round(p, 3)}
            act = SETS[set_name][1](te) if set_name in SETS else pd.Series(True, index=te.index)
            out["subgroups"][name] = {"active_rows": subgroup(te, act.to_numpy()),
                                      "haor_boro": subgroup(te, ((te["season"] == "Boro") & te["district"].isin(HAOR)).to_numpy()),
                                      "coastal": subgroup(te, te["district"].isin(COASTAL).to_numpy())}
            preds["base"] = te["base"].to_numpy()
            preds[f"eff_{name}"] = te["eff"].to_numpy()
            print(name, row["w_chosen"], row["test_rmse_w_chosen"], row["test_rmse_w1"], out["permutation_w1"][name])

    expl, cor, r = explanatory_check(df, base_kind)
    out["explanatory_loyo"] = expl
    out["correlations_with_residual"] = cor
    print(json.dumps(expl, indent=1)); print(json.dumps(cor, indent=1))

    out["area_production_check"] = area_check(df, n_boot, rng)
    out["residual_structure"] = residual_structure(r, df)
    print(out["residual_structure"])

    # residuals in the worst test cells, with indicators, for the write-up
    preds["resid_base"] = preds["yield_mtha"] - preds["base"]
    preds.to_csv(f"{OUT}/test_predictions_shocks.csv", index=False)
    r[["district", "season", "year", "yield_mtha", "base", "resid"] + ALL_COLS].to_csv(f"{OUT}/residuals_2013_2025_with_indicators.csv", index=False)
    with open(f"{OUT}/shock_numbers.json", "w") as f:
        json.dump(out, f, indent=2, default=float)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
