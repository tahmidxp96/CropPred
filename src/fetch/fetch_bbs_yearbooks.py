"""Download the BBS Yearbooks of Agricultural Statistics and extract district rice yields.

Source: Bangladesh Bureau of Statistics, "Yearbook of Agricultural Statistics of
Bangladesh", editions 2012-2025, listed at
https://bbs.gov.bd/pages/static-pages/6922e0d6933eb65569e28cbf
(the 2021 edition's link is broken; its two crop years are covered by the 2020 and 2022
editions).

Each edition has, for Aus, Aman and Boro, a "Total" table (local + HYV + hybrid) with one
row per district and two crop years: area (acres, hectares), yield (maund/acre, t/ha) and
production (metric tons). The text layer is read with `pdftotext -layout` (poppler).

Every crop year appears in two editions: as the current year (first estimate) and as the
previous year in the next edition (revised). The revised figure is kept when it exists;
the difference between the two is reported in the extraction log.

Harvest-year convention (matches src/features.SEASON_MONTHS): for crop year Y-(Y+1),
Aus and Aman are harvested in calendar year Y and Boro in Y+1.

Usage:
    python -m src.fetch.fetch_bbs_yearbooks              # download (cached) + extract
    python -m src.fetch.fetch_bbs_yearbooks --pdf-dir DIR  # PDFs already downloaded

Writes data/raw/bbs_yearbook_district_rice.csv (all extracted rows with provenance) and
data/raw/bbs_crop_yield.csv (pipeline labels, source="BBS").
"""
import argparse
import difflib
import hashlib
import os
import re
import subprocess
import sys

import pandas as pd
import requests

from src.features import normalize_district_name
from src.utils.coordinates import DISTRICT_COORDINATES
from src.utils.manifest import record

_B = "https://objectstorage.ap-dcc-gazipur-1.oraclecloud15.com/n/axvjbnqprylg/b/V2Ministry/o/office-bbs"
YEARBOOK_URLS = {
    2012: f"{_B}/2024/12/11a0d621571a41bf85f5dbf66b2cff6f.pdf",
    2013: f"{_B}/2024/12/ec3f36dfee9c4adf99cc82f248da2a4a.pdf",
    2014: f"{_B}/2024/12/1aa452d6da76465cb14f36ab494c48a1.pdf",
    2015: f"{_B}/2024/12/f393ed9d22e94303ae27f41ff5ef05ad.pdf",
    2016: f"{_B}/2024/12/2392443cc06247a0a01094c57cc0b46f.pdf",
    2017: f"{_B}/2024/12/44df01e1fa7e442496cdc35cc9dae0ab.pdf",
    2018: f"{_B}/2024/12/14091496465c4fc49d5adc56c459f057.pdf",
    2019: f"{_B}/2024/12/2dd420c42e2544ea8b556b683d73fab3.pdf",
    2020: f"{_B}/2024/12/4b0a4874dbbf461eb7aebb0a64348c1f.pdf",
    2022: f"{_B}/2024/12/85216bc379fa443e837ffac3052a45dc.pdf",
    2023: f"{_B}/2024/12/d09f33a6167a46fd980e5797749de63d.pdf",
    2024: f"{_B}/2024/12/58f325576f9a47cc91e7d227e336e40f.pdf",
    2025: f"{_B}/2026/5/cfb80ec8-1c7f-4632-8a59-7649b6ac7ffe.pdf",
}

EXTRACT_OUT = "data/raw/bbs_yearbook_district_rice.csv"
LABELS_OUT = "data/raw/bbs_crop_yield.csv"
SOURCES_OUT = "data/raw/bbs_yearbook_sources.csv"

