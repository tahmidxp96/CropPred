"""Export everything the static site reads into public/data/.

* Observed years: actual yield, plus the model's prediction. Where the year was held out
  in cross-validation or testing, that held-out prediction is shown (pred_kind
  "out_of_sample"); the first years, which no fold held out, show the fitted value
  ("fitted").
* Weather years after the last fully observed year without a yield (Aus and Aman 2025;
  Boro 2025 is observed): a nowcast from that year's real
  weather ("nowcast").
* Area and production: the predicted area is the last observed area of the district-
  season (production_model.py); predicted production = predicted area x predicted
  yield, with a 10th-90th percentile band from held-out production errors.
* Later years: a scenario forecast. The trend is extended, and the weather effect is
  computed for every past weather year (analog years). The point is the median and the
  band is the 10th-90th percentile after adding the model's held-out errors ("forecast").

Reads  model/yield_model.joblib, data/processed/*.csv, data/raw/*
Writes public/data/*.json (minified)

Usage: python -m src.model.export_frontend_data
"""
import datetime
import json
import os

import joblib
import numpy as np
import pandas as pd

from src.features import SEASONAL_FEATURES, division_of
from src.model.production_model import area_forecast
from src.utils.coordinates import DISTRICT_COORDINATES
from src.utils.manifest import load_manifest

MODEL_PATH = "model/yield_model.joblib"
FEATURES = "data/processed/features.csv"
WEATHER = "data/processed/weather_seasonal.csv"
OUT = "public/data"
FORECAST_END_YEAR = 2029
INTERVAL = (10, 90)

DISPLAY_WEATHER = {
    "season_temp_c": ("temp_c", 1),
    "season_rain_mm": ("rain_mm", 1),
    "season_rh_pct": ("rh_pct", 1),
    "season_solar_mj_m2": ("solar_mj", 1),
    "flood_index": ("flood", 2),
    "drought_index": ("drought", 2),
    "season_wind_speed": ("wind_speed", 2),
    "season_earth_skin_temp": ("earth_skin_temp", 1),
    "season_et": ("et", 1),
    "season_pet": ("pet", 1),
}


def write_json(name, data):
    with open(os.path.join(OUT, name), "w") as f:
        json.dump(data, f, separators=(",", ":"), allow_nan=False)
    print(f"Exported {name}")


def r(x, nd=2):
    return None if x is None or (isinstance(x, float) and np.isnan(x)) else float(np.round(x, nd))


# ---------------------------------------------------------------- predictions

def observed_rows(features, bundle):
    model = bundle["model"]
    heldout = bundle["heldout_predictions"].set_index(["district", "season", "year"])["pred"]
    df = features.copy()
    df["trend"] = model.predict_base(df)
    df["weather_effect"] = model.weather_weight * model.predict_weather_effect(df)
    fitted = df["trend"] + df["weather_effect"]
    held = [heldout.get(k, np.nan) for k in zip(df["district"], df["season"], df["year"])]
    df["pred"] = np.where(np.isnan(held), fitted, held)
    df["pred_kind"] = np.where(np.isnan(held), "fitted", "out_of_sample")
    df["pred_low"] = np.nan
    df["pred_high"] = np.nan
    df["pred_area_ha"], _ = area_forecast(df, features)
    df["pred_production_mt"] = df["pred_area_ha"] * df["pred"]
    df["prod_low"] = np.nan
    df["prod_high"] = np.nan
    return df


def residual_quantiles(errors, horizon):
    errors = np.asarray(errors) * np.sqrt(horizon)
    return np.percentile(errors, INTERVAL)


