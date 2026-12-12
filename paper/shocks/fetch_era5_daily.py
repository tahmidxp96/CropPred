"""Daily ERA5 rainfall and wind gusts (Open-Meteo historical archive, ERA5 reanalysis,
CC BY 4.0) at the 64 district centroids and at upstream catchment points.

    python -m paper.shocks.fetch_era5_daily

Writes data/raw/shocks/era5_daily.csv (one row per point and day, 2009-01-01..2025-12-31).
Upstream points cover the catchments that drive Bangladesh river floods:
Meghalaya hills (haor flash floods), Barak, Assam Brahmaputra, Teesta and the Ganges.
"""
import os
import time

import pandas as pd
import requests

from src.utils.coordinates import DISTRICT_COORDINATES
from src.features import normalize_district_name

URL = "https://archive-api.open-meteo.com/v1/archive"
OUT = "data/raw/shocks/era5_daily.csv"
VARS = ["precipitation_sum", "wind_gusts_10m_max"]
CACHE = "data/interim/era5"
UPSTREAM = {
    "up_meghalaya_cherrapunji": (25.27, 91.73),
    "up_meghalaya_shillong": (25.57, 91.88),
    "up_meghalaya_west_garo": (25.52, 90.22),
    "up_barak_silchar": (24.83, 92.80),
    "up_barak_manipur": (24.80, 93.94),
    "up_brahmaputra_guwahati": (26.14, 91.74),
    "up_brahmaputra_dibrugarh": (27.47, 94.91),
    "up_teesta_sikkim": (27.33, 88.61),
    "up_ganges_patna": (25.59, 85.14),
    "up_ganges_farakka": (24.81, 87.92),
}


def points():
    p = {normalize_district_name(d): (v["lat"], v["lon"]) for d, v in DISTRICT_COORDINATES.items()}
    p.update(UPSTREAM)
    return p


def fetch(name, lat, lon):
    params = {"latitude": lat, "longitude": lon, "start_date": "2009-01-01", "end_date": "2025-12-31",
              "daily": ",".join(VARS), "timezone": "Asia/Dhaka", "models": "era5"}
    for attempt in range(12):
        try:
            r = requests.get(URL, params=params, timeout=180)
        except requests.RequestException as e:
            print(name, "retry after", e, flush=True)
            time.sleep(15 * (attempt + 1))
            continue
        if r.status_code == 200:
            d = r.json()["daily"]
            df = pd.DataFrame(d)
            df.insert(0, "point", name)
            return df
        print(name, "HTTP", r.status_code, r.text[:200], flush=True)
        time.sleep(60 * (attempt + 1))
    raise RuntimeError(f"{name}: failed after retries")


def main():
    # Open-Meteo's free tier is rate limited by data volume, so cache each point.
    os.makedirs(CACHE, exist_ok=True)
    frames = []
    for i, (name, (lat, lon)) in enumerate(points().items()):
        path = f"{CACHE}/{name}.csv"
        if not os.path.exists(path):
            fetch(name, lat, lon).to_csv(path, index=False)
            time.sleep(2)
        frames.append(pd.read_csv(path))
        print(i, name, len(frames[-1]), flush=True)
    out = pd.concat(frames).rename(columns={"time": "date"})
    out.to_csv(OUT, index=False)
    print("wrote", OUT, len(out))


if __name__ == "__main__":
    main()
