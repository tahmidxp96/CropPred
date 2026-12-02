import numpy as np
import pandas as pd
import pytest

from src.process.feature_engineer import engineer_seasonal_features
from tests.conftest import make_merged_row


@pytest.fixture(autouse=True)
def isolated_cwd(tmp_path, monkeypatch):
    # engineer_seasonal_features reads data/raw/noaa_oni.csv relative to cwd.
    monkeypatch.chdir(tmp_path)
    return tmp_path


def test_output_columns_and_rows(merged_sample):
    out = engineer_seasonal_features(merged_sample.copy())
    assert len(out) == len(merged_sample)
    assert not any(c.startswith("temp_c_") for c in out.columns)
    assert {"season_gdd", "season_pet", "flood_index", "drought_index", "division"} <= set(out.columns)
    assert not out.isna().any().any()


def test_seasonal_aggregates_on_constant_weather(merged_sample):
    out = engineer_seasonal_features(merged_sample.copy()).set_index("season")
    n_months = {"Aus": 5, "Aman": 6, "Boro": 6}
    for season, months in n_months.items():
        row = out.loc[season]
        assert row["season_temp_c"] == pytest.approx(27.0)
        assert row["season_rain_mm"] == pytest.approx(5.0 * months * 30.0)
        assert row["season_dtr"] == pytest.approx(10.0)
        # GDD: ((32 + 22) / 2 - 10) * 30.4 per month
        assert row["season_gdd"] == pytest.approx(17.0 * 30.4 * months)
        assert row["season_et"] == pytest.approx(3.0 * 30.4 * months)
        expected_pet = 0.0023 * (27.0 + 17.8) * np.sqrt(10.0) * 18.0 * 30.4 * months
        assert row["season_pet"] == pytest.approx(expected_pet)
        assert row["season_oni"] == 0.0  # no ONI file present


def test_division_mapping(merged_sample):
    out = engineer_seasonal_features(merged_sample.copy())
    assert dict(zip(out["district"], out["division"])) == {
        "Dhaka": "Dhaka",
        "Rangpur": "Rangpur",
        "Khulna": "Khulna",
    }


def test_flood_index_only_in_wet_seasons():
    df = pd.DataFrame(
        [
            make_merged_row(season=s, **{f"gwettop_{m}": 0.92 for m in range(1, 13)})
            for s in ("Aus", "Aman", "Boro")
        ]
    )
    out = engineer_seasonal_features(df).set_index("season")
    assert out.loc["Aus", "flood_index"] == pytest.approx(5.0)
    assert out.loc["Aman", "flood_index"] == pytest.approx(5.0)
    assert out.loc["Boro", "flood_index"] == 0.0


def test_drought_index_only_in_boro():
    df = pd.DataFrame(
        [
            make_merged_row(season=s, **{f"gwetroot_{m}": 0.40 for m in range(1, 13)})
            for s in ("Aus", "Aman", "Boro")
        ]
    )
    out = engineer_seasonal_features(df).set_index("season")
    assert out.loc["Boro", "drought_index"] == pytest.approx(5.0)
    assert out.loc["Aman", "drought_index"] == 0.0


def test_boro_december_uses_previous_year_oni(isolated_cwd):
    (isolated_cwd / "data" / "raw").mkdir(parents=True)
    oni = [{"year": 2020, "month": m, "oni_anomaly": 0.0} for m in range(1, 13)]
    oni += [{"year": 2019, "month": 12, "oni_anomaly": 6.0}]
    pd.DataFrame(oni).to_csv(isolated_cwd / "data" / "raw" / "noaa_oni.csv", index=False)

    out = engineer_seasonal_features(pd.DataFrame([make_merged_row(year=2020, season="Boro")]))
    # Boro months: Dec (previous year) + Jan-May -> 6.0 / 6
    assert out.iloc[0]["season_oni"] == pytest.approx(1.0)
