"""Checks on the committed raw snapshot and the JSON the static site ships."""
import json
from pathlib import Path

import pytest

from src.utils.coordinates import DISTRICT_COORDINATES

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "public" / "data"


def load(name):
    with open(DATA / name) as f:
        return json.load(f)


def test_raw_snapshot_matches_manifest():
    from src.utils.manifest import verify

    assert verify(str(ROOT / "data" / "raw" / "MANIFEST.json")) == []


def test_robustness_inputs_match_their_manifest():
    # kept apart from data/raw/MANIFEST.json, which the site publishes as its own data sources
    from src.utils.manifest import load_manifest, verify

    path = str(ROOT / "data" / "raw" / "robustness" / "MANIFEST.json")
    assert len(load_manifest(path)) == 3
    assert verify(path) == []


def test_summary_schema():
    summary = load("summary.json")
    assert {"model_type", "train_years", "test_years", "data_sources", "model_metrics", "feature_importances"} <= set(summary)
    m = summary["model_metrics"]
    assert {"train", "test", "cv", "baselines", "test_r2_by_season", "test_anomaly_r2", "kalman"} <= set(m)
    names = {b["name"] for b in m["baselines"]}
    assert {"CropPred model", "Trend only (no weather)", "District-season average", "Last year's yield"} <= names
    assert summary["data_sources"]["yields"] == "BBS"


def test_no_simulated_inputs():
    from src.utils.manifest import load_manifest

    manifest = load_manifest(str(ROOT / "data" / "raw" / "MANIFEST.json"))
    assert all("simulat" not in e["source"].lower() for e in manifest.values())


def test_districts_match_coordinates():
    assert {d["name"] for d in load("districts.json")} == set(DISTRICT_COORDINATES)


def test_yield_data_records():
    records = load("yield_data.json")
    assert records
    for r in records:
        assert r["season"] in {"Aus", "Aman", "Boro"}
        assert r["district"] in DISTRICT_COORDINATES
        assert r["division"] == DISTRICT_COORDINATES[r["district"]]["division"]
        assert 0 < r["pred_yield_mtha"] < 15
        if r["observed"]:
            assert r["yield_mtha"] is not None
            assert r["pred_kind"] in {"fitted", "out_of_sample"}
        else:
            assert r["yield_mtha"] is None
            assert r["pred_kind"] in {"nowcast", "forecast"}
            assert r["pred_low"] <= r["pred_yield_mtha"] <= r["pred_high"]


def test_every_district_season_year_once():
    records = load("yield_data.json")
    keys = [(r["district"], r["season"], r["year"]) for r in records]
    assert len(keys) == len(set(keys))
    # Observed years can have gaps (rows BBS did not report, or under 500 ha); every
    # forecast year covers all 64 districts x 3 seasons.
    forecast_years = {r["year"] for r in records if r["pred_kind"] == "forecast"}
    forecast = [r for r in records if r["pred_kind"] == "forecast"]
    assert len(forecast) == 64 * 3 * len(forecast_years)


@pytest.mark.parametrize("name", sorted(p.name for p in DATA.glob("*.json")))
def test_every_data_file_is_valid_json(name):
    load(name)
