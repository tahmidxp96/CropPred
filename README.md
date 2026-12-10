# CropPred: district rice yield estimates for Bangladesh

[![Deploy static content to Pages](https://github.com/tahmidxp96/CropPred/actions/workflows/deploy.yml/badge.svg)](https://github.com/tahmidxp96/CropPred/actions/workflows/deploy.yml)
[![Live Site](https://img.shields.io/badge/Visit_Live_Page-Github-pages)](https://tahmidxp96.github.io/CropPred/)

CropPred estimates rice yields for Bangladesh's 64 districts and three seasons (Aus, Aman, Boro) from NASA POWER weather, and publishes the results as a static Next.js site on GitHub Pages.

> **Data.** Yields are the district Aus, Aman and Boro estimates from the BBS *Yearbook of
> Agricultural Statistics* (editions 2012–2025, harvest years 2010–2025), extracted by
> `src/fetch/fetch_bbs_yearbooks.py`. Weather is NASA POWER. No simulated or hand-entered
> data is used. See [docs/REAL_DATA_RESULTS.md](docs/REAL_DATA_RESULTS.md) for sources,
> checks and the comparison with the earlier model, which had been trained on simulated
> labels.

## How it works

```
yield(district, season, year) = base(district, season, year) + w × weather_effect(season anomalies)
```

1. **Seasonal weather.** Monthly NASA POWER data at each district centroid is aggregated over each season's months: Aus April–August, Aman July–December, Boro the previous December to May. Derived indicators include growing degree days, day-night temperature range, Hargreaves-Samani potential evapotranspiration, and flood/drought threshold indices.
2. **Base.** Either a straight trend line per district and season, or persistence: the most recent observed yield, drifting with the district trend beyond one year. Rolling cross-validation on the training years picks one. On the BBS yields it picks persistence, because yields rose faster than the trend in 2022–2024.
3. **Weather effect.** XGBoost on each season's weather expressed as an anomaly from that district's own climatology, fitted to what the base leaves unexplained.
4. **Weight.** `w` is chosen from {0, 0.25, 0.5, 0.75, 1} by rolling cross-validation (2016–2021). On the BBS yields it is 0.25.
5. **Forecasts.** The model is refit on all observed years. Seasons with real weather but no yield yet (Aus and Aman 2025) are nowcasts. Later years extend the base and apply every past weather year in turn (analog years); the median is shown with a 10–90% band built from held-out errors. No random noise is injected.

An error-feedback ("Kalman-style") correction is tested on out-of-fold errors and applied only if it lowers CV error. It currently does not.

## Current results (BBS yields)

Trained on harvest years 2010–2021 and scored on held-out 2022–2025 (632 district-season-years). Written by `src/model/train_model.py` to `public/data/summary.json`.

| Predictor | R² (%) | RMSE (t/ha) | MAE (t/ha) |
| --- | --- | --- | --- |
| CropPred model (persistence + 0.25 × weather) | 93.16 | 0.225 | 0.156 |
| Last year's yield | 92.94 | 0.228 | 0.160 |
| Trend only, no weather | 87.70 | 0.301 | 0.229 |
| District-season average | 67.58 | 0.489 | 0.414 |

Within a season, R² is 77% for Aus, 86% for Aman and 59% for Boro, and the anomaly R² is 41%. Most of the skill comes from persistence. Weather lowers RMSE by 1.6% against the same base without weather, and the gain is consistent: 84% of districts improve and the district-bootstrap CI excludes zero. The earlier headline of 97.67% was measured on simulated labels; see [docs/REAL_DATA_RESULTS.md](docs/REAL_DATA_RESULTS.md).

## Second test: older district table (2005–2014)

A smaller, older real set is the supplied 2005–2014 district table (`data/raw/crop_2005_2014.csv`): 16 districts, three seasons, 450 usable rows after dropping blank and implausible entries (`src/process/historical_labels.py`). `make historical` trains on 2005–2012 and scores 2013–2014, writing `public/data/historical_evaluation.json`, which the Performance page shows.

| Predictor, test 2013–2014 | R² (%) | RMSE (t/ha) | MAE (t/ha) |
| --- | --- | --- | --- |
| CropPred model (CV picked persistence, w = 0.25) | 84.85 | 0.320 | 0.219 |
| Trend only | 85.86 | 0.309 | 0.245 |
| Last year's yield | 85.36 | 0.313 | 0.212 |
| District-season average | 81.45 | 0.354 | 0.301 |

**On this older set weather still does not help.** Cross-validation on 2009–2012 prefers persistence (CV RMSE 0.274 vs 0.311 for the trend) and w = 0.25, but on 2013–2014 the trend line does best. Caveats: only 16 districts and 8 training years, centroid weather, some rows may be greater-district totals, and the table does not say whether `Year` is calendar or fiscal.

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

`public/data/fao_national.json` holds BBS national totals (the sum of the district estimates) unless `data/raw/fao_national_rice.csv` has been fetched from FAOSTAT.

### Refreshing the BBS yields

```bash
make fetch-yields   # downloads the yearbook PDFs to data/external/ (needs poppler's pdftotext)
make pipeline
```

`src/fetch/fetch_bbs_yearbooks.py` reads each edition's Total Aus, Total Aman and Total Boro district tables. It keeps the revised figure when two editions report a year, and drops records whose area, yield and production disagree with each other. It writes `data/raw/bbs_yearbook_district_rice.csv` (every extracted record with its edition), `data/raw/bbs_yearbook_sources.csv` (PDF URLs and SHA-256) and `data/raw/bbs_crop_yield.csv` (the labels). Another digitized table can still be imported with `python -m src.fetch.import_bbs <csv>`.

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
  fetch/fetch_bbs_yearbooks.py  District yields from the BBS yearbook PDFs
  process/build_features.py   Join yields and seasonal weather
  model/yield_model.py        Base (trend or persistence) + weather-anomaly model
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

1. **Yields:** Bangladesh Bureau of Statistics, *Yearbook of Agricultural Statistics*, editions 2012–2025 ([BBS page](https://bbs.gov.bd/pages/static-pages/6922e0d6933eb65569e28cbf)). Cross-checked against the BRRI-compiled panel on Mendeley Data (doi:10.17632/h94z4ftts2.1).
2. **NASA POWER** monthly point API (community AG): T2M, T2M_MAX, T2M_MIN, PRECTOTCORR, RH2M, ALLSKY_SFC_PAR_TOT, GWETTOP, GWETROOT, WS2M, TS, EVLAND, T2MDEW, QV2M, ALLSKY_SFC_SW_DWN, WS50M.
3. **National reference:** BBS national totals (sum of the district estimates). `src/fetch/fetch_fao.py` can add FAOSTAT where that API is reachable.
4. **NOAA CPC Oceanic Niño Index** (collected, not used by the model).
5. **District boundaries:** geoBoundaries gbOpen BGD ADM2 (BBS, OCHA ROAP), CC BY 3.0 IGO.

The explorer also shows two older tables, 1995–2014 greater-district rice records and a 2000–2024 division table, committed in `data/raw/` but not used by the model. [docs/DATA_AUDIT.md](docs/DATA_AUDIT.md) records what each supplied file contains, the typos and inconsistencies found, and the December 2026 checks of the Hugging Face and Mendeley sources.

---

Developed by **[tahmidxp96](https://github.com/tahmidxp96)** | Made with **Antigravity**
