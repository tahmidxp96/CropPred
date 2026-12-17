"""Extract the non-yield factors the area and yield models test, from the same BBS
Yearbooks of Agricultural Statistics that give the rice labels.

Three kinds of table are read (all editions 2012-2025 listed in fetch_bbs_yearbooks.py):

1. Variety mix, district by crop year, same layout as the rice Total tables
   (area acres/ha, yield maund/acre and t/ha, production): HYV Aus, HYV Aman, HYV Boro,
   hybrid Boro. Divided by the Total table this gives the HYV / hybrid share of area.
2. Competing crops, district by crop year: wheat and potato (same five-number layout),
   and maize, tobacco and rape/mustard ("Area and Production of ... by District", three
   crop years of acres and metric tons). These grow in the dry (rabi) season and compete
   with Boro for land, water and labour.
3. National prices, crop year: the harvest-time market price table (10.3.1 / 10.5.1,
   Tk per quintal) and the farmers' average monthly price table (10.3.2 / 10.5.2).
   Every row is stored with the edition, table and printed label it came from, so a year
   to year change is only ever computed inside one printed series (the 2018-19 switch
   from "HYV" to "medium" grade does not create a fake jump).

For every quantity a crop year reported by several editions keeps the latest edition
(the revised figure), as for the rice labels.

Usage:
    python -m src.fetch.fetch_bbs_factors              # download (cached) + extract
    python -m src.fetch.fetch_bbs_factors --pdf-dir DIR

Writes data/raw/bbs_district_factors.csv and data/raw/bbs_national_prices.csv.
"""
import argparse
import os
import re
import sys

import numpy as np
import pandas as pd

from src.fetch.fetch_bbs_yearbooks import (
    ACRES_PER_HA, FY, MAUND_KG, NAME_ONLY, NUM, SKIP_NAMES, canonical, download, extract_edition,
    parse_numbers, pdf_text,
)
from src.utils.manifest import record

DISTRICT_OUT = "data/raw/bbs_district_factors.csv"
PRICES_OUT = "data/raw/bbs_national_prices.csv"

_T = r"^\s*(?:[\d.]+\s*)?Table"
FIVE_COL = {
    "aus_hyv": re.compile(_T + r"(?!.*total).*\bAus\b.*\(\s*HYV\s*\)", re.I),
    "aman_hyv": re.compile(_T + r"(?!.*total).*High\s*Yielding\s*Variety", re.I),
    "boro_hyv": re.compile(_T + r"(?!.*total).*\bHYV\s*Boro", re.I),
    "boro_hybrid": re.compile(_T + r"(?!.*total).*Hybrid\s*Boro", re.I),
    "wheat": re.compile(_T + r".*Estimates?\s*of\s*wheat", re.I),
    "potato": re.compile(_T + r".*Total\s*Potato", re.I),
}
THREE_YEAR = {
    "maize": re.compile(_T + r".*Maize\s*\(\s*Rabi\s*&\s*Kharif\s*\).*by\s*District", re.I),
    "tobacco": re.compile(_T + r".*Tobacco\s*\(\s*Jati\s*\+.*by\s*District", re.I),
    "mustard": re.compile(_T + r".*Rape\s*and\s*Mustard.*by\s*District", re.I),
}
YIELD_RANGE = {"potato": (5.0, 45.0)}  # t/ha; everything else 0.3-9

PRICE_TABLE = re.compile(r"^\s*Table.*(Harvest\s*Time\s*Market\s*Price|Farmers\s*received)", re.I)
# Printed labels kept, mapped to a crop and a grade.
PRICE_SERIES = [
    ("aman_paddy", re.compile(r"aman\s*paddy\s*\(?\s*(h\s*y\s*v|medium)|paddy-aman-medium", re.I)),
    ("boro_paddy", re.compile(r"boro\s*paddy\s*\(?\s*(h\s*y\s*v|medium)|paddy-boro-medium", re.I)),
    ("aus_paddy", re.compile(r"aus\s*paddy\s*\(?\s*(h\s*y\s*v|medium)|paddy-aus-medium", re.I)),
    ("wheat", re.compile(r"^wheat$|wheat-normal\s*white", re.I)),
    ("maize", re.compile(r"^maize$", re.I)),
    ("jute", re.compile(r"jute\s*\(?\s*tos+h?a|jute-\s*tos+h?a", re.I)),
    ("mustard", re.compile(r"^mustard$|oilseed-mustard", re.I)),
    ("potato", re.compile(r"potato\s*\(?\s*local|potato-local", re.I)),
]
PRICE_ROW = re.compile(r"^\s*\d{1,3}\s+([A-Za-z][A-Za-z().\-&' ]*?[A-Za-z)])\s{2,}(.*)$")
PRICE_TOKEN = re.compile(rf"{NUM}|-")


# ---------------------------------------------------------------- district tables

def five_col_rows(edition, lines):
    rows = extract_edition(edition, lines, headers=FIVE_COL, required=False)
    return [dict(r, crop=r.pop("season")) for r in rows]


