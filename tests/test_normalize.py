import pytest

from src.process import merge_process, parse_historical_excels

NORMALIZERS = [merge_process.normalize_district_name, parse_historical_excels.normalize_district_name]


@pytest.mark.parametrize("normalize", NORMALIZERS)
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
        ("narayanganj", "Narayanganj"),
    ],
)
def test_normalize_district_name(normalize, raw, expected):
    assert normalize(raw) == expected


@pytest.mark.parametrize("normalize", NORMALIZERS)
def test_normalize_district_name_passes_through_non_strings(normalize):
    assert normalize(None) is None
    assert normalize(42) == 42


@pytest.mark.parametrize(
    "raw, expected",
    [("Aus Rice", "Aus"), ("T. Aman", "Aman"), ("HYV BORO", "Boro"), ("Wheat", "Wheat"), (None, None)],
)
def test_normalize_season(raw, expected):
    assert parse_historical_excels.normalize_season(raw) == expected
