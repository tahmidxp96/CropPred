"""Join yields with seasonal weather.

Reads  data/raw/bbs_crop_yield.csv (BBS yearbook district yields) and data/raw/nasa_weather.csv
Writes data/processed/features.csv          (observed years: yields + weather)
       data/processed/weather_seasonal.csv  (every year with weather, for forecasts)

Usage: python -m src.process.build_features
"""
import os

import pandas as pd

from src.features import division_of, normalize_district_name, seasonal_weather
from src.utils.coordinates import DISTRICT_COORDINATES

YIELDS = "data/raw/bbs_crop_yield.csv"
WEATHER = "data/raw/nasa_weather.csv"
FEATURES_OUT = "data/processed/features.csv"
# District-seasons with less rice than this are left out of the model: a few hundred
# hectares of Aus in an urban or Boro-dominated district gives a noisy yield that says
# little about weather. They stay in data/raw/bbs_crop_yield.csv.
MIN_AREA_HA = 500
WEATHER_OUT = "data/processed/weather_seasonal.csv"


def load_inputs(yields_path=YIELDS, weather_path=WEATHER):
    for path in (yields_path, weather_path):
        if not os.path.exists(path):
            raise FileNotFoundError(f"{path} not found; see README 'Running the pipeline'")
    yields = pd.read_csv(yields_path)
    nasa = pd.read_csv(weather_path)
    yields["district"] = yields["district"].map(normalize_district_name)
    nasa["district"] = nasa["district"].map(normalize_district_name)

    for name, df in (("yields", yields), ("weather", nasa)):
        unknown = sorted(set(df["district"]) - set(DISTRICT_COORDINATES))
        if unknown:
            raise ValueError(f"{name}: unknown districts {unknown}")
    if nasa.isna().any().any():
        raise ValueError("weather has missing values; refetch with src.fetch.fetch_nasa")
    return yields, nasa


def build(yields, nasa):
    weather = seasonal_weather(nasa, verbose=True)
    weather.insert(1, "division", weather["district"].map(division_of))

    keep = ["district", "year", "season", "area_ha", "production_mt", "yield_mtha"]
    yields = yields[yields["area_ha"] >= MIN_AREA_HA]
    features = yields[keep].merge(weather, on=["district", "year", "season"], how="inner")
    lost = len(yields) - len(features)
    if lost:
        raise ValueError(f"{lost} yield rows have no matching weather")
    return features, weather


def main():
    yields, nasa = load_inputs()
    features, weather = build(yields, nasa)
    os.makedirs("data/processed", exist_ok=True)
    features.to_csv(FEATURES_OUT, index=False)
    weather.to_csv(WEATHER_OUT, index=False)
    print(f"Wrote {FEATURES_OUT} ({len(features)} rows) and {WEATHER_OUT} ({len(weather)} rows)")


if __name__ == "__main__":
    main()
