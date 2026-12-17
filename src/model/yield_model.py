"""Baseline + weather-anomaly yield model.

yield(district, season, year) = base(district, season, year) + weight * weather_effect

* base, one of the kinds below (picked by rolling cross-validation in train_model.py;
  the candidate set matches the manuscript's, paper/scripts/revision_analysis.py, plus
  "reverting" and "smoothed"):
  - "trend": a straight line per district and season, fitted by least squares. Unlike a
    tree model it keeps rising (or falling) past the last training year.
  - "persistence": the district-season's most recent observed yield (at most 3 years
    back), plus the trend slope for every year beyond the first. One year ahead this is
    last year's yield; further ahead it drifts with the district's trend. Falls back to
    the trend line when there is no recent observation.
  - "reverting": persistence plus the season's average yearly gain, minus a share of
    last year's change. Yields bounce back after a bad year (and give back part of a
    jump), so the base is last + mu_season + rho_season * (last - year before), with
    mu and rho fitted by least squares on the training years for each season (rho comes
    out negative).
    Tested with the other candidate factors in src/model/factor_study.py.
  - "persistence_drift": the most recent observed yield plus the season's mean annual
    change (over all districts, training years) per year since that observation. The
    random walk with drift, the bar the manuscript recommends.
  - "persistence_slope": the most recent observed yield plus the district-season trend
    slope per year since that observation.
  - "blend_A": A x persistence_drift + (1 - A) x trend, for A in 0.25, 0.5, 0.75.
  - "smoothed": exponential smoothing with drift (a local-level filter). Official
    yields are a slowly moving level seen through crop-cut sampling noise, and the
    best forecast for that is a smoothed level, not the last value:
        forecast = level + drift,  level <- forecast + K * (observed - forecast)
    with one gain K per season chosen on the training years by one-step-ahead error
    (K = 1 is persistence with drift).
* weather_effect: an XGBoost model of the residual from the base, after removing each
  season's mean training residual (so it cannot learn the drift as "weather"), using each season's
  weather as an anomaly from that district's own climatology, so it can only learn
  "this season was hotter/wetter than usual" and not who the district is.
* weight: how much of the weather effect to trust, picked by rolling cross-validation
  (0 means the weather adds nothing over the trend).
"""
import numpy as np
import pandas as pd
from xgboost import XGBRegressor

from src.features import SEASONS

# Weather features used by the anomaly model. The raw value minus the district-season
# climatology is what the model sees.
ANOMALY_FEATURES = [
    "season_temp_c", "season_rain_mm", "season_rh_pct", "season_solar_irradiance",
    "season_gdd", "season_dtr", "season_soil_wetness", "season_soil_wetness_root",
    "season_specific_humidity", "season_et", "season_pet",
]
# Threshold indices are already "excess over normal", so they are used as they are.
RAW_FEATURES = ["flood_index", "drought_index"]

XGB_PARAMS = dict(
    n_estimators=300,
    learning_rate=0.03,
    max_depth=3,
    min_child_weight=5,
    subsample=0.8,
    colsample_bytree=0.8,
    reg_lambda=5.0,
    random_state=42,
    n_jobs=1,
)

KEYS = ["district", "season"]


def model_feature_names():
    return [f"{c}_anom" for c in ANOMALY_FEATURES] + RAW_FEATURES + [f"season_{s}" for s in SEASONS]


BLEND_ALPHAS = (0.25, 0.5, 0.75)
BASES = ("trend", "persistence", "persistence_drift", "persistence_slope",
         *(f"blend_{a}" for a in BLEND_ALPHAS), "reverting", "smoothed")
PERSISTENCE_LOOKBACK = 3  # years
SMOOTHING_GAINS = (0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0)


