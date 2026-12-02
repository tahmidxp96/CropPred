"""Real district rice yields from the supplied 2005-2014 table (data/raw/crop_2005_2014.csv).

The table is in acres and long tons. This module converts it to hectares, metric tonnes
and t/ha, normalizes district names, and drops rows that cannot be real yields:
zero or blank area/production (e.g. Rangpur Aus in several years) and yields outside
0.8-7.0 t/ha (e.g. Noakhali Boro 2008, Khulna Boro 2012, both likely area typos).
District-seasons with fewer than MIN_YEARS clean years are dropped too, since a trend
cannot be fitted to them.

`Year` is taken as the harvest year. The table does not say whether it is a calendar
or a fiscal (July-June) year; see docs/DATA_AUDIT.md.
"""
import pandas as pd

from src.features import normalize_district_name

PATH = "data/raw/crop_2005_2014.csv"
ACRE_TO_HA = 0.404686
LONG_TON_TO_T = 1.01605
YIELD_RANGE = (0.8, 7.0)
MIN_YEARS = 5
SEASON_NAMES = {"Aus Rice": "Aus", "Aman Rice": "Aman", "Boro Rice": "Boro"}


def load_historical_labels(path=PATH, return_dropped=False):
    raw = pd.read_csv(path)
    df = pd.DataFrame({
        "district": raw["District"].map(normalize_district_name),
        "year": raw["Year"].astype(int),
        "season": raw["Crop Type"].map(SEASON_NAMES),
        "area_ha": raw["Area(acres)"] * ACRE_TO_HA,
        "production_mt": raw["Production(tons)"] * LONG_TON_TO_T,
    })
    if df["season"].isna().any():
        raise ValueError(f"unknown crop types: {sorted(raw.loc[df['season'].isna(), 'Crop Type'].unique())}")
    if df.duplicated(["district", "year", "season"]).any():
        raise ValueError("duplicate district/year/season rows after name normalization")

    df["yield_mtha"] = df["production_mt"] / df["area_ha"]
    reason = pd.Series("", index=df.index)
    blank = df["area_ha"].isna() | df["production_mt"].isna() | (df["area_ha"] <= 0) | (df["production_mt"] <= 0)
    reason[blank] = "missing or zero area/production"
    lo, hi = YIELD_RANGE
    reason[~blank & ~df["yield_mtha"].between(lo, hi)] = "implausible yield"
    clean = df[reason == ""]
    counts = clean.groupby(["district", "season"])["year"].transform("size")
    reason[clean.index[counts < MIN_YEARS]] = f"fewer than {MIN_YEARS} clean years for this district and season"

    kept = df[reason == ""].sort_values(["district", "season", "year"]).reset_index(drop=True)
    kept["source"] = "BBS (supplied 2005-2014 table)"
    if return_dropped:
        dropped = df[reason != ""].assign(reason=reason[reason != ""])
        return kept, dropped.sort_values(["district", "season", "year"]).reset_index(drop=True)
    return kept


if __name__ == "__main__":
    kept, dropped = load_historical_labels(return_dropped=True)
    print(f"{len(kept)} rows kept, {kept['district'].nunique()} districts, years {kept['year'].min()}-{kept['year'].max()}")
    print(dropped[["district", "season", "year", "yield_mtha", "reason"]].round(2).to_string())
