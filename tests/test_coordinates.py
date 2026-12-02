from src.process.merge_process import normalize_district_name
from src.utils.coordinates import DISTRICT_COORDINATES

DIVISIONS = {"Barishal", "Chattogram", "Dhaka", "Khulna", "Mymensingh", "Rajshahi", "Rangpur", "Sylhet"}


def test_all_64_districts_in_8_divisions():
    assert len(DISTRICT_COORDINATES) == 64
    assert {v["division"] for v in DISTRICT_COORDINATES.values()} == DIVISIONS


def test_coordinates_fall_inside_bangladesh():
    for name, info in DISTRICT_COORDINATES.items():
        assert 20.5 <= info["lat"] <= 26.7, name
        assert 88.0 <= info["lon"] <= 92.7, name


def test_canonical_names_survive_normalization():
    """Every canonical district name must map to itself, or the division join breaks."""
    for name in DISTRICT_COORDINATES:
        assert normalize_district_name(name) == name