class TrendAnomalyModel:
    def __init__(self, weather_weight=1.0, xgb_params=None, base="trend"):
        if base not in BASES:
            raise ValueError(f"base must be one of {BASES}")
        self.weather_weight = weather_weight
        self.xgb_params = dict(XGB_PARAMS, **(xgb_params or {}))
        self.base = base

    # ------------------------------------------------------------ fitting
    def fit(self, df):
        """df: one row per (district, season, year) with yield_mtha and seasonal weather."""
        self.fit_trend(df)
        self.climatology_ = df.groupby(KEYS)[ANOMALY_FEATURES].mean()
        base = self.predict_base(df)
        ok = ~np.isnan(base)
        residual = pd.Series(df["yield_mtha"].to_numpy()[ok] - base[ok], index=df.index[ok])
        seasons = df.loc[ok, "season"]
        residual = residual - residual.groupby(seasons).transform("mean")
        self.regressor_ = XGBRegressor(**self.xgb_params)
        self.regressor_.fit(self._design(df[ok]), residual.to_numpy())
        return self

    def fit_trend(self, df):
        """Fit only the trend lines (needs district, season, year, yield_mtha)."""
        self.trend_ = self._fit_trend(df)
        self.season_trend_ = self._fit_season_trend(df)
        self.last_year_ = int(df["year"].max())
        self.history_ = df.set_index(["district", "season", "year"])["yield_mtha"].to_dict()
        self.reversion_ = self._fit_reversion(df)
        self.drift_ = self._fit_drift(df)
        self.gain_ = self._fit_gain(df) if self.base == "smoothed" else {}
        return self

    @staticmethod
    def _fit_drift(df):
        """Season mean annual change in yield over all districts (per year of gap)."""
        g = df.sort_values(["district", "season", "year"])
        dy = g.groupby(KEYS)["yield_mtha"].diff() / g.groupby(KEYS)["year"].diff()
        return {s: float(v) for s, v in dy.groupby(g["season"]).mean().dropna().items()}

    def _smooth(self, obs_years, d, s, y, gain):
        """Smoothed level of district-season (d, s) from observations before year y,
        returned as (forecast for y, year of last observation) or None."""
        yrs = obs_years.get((d, s), [])
        yrs = [yy for yy in yrs if yy < y]
        if not yrs:
            return None
        obs, mu = self._obs_, self.drift_.get(s, 0.0)
        level, prev = obs[(d, s, yrs[0])], yrs[0]
        for yy in yrs[1:]:
            fc = level + mu * (yy - prev)
            level, prev = fc + gain * (obs[(d, s, yy)] - fc), yy
        return level + mu * (y - prev), prev

    def _fit_gain(self, df):
        """Per-season smoothing gain K with the lowest one-step-ahead squared error on the
        training years (each step only uses earlier years; drift from the training years)."""
        self._index_obs(self.history_)
        out = {}
        rows = df[["district", "season", "year", "yield_mtha"]].itertuples(index=False)
        rows = [r for r in rows if (r.district, r.season, r.year - 1) in self._obs_]
        for s in df["season"].unique():
            r_s = [r for r in rows if r.season == s]
            if not r_s:
                continue
            err = {}
            for k in SMOOTHING_GAINS:
                e = [r.yield_mtha - self._smooth(self._years_, r.district, s, r.year, k)[0] for r in r_s]
                err[k] = float(np.mean(np.square(e)))
            out[s] = min(err, key=lambda k: (round(err[k], 8), -k))
        return out

    def _index_obs(self, obs):
        self._obs_ = obs
        years = {}
        for (d, s, y) in obs:
            years.setdefault((d, s), []).append(y)
        self._years_ = {k: sorted(v) for k, v in years.items()}

    @staticmethod
    def _fit_reversion(df):
        """Per-season (mu, rho) in y_t - y_t-1 = mu + rho * (y_t-1 - y_t-2), least squares."""
        obs = df.set_index(["district", "season", "year"])["yield_mtha"].to_dict()
        rows = {}
        for (d, s, y), v in obs.items():
            p1, p2 = obs.get((d, s, y - 1)), obs.get((d, s, y - 2))
            if p1 is not None and p2 is not None:
                rows.setdefault(s, []).append((v - p1, p1 - p2))
        out = {}
        for s, r in rows.items():
            dy, lag = np.array(r).T
            if len(r) >= 10 and lag.std() > 0:
                rho, mu = np.polyfit(lag, dy, 1)
                out[s] = (float(mu), float(np.clip(rho, -1.0, 0.5)))
        return out

    @staticmethod
    def _fit_trend(df):
        rows = {}
        for key, g in df.groupby(KEYS):
            x, y = g["year"].to_numpy(float), g["yield_mtha"].to_numpy(float)
            if len(g) >= 3 and np.ptp(x) > 0:
                slope, intercept = np.polyfit(x, y, 1)
            else:
                slope, intercept = 0.0, float(y.mean())
            rows[key] = (slope, intercept)
        return rows

    @staticmethod
    def _fit_season_trend(df):
        # Fallback for a district-season the model never saw: the season-wide line.
        out = {}
        for season, g in df.groupby("season"):
            slope, intercept = np.polyfit(g["year"].to_numpy(float), g["yield_mtha"].to_numpy(float), 1)
            out[season] = (slope, intercept)
        return out

    # ------------------------------------------------------------ prediction
    def predict_trend(self, df):
        out = np.empty(len(df))
        for i, (d, s, y) in enumerate(zip(df["district"], df["season"], df["year"])):
            slope, intercept = self.trend_.get((d, s), self.season_trend_.get(s, (0.0, np.nan)))
            out[i] = intercept + slope * y
        return out

    def predict_base(self, df, history=None):
        """Base prediction. `history` (a frame with district, season, year, yield_mtha)
        adds observed yields not seen in fitting, e.g. earlier held-out years; for a row
        of year y only observations from years before y are used."""
        trend = self.predict_trend(df)
        if self.base == "trend":
            return trend
        obs = dict(self.history_)
        if history is not None:
            obs.update(history.set_index(["district", "season", "year"])["yield_mtha"].to_dict())
        if self.base == "smoothed":
            self._index_obs(obs)
            years = self._years_
        out = np.empty(len(df))
        for i, (d, s, y) in enumerate(zip(df["district"], df["season"], df["year"])):
            slope = self.trend_.get((d, s), self.season_trend_.get(s, (0.0, np.nan)))[0]
            prev = next(((y - k, obs[(d, s, y - k)]) for k in range(1, PERSISTENCE_LOOKBACK + 1)
                         if (d, s, y - k) in obs), None)
            if prev is None:
                # nothing recent: the most recent observation drifted, else the trend line
                older = [yr for (dd, ss, yr) in obs if dd == d and ss == s and yr < y]
                if older:
                    last = max(older)
                    out[i] = obs[(d, s, last)] + slope * (y - last - 1)
                else:
                    out[i] = trend[i]
            else:
                last, value = prev
                gap = y - last
                drift = self.drift_.get(s, 0.0)
                if self.base == "persistence_drift":
                    out[i] = value + drift * gap
                elif self.base == "persistence_slope":
                    out[i] = value + slope * gap
                elif self.base.startswith("blend_"):
                    a = float(self.base.split("_")[1])
                    out[i] = a * (value + drift * gap) + (1 - a) * trend[i]
                elif self.base == "smoothed":
                    out[i] = self._smooth(years, d, s, y, self.gain_.get(s, 1.0))[0]
                else:
                    out[i] = value + slope * (gap - 1)
                    if self.base == "reverting" and (d, s, last - 1) in obs and s in self.reversion_:
                        mu, rho = self.reversion_[s]
                        out[i] += mu + rho * (value - obs[(d, s, last - 1)])
        return out

    def predict_weather_effect(self, df):
        return self.regressor_.predict(self._design(df))

    def predict(self, df, history=None):
        return self.predict_base(df, history) + self.weather_weight * self.predict_weather_effect(df)

    def _design(self, df):
        clim = self.climatology_.reindex(pd.MultiIndex.from_frame(df[KEYS]))
        clim = clim.fillna(self.climatology_.mean())  # unseen district-season
        X = pd.DataFrame(index=df.index)
        for c in ANOMALY_FEATURES:
            X[f"{c}_anom"] = df[c].to_numpy() - clim[c].to_numpy()
        for c in RAW_FEATURES:
            X[c] = df[c].to_numpy()
        for s in SEASONS:
            X[f"season_{s}"] = (df["season"] == s).astype(float).to_numpy()
        return X[model_feature_names()]

    def feature_importances(self):
        return dict(zip(model_feature_names(), map(float, self.regressor_.feature_importances_)))
