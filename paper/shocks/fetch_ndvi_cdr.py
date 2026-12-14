"""Daily NOAA Climate Data Record NDVI (AVHRR v5 to 2013, VIIRS v1 from 2014; 0.05 deg)
from the NOAA Open Data bucket on AWS (s3://noaa-cdr-ndvi-pds), cut to Bangladesh.

    python -m paper.shocks.fetch_ndvi_cdr [--workers 16]

Reads only the HDF5 chunks covering Bangladesh (byte ranges), keeps NDVI on clear-sky
pixels (cloud and cloud-shadow flags off), and writes a cube to
data/interim/ndvi_cdr_bgd.npz: ndvi[int16, day, lat, lon] (-9999 = missing), dates,
lat, lon, sensor.
"""
import argparse
import datetime as dt
import os
import re
from concurrent.futures import ProcessPoolExecutor

import fsspec
import numpy as np
import requests
import xarray as xr

BUCKET = "https://noaa-cdr-ndvi-pds.s3.amazonaws.com"
OUT = "data/interim/ndvi_cdr_bgd.npz"
LAT = slice(26.72, 20.48)
LON = slice(87.98, 92.77)
# fixed 0.05-degree cell centres; every sensor's grid is snapped onto these
LATS = np.round(np.arange(26.675, 20.5, -0.05), 3)
LONS = np.round(np.arange(88.025, 92.75, 0.05), 3)
CACHE = "data/interim/ndvi_days"

START, END = dt.date(2009, 10, 1), dt.date(2025, 12, 31)


def list_keys(year):
    keys, token = [], None
    while True:
        p = {"list-type": 2, "prefix": f"data/{year}/", "max-keys": 1000}
        if token:
            p["continuation-token"] = token
        t = requests.get(BUCKET + "/", params=p, timeout=60).text
        keys += re.findall(r"<Key>([^<]+\.nc)</Key>", t)
        m = re.search(r"<NextContinuationToken>([^<]+)</NextContinuationToken>", t)
        if not m:
            return keys
        token = m.group(1)


def date_of(key):
    m = re.search(r"_(\d{8})_c\d+\.nc$", key)
    return dt.datetime.strptime(m.group(1), "%Y%m%d").date()


def clear_mask(qa, avhrr):
    qa = qa.astype(np.int64) & 0xFFFF
    if avhrr:   # bit 1 cloudy, bit 2 cloud shadow
        return (qa & 0b110) == 0
    # VIIRS: bits 0-1 cloud state (0 confident clear, 1 probably clear), bit 2 shadow, bit 10 cloud flag
    return ((qa & 0b11) <= 1) & ((qa & 4) == 0) & ((qa & 1024) == 0)


def read_day(key):
    path = f"{CACHE}/{os.path.basename(key)}.npy"
    if os.path.exists(path):
        return np.load(path), LATS, LONS
    url = f"{BUCKET}/{key}"
    for attempt in range(4):
        try:
            with fsspec.open(url, block_size=2 ** 18, cache_type="bytes") as f:
                ds = xr.open_dataset(f, engine="h5netcdf", mask_and_scale=True)
                s = ds[["NDVI", "QA"]].sel(latitude=LAT, longitude=LON).load()
                s = s.reindex(latitude=LATS, longitude=LONS, method="nearest", tolerance=0.02)
                n = s["NDVI"].values[0]
                q = np.nan_to_num(s["QA"].values[0], nan=2).astype(np.int64)
                lat, lon = LATS, LONS
            ok = clear_mask(q, "AVHRR" in key) & np.isfinite(n)
            out = np.where(ok, np.round(n * 10000), -9999).astype(np.int16)
            np.save(path, out)
            return out, lat, lon
        except Exception as e:  # network hiccup: retry
            err = e
    print("FAILED", key, err, flush=True)
    return None, None, None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=16)
    a = ap.parse_args()
    os.makedirs(CACHE, exist_ok=True)
    keys = []
    for y in range(START.year, END.year + 1):
        keys += [k for k in list_keys(y) if START <= date_of(k) <= END]
    by_date = {}
    for k in sorted(keys):      # one file per day; prefer the latest processing
        by_date[date_of(k)] = k
    dates = sorted(by_date)
    print(len(dates), "days", flush=True)
    res = [None] * len(dates)
    with ProcessPoolExecutor(a.workers) as ex:
        for i, r in enumerate(ex.map(read_day, [by_date[d] for d in dates], chunksize=4)):
            res[i] = r
            if i % 200 == 0:
                print(i, dates[i], flush=True)
    good = [i for i, r in enumerate(res) if r[0] is not None]
    lat, lon = res[good[0]][1], res[good[0]][2]
    cube = np.stack([res[i][0] for i in good])
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    np.savez_compressed(OUT, ndvi=cube, dates=np.array([str(dates[i]) for i in good]), lat=lat, lon=lon,
                        sensor=np.array([by_date[dates[i]].split("/")[-1].split("_")[0] + "_" +
                                         by_date[dates[i]].split("/")[-1].split("_")[3] for i in good]))
    print("wrote", OUT, cube.shape, "missing days", len(dates) - len(good))


if __name__ == "__main__":
    main()