# Header of the season's "Total" table, by season.
TOTAL_HEADER = {
    "Aus": re.compile(r"Table.*Aus.*TOTAL\s*=", re.I),
    "Aman": re.compile(r"Table.*Total\s*Aman", re.I),
    "Boro": re.compile(r"Table.*Total\s*(Boro|\(\s*Local\s*\+\s*HYV\s*\+\s*Hybrid)", re.I),
}
FY = re.compile(r"(20\d\d)\s*-\s*(20)?(\d\d)")
NUM = r"\d[\d,]*(?:\.\d+)?"
# optional serial number, a name, then the numbers
ROW = re.compile(rf"^\s*(?:\d{{1,3}}\s+)?([A-Za-z][A-Za-z.'’`\- ]*?)\s+((?:{NUM}\s+){{8}}{NUM}.*)$")
NAME_ONLY = re.compile(r"^\s*(?:\d{1,3}\s+)?([A-Za-z][A-Za-z.'’`\- ]+?)\s*$")
NUMS_ONLY = re.compile(rf"^\s*(?:\d{{1,3}}\s{{3,}})?((?:{NUM}\s+){{8}}{NUM}.*)$")
SKIP_NAMES = re.compile(r"division|bangladesh|total|reg\w*n$", re.I)
# Name fragments that pdftotext splits over two lines.
PARTIAL = {"chapai": "Chapainawabganj", "chapainawab": "Chapainawabganj"}


_KEYS = {re.sub(r"[^a-z]", "", d.lower()): d for d in DISTRICT_COORDINATES}
RAW_NAME_MAP = {}  # fuzzy matches, printed for review


def download(pdf_dir):
    os.makedirs(pdf_dir, exist_ok=True)
    paths = {}
    for edition, url in YEARBOOK_URLS.items():
        path = os.path.join(pdf_dir, f"bbs_agri_yearbook_{edition}.pdf")
        if not os.path.exists(path) or os.path.getsize(path) == 0:
            print(f"downloading {edition} ...", file=sys.stderr)
            r = requests.get(url, timeout=600)
            r.raise_for_status()
            if not r.content.startswith(b"%PDF"):
                raise RuntimeError(f"{edition}: not a PDF")
            with open(path, "wb") as f:
                f.write(r.content)
        paths[edition] = path
    return paths


def pdf_text(path):
    return subprocess.run(["pdftotext", "-layout", path, "-"], check=True,
                          capture_output=True, text=True).stdout.splitlines()


def canonical(name):
    raw = re.sub(r"\s+", " ", name.replace("’", "'")).strip()
    key = re.sub(r"[^a-z]", "", raw.lower())
    if key in PARTIAL:
        return PARTIAL[key]
    region = re.sub(r"\s*reg\w*n$", "", raw, flags=re.I)
    d = normalize_district_name(region)
    if d in DISTRICT_COORDINATES:
        return d
    extra = {"maulavibazar": "Moulvibazar", "munsigonj": "Munshiganj", "manikgonj": "Manikganj",
             "sunamgonj": "Sunamganj", "hobigonj": "Habiganj", "habigonj": "Habiganj",
             "narshingdi": "Narsingdi", "narsingdi": "Narsingdi", "narayangonj": "Narayanganj",
             "kishorgonj": "Kishoreganj", "kishoregonj": "Kishoreganj", "gopalgonj": "Gopalganj",
             "sirajgonj": "Sirajganj", "jhalakati": "Jhalokati", "jhallokati": "Jhalokati",
             "jhalokathi": "Jhalokati", "khagrachari": "Khagrachhari", "netrokona": "Netrokona",
             "netrakona": "Netrokona", "chapainababganj": "Chapainawabganj",
             "chapainawabgonj": "Chapainawabganj", "nawabgonj": "Chapainawabganj",
             "laksmipur": "Lakshmipur", "lakshmipur": "Lakshmipur", "laxmipur": "Lakshmipur",
             "jaipurhat": "Joypurhat", "joypurhat": "Joypurhat", "panchagar": "Panchagarh",
             "thakurgoan": "Thakurgaon", "nilphamary": "Nilphamari", "lalmonirhat": "Lalmonirhat",
             "coxsbazar": "Cox's Bazar", "rangamati": "Rangamati", "bandarban": "Bandarban",
             "moulvibazar": "Moulvibazar", "chuadanga": "Chuadanga", "jhinaidah": "Jhenaidah",
             "jhenaidaha": "Jhenaidah", "jhenidah": "Jhenaidah", "bagherhat": "Bagerhat",
             "potuakhali": "Patuakhali", "borguna": "Barguna", "chattagram": "Chattogram",
             "jhalakathi": "Jhalokati", "jhalakati": "Jhalokati", "coxbazar": "Cox's Bazar",
             "kustia": "Kushtia", "moulavibazar": "Moulvibazar", "maulvibazar": "Moulvibazar"}
    key = re.sub(r"[^a-z]", "", region.lower())
    if key in extra:
        return extra[key]
    # remaining spelling variants ("Noagaon", "Mymenshing", ...): closest canonical name
    match = difflib.get_close_matches(key, list(_KEYS), n=1, cutoff=0.8)
    if match:
        RAW_NAME_MAP[raw] = _KEYS[match[0]]
        return _KEYS[match[0]]
    return None


