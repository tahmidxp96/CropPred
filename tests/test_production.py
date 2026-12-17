import numpy as np
import pandas as pd

from src.fetch.fetch_bbs_factors import align_years, price_changes, price_rows, three_year_rows
from src.model.production_model import area_forecast, production_scores
from src.model.yield_model import TrendAnomalyModel


def test_reverting_base_learns_bounce_back():
    # yields alternate around a rising line: last year's change is fully taken back
    rows = []
    for d in ("Dhaka", "Rangpur", "Khulna", "Sylhet"):
        for y in range(2010, 2024):
            rows.append({"district": d, "season": "Aus", "year": y,
                         "yield_mtha": 3.0 + 0.05 * (y - 2010) + (0.3 if y % 2 else -0.3)})
    df = pd.DataFrame(rows)
    model = TrendAnomalyModel(weather_weight=0.0, base="reverting").fit_trend(df[df.year <= 2020])
    mu, rho = model.reversion_["Aus"]
    assert rho < -0.8
    target = df[df.year == 2021]
    rev = TrendAnomalyModel(weather_weight=0.0, base="reverting").fit_trend(df[df.year <= 2020]).predict_base(target)
    per = TrendAnomalyModel(weather_weight=0.0, base="persistence").fit_trend(df[df.year <= 2020]).predict_base(target)
    truth = target["yield_mtha"].to_numpy()
    assert np.abs(rev - truth).mean() < np.abs(per - truth).mean() / 2


def test_area_forecast_uses_last_observed_year_only():
    hist = pd.DataFrame({"district": ["A", "A", "A"], "season": ["Boro"] * 3,
                         "year": [2019, 2020, 2022], "area_ha": [100.0, 120.0, 150.0]})
    target = pd.DataFrame({"district": ["A", "A", "A"], "season": ["Boro"] * 3, "year": [2021, 2023, 2030]})
    area, last = area_forecast(target, hist)
    assert area[0] == 120.0 and last[0] == 2020   # never peeks at 2022
    assert area[1] == 150.0
    assert np.isnan(area[2])                       # nothing within the lookback


def test_production_scores_wape():
    s = production_scores([100, 200], [110, 180])
    assert s["wape_pct"] == 10.0 and s["n"] == 2


def test_price_rows_and_year_alignment():
    old = ["Table: 10.3.2 Farmers received average monthly Market Price of Agricultural Crops, 2017-18 to 2021-2022.",
           "    SL:   Name of crops      2017-18     2018-19     2019-2020    2020-2021   2021-2022",
           "     5    Paddy-Aman-medium      -          1759        1900         2842        2639"]
    new = ["Table: 10.5.2 Farmers received average monthly Market Price of Agricultural Crops, 2018-19 to 2023-2024.",
           "  SL:    Name of crops       2019-20      2020-2021     2021-2022    2022-2023   2023-2024",
           "    5    Paddy-Aman-medium      1759         1900          2842         2639        2977"]
    p = pd.DataFrame(price_rows(2022, old) + price_rows(2024, new))
    assert set(p["crop"]) == {"aman_paddy"}
    aligned = align_years(p)
    later = aligned[aligned.edition == 2024].set_index("price_tk_quintal")["crop_year"]
    assert later[1759] == 2018 and later[2977] == 2022  # shifted back one year to match 2022
    ch = price_changes(aligned).set_index("crop_year")["dlog_price"]
    assert abs(ch[2020] - np.log(2842 / 1900)) < 1e-9
    assert abs(ch[2022] - np.log(2977 / 2639)) < 1e-9


def test_three_year_district_table():
    lines = ["Table: 3.1.2.6 Area and Production of Maize (Rabi & Kharif) by District, 2019-2020 to 2021-22",
             "                     2019-20            2020-21            2021-22",
             "   1   Barguna     125    162     126    181     127.00    180.00",
             "   1   Barishal Division   4477  8462  4480  10321  4881.00  10665.00",
             "Table: something else"]
    rows = three_year_rows(2022, lines)
    assert [(r["district"], r["crop_year"]) for r in rows] == [("Barguna", 2019), ("Barguna", 2020), ("Barguna", 2021)]
    assert rows[2]["production_mt_reported"] == 180.0


def test_smoothed_base_filters_measurement_noise():
    # a rising level seen through independent noise: smoothing beats the last value
    rng = np.random.default_rng(1)
    rows = []
    for d in [f"D{i}" for i in range(30)]:
        level = 3.0
        for y in range(2010, 2024):
            level += 0.05 + rng.normal(0, 0.03)
            rows.append({"district": d, "season": "Boro", "year": y, "yield_mtha": level + rng.normal(0, 0.2)})
    df = pd.DataFrame(rows)
    train, target = df[df.year <= 2020], df[df.year > 2020]
    sm = TrendAnomalyModel(weather_weight=0.0, base="smoothed").fit_trend(train)
    assert sm.gain_["Boro"] < 0.9
    dr = TrendAnomalyModel(weather_weight=0.0, base="persistence_drift").fit_trend(train)
    truth = target["yield_mtha"].to_numpy()
    e_sm = np.sqrt(np.mean((sm.predict_base(target, history=target) - truth) ** 2))
    e_dr = np.sqrt(np.mean((dr.predict_base(target, history=target) - truth) ** 2))
    assert e_sm < e_dr


def test_smoothed_base_never_uses_target_year():
    df = pd.DataFrame({"district": ["A"] * 6, "season": ["Aus"] * 6, "year": range(2010, 2016),
                       "yield_mtha": [2.0, 2.1, 2.2, 2.3, 2.4, 9.9]})
    m = TrendAnomalyModel(weather_weight=0.0, base="smoothed").fit_trend(df[df.year <= 2014])
    p = m.predict_base(df[df.year == 2015], history=df)
    assert p[0] < 3.0
