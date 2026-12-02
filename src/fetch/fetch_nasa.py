"""Download monthly NASA POWER weather for every district centroid.

Writes data/raw/nasa_weather.csv and records it in data/raw/MANIFEST.json.
There is no offline fallback: if the API cannot be reached, or returns missing values,
the script stops with an error instead of writing made-up weather.

Usage: python -m src.fetch.fetch_nasa [--start 2014] [--end 2024]

Weather for the 2005-2014 district records (only the districts in that table):
    python -m src.fetch.fetch_nasa --start 2004 --end 2014 --historical
"""
import argparse
import os
import time

import pandas as pd
import requests

from src.utils.coordinates import DISTRICT_COORDINATES
from src.utils.manifest import record

URL = "https://power.larc.nasa.gov/api/temporal/monthly/point"
OUTPUT = "data/raw/nasa_weather.csv"
HISTORICAL_OUTPUT = "data/raw/nasa_weather_2004_2014.csv"

# POWER parameter -> column name. The API accepts at most 10 parameters per request.
PARAMS = {
    "T2M": "temp_c",
    "T2M_MAX": "temp_max_c",
    "T2M_MIN": "temp_min_c",
    "PRECTOTCORR": "rain_mm_day",
    "RH2M": "rh_pct",
    "ALLSKY_SFC_PAR_TOT": "solar_mj_m2_day",
    "GWETTOP": "gwettop",
    "GWETROOT": "gwetroot",
    "WS2M": "wind_speed",
    "TS": "earth_skin_temp",
    "EVLAND": "evland",
    "T2MDEW": "dew_point_temp",
    "QV2M": "specific_humidity",
    "ALLSKY_SFC_SW_DWN": "solar_irradiance",
    "WS50M": "wind_speed_50m",
}
MISSING = -999.0


class FetchError(RuntimeError):
    pass


def _get(params, retries=3):
    for attempt in range(1, retries + 1):
        try:
            r = requests.get(URL, params=params, timeout=60)
            if r.status_code == 200:
                return r.json()["properties"]["parameter"]
            err = f"HTTP {r.status_code}"
        except (requests.RequestException, KeyError, ValueError) as e:
            err = str(e)
        print(f"  attempt {attempt} failed: {err}")
        time.sleep(2.0 * attempt)
    raise FetchError(f"NASA POWER request failed after {retries} attempts: {err}")


def fetch_district(district, info, start, end):
    names = list(PARAMS)
    data = {}
    for chunk in (names[:8], names[8:]):
        data.update(_get({
            "parameters": ",".join(chunk), "community": "AG",
            "longitude": info["lon"], "latitude": info["lat"],
            "start": str(start), "end": str(end), "format": "JSON",
        }))
    records = []
    for key in sorted(data["T2M"]):
        if len(key) != 6 or key.endswith("13"):  # skip annual means (YYYY13)
            continue
        row = {"district": district, "year": int(key[:4]), "month": int(key[4:])}
        for param, col in PARAMS.items():
            value = data.get(param, {}).get(key)
            if value is None or value == MISSING:
                raise FetchError(f"{district} {key}: {param} is missing in the NASA POWER response")
            row[col] = value
        records.append(row)
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    # Start one year early so Boro has the December before its first harvest year.
    parser.add_argument("--start", type=int, default=2014)
    parser.add_argument("--end", type=int, default=2024)
    parser.add_argument("--historical", action="store_true",
                        help=f"only the districts in the 2005-2014 records, written to {HISTORICAL_OUTPUT}")
    args = parser.parse_args()

    districts = DISTRICT_COORDINATES
    output = OUTPUT
    if args.historical:
        from src.process.historical_labels import load_historical_labels
        names = set(load_historical_labels()["district"])
        districts = {d: info for d, info in DISTRICT_COORDINATES.items() if d in names}
        output = HISTORICAL_OUTPUT

    os.makedirs("data/raw", exist_ok=True)
    rows = []
    for i, (district, info) in enumerate(districts.items(), 1):
        print(f"[{i}/{len(districts)}] {district}")
        rows.extend(fetch_district(district, info, args.start, args.end))
        time.sleep(1.0)
    df = pd.DataFrame(rows)
    df.to_csv(output, index=False)
    record(os.path.basename(output), "NASA POWER monthly point API", f"{args.start}-{args.end}, community AG")
    print(f"Wrote {output} ({len(df)} rows)")


if __name__ == "__main__":
    main()