def future_rows(features, weather, bundle):
    model = bundle["model"]
    last_obs = bundle["last_observed_year"]
    residuals = bundle["residuals_by_season"]

    prod_res = bundle["production_log_residuals_by_season"]
    last_area = features.sort_values("year").groupby(["district", "season"])[["area_ha", "year"]].last()

    rows = []
    weather_years = sorted(weather["year"].unique())
    last_weather = max(weather_years)

    # Nowcast years: real weather, no yield yet
    observed = set(zip(features["district"], features["season"], features["year"]))
    for year in range(last_obs + 1, last_weather + 1):
        w = weather[weather["year"] == year].copy()
        w = w[[k not in observed for k in zip(w["district"], w["season"], w["year"])]]
        h = year - last_obs
        w["trend"] = model.predict_base(w)
        w["weather_effect"] = model.weather_weight * model.predict_weather_effect(w)
        w["pred"] = w["trend"] + w["weather_effect"]
        lo, hi = [], []
        for season, p in zip(w["season"], w["pred"]):
            ql, qh = residual_quantiles(residuals[season], h)
            lo.append(p + ql)
            hi.append(p + qh)
        w["pred_low"], w["pred_high"], w["pred_kind"] = lo, hi, "nowcast"
        rows.append(w)

    # Scenario years: extended trend + weather effect of every past weather year
    analog = weather.copy()
    for year in range(last_weather + 1, FORECAST_END_YEAR + 1):
        h = year - last_obs
        a = analog.copy()
        a["analog_year"] = a["year"]
        a["year"] = year
        a["trend"] = model.predict_base(a)
        a["weather_effect"] = model.weather_weight * model.predict_weather_effect(a)
        a["pred"] = a["trend"] + a["weather_effect"]
        grouped = a.groupby(["district", "season"])
        out = grouped[SEASONAL_FEATURES + ["trend", "weather_effect", "pred"]].median().reset_index()
        lo, hi = [], []
        for (d, s), g in grouped:
            samples = (g["pred"].to_numpy()[:, None] + np.asarray(residuals[s])[None, :] * np.sqrt(h)).ravel()
            ql, qh = np.percentile(samples, INTERVAL)
            lo.append(ql)
            hi.append(qh)
        out["pred_low"], out["pred_high"] = lo, hi
        out["year"], out["pred_kind"] = year, "forecast"
        rows.append(out)

    fut = pd.concat(rows, ignore_index=True)
    fut["division"] = fut["district"].map(division_of)
    keys = list(zip(fut["district"], fut["season"]))
    fut["pred_area_ha"] = [last_area["area_ha"].get(k, np.nan) for k in keys]
    fut["pred_production_mt"] = fut["pred_area_ha"] * fut["pred"]
    lo, hi = [], []
    for k, season, year, p in zip(keys, fut["season"], fut["year"], fut["pred_production_mt"]):
        h = year - last_area["year"].get(k, year - 1)
        ql, qh = np.percentile(np.asarray(prod_res[season]) * np.sqrt(max(h, 1)), INTERVAL)
        lo.append(p * np.exp(ql))
        hi.append(p * np.exp(qh))
    fut["prod_low"], fut["prod_high"] = lo, hi
    fut["area_ha"] = fut["pred_area_ha"]  # shown as the area on the forecast cards
    fut["production_mt"] = np.nan
    fut["yield_mtha"] = np.nan
    return fut


def yield_records(df):
    records = []
    df = df.sort_values(["district", "season", "year"])
    for row in df.itertuples(index=False):
        row = row._asdict()
        observed = not np.isnan(row["yield_mtha"])
        rec = {
            "district": row["district"],
            "division": row["division"],
            "year": int(row["year"]),
            "season": row["season"],
            "observed": observed,
            "area_ha": r(row["area_ha"], 1),
            "production_mt": r(row["production_mt"], 0) if observed else None,
            "pred_area_ha": r(row["pred_area_ha"], 0),
            "pred_production_mt": r(row["pred_production_mt"], 0),
            "prod_low": r(row["prod_low"], 0),
            "prod_high": r(row["prod_high"], 0),
            "yield_mtha": r(row["yield_mtha"]) if observed else None,
            "pred_yield_mtha": r(row["pred"]),
            "pred_low": r(row["pred_low"]),
            "pred_high": r(row["pred_high"]),
            "pred_kind": row["pred_kind"],
            "trend_yield_mtha": r(row["trend"]),
            "weather_effect": r(row["weather_effect"], 3),
        }
        for col, (name, nd) in DISPLAY_WEATHER.items():
            rec[name] = r(row[col], nd)
        records.append(rec)
    return records


# ---------------------------------------------------------------- raw copies for the explorer

def export_raw_tables():
    raw = "data/raw"
    if os.path.exists(f"{raw}/bbs_crop_yield.csv"):
        write_json("bbs_raw.json", pd.read_csv(f"{raw}/bbs_crop_yield.csv").to_dict(orient="records"))
    if os.path.exists(f"{raw}/nasa_weather.csv"):
        write_json("nasa_raw.json", pd.read_csv(f"{raw}/nasa_weather.csv").to_dict(orient="records"))
    if os.path.exists(f"{raw}/fao_national_rice.csv"):
        fao = pd.read_csv(f"{raw}/fao_national_rice.csv")
        write_json("fao_national.json", fao[["year", "element", "value", "unit"]].to_dict(orient="records"))
    elif os.path.exists(f"{raw}/bbs_crop_yield.csv"):
        write_json("fao_national.json", bbs_national(pd.read_csv(f"{raw}/bbs_crop_yield.csv")))
    # Older district records (not model inputs), with suspect rows flagged rather than hidden.
    hist = [f"{raw}/crop_1995_2004.csv", f"{raw}/crop_2005_2014.csv"]
    if all(os.path.exists(p) for p in hist):
        write_json("historical_crop_raw.json", historical_records(pd.concat([pd.read_csv(p) for p in hist])))
    # division_agroclimatic_raw.json is kept as committed (see docs/DATA_AUDIT.md).


