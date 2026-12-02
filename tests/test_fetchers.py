"""Fetchers must fail loudly rather than write made-up data."""
from pathlib import Path

import pytest

FETCH = Path(__file__).resolve().parent.parent / "src" / "fetch"


@pytest.mark.parametrize("name", ["fetch_nasa.py", "fetch_fao.py", "fetch_oni.py"])
def test_no_synthetic_fallback(name):
    src = (FETCH / name).read_text()
    for marker in ("np.random", "FALLBACK", "CLIMATOLOGY", "hash("):
        assert marker not in src, f"{name} still contains {marker!r}"


def test_import_bbs_rejects_incomplete_data(tmp_path):
    from src.fetch.import_bbs import load_and_validate

    p = tmp_path / "bbs.csv"
    p.write_text("district,year,season,area_ha,production_mt\nDhaka,2020,Aus,1000,2000\n")
    with pytest.raises(ValueError, match="expected 192 rows"):
        load_and_validate(p)


def test_import_bbs_normalizes_and_computes_yield(tmp_path):
    import pandas as pd

    from src.fetch.import_bbs import load_and_validate
    from src.utils.coordinates import DISTRICT_COORDINATES

    rows = [
        {"district": "Chittagong" if d == "Chattogram" else d, "year": 2020, "season": s,
         "area_ha": 1000.0, "production_mt": 3000.0}
        for d in DISTRICT_COORDINATES for s in ("aus", "Aman", "BORO")
    ]
    p = tmp_path / "bbs.csv"
    pd.DataFrame(rows).to_csv(p, index=False)
    out = load_and_validate(p)
    assert len(out) == 192
    assert set(out["source"]) == {"BBS"}
    assert out["yield_mtha"].eq(3.0).all()
    assert "Chattogram" in set(out["district"])
