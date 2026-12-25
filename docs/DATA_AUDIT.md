# Audit of the supplied raw data files (December 2026)

Nine files from the project owner's local folder were checked to find real district rice yields for 2015–2023. **None of them contains real district yields for 2015–2023.** (Superseded: see the update at the end. The model now uses the BBS yearbooks.)

| File | What it is | Real? | Used now |
| --- | --- | --- | --- |
| `bbs_crop_yield.csv` | 64 districts × 3 seasons × 2015–2023 | **No.** Byte-identical to the output of `src/fetch/simulate_bbs.py` (seed 42) | Labels (simulated, flagged on the site) |
| `nasa_weather.csv` | NASA POWER monthly, 64 districts, 2015–2024 | Yes | Weather input (identical to `data/raw/nasa_weather.csv`) |
| `fao_national_rice.csv` | National rice area/production/yield 2015–2023 | **No.** Value-for-value equal to the old hard-coded `FAO_FALLBACK_DATA` table, i.e. what `fetch_fao.py` wrote when the API failed | Shown as approximate reference only |
| `Dataset_BBS.csv` | 64 districts, 2014–2024, area and production | Plausibly real, but vegetables only (onion, cauliflower, cabbage, tomato, radish, laushak, garlic, beans). No rice | Not used |
| `crop_1995_2004.csv` | Aus rice, 11 old "greater" districts, 1995–2004, acres and long tons | Looks like real BBS records | Committed to `data/raw/`; shown in the explorer with quality flags; not a model input |
| `crop_2005_2014.csv` | Aus/Aman/Boro, 17 greater districts, 2005–2014 (2005 partial) | Looks like real BBS records | Same as above |
| `Bangladesh_Agroclimatic_Crop_Yield_2000-2024.csv` | Annual "crop yield" and weather summaries for 6 of 8 divisions | Origin unknown; serious inconsistencies (below) | Committed to `data/raw/`; not a model input |
| `noaa_oni.csv`, `oni_raw.txt` | NOAA Oceanic Niño Index | Yes | Not a model input |

## Problems found

**1995–2014 district records**
- Cumilla 1996 Aus: 30,821 acres and 162,080 t, a yield of 13.2 t/ha (production probably has an extra digit).
- Noakhali 2008 Boro: 1,331,128 acres (yield 0.40 t/ha); Khulna 2012 Boro: 1,115,081 acres (0.39 t/ha). Areas look like a digit was added.
- Rangpur Aus 2006, 2008–2010 and 2013 are zero, and 2007 is blank.
- Districts are the pre-1984 greater districts (17), so they do not map one-to-one onto today's 64.

These rows are kept as supplied and marked in `quality_flag` in `public/data/historical_crop_raw.json`.

**Division table (2000–2024)**
- Only Barishal, Chittagong, Khulna, Rajshahi, Rangpur and Sylhet; Dhaka and Mymensingh are missing.
- Areas jump in ways real rice area does not: Khulna 539k ha (2008) → 146k (2009) → 585k (2011); Rangpur 373k → 666k → 439k (2005–2008); Barishal 135k → 43k (2022–2023); Sylhet 247k in 2017 between ~420k years. Barishal's 43k–148k ha is far below its actual rice area.
- Khulna 2020 yield 2.64 t/ha sits between 4.39 and 4.26.
- "Precipitation Corrected Sum" ranges from 28 to 1,329 and does not behave like an annual rainfall total.

## Does weather add skill on the real data that exists?

> Superseded by the test on the BBS yearbook yields, where weather adds no detectable skill
> ([paper/README.md](../paper/README.md)).

A rough check on the division table (rolling CV, validating 2012–2024 on earlier years, the same trend + weather-anomaly model as the pipeline):

| Predictor | RMSE (t/ha) |
| --- | --- |
| Last year's yield | 0.303 |
| Trend + 0.5 × weather effect | 0.338 |
| Trend only | 0.344 |
| Division average | 0.640 |

Weather improves on the trend by about 2%, but last year's yield beats both, because the series has level shifts that a straight trend cannot follow. Given the inconsistencies above, this is weak evidence either way.

## What would unblock real labels

1. District Aus/Aman/Boro area and production for 2015 onward from the BBS *Yearbook of Agricultural Statistics* (district tables), saved in the format `src/fetch/import_bbs.py` expects.
2. Or, to use the 2005–2014 greater-district records: fetch NASA POWER for 2004–2014 (`python -m src.fetch.fetch_nasa --start 2004 --end 2014`) and add greater-district centroids, so the pipeline can train on those years.
3. A real FAOSTAT pull: `python -m src.fetch.fetch_fao`.

## Update (December 2026): real district yields found and imported

The district yields now come from the official BBS *Yearbook of Agricultural Statistics* PDFs (editions 2012–2025), extracted by `src/fetch/fetch_bbs_yearbooks.py`. Two other candidate sources were checked:

- **Hugging Face `Zulqarnain/bangladesh-rice-yield-source-data`** (`bbs_master_1970_2024_district_season.csv`). The "BBS Historical (1969–2014)" rows (1970–2011, up to 58 districts) look plausible and match `crop_2005_2014.csv` for 2009–2011, apart from two single-digit differences (Jessore Aman 2010 area, Bogura Boro 2011 area). The "BBS Modern Excel (2012–2024)" rows are unusable: yields of 0.05–0.16 t/ha (about 30× too low), inflated areas, values only for 2015–2019, and half of 2015 blank. Not used.
- **Mendeley Data doi:10.17632/h94z4ftts2.1** (BRRI compilation of the BBS yearbooks, 2015-16 to 2023-24, CC BY 4.0). It agrees exactly with the yearbook extraction for 97.8% of matched rows. The rest are pairs of district rows swapped in the compilation (Narsingdi/Narayanganj, Meherpur/Moulvibazar). Used as a cross-check only.

Details and results: [REAL_DATA_RESULTS.md](REAL_DATA_RESULTS.md).
