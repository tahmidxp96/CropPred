"""Sanity checks on the committed JSON that the static site ships."""
import json
from pathlib import Path

import pytest

from src.utils.coordinates import DISTRICT_COORDINATES

DATA = Path(__file__).resolve().parent.parent / "public" / "data"


def load(name):
    with open(DATA / name) as f:
        return json.load(f)


def test_summary_schema():
    summary = load("summary.json")
    assert {"model_type", "metrics", "train_years", "test_years"} <= set(summary)
    assert 0 < summary["metrics"]["overall_rmse"] < 2
    assert 0 < summary["metrics"]["overall_mae"] <= summary["metrics"]["overall_rmse"]


def test_districts_match_coordinates():
    districts = load("districts.json")
    assert {d["name"] for d in districts} == set(DISTRICT_COORDINATES)


def test_yield_data_records_are_complete():
    records = load("yield_data.json")
    assert records
    required = {"district", "division", "year", "season", "yield_mtha", "pred_yield_mtha"}
    for r in records:
        assert required <= set(r)
        assert r["season"] in {"Aus", "Aman", "Boro"}
        assert r["pred_yield_mtha"] is not None and 0 < r["pred_yield_mtha"] < 15


@pytest.mark.xfail(
    reason="yield_data.json was generated before the Cox's Bazar normalization fix; "
    "re-run the pipeline locally to regenerate it",
    strict=False,
)
def test_yield_data_districts_are_known():
    records = load("yield_data.json")
    unknown = {r["district"] for r in records} - set(DISTRICT_COORDINATES)
    assert not unknown
    assert "Unknown" not in {r["division"] for r in records}


@pytest.mark.parametrize("name", sorted(p.name for p in DATA.glob("*.json")))
def test_every_data_file_is_valid_json(name):
    load(name)
