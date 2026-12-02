"""Shared definitions for every pipeline step: district names, seasons and seasonal weather.

Training, export and the tests all import from here so the season calendar and the
feature formulas exist in exactly one place.
"""
import re

import numpy as np
import pandas as pd

from src.utils.coordinates import DISTRICT_COORDINATES

SEASONS = ("Aus", "Aman", "Boro")

# (year offset, month) for each season, relative to the harvest year of that season.
# Boro is transplanted in December and harvested in April/May, so its December is the
# December of the *previous* calendar year.
SEASON_MONTHS = {
    "Aus": [(0, 4), (0, 5), (0, 6), (0, 7), (0, 8)],
    "Aman": [(0, 7), (0, 8), (0, 9), (0, 10), (0, 11), (0, 12)],
    "Boro": [(-1, 12), (0, 1), (0, 2), (0, 3), (0, 4), (0, 5)],
}

DAYS_PER_MONTH = 30.4

# Monthly NASA POWER columns in data/raw/nasa_weather.csv
MONTHLY_VARS = [
    "temp_c", "temp_max_c", "temp_min_c", "rain_mm_day", "rh_pct", "solar_mj_m2_day",
    "gwettop", "gwetroot", "wind_speed", "earth_skin_temp", "evland",
    "dew_point_temp", "specific_humidity", "solar_irradiance", "wind_speed_50m",
]

# Seasonal features produced by seasonal_weather()
SEASONAL_FEATURES = [
    "season_temp_c", "season_rain_mm", "season_rh_pct", "season_solar_mj_m2",
    "season_gdd", "season_dtr", "season_soil_wetness", "season_soil_wetness_root",
    "season_swdi", "flood_index", "drought_index", "season_wind_speed",
    "season_earth_skin_temp", "season_et", "season_pet", "season_dew_point",
    "season_specific_humidity", "season_solar_irradiance", "season_wind_speed_50m",
]

# ---------------------------------------------------------------- district names

_ALIASES = {
    "chittagong": "Chattogram",
    "comilla": "Cumilla",
    "barisal": "Barishal",
    "jessore": "Jashore",
    "jessor": "Jashore",
    "bogra": "Bogura",
    "coxsbazar": "Cox's Bazar",
    "brahamanbaria": "Brahmanbaria",
    "maulvibazar": "Moulvibazar",
    "nawabganj": "Chapainawabganj",
    "netrakona": "Netrokona",
}


def _key(name):
    return re.sub(r"[^a-z]", "", name.lower())


_CANONICAL = {_key(d): d for d in DISTRICT_COORDINATES}
_CANONICAL.update({_key(k): v for k, v in _ALIASES.items()})


def normalize_district_name(name):
    """Map spelling variants to the canonical name used in DISTRICT_COORDINATES.

    Matching ignores case, spaces and punctuation, so "COX'S BAZAR", "Coxs Bazar" and
    "cox’sbazar" all become "Cox's Bazar". Unknown names are returned stripped, unchanged.
    """
    if not isinstance(name, str):
        return name
    return _CANONICAL.get(_key(name), name.strip())


def division_of(district):
    return DISTRICT_COORDINATES.get(district, {}).get("division", "Unknown")


# ---------------------------------------------------------------- seasonal weather

def _monthly_tables(nasa):
    """Monthly weather indexed by (district, year, month), and each district's mean per
    calendar month. The mean fills a month the data does not cover, such as the December
    before the first year that Boro needs."""
    monthly = nasa.set_index(["district", "year", "month"])[MONTHLY_VARS].sort_index()
    climatology = nasa.groupby(["district", "month"])[MONTHLY_VARS].mean()
    return monthly, climatology


def seasonal_weather(nasa, years=None, verbose=False):
    """Aggregate long monthly weather (district, year, month, ...) to season rows.

    Returns one row per (district, year, season) with SEASONAL_FEATURES. `years`
    defaults to every year present in the data.
    """
    monthly, climatology = _monthly_tables(nasa)
    districts = sorted(nasa["district"].unique())
    years = sorted(nasa["year"].unique()) if years is None else list(years)

    rows = []
    filled = 0
    for district in districts:
        for year in years:
            for season in SEASONS:
                frames = []
                for offset, month in SEASON_MONTHS[season]:
                    key = (district, year + offset, month)
                    if key in monthly.index:
                        frames.append(monthly.loc[key])
                    else:
                        frames.append(climatology.loc[(district, month)])
                        filled += 1
                m = pd.DataFrame(frames)
                rows.append({"district": district, "year": year, "season": season, **_aggregate(m, season)})
    if verbose and filled:
        print(f"Filled {filled} missing month(s) with district monthly climatology")
    return pd.DataFrame(rows)


def _aggregate(m, season):
    t_mean, t_max, t_min = m["temp_c"], m["temp_max_c"], m["temp_min_c"]
    rain = float(m["rain_mm_day"].sum() * DAYS_PER_MONTH)
    temp = float(t_mean.mean())
    par = float(m["solar_mj_m2_day"].mean())
    soil = float(m["gwettop"].mean())
    root = float(m["gwetroot"].mean())
    gdd = float((((t_max + t_min) / 2.0 - 10.0).clip(lower=0.0) * DAYS_PER_MONTH).sum())
    # Hargreaves-Samani potential evapotranspiration
    pet = float((0.0023 * (t_mean + 17.8) * np.sqrt((t_max - t_min).clip(lower=0.1)) * m["solar_mj_m2_day"]).sum() * DAYS_PER_MONTH)
    return {
        "season_temp_c": temp,
        "season_rain_mm": rain,
        "season_rh_pct": float(m["rh_pct"].mean()),
        "season_solar_mj_m2": par,
        "season_gdd": gdd,
        "season_dtr": float((t_max - t_min).mean()),
        "season_soil_wetness": soil,
        "season_soil_wetness_root": root,
        "season_swdi": rain - 1.15 * temp * par,
        "flood_index": max(0.0, (soil - 0.82) * 50.0) if season in ("Aus", "Aman") else 0.0,
        "drought_index": max(0.0, (0.50 - root) * 50.0) if season == "Boro" else 0.0,
        "season_wind_speed": float(m["wind_speed"].mean()),
        "season_earth_skin_temp": float(m["earth_skin_temp"].mean()),
        "season_et": float(m["evland"].sum() * DAYS_PER_MONTH),
        "season_pet": pet,
        "season_dew_point": float(m["dew_point_temp"].mean()),
        "season_specific_humidity": float(m["specific_humidity"].mean()),
        "season_solar_irradiance": float(m["solar_irradiance"].mean()),
        "season_wind_speed_50m": float(m["wind_speed_50m"].mean()),
    }
