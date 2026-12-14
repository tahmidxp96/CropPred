"""District-season shock indicators from the free public sources fetched by
fetch_era5_daily.py and fetch_ndvi_cdr.py.

    python -m paper.shocks.build_indicators

Writes data/processed/shock_indicators.csv: one row per (district, season, year), where
year is the harvest year used in features.csv (Boro year Y = Dec Y-1 .. May Y).

Indicator groups (hypothesis in brackets)
* haor flash flood [Boro, haor]: upstream Meghalaya + Barak rainfall 15 Mar-15 May
  (total, max 5-day) and local max 3-day rain over the same window.
* inundation [Aus, Aman]: upstream Brahmaputra/Teesta/Ganges/Meghalaya rainfall
  (season total, max 5-day), local rain extremes, NDVI-detected surface-water fraction.
* cyclone [Aus, Aman, Boro, coastal]: max daily wind and days with strong wind (POWER
  10 m max wind >= 12 m/s, or ERA5 gust >= 17 m/s) at the district centroid, in the season.
* vegetation [all]: season peak and mean of 16-day district NDVI (clear-sky), plus the
  late-season NDVI.
"""
import json

import numpy as np
import pandas as pd
from shapely.geometry import shape, Point
from shapely.prepared import prep

from src.features import normalize_district_name, SEASON_MONTHS

SOURCES = {"power": ("data/raw/shocks/power_daily.csv.gz", "wind_max_10m", 12.0),
           "era5": ("data/raw/shocks/era5_daily.csv", "wind_gusts_10m_max", 17.0)}
NDVI = "data/interim/ndvi_cdr_bgd.npz"
GEO = "data/raw/shocks/bgd_adm3_geoboundaries_simplified.geojson"
OUT = "data/processed/shock_indicators.csv"
YEARS = range(2010, 2026)
SEASONS = ("Aus", "Aman", "Boro")
NAME_FIX = {"Khagrachari": "Khagrachhari", "Sirajgonj": "Sirajganj"}

# growth windows for NDVI (month, day) relative to harvest year
NDVI_WINDOW = {"Boro": ((-1, 12, 15), (0, 4, 30)), "Aus": ((0, 4, 15), (0, 8, 15)), "Aman": ((0, 7, 15), (0, 11, 30))}
LATE_WINDOW = {"Boro": ((0, 3, 15), (0, 4, 30)), "Aus": ((0, 7, 1), (0, 8, 15)), "Aman": ((0, 10, 1), (0, 11, 15))}
WATER_WINDOW = {"Boro": ((0, 3, 15), (0, 5, 15)), "Aus": ((0, 5, 1), (0, 8, 31)), "Aman": ((0, 7, 1), (0, 10, 31))}
HAOR_UP = ["up_meghalaya_cherrapunji", "up_meghalaya_shillong", "up_meghalaya_west_garo", "up_barak_silchar", "up_barak_manipur"]
BIG_RIVER_UP = ["up_brahmaputra_guwahati", "up_brahmaputra_dibrugarh", "up_teesta_sikkim", "up_ganges_patna",
                "up_ganges_farakka", "up_meghalaya_cherrapunji"]


def window(year, w):
    (o1, m1, d1), (o2, m2, d2) = w
    return pd.Timestamp(year + o1, m1, d1), pd.Timestamp(year + o2, m2, d2)


def season_months_window(year, season):
    mm = SEASON_MONTHS[season]
    (o1, m1), (o2, m2) = mm[0], mm[-1]
    return pd.Timestamp(year + o1, m1, 1), pd.Timestamp(year + o2, m2, 1) + pd.offsets.MonthEnd(0)


def roll_max(s, k):
    return float(s.rolling(k, min_periods=k).sum().max()) if len(s) >= k else np.nan


# ------------------------------------------------------------------ ERA5

def daily_indicators(source):
    path, wind, strong = SOURCES[source]
    e = pd.read_csv(path, parse_dates=["date"])
    e["point"] = e["point"].map(lambda p: p if p.startswith("up_") else normalize_district_name(p))
    up = e[e["point"].str.startswith("up_")].pivot(index="date", columns="point", values="precipitation_sum")
    haor_up = up[HAOR_UP].mean(axis=1)
    river_up = up[BIG_RIVER_UP].mean(axis=1)
    loc = e[~e["point"].str.startswith("up_")]
    rows = []
    for d, g in loc.groupby("point"):
        g = g.set_index("date").sort_index()
        for y in YEARS:
            for s in SEASONS:
                a, b = season_months_window(y, s)
                w = g.loc[a:b]
                ha, hb = window(y, WATER_WINDOW["Boro"])
                fa, fb = window(y, WATER_WINDOW[s])
                r = {"district": d, "year": y, "season": s,
                     "rain_max3d": roll_max(w["precipitation_sum"], 3),
                     "rain_days_gt50": int((w["precipitation_sum"] > 50).sum()),
                     "wind_max": float(w[wind].max()),
                     "wind_days_strong": int((w[wind] >= strong).sum())
                     }
                if s == "Boro":
                    r["haor_up_rain"] = float(haor_up.loc[ha:hb].sum())
                    r["haor_up_max5d"] = roll_max(haor_up.loc[ha:hb], 5)
                    r["local_preharvest_max3d"] = roll_max(g.loc[ha:hb, "precipitation_sum"], 3)
                else:
                    r["haor_up_rain"] = r["haor_up_max5d"] = r["local_preharvest_max3d"] = 0.0
                r["river_up_rain"] = float(river_up.loc[fa:fb].sum())
                r["river_up_max5d"] = roll_max(river_up.loc[fa:fb], 5)
                r["local_flood_max5d"] = roll_max(g.loc[fa:fb, "precipitation_sum"], 5)
                rows.append(r)
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ NDVI

