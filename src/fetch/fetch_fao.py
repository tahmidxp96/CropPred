"""Download FAOSTAT national rice (paddy) statistics for Bangladesh.

Writes data/raw/fao_national_rice.csv and records it in data/raw/MANIFEST.json.
There is no hard-coded fallback: if FAOSTAT cannot be reached the script stops with an
error, so approximate numbers can never be published as FAO data.

Usage: python -m src.fetch.fetch_fao [--start 2015] [--end 2024]
"""
import argparse
import os

import pandas as pd
import requests

from src.utils.manifest import record

URL = "https://fenixservices.fao.org/faostat/api/v1/en/data/QCL"
OUTPUT = "data/raw/fao_national_rice.csv"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start", type=int, default=2015)
    parser.add_argument("--end", type=int, default=2024)
    args = parser.parse_args()

    params = {
        "area": "16",  # Bangladesh
        "item": "27",  # Rice, paddy
        "year": ",".join(str(y) for y in range(args.start, args.end + 1)),
        "format": "JSON",
    }
    r = requests.get(URL, params=params, timeout=60)
    r.raise_for_status()
    items = r.json().get("data") or []
    if not items:
        raise RuntimeError("FAOSTAT returned no records")

    df = pd.DataFrame([
        {
            "year": int(it.get("Year", it.get("year"))),
            "element": it.get("Element", it.get("element")),
            "value": float(it.get("Value", it.get("value"))),
            "unit": it.get("Unit", it.get("unit")),
        }
        for it in items
    ])
    os.makedirs("data/raw", exist_ok=True)
    df.to_csv(OUTPUT, index=False)
    record(os.path.basename(OUTPUT), "FAOSTAT QCL API", f"area 16, item 27, {args.start}-{args.end}")
    print(f"Wrote {OUTPUT} ({len(df)} rows)")


if __name__ == "__main__":
    main()
