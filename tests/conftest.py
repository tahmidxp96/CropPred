"""Shared fixtures: small synthetic sample data so tests never need data/raw or model/."""
import numpy as np
import pandas as pd
import pytest

MONTHLY_VARS = {
    "temp_c": 27.0,
    "temp_max_c": 32.0,
    "temp_min_c": 22.0,
    "rain_mm_day": 5.0,
    "rh_pct": 80.0,
    "solar_mj_m2_day": 18.0,
    "gwettop": 0.70,
    "gwetroot": 0.60,
    "wind_speed": 2.0,
    "earth_skin_temp": 28.0,
    "evland": 3.0,
    "dew_point_temp": 23.0,
    "specific_humidity": 18.0,
    "solar_irradiance": 5.0,
    "wind_speed_50m": 4.0,
}


def make_merged_row(district="Dhaka", year=2020, season="Aman", **overrides):
    """One row shaped like data/processed/cleaned_merged.csv (wide monthly weather)."""
    row = {
        "district": district,
        "year": year,
        "season": season,
        "area_ha": 50000.0,
        "production_mt": 150000.0,
        "yield_mtha": 3.0,
    }
    for var, value in MONTHLY_VARS.items():
        for m in range(1, 13):
            row[f"{var}_{m}"] = value
    row.update(overrides)
    return row


@pytest.fixture
def merged_sample():
    rows = [
        make_merged_row("Dhaka", 2020, "Aus"),
        make_merged_row("Rangpur", 2020, "Aman"),
        make_merged_row("Khulna", 2021, "Boro"),
    ]
    return pd.DataFrame(rows)


@pytest.fixture
def features_sample():
    """Synthetic feature table with the columns train_model.build_model_pipeline expects."""
    rng = np.random.default_rng(0)
    districts = [("Dhaka", "Dhaka"), ("Rangpur", "Rangpur"), ("Khulna", "Khulna"), ("Sylhet", "Sylhet")]
    rows = []
    for district, division in districts:
        for year in range(2015, 2021):
            for season in ("Aus", "Aman", "Boro"):
                rows.append({"district": district, "division": division, "season": season, "year": year})
    df = pd.DataFrame(rows)
    n = len(df)
    numeric = {
        "area_ha": rng.uniform(1e4, 1e5, n),
        "season_temp_c": rng.uniform(20, 30, n),
        "season_rain_mm": rng.uniform(100, 2000, n),
        "season_rh_pct": rng.uniform(60, 90, n),
        "season_solar_mj_m2": rng.uniform(12, 22, n),
        "season_gdd": rng.uniform(1500, 3500, n),
        "season_dtr": rng.uniform(5, 12, n),
        "season_soil_wetness": rng.uniform(0.4, 0.95, n),
        "season_soil_wetness_root": rng.uniform(0.4, 0.95, n),
        "season_swdi": rng.uniform(-500, 1500, n),
        "flood_index": rng.uniform(0, 5, n),
        "drought_index": rng.uniform(0, 5, n),
        "season_wind_speed": rng.uniform(1, 4, n),
        "season_earth_skin_temp": rng.uniform(20, 32, n),
        "season_dew_point": rng.uniform(15, 25, n),
        "season_specific_humidity": rng.uniform(10, 20, n),
        "season_solar_irradiance": rng.uniform(3, 7, n),
        "season_wind_speed_50m": rng.uniform(2, 6, n),
        "division_yield_prior": rng.uniform(2, 4, n),
        "historical_baseline_yield": rng.uniform(2, 4, n),
    }
    for col, values in numeric.items():
        df[col] = values
    df["yield_mtha"] = 0.6 * df["historical_baseline_yield"] + 0.4 * df["division_yield_prior"] + rng.normal(0, 0.05, n)
    return df