def parse_numbers(s):
    return [float(x.replace(",", "")) for x in re.findall(NUM, s)]


def extract_edition(edition, lines, headers=None, required=True):
    """Rows from the three Total tables of one yearbook edition.

    `headers` maps a label (stored in the `season` column) to the regex of its table
    header; other tables with the same layout (HYV Aus, hybrid Boro, wheat, potato) are
    read by src/fetch/fetch_bbs_factors.py. With required=False a missing table is skipped.
    """
    rows = []
    for season, header in (headers or TOTAL_HEADER).items():
        starts = [i for i, l in enumerate(lines) if header.search(l)]
        if not starts:
            if not required:
                continue
            raise RuntimeError(f"{edition} {season}: Total table not found")
        seen = {}
        for start in starts:
            # crop years from the header block
            block = " ".join(lines[start:start + 6])
            fys = [int(m.group(1)) for m in FY.finditer(block)]
            years = sorted(set(fys))[-2:]
            if len(years) == 1:
                years = [years[0] - 1, years[0]]
            if len(years) != 2 or years[1] - years[0] != 1:
                raise RuntimeError(f"{edition} {season}: cannot read crop years at line {start}")
            end = start + 1
            while end < len(lines) and end - start < 300 and not (
                    lines[end].lstrip().startswith("Table") and not header.search(lines[end])):
                end += 1
            region_rows = {}
            pending, pending_at = None, -9
            for j, line in enumerate(lines[start + 1:end]):
                m = ROW.match(line)
                if not m:
                    nm = NAME_ONLY.match(line)
                    nums_only = NUMS_ONLY.match(line)
                    if nm and not nums_only:
                        pending, pending_at = nm.group(1), j
                        continue
                    if nums_only and pending and j - pending_at <= 2 and len(parse_numbers(line)) >= 9:
                        name, rest = pending, nums_only.group(1)  # name printed on its own line
                        pending = None
                    else:
                        continue
                else:
                    name, rest = m.group(1).strip(), m.group(2)
                nums = parse_numbers(rest)
                if len(nums) < 9:
                    continue
                is_region = bool(re.search(r"reg\w*n\s*$", name, re.I))
                if not is_region and SKIP_NAMES.search(name):
                    continue
                d = canonical(name)
                if d is None:
                    continue
                rec = []
                for k, fy in enumerate(years):
                    a_ac, a_ha, y_md, y_t = nums[5 * k: 5 * k + 4]
                    prod = nums[5 * k + 4] if len(nums) > 5 * k + 4 else float("nan")
                    rec.append(dict(edition=edition, season=season, district=d, crop_year=fy,
                                    area_acres=a_ac, area_ha=a_ha, yield_maund_acre=y_md,
                                    yield_tha=y_t, production_mt_reported=prod,
                                    column="previous" if k == 0 else "current",
                                    from_region_row=is_region))
                (region_rows if is_region else seen).setdefault(d, rec)  # first row wins: a division
                # total whose 'Division' label wrapped to the next line comes after its districts
            for d, rec in region_rows.items():
                seen.setdefault(d, rec)  # single-district regions (Bandarban, Rangamati, ...)
        for rec in seen.values():
            rows.extend(rec)
    return rows


MAUND_KG = 37.3242
ACRES_PER_HA = 2.47105


