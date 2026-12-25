"""The thesis text, its committed results and the docs that quote them must agree."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "paper/results/revision"
ROWS = {
    "Trend": "trend", "Persistence": "persistence", "Persistence with slope": "persistence_slope",
    "Persistence with drift": "persistence_drift", "Blend, α = 0.25": "blend_0.25",
    "Blend, α = 0.5": "blend_0.5", "Blend, α = 0.75 (selected base)": "blend_0.75",
}


def load(name):
    return json.loads((RESULTS / name).read_text())


def test_manuscript_table1_matches_results():
    text = (ROOT / "paper/manuscript.md").read_text().replace("**", "").replace("−", "-")
    test = {r["predictor"]: r for r in load("section5_numbers.json")["table1"]}
    cv = {r["base"]: r["cv_rmse"] for r in load("revision_numbers.json")["bases"]}
    for label, key in ROWS.items():
        cells = re.search(rf"^\| {re.escape(label)} \|(.+)\|$", text, re.M).group(1).split("|")
        got = [float(c) for c in cells]
        r = test[key]
        want = [cv[key], r["test_r2_pct"], r["test_rmse"], r["test_mae"], r["mean_error"]]
        for g, w, tol in zip(got, want, (0.00056, 0.006, 0.00056, 0.00056, 0.00056)):
            assert abs(g - w) <= tol, f"{label}: manuscript {g}, results {w}"


def test_thesis_model_is_the_selected_blend():
    numbers = load("revision_numbers.json")
    assert numbers["best_base_by_cv"] == "blend_0.75"
    blend = next(b for b in numbers["bases"] if b["base"] == "blend_0.75")
    assert (blend["test_rmse"], blend["test_r2"]) == (0.2112, 0.9396)


def test_thesis_scripts_do_not_depend_on_the_site_model():
    for path in (ROOT / "paper").rglob("*.py"):
        assert not re.search(r"^\s*(from|import) src\.model", path.read_text(), re.M), path
