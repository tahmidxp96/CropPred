"""Daily NASA POWER rainfall and maximum wind (MERRA-2 based; free, no key) at the 64
district centroids and the upstream catchment points listed in fetch_era5_daily.py.

    python -m paper.shocks.fetch_power_daily

Writes data/raw/shocks/power_daily.csv.gz with columns point, date, precipitation_sum,
wind_max_10m, wind_max_50m (2009-01-01..2025-12-31). This is the primary daily source:
the Open-Meteo ERA5 archive hit its shared daily quota part-way (see fetch_era5_daily.py).
"""
import os
import time

import pandas as pd
import requests

from paper.shocks.fetch_era5_daily import points

URL = "https://power.larc.nasa.gov/api/temporal/daily/point"
OUT = "data/raw/shocks/power_daily.csv.gz"
CACHE = "data/interim/power_daily"
MAP = {"PRECTOTCORR": "precipitation_sum", "WS10M_MAX": "wind_max_10m", "WS50M_MAX": "wind_max_50m"}


def fetch(name, lat, lon):
    params = {"parameters": ",".join(MAP), "community": "AG", "latitude": lat, "longitude": lon,
              "start": "20090101", "end": "20251231", "format": "JSON"}
    for attempt in range(8):
        try:
            r = requests.get(URL, params=params, timeout=180)
            if r.status_code == 200:
                p = r.json()["properties"]["parameter"]
                df = pd.DataFrame({MAP[k]: pd.Series(v) for k, v in p.items()})
                df.index = pd.to_datetime(df.index, format="%Y%m%d")
                df = df.where(df > -900)
                df = df.rename_axis("date").reset_index()
                df.insert(0, "point", name)
                return df
            print(name, "HTTP", r.status_code, r.text[:200], flush=True)
        except requests.RequestException as e:
            print(name, "retry after", e, flush=True)
        time.sleep(10 * (attempt + 1))
    raise RuntimeError(f"{name}: failed")


def main():
    os.makedirs(CACHE, exist_ok=True)
    frames = []
    for i, (name, (lat, lon)) in enumerate(points().items()):
        path = f"{CACHE}/{name}.csv"
        if not os.path.exists(path):
            fetch(name, lat, lon).to_csv(path, index=False)
        frames.append(pd.read_csv(path))
        print(i, name, len(frames[-1]), flush=True)
    out = pd.concat(frames)
    out.to_csv(OUT, index=False)
    print("wrote", OUT, out.shape)


if __name__ == "__main__":
    main()