def clean(df):
    """Check each extracted record against itself and mark the ones to keep.

    A table row gives the same quantity three ways (area in acres and hectares; yield in
    maund/acre and t/ha; production), so a record whose numbers were shifted or misread
    in the PDF text does not agree with itself and is dropped.
    """
    df = df.copy()
    calc = df["area_ha"] * df["yield_tha"]
    prod_ok = (df["production_mt_reported"] - calc).abs() <= 0.03 * calc + 10
    # printed yield 0.000 with real area and production: take production / area
    zero_yield = (df["yield_tha"] == 0) & (df["area_ha"] > 0) & (df["production_mt_reported"] > 0)
    df.loc[zero_yield, "yield_tha"] = (df["production_mt_reported"] / df["area_ha"]).round(3)
    maund_tha = df["yield_maund_acre"] * MAUND_KG * ACRES_PER_HA / 1000
    maund_ok = (maund_tha - df["yield_tha"]).abs() <= 0.04 * df["yield_tha"]
    ratio_ok = ((df["area_acres"] / df["area_ha"].where(df["area_ha"] > 0) - ACRES_PER_HA).abs() <= 0.05) \
        | (df["area_ha"] < 100)
    range_ok = df["yield_tha"].between(0.3, 9.0) & (df["area_ha"] > 0)
    df["valid"] = range_ok & (ratio_ok | prod_ok) & (prod_ok | maund_ok | zero_yield)
    # production: as printed when it agrees with area x yield (it can wrap onto the next
    # line in the PDF text and lose digits), otherwise area x yield
    df["production_mt"] = df["production_mt_reported"].where(prod_ok | zero_yield, calc.round())
    df["production_recomputed"] = ~(prod_ok | zero_yield)
    return df


def build_labels(df):
    df = df[df["valid"]].copy()
    df["year"] = df["crop_year"] + (df["season"] == "Boro").astype(int)
    df["rank"] = (df["column"] == "previous").astype(int)  # revised figures win
    df = df.sort_values(["district", "season", "crop_year", "rank", "edition"])
    best = df.groupby(["district", "season", "crop_year"]).tail(1)
    first = df[df["column"] == "current"].set_index(["district", "season", "crop_year"])["yield_tha"]
    best = best.set_index(["district", "season", "crop_year"])
    best["yield_first_estimate"] = first.reindex(best.index)
    best = best.reset_index()
    labels = pd.DataFrame({
        "district": best["district"], "year": best["year"], "season": best["season"],
        "area_ha": best["area_ha"], "production_mt": best["production_mt"],
        "yield_mtha": (best["production_mt"] / best["area_ha"]).round(3),
        "source": "BBS",
        "source_ref": "BBS Yearbook of Agricultural Statistics " + best["edition"].astype(str)
        + " (" + best["column"] + " year column), crop year " + best["crop_year"].astype(str)
        + "-" + (best["crop_year"] + 1).astype(str).str[-2:],
    })
    return labels.sort_values(["district", "year", "season"]), best


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pdf-dir", default="data/external/bbs_yearbooks")
    args = ap.parse_args()
    paths = download(args.pdf_dir)
    rows, sources = [], []
    for edition, path in sorted(paths.items()):
        r = extract_edition(edition, pdf_text(path))
        digest = sha256(path)
        print(f"{edition}: {len(r)} rows, sha256 {digest[:12]}", file=sys.stderr)
        sources.append({"edition": edition, "url": YEARBOOK_URLS[edition], "sha256": digest})
        rows.extend(r)
    pd.DataFrame(sources).to_csv(SOURCES_OUT, index=False)
    df = clean(pd.DataFrame(rows))
    os.makedirs("data/raw", exist_ok=True)
    df.to_csv(EXTRACT_OUT, index=False)
    labels, best = build_labels(df)
    labels.to_csv(LABELS_OUT, index=False)
    note = (f"Extracted by src/fetch/fetch_bbs_yearbooks.py from {len(sources)} editions (2012-2025) of the BBS "
            f"Yearbook of Agricultural Statistics; PDF URLs and SHA-256 in bbs_yearbook_sources.csv")
    record(os.path.basename(EXTRACT_OUT), "BBS Yearbook of Agricultural Statistics", note)
    record(os.path.basename(SOURCES_OUT), "BBS Yearbook of Agricultural Statistics", "PDF URLs and checksums")
    record(os.path.basename(LABELS_OUT), "BBS", note + "; revised figure kept where two editions report a year")
    diff = (best["yield_tha"] - best["yield_first_estimate"]).abs()
    print(f"labels: {len(labels)} rows, harvest years {labels.year.min()}-{labels.year.max()}, "
          f"{labels.district.nunique()} districts; revised vs first estimate: "
          f"median |diff| {diff.median():.3f} t/ha, max {diff.max():.3f}", file=sys.stderr)


if __name__ == "__main__":
    main()
