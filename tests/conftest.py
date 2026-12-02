"""Shared fixtures: small synthetic data so unit tests never need data/raw or model/."""
import numpy as np
import pandas as pd
import pytest

from src.features import MONTHLY_VARS

CONSTANT_WEATHER = {
    "temp_c": 27.0, "temp_max_c": 32.0, "temp_min_c": 22.0, "rain_mm_day": 5.0,
    "rh_pct": 80.0, "solar_mj_m2_day": 18.0, "gwettop": 0.7, "gwetroot": 0.6,
    "wind_speed": 2.0, "earth_skin_temp": 28.0, "evland": 3.0, "dew_point_temp": 22.0,
    "specific_humidity": 15.0, "solar_irradiance": 5.0, "wind_speed_50m": 4.0,
}
assert set(CONSTANT_WEATHER) == set(MONTHLY_VARS)


def monthly_weather(districts=("Dhaka",), years=(2019, 2020), overrides=None):
    """Long monthly weather shaped like data/raw/nasa_weather.csv.

    overrides: {(year, month): {var: value}} applied to every district.
    """
    rows = []
    for d in districts:
        for y in years:
            for m in range(1, 13):
                row = {"district": d, "year": y, "month": m, **CONSTANT_WEATHER}
                row.update((overrides or {}).get((y, m), {}))
                rows.append(row)
    return pd.DataFrame(rows)


@pytest.fixture
def season_panel():
    """District x season x year panel with seasonal weather columns and a yield trend."""
    from src.features import SEASONAL_FEATURES

    rng = np.random.default_rng(0)
    rows = []
    base = {"Aus": 2.0, "Aman": 2.5, "Boro": 4.0}
    for d in ("Dhaka", "Rangpur", "Khulna", "Sylhet", "Bogura", "Pabna"):
        for s in ("Aus", "Aman", "Boro"):
            for y in range(2010, 2024):
                rows.append({"district": d, "season": s, "year": y,
                             "yield_mtha": base[s] + 0.03 * (y - 2010) + rng.normal(0, 0.03)})
    df = pd.DataFrame(rows)
    for c in SEASONAL_FEATURES:
        df[c] = rng.normal(0, 1, len(df))
    return df