def district_grid(lat, lon):
    gj = json.load(open(GEO))
    polys, names = [], []
    for f in gj["features"]:
        polys.append(shape(f["geometry"]))
        n = f["properties"].get("district_name") or ""
        names.append(normalize_district_name(NAME_FIX.get(n, n)) if n else "")
    matched = [i for i, n in enumerate(names) if n]
    for i, n in enumerate(names):          # unmatched upazilas: nearest matched polygon's district
        if not n:
            c = polys[i].representative_point()
            j = min(matched, key=lambda k: polys[k].distance(c))
            names[i] = names[j]
    prepared = [prep(p) for p in polys]
    bounds = [p.bounds for p in polys]
    grid = np.full((len(lat), len(lon)), "", dtype=object)
    for a, la in enumerate(lat):
        for b, lo in enumerate(lon):
            pt = Point(float(lo), float(la))
            for i, (x0, y0, x1, y1) in enumerate(bounds):
                if x0 <= lo <= x1 and y0 <= la <= y1 and prepared[i].contains(pt):
                    grid[a, b] = names[i]
                    break
    return grid


def composites(cube, dates):
    """16-day windows per calendar year (23 per year): per-pixel median of clear-sky NDVI."""
    d = pd.to_datetime(dates)
    key = d.year * 100 + ((d.dayofyear - 1) // 16)
    out, starts = [], []
    for k in np.unique(key):
        idx = np.where(key == k)[0]
        x = cube[idx].astype(np.float32)
        x[x == -9999] = np.nan
        with np.errstate(all="ignore"):
            out.append(np.nanmedian(x, axis=0) / 10000.0)
        starts.append(d[idx[0]])
    return np.stack(out), pd.DatetimeIndex(starts)


def ndvi_indicators():
    z = np.load(NDVI, allow_pickle=True)
    comp, starts = composites(z["ndvi"], z["dates"])
    sensor = pd.Series(z["sensor"], index=pd.to_datetime(z["dates"]))
    grid = district_grid(z["lat"], z["lon"])
    rows = []
    for dname in sorted(set(grid.ravel()) - {""}):
        m = grid == dname
        px = comp[:, m]                                  # windows x pixels
        valid = np.isfinite(px)
        land = np.nanmedian(px, axis=0) > 0.2           # pixels that are usually vegetated
        veg = np.where(valid[:, land], px[:, land], np.nan)
        with np.errstate(all="ignore"):
            veg_mean = np.nanmean(veg, axis=1)
            cover = valid[:, land].mean(axis=1)
            water = np.nansum(veg < 0.05, axis=1) / np.maximum(valid[:, land].sum(axis=1), 1)
        ts = pd.DataFrame({"ndvi": np.where(cover >= 0.3, veg_mean, np.nan),
                           "water": np.where(cover >= 0.3, water, np.nan), "cover": cover}, index=starts)
        for y in YEARS:
            for s in SEASONS:
                a, b = window(y, NDVI_WINDOW[s])
                la, lb = window(y, LATE_WINDOW[s])
                wa, wb = window(y, WATER_WINDOW[s])
                w, late, wat = ts.loc[a:b], ts.loc[la:lb], ts.loc[wa:wb]
                sens = sensor.loc[a:b]
                rows.append({"district": dname, "year": y, "season": s,
                             "ndvi_peak": float(w["ndvi"].max()), "ndvi_mean": float(w["ndvi"].mean()),
                             "ndvi_late": float(late["ndvi"].mean()),
                             "water_frac_max": float(wat["water"].max()), "water_frac_mean": float(wat["water"].mean()),
                             "ndvi_sensor": sens.mode().iloc[0] if len(sens) else ""})
    return pd.DataFrame(rows)


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", default="power", choices=list(SOURCES))
    a = ap.parse_args()
    e = daily_indicators(a.source)
    n = ndvi_indicators()
    out = e.merge(n, on=["district", "year", "season"], how="outer")
    out["daily_source"] = a.source
    out.to_csv(OUT, index=False)
    print("wrote", OUT, out.shape)
    print(out.describe().T.to_string())


if __name__ == "__main__":
    main()
