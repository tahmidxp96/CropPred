"""Checks on the committed analysis results in paper/results."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "paper/results/revision"


def load(name):
    return json.loads((RESULTS / name).read_text())


def test_cross_validation_selects_the_blend():
    numbers = load("revision_numbers.json")
    assert numbers["best_base_by_cv"] == "blend_0.75"
    blend = next(b for b in numbers["bases"] if b["base"] == "blend_0.75")
    assert (blend["test_rmse"], blend["test_r2"]) == (0.2112, 0.9396)


def test_analysis_scripts_do_not_depend_on_the_site_model():
    for path in (ROOT / "paper").rglob("*.py"):
        assert not re.search(r"^\s*(from|import) src\.model", path.read_text(), re.M), path