def bbs_national(bbs):
    """National rice area, production and yield by harvest year, summed from the BBS
    district estimates; only years where every district reports all three seasons."""
    full = bbs.groupby("year").filter(lambda g: len(g) == len(DISTRICT_COORDINATES) * 3)
    out = []
    for year, g in full.groupby("year"):
        area, prod = g["area_ha"].sum(), g["production_mt"].sum()
        out += [
            {"year": int(year), "element": "Area harvested", "value": round(float(area)), "unit": "ha"},
            {"year": int(year), "element": "Yield", "value": round(float(prod / area * 1e4)), "unit": "hg/ha"},
            {"year": int(year), "element": "Production", "value": round(float(prod)), "unit": "t"},
        ]
    return out


def historical_records(df):
    """1995-2014 district rows (acres, long tons) with yield in t/ha and a quality flag."""
    out = []
    for row in df.itertuples(index=False):
        area, prod = row[4], row[5]
        area = None if pd.isna(area) else float(area)
        prod = None if pd.isna(prod) else float(prod)
        y = None
        flag = ""
        if not area or not prod:
            flag = "missing or zero area/production"
        else:
            y = round(prod * 1.01605 / (area * 0.404686), 2)
            if not 0.8 <= y <= 7.0:
                flag = "implausible yield; likely a typo in area or production"
        out.append({
            "district": str(row[0]), "division": str(row[1]), "year": int(row[2]), "season": str(row[3]),
            "area_acres": area, "production_tons": prod, "yield_mtha": y, "quality_flag": flag,
        })
    return out


def data_sources():
    manifest = load_manifest()
    yields = "unknown"
    if os.path.exists("data/raw/bbs_crop_yield.csv"):
        src = pd.read_csv("data/raw/bbs_crop_yield.csv", usecols=lambda c: c == "source")
        if "source" in src:
            yields = "simulated" if (src["source"] == "simulated").any() else "BBS"
    fao_entry = manifest.get("fao_national_rice.csv")
    return {
        "yields": yields,
        "weather": manifest.get("nasa_weather.csv", {}).get("source", "NASA POWER"),
        "fao": fao_entry["source"] if fao_entry else "BBS national totals (sum of the district estimates, Aus + Aman + Boro, by harvest year)",
        "manifest": manifest,
    }


def main():
    os.makedirs(OUT, exist_ok=True)
    for path in (MODEL_PATH, FEATURES, WEATHER):
        if not os.path.exists(path):
            raise FileNotFoundError(f"{path} not found; run `make pipeline`")
    bundle = joblib.load(MODEL_PATH)
    features = pd.read_csv(FEATURES)
    weather = pd.read_csv(WEATHER)
    weather["division"] = weather["district"].map(division_of)

    combined = pd.concat([observed_rows(features, bundle), future_rows(features, weather, bundle)], ignore_index=True)
    write_json("yield_data.json", yield_records(combined))

    write_json("districts.json", [
        {"name": d, "lat": i["lat"], "lon": i["lon"], "division": i["division"]}
        for d, i in DISTRICT_COORDINATES.items()
    ])
    export_raw_tables()

    model = bundle["model"]
    summary_path = os.path.join(OUT, "summary.json")
    previous = {}
    if os.path.exists(summary_path):
        with open(summary_path) as f:
            previous = json.load(f)
    metrics = previous.get("model_metrics")
    if not metrics:
        raise RuntimeError("summary.json has no model_metrics; run python -m src.model.train_model first")
    summary = {
        "model_type": metrics["model"],
        "train_years": metrics["train_years"],
        "test_years": metrics["test_years"],
        "last_observed_year": bundle["last_observed_year"],
        "forecast_years": [bundle["last_observed_year"] + 1, FORECAST_END_YEAR],
        "interval": {"low_percentile": INTERVAL[0], "high_percentile": INTERVAL[1]},
        "weather_weight": model.weather_weight,
        "feature_importances": {k: round(v, 4) for k, v in model.feature_importances().items()},
        "data_sources": data_sources(),
        "run_date": datetime.date.today().isoformat(),
        "model_metrics": metrics,
        "production_metrics": metrics.get("production"),
    }
    with open(summary_path, "w") as f:
        json.dump(summary, f, indent=2)
        f.write("\n")
    print("Exported summary.json")


if __name__ == "__main__":
    main()
