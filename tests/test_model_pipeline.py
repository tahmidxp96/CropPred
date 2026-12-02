import numpy as np
import pandas as pd

from src.model.train_model import choose_weight, cross_validate, evaluate_kalman
from src.model.yield_model import TrendAnomalyModel


def test_trend_extrapolates_beyond_training_years(season_panel):
    model = TrendAnomalyModel(weather_weight=0.0).fit(season_panel[season_panel["year"] <= 2020])
    future = season_panel[season_panel["year"] == 2023]
    # Yields rise 0.03 t/ha per year; a tree model would stay flat at the 2020 level.
    expected = future["yield_mtha"].to_numpy()
    assert np.abs(model.predict(future) - expected).mean() < 0.06


def test_weather_weight_is_zero_when_weather_is_noise(season_panel):
    oof = cross_validate(season_panel, last_year=2023)
    weight, _ = choose_weight(oof)
    assert weight <= 0.25


def test_weather_signal_is_picked_up(season_panel):
    df = season_panel.copy()
    df["yield_mtha"] += 0.15 * df["season_rain_mm"]  # yield now depends on rain anomaly
    oof = cross_validate(df, last_year=2023)
    weight, rmse = choose_weight(oof)
    assert weight >= 0.75
    assert rmse[weight] < rmse[0.0] * 0.8


def test_unseen_district_falls_back_to_season_trend(season_panel):
    model = TrendAnomalyModel().fit(season_panel)
    row = season_panel.iloc[[0]].copy()
    row["district"] = "Bandarban"
    assert np.isfinite(model.predict(row)).all()


def test_kalman_uses_previous_out_of_fold_error():
    oof = pd.DataFrame({
        "district": ["A"] * 3, "season": ["Aus"] * 3, "year": [2019, 2020, 2021],
        "yield_mtha": [3.0, 3.0, 3.0], "pred": [2.8, 2.8, 2.8],
    })
    result = evaluate_kalman(oof)
    # A constant bias of 0.2 is partly corrected (0.35 * 0.2), so the correction helps.
    assert result["applied"] is True
    assert result["cv_rmse_with"] < result["cv_rmse_without"]