def three_year_rows(edition, lines):
    """'Area and Production of <crop> by District' tables: 3 crop years x (acres, tons)."""
    out = []
    for crop, header in THREE_YEAR.items():
        for start in [i for i, l in enumerate(lines) if header.search(l)]:
            block = " ".join(lines[start:start + 4])
            years = sorted({int(m.group(1)) for m in FY.finditer(block)})
            if len(years) >= 2:
                years = list(range(years[-1] - 2, years[-1] + 1))
            else:
                continue
            end = start + 1
            while end < len(lines) and end - start < 200 and not lines[end].lstrip().startswith("Table"):
                end += 1
            seen = set()
            for line in lines[start + 1:end]:
                m = re.match(rf"^\s*(?:\d{{1,3}}\s+)?([A-Za-z][A-Za-z.'’`\- ]*?)\s+((?:{NUM}\s+){{5}}{NUM})\s*$", line)
                if not m or SKIP_NAMES.search(m.group(1)):
                    continue
                d = canonical(m.group(1))
                if d is None or d in seen:
                    continue
                seen.add(d)
                nums = parse_numbers(m.group(2))
                for k, fy in enumerate(years):
                    acres, tons = nums[2 * k], nums[2 * k + 1]
                    out.append(dict(edition=edition, crop=crop, district=d, crop_year=fy,
                                    area_acres=acres, area_ha=round(acres / ACRES_PER_HA, 1),
                                    production_mt_reported=tons, column=f"year{k + 1}of3"))
    return out


def validate(df):
    """Same self-consistency checks as the rice labels; zero-area rows are kept as zeros
    (a district that grows no hybrid Boro, maize or tobacco)."""
    df = df.copy()
    zero = (df["area_ha"].fillna(0) == 0) & (df["area_acres"].fillna(0) == 0)
    lo = df["crop"].map(lambda c: YIELD_RANGE.get(c, (0.3, 9.0))[0])
    hi = df["crop"].map(lambda c: YIELD_RANGE.get(c, (0.3, 9.0))[1])
    five = df["yield_tha"].notna()
    calc = df["area_ha"] * df["yield_tha"]
    prod_ok = (df["production_mt_reported"] - calc).abs() <= 0.03 * calc + 10
    maund_ok = (df["yield_maund_acre"] * MAUND_KG * ACRES_PER_HA / 1000 - df["yield_tha"]).abs() <= 0.04 * df["yield_tha"]
    ratio_ok = ((df["area_acres"] / df["area_ha"].where(df["area_ha"] > 0) - ACRES_PER_HA).abs() <= 0.05) | (df["area_ha"] < 100)
    ok5 = df["yield_tha"].between(lo, hi) & (ratio_ok | prod_ok) & (prod_ok | maund_ok)
    y3 = df["production_mt_reported"] / df["area_ha"].where(df["area_ha"] > 0)
    ok3 = y3.between(0.2, 60) | (df["area_ha"] < 20)
    df["valid"] = zero | np.where(five, ok5, ok3)
    df.loc[zero, ["area_ha", "production_mt_reported"]] = 0.0
    return df


def latest(df, keys):
    """One value per key: the latest edition, preferring a revised (earlier) column."""
    rank = {"previous": 0, "current": 1, "year1of3": 0, "year2of3": 1, "year3of3": 2}
    df = df.assign(_r=df["column"].map(rank)).sort_values(keys + ["edition", "_r"], ascending=True)
    # within the latest edition, the earliest column is the most revised figure
    last_ed = df.groupby(keys)["edition"].transform("max")
    return df[df["edition"] == last_ed].groupby(keys).head(1).drop(columns="_r")


# ---------------------------------------------------------------- prices

def price_rows(edition, lines):
    out = []
    starts = [i for i, l in enumerate(lines) if PRICE_TABLE.search(l)]
    for start in starts:
        title = lines[start].strip()
        table = "farmers_monthly" if re.search(r"farmers", title, re.I) else "harvest"
        end = start + 1
        while end < len(lines) and end - start < 400 and not lines[end].lstrip().startswith("Table"):
            end += 1
        years = None
        for line in lines[start:end]:
            fys = [int(m.group(1)) for m in FY.finditer(line)]
            if len(fys) >= 2 and not PRICE_ROW.match(line):
                years = fys
                continue
            if len(fys) == 1 and "Table" in line and years is None:
                years = fys  # one-year tables ("... 2022-2023")
                continue
            m = PRICE_ROW.match(line)
            if not m or years is None:
                continue
            label = re.sub(r"\s+", " ", m.group(1)).strip()
            crop = next((c for c, rx in PRICE_SERIES if rx.search(label)), None)
            if crop is None:
                continue
            toks = PRICE_TOKEN.findall(m.group(2))
            if len(toks) < len(years):
                continue
            for fy, t in zip(years, toks[:len(years)]):
                if t == "-":
                    continue
                v = float(t.replace(",", ""))
                if v <= 0:
                    continue
                out.append(dict(edition=edition, table=table, title=title[:120], label=label,
                                crop=crop, crop_year=fy, price_tk_quintal=v))
    return out


