"""The real 2005-2014 labels and the evaluation that uses them."""
import numpy as np

from src.model import evaluate_historical as eh
from src.process.historical_labels import load_historical_labels
from tests.conftest import monthly_weather


def test_labels_drop_known_typos_and_blank_rows():
    kept, dropped = load_historical_labels(return_dropped=True)
    bad = {(r.district, r.season, r.year) for r in dropped.itertuples()}
    assert ("Noakhali", "Boro", 2008) in bad
    assert ("Khulna", "Boro", 2012) in bad
    assert ("Rangpur", "Aus", 2007) in bad
    assert kept["yield_mtha"].between(0.8, 7.0).all()
    assert not kept.duplicated(["district", "year", "season"]).any()
    assert kept.groupby(["district", "season"]).size().min() >= 5
    # Jessor/Comilla/Bogra are merged into the current names
    assert {"Jashore", "Cumilla", "Bogura"} <= set(kept["district"])


def test_weather_path_runs_on_fetched_file_shape():
    labels = load_historical_labels()
    rng = np.random.default_rng(1)
    nasa = monthly_weather(sorted(labels["district"].unique()), range(2004, 2015))
    nasa["temp_c"] += rng.normal(0, 0.5, len(nasa))
    nasa["rain_mm_day"] *= rng.uniform(0.6, 1.4, len(nasa))
    m = eh.with_weather(labels, nasa)
    assert m["train_years"][1] == eh.TRAIN_END_YEAR
    assert [f["val_year"] for f in m["cv"]["folds"]] == list(range(eh.FIRST_CV_YEAR, eh.TRAIN_END_YEAR + 1))
    assert m["weather_weight"] in (0.0, 0.25, 0.5, 0.75, 1.0)
    assert isinstance(m["weather_beats_trend"], bool)


def test_status_without_weather(tmp_path, monkeypatch):
    monkeypatch.setattr(eh, "WEATHER", str(tmp_path / "missing.csv"))
    result = eh.evaluate()
    assert result["status"] == "awaiting_weather"
    assert {b["name"] for b in result["baselines_no_weather"]} == {
        "District-season average", "Trend only (no weather)", "Last year's yield",
            "Last year's yield + season drift"}
