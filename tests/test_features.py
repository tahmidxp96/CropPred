import pandas as pd
import pytest

from src.features import SEASON_MONTHS, normalize_district_name, seasonal_weather
from tests.conftest import monthly_weather


def one(df, season, year=2020):
    return df[(df["season"] == season) & (df["year"] == year)].iloc[0]


def test_aggregates_on_constant_weather():
    out = seasonal_weather(monthly_weather())
    for season, months in SEASON_MONTHS.items():
        row = one(out, season)
        n = len(months)
        assert row["season_temp_c"] == pytest.approx(27.0)
        assert row["season_rain_mm"] == pytest.approx(5.0 * 30.4 * n)
        assert row["season_dtr"] == pytest.approx(10.0)
        assert row["season_gdd"] == pytest.approx(17.0 * 30.4 * n)
        assert row["season_et"] == pytest.approx(3.0 * 30.4 * n)


def test_boro_uses_previous_december():
    # Only December 2019 is hot; Boro 2020 must see it, Aman 2020 must not.
    w = monthly_weather(overrides={(2019, 12): {"temp_c": 33.0}})
    out = seasonal_weather(w)
    assert one(out, "Boro")["season_temp_c"] == pytest.approx((33.0 + 5 * 27.0) / 6)
    assert one(out, "Aman")["season_temp_c"] == pytest.approx(27.0)


def test_december_of_harvest_year_is_not_used_for_boro():
    w = monthly_weather(overrides={(2020, 12): {"temp_c": 40.0}})
    assert one(seasonal_weather(w), "Boro")["season_temp_c"] == pytest.approx(27.0)


def test_missing_previous_december_is_filled_with_climatology():
    w = monthly_weather(years=(2020,))
    out = seasonal_weather(w)
    assert one(out, "Boro")["season_temp_c"] == pytest.approx(27.0)
    assert not out.isna().any().any()


def test_flood_and_drought_indices_are_season_specific():
    wet = {(2020, m): {"gwettop": 0.92, "gwetroot": 0.40} for m in range(1, 13)}
    wet[(2019, 12)] = {"gwettop": 0.92, "gwetroot": 0.40}
    out = seasonal_weather(monthly_weather(overrides=wet))
    assert one(out, "Aus")["flood_index"] == pytest.approx(5.0)
    assert one(out, "Aman")["flood_index"] == pytest.approx(5.0)
    assert one(out, "Boro")["flood_index"] == 0.0
    assert one(out, "Boro")["drought_index"] == pytest.approx(5.0)
    assert one(out, "Aman")["drought_index"] == 0.0


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("Chittagong", "Chattogram"),
        ("  comilla ", "Cumilla"),
        ("BARISAL", "Barishal"),
        ("Jessore", "Jashore"),
        ("Bogra", "Bogura"),
        ("Coxs Bazar", "Cox's Bazar"),
        ("cox'sbazar", "Cox's Bazar"),
        ("Cox's Bazar", "Cox's Bazar"),
        ("COX'S BAZAR", "Cox's Bazar"),
        ("Cox’s Bazar", "Cox's Bazar"),
        ("narayanganj", "Narayanganj"),
        ("Chapainawabganj", "Chapainawabganj"),
    ],
)
def test_normalize_district_name(raw, expected):
    assert normalize_district_name(raw) == expected


def test_normalize_passes_through_non_strings():
    assert normalize_district_name(None) is None
    assert normalize_district_name(42) == 42