def align_years(prices, max_shift=2):
    """Fix misprinted year headers by overlap with earlier editions.

    Some editions print a price table under year labels one year off from the earlier
    editions that report the same numbers (e.g. the 2024 and 2025 farmers' price tables
    repeat the 2022 edition's Aman 1759, 1900, 2842, 2639 one column later). Each printed
    series is compared with every value earlier editions give for that crop; if a year
    shift makes at least two values match exactly and more than with no shift, the shift
    is applied. `printed_year` keeps the label as printed.
    """
    prices = prices.copy()
    prices["printed_year"] = prices["crop_year"]
    for (ed, table, label, crop), g in prices.groupby(["edition", "table", "label", "crop"]):
        earlier = prices[(prices["edition"] < ed) & (prices["crop"] == crop)]
        same = earlier[earlier["table"] == table]
        # prefer the same table in earlier editions; fall back to the crop's other table
        # only when the same table never overlaps (the 2025 harvest table)
        if not same.empty and set(same["crop_year"]) & set(g["printed_year"]):
            earlier = same
        ref = set(zip(earlier["crop_year"], earlier["price_tk_quintal"]))
        if not ref:
            continue
        hits = {k: sum((y + k, v) in ref for y, v in zip(g["printed_year"], g["price_tk_quintal"]))
                for k in range(-max_shift, max_shift + 1)}
        best = max(hits, key=lambda k: (hits[k], -abs(k)))
        if best != 0 and hits[best] >= 2 and hits[best] > hits[0]:
            prices.loc[g.index, "crop_year"] = g["printed_year"] + best
            print(f"price years shifted {best:+d}: edition {ed} {table} '{label}'", file=sys.stderr)
    return prices


def price_changes(prices):
    """Year-to-year log change of each crop's price, computed within one printed series
    (edition, table, label) and keeping the latest edition for each crop year."""
    rows = []
    for (ed, table, label, crop), g in prices.groupby(["edition", "table", "label", "crop"]):
        s = g.groupby("crop_year")["price_tk_quintal"].mean().sort_index()
        for y in s.index:
            if y - 1 in s.index:
                rows.append(dict(edition=ed, table=table, label=label, crop=crop, crop_year=y,
                                 dlog_price=float(np.log(s[y] / s[y - 1]))))
    ch = pd.DataFrame(rows)
    pref = {"harvest": 0, "farmers_monthly": 1}  # harvest-time price first when both exist
    ch["_p"] = ch["table"].map(pref)
    ch = ch.sort_values(["crop", "crop_year", "edition", "_p"], ascending=[True, True, False, True])
    return ch.groupby(["crop", "crop_year"]).head(1).drop(columns="_p")


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pdf-dir", default="data/external/bbs_yearbooks")
    args = ap.parse_args()
    paths = download(args.pdf_dir)
    district, prices = [], []
    for edition, path in sorted(paths.items()):
        lines = pdf_text(path)
        a, b, c = five_col_rows(edition, lines), three_year_rows(edition, lines), price_rows(edition, lines)
        print(f"{edition}: {len(a)} variety/wheat/potato rows, {len(b)} maize/tobacco/mustard rows, "
              f"{len(c)} prices", file=sys.stderr)
        district += a + b
        prices += c
    df = validate(pd.DataFrame(district))
    df = df[df["valid"]]
    best = latest(df, ["crop", "district", "crop_year"])
    best = best[["crop", "district", "crop_year", "area_ha", "production_mt_reported", "edition", "column"]]
    best = best.rename(columns={"production_mt_reported": "production_mt"}).sort_values(["crop", "district", "crop_year"])
    os.makedirs("data/raw", exist_ok=True)
    best.to_csv(DISTRICT_OUT, index=False)
    p = align_years(pd.DataFrame(prices).drop_duplicates().reset_index(drop=True))
    p.to_csv(PRICES_OUT, index=False)
    note = "Extracted by src/fetch/fetch_bbs_factors.py from the BBS Yearbook editions in bbs_yearbook_sources.csv"
    record(os.path.basename(DISTRICT_OUT), "BBS Yearbook of Agricultural Statistics",
           note + " (HYV/hybrid rice, wheat, potato, maize, tobacco, mustard by district; latest edition kept)")
    record(os.path.basename(PRICES_OUT), "BBS Yearbook of Agricultural Statistics",
           note + " (national harvest-time and farmers' monthly prices, Tk/quintal, every printed row with its edition)")
    cover = best.groupby("crop")["crop_year"].agg(["min", "max", "count"])
    print(cover.to_string(), file=sys.stderr)
    print(price_changes(p).pivot(index="crop_year", columns="crop", values="dlog_price").round(3).to_string(),
          file=sys.stderr)


if __name__ == "__main__":
    main()
