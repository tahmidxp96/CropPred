"""Import real district rice yields (e.g. digitized from the BBS Yearbook of Agricultural
Statistics) and make them the pipeline's labels.

Input: a CSV with one row per district, harvest year and season and these columns:
    district, year, season, area_ha, production_mt
Optional: yield_mtha (computed as production_mt / area_ha when absent), source_ref
(e.g. "BBS Yearbook 2023, table 2.12").

District spellings are normalized ("Chittagong" -> "Chattogram"). Seasons must be Aus,
Aman or Boro. Every one of the 64 districts must be present for every year and season.

Writes data/raw/bbs_crop_yield.csv with source="BBS" and records it in the manifest.

Usage: python -m src.fetch.import_bbs path/to/bbs_district_yields.csv
"""
import argparse
import os

import pandas as pd

from src.features import SEASONS, normalize_district_name
from src.utils.coordinates import DISTRICT_COORDINATES
from src.utils.manifest import record

OUTPUT = "data/raw/bbs_crop_yield.csv"
REQUIRED = ["district", "year", "season", "area_ha", "production_mt"]


def load_and_validate(path):
    df = pd.read_csv(path)
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        raise ValueError(f"missing columns: {missing}")

    df["district"] = df["district"].map(normalize_district_name)
    df["season"] = df["season"].str.strip().str.title()
    unknown = sorted(set(df["district"]) - set(DISTRICT_COORDINATES))
    if unknown:
        raise ValueError(f"unknown districts: {unknown}")
    bad_seasons = sorted(set(df["season"]) - set(SEASONS))
    if bad_seasons:
        raise ValueError(f"unknown seasons: {bad_seasons}")
    dupes = df[df.duplicated(["district", "year", "season"], keep=False)]
    if len(dupes):
        raise ValueError(f"duplicate rows:\n{dupes[['district', 'year', 'season']]}")
    if (df["area_ha"] <= 0).any() or (df["production_mt"] <= 0).any():
        raise ValueError("area_ha and production_mt must be positive")

    if "yield_mtha" not in df.columns:
        df["yield_mtha"] = df["production_mt"] / df["area_ha"]
    if not df["yield_mtha"].between(0.5, 9.0).all():
        raise ValueError("yields outside 0.5-9 t/ha; check units (hectares and metric tonnes)")

    expected = len(DISTRICT_COORDINATES) * len(SEASONS) * df["year"].nunique()
    if len(df) != expected:
        counts = df.groupby("year").size()
        raise ValueError(f"expected {expected} rows (64 districts x 3 seasons per year), got {len(df)}:\n{counts}")

    df["source"] = "BBS"
    cols = REQUIRED + ["yield_mtha", "source"] + (["source_ref"] if "source_ref" in df.columns else [])
    return df[cols].sort_values(["district", "year", "season"])


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("csv")
    args = parser.parse_args()
    df = load_and_validate(args.csv)
    os.makedirs("data/raw", exist_ok=True)
    df.to_csv(OUTPUT, index=False)
    record("bbs_crop_yield.csv", "BBS", f"imported from {os.path.basename(args.csv)}")
    print(f"Wrote {OUTPUT}: {len(df)} rows, years {df.year.min()}-{df.year.max()}")


if __name__ == "__main__":
    main()
