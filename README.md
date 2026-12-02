# CropPred: district rice yield estimates for Bangladesh

[![Deploy static content to Pages](https://github.com/tahmidxp96/CropPred/actions/workflows/deploy.yml/badge.svg)](https://github.com/tahmidxp96/CropPred/actions/workflows/deploy.yml)
[![Live Site](https://img.shields.io/badge/Visit_Live_Page-Github-pages)](https://tahmidxp96.github.io/CropPred/)

CropPred estimates rice yields for Bangladesh's 64 districts and three seasons (Aus, Aman, Boro) from NASA POWER weather, and publishes the results as a static Next.js site on GitHub Pages.

> **Status: demo data.** The yield labels in `data/raw/bbs_crop_yield.csv` are **simulated** by
> `src/fetch/simulate_bbs.py` (season base × district factor × national year factor × 2% noise). They are not
> BBS yearbook figures and do not depend on weather, so the accuracy numbers below test the pipeline, not
> real-world skill. The weather is real. To use real yields, see [Importing real BBS yields](#importing-real-bbs-yields).
> The site shows a banner while the labels are simulated.

## How it works

```
yield(district, season, year) = trend(district, season, year) + w × weather_effect(season anomalies)
```

1. **Seasonal weather.** Monthly NASA POWER data at each district centroid is aggregated over each season's months: Aus April–August, Aman July–December, Boro the previous December to May. Derived indicators include growing degree days, day-night temperature range, Hargreaves-Samani potential evapotranspiration, and flood/drought threshold indices.
2. **Trend.** A straight line per district and season. It extrapolates past the last training year, which a tree model cannot do.
3. **Weather effect.** XGBoost on each season's weather expressed as an anomaly from that district's own climatology, fitted to what the trend leaves unexplained.
4. **Weight.** `w` is chosen from {0, 0.25, 0.5, 0.75, 1} by rolling cross-validation. On the simulated labels it is 0, as it should be.
5. **Forecasts.** The model is refit on all observed years. The first year with weather but no yield is a nowcast from real weather. Later years extend the trend and apply every past weather year in turn (analog years); the median is shown with a 10–90% band built from held-out errors. No random noise is injected.

An error-feedback ("Kalman-style") correction is tested on out-of-fold errors and applied only if it lowers CV error. It currently does not.

## Current results (simulated labels)

Trained on 2015–2021, scored on held-out 2022–2023. Written by `src/model/train_model.py` to `public/data/summary.json`.

| Predictor | R² (%) | RMSE (t/ha) | MAE (t/ha) |
| --- | --- | --- | --- |
| CropPred model (w = 0) | 97.67 | 0.144 | 0.089 |
| Trend only, no weather | 97.67 | 0.144 | 0.089 |
| District-season average | 96.99 | 0.163 | 0.122 |
| Last year's yield | 95.24 | 0.205 | 0.128 |

Pooled R² is high because Boro yields are about twice Aus yields. Within a single season R² is 65–69%, and on year-to-year anomalies it is about 0. See the Performance page and [MODEL_CARD.md](MODEL_CARD.md).

## Test on real yields (2005–2014)

The only real labels so far are the supplied 2005–2014 district table (`data/raw/crop_2005_2014.csv`): 16 districts, three seasons, 450 usable rows after dropping blank and implausible entries (`src/process/historical_labels.py`). `make historical` trains on 2005–2012 and scores 2013–2014, writing `public/data/historical_evaluation.json`, which the Performance page shows.

| Predictor, test 2013–2014 | R² (%) | RMSE (t/ha) | MAE (t/ha) |
| --- | --- | --- | --- |
| CropPred model (CV picked w = 0) | 85.86 | 0.309 | 0.245 |
| Trend only | 85.86 | 0.309 | 0.245 |
| Last year's yield | 85.36 | 0.313 | 0.212 |
| District-season average | 81.45 | 0.354 | 0.301 |

**Weather does not add skill on these real yields.** Cross-validation on 2009–2012 picks weather weight 0 (CV RMSE 0.311 at w = 0, rising steadily to 0.322 at w = 1). Forcing w = 1 makes the 2013–2014 test worse (RMSE 0.329), and worse in every season. Caveats: only 16 districts and 8 training years, centroid weather, some rows may be greater-district totals, and the table does not say whether `Year` is calendar or fiscal.

The 2004–2014 weather (`data/raw/nasa_weather_2004_2014.csv`) was fetched with:

```bash
python -m src.fetch.fetch_nasa --start 2004 --end 2014 --historical
make historical
```

The fetch needs only `pandas`, `numpy` and `requests` and runs on Python 3.9 or newer (e.g. macOS's built-in `python3`): `python3 -m pip install pandas numpy requests`. The full pipeline needs Python 3.11+ for the pinned versions in `requirements.txt` (3.12 recommended).

## Running the pipeline

Python 3.12 (`.python-version`), pinned dependencies:

```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements-dev.txt

make pipeline   # data/raw -> data/processed -> model/ -> public/data
make test       # pytest
make check-reproducible   # fails if rerunning changes public/data (CI runs this)
```

The raw inputs are committed in `data/raw/`, and `data/raw/MANIFEST.json` records each file's source and SHA-256. To refresh them from the APIs (needs network):

```bash
make fetch      # NASA POWER, FAOSTAT, NOAA ONI. Each fetcher fails instead of writing placeholder data.
make pipeline
```

FAOSTAT has not been fetched yet; `public/data/fao_national.json` still holds approximate hand-entered reference values and is labelled as such on the site.

### Importing real BBS yields

Digitize the district tables (Aus, Aman, Boro) from the BBS *Yearbook of Agricultural Statistics* into a CSV with columns `district, year, season, area_ha, production_mt` (optional `yield_mtha`, `source_ref`), one row per district, harvest year and season, then:

```bash
python -m src.fetch.import_bbs path/to/bbs_district_yields.csv
make pipeline
```

The importer normalizes spellings ("Chittagong" → "Chattogram"), checks that all 64 districts and three seasons are present for every year and that yields are plausible, and marks the data as `BBS` in the manifest. The banner disappears on the next build. Adjust `TRAIN_END_YEAR` in `src/model/train_model.py` if the years change.

### District map

`public/data/district_shapes.json` is generated from geoBoundaries (BBS / OCHA ROAP, CC BY 3.0 IGO):

```bash
python scripts/build_district_map.py geoBoundaries-BGD-ADM2_simplified.geojson
```

### Front end

```bash
npm ci
npm run dev     # http://localhost:3000
```

## Repository layout

```
src/
  features.py                 Season calendar, district names, seasonal weather (shared by every step)
  fetch/fetch_nasa.py         NASA POWER monthly weather
  fetch/fetch_fao.py          FAOSTAT national reference
  fetch/fetch_oni.py          NOAA Oceanic Nino Index (collected, not a model input)
  fetch/import_bbs.py         Import real district yields
  fetch/simulate_bbs.py       Placeholder simulated yields
  process/build_features.py   Join yields and seasonal weather
  model/yield_model.py        Trend + weather-anomaly model
  model/train_model.py        CV, baselines, test scores, final fit
  model/export_frontend_data.py, export_performance_data.py   Site JSON
  utils/manifest.py           Source and checksum of raw files
data/raw/                     Committed input snapshot + MANIFEST.json
public/data/                  JSON the site reads (minified)
app/                          Next.js pages: dashboard, performance, methodology, explorer
tests/                        pytest
```

## Deployment

`.github/workflows/deploy.yml` runs lint, pytest and the reproducibility check on every push and pull request, then builds the static export and deploys it with `actions/deploy-pages` from `main`. Data URLs carry the build id, so each deploy is fetched fresh and cached until the next one.

## Data sources

1. **Yields:** simulated for now (`src/fetch/simulate_bbs.py`). Intended source: Bangladesh Bureau of Statistics, *Yearbook of Agricultural Statistics*.
2. **NASA POWER** monthly point API (community AG): T2M, T2M_MAX, T2M_MIN, PRECTOTCORR, RH2M, ALLSKY_SFC_PAR_TOT, GWETTOP, GWETROOT, WS2M, TS, EVLAND, T2MDEW, QV2M, ALLSKY_SFC_SW_DWN, WS50M.
3. **FAOSTAT** QCL, Bangladesh rice paddy (reference only; not yet fetched).
4. **NOAA CPC Oceanic Niño Index** (collected, not used by the model).
5. **District boundaries:** geoBoundaries gbOpen BGD ADM2 (BBS, OCHA ROAP), CC BY 3.0 IGO.

The explorer also shows two older tables, 1995–2014 greater-district rice records and a 2000–2024 division table, committed in `data/raw/` but not used by the model. [docs/DATA_AUDIT.md](docs/DATA_AUDIT.md) records what each supplied file contains, the typos and inconsistencies found, and what would unblock real labels.

---

Developed by **[tahmidxp96](https://github.com/tahmidxp96)** | Made with **Antigravity**
