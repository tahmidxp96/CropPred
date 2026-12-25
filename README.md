# CropPred: district rice yield and production estimates for Bangladesh

[![Deploy static content to Pages](https://github.com/tahmidxp96/CropPred/actions/workflows/deploy.yml/badge.svg)](https://github.com/tahmidxp96/CropPred/actions/workflows/deploy.yml)
[![Live Site](https://img.shields.io/badge/Visit_Live_Page-Github-pages)](https://tahmidxp96.github.io/CropPred/)

CropPred estimates rice yield and production for Bangladesh's 64 districts and three seasons (Aus, Aman, Boro) and publishes the results as a static Next.js site on GitHub Pages. Production is forecast area × forecast yield. Candidate drivers (prices, COVID, variety mix, competing rabi crops, weather) are tested out of sample and kept only if they help; see [docs/PRODUCTION_AND_FACTORS.md](docs/PRODUCTION_AND_FACTORS.md).

> **Data.** Yields are the district Aus, Aman and Boro estimates from the BBS *Yearbook of
> Agricultural Statistics* (editions 2012–2025, harvest years 2010–2025), extracted by
> `src/fetch/fetch_bbs_yearbooks.py`. Weather is NASA POWER. No simulated or hand-entered
> data is used. See [docs/REAL_DATA_RESULTS.md](docs/REAL_DATA_RESULTS.md) for sources,
> checks and the comparison with the earlier model, which had been trained on simulated
> labels.

## Thesis or website?

This repository holds two models. They agree that weather adds no detectable skill, but their numbers differ.

| | Thesis | Website |
| --- | --- | --- |
| Where | [`paper/`](paper/README.md) | `src/model/`, and the rest of this README |
| Model | 0.75 × (last yield + yearly gain) + 0.25 × trend line, chosen from 7 candidates | Smoothed level of past yields + yearly gain, chosen from 9 candidates |
| Test 2022–2025 | RMSE 0.211 t/ha, R² 93.96% | RMSE 0.217 t/ha, R² 93.63% |
| Reproduce | `make check-thesis` | `make check-reproducible` |

**To check a number in the thesis, start at [paper/README.md](paper/README.md).** Both models are picked by cross-validation on 2016–2021, not by their 2022–2025 scores, but some candidates in each were added after those scores had been seen ([details](paper/README.md#how-independent-is-the-20222025-test)).

An earlier version reported a 1.6% gain from weather. That claim is withdrawn: the gain was the yearly rise in yields ([explanation](paper/README.md#the-withdrawn-16-weather-gain)).

## How it works (website model)

```
yield(district, season, year)      = base(district, season, year) + w × weather_effect(season anomalies)
production(district, season, year) = last observed area × yield
```

1. **Seasonal weather.** Monthly NASA POWER data at each district centroid is aggregated over each season's months: Aus April–August, Aman July–December, Boro the previous December to May. Derived indicators include growing degree days, day-night temperature range, Hargreaves-Samani potential evapotranspiration, and flood/drought threshold indices.
2. **Base.** One of nine, picked by rolling cross-validation on the training years: the trend line per district and season; persistence (most recent observed yield); persistence plus the season's mean yearly gain (drift); persistence plus the district's slope; three blends of persistence-with-drift and the trend line; persistence with bounce-back; and a smoothed level with drift. The first seven are the thesis's candidates; the thesis selects the 0.75 blend. The smoothed base treats official yields as a slowly moving level seen through crop-cut noise: each new figure moves the level only part of the way (gain 0.5 for Aus, 0.8 Aman, 0.6 Boro, fitted on the training years). CV picks it (CV RMSE 0.2159; bounce-back 0.2203, blend 0.75 0.2253, persistence with drift 0.2309, persistence 0.2339, trend 0.2486).
3. **Weather effect.** XGBoost on each season's weather expressed as an anomaly from that district's own climatology, fitted to what the base leaves unexplained, after removing each season's mean, so it cannot learn the yearly gain as "weather".
4. **Weight.** `w` is chosen from {0, 0.25, 0.5, 0.75, 1} by rolling cross-validation (2016–2021). It is 0 (CV RMSE 0.2159 at 0 and at 0.25; ties go to 0): the weather model adds nothing.
5. **Area and production.** Area is forecast as the district-season's last observed area. Nothing tested beat it: last harvest's paddy, jute and rabi-crop prices, the 2020 COVID season, HYV/hybrid share, competing wheat, maize, potato, tobacco and mustard area, recent trends, and the 3-year median the site used before. Production = area × yield, with a 10–90% band from held-out production errors.
6. **Forecasts.** The model is refit on all observed years. Seasons with real weather but no yield yet (Aus and Aman 2025) are nowcasts. Later years extend the base and apply every past weather year in turn (analog years); the median is shown with a 10–90% band built from held-out errors. No random noise is injected.

An error-feedback ("Kalman-style") correction is tested on out-of-fold errors and applied only if it lowers CV error. It currently does not.

## Current results (website model, BBS yields)

Trained on harvest years 2010–2021 and scored on held-out 2022–2025 (632 district-season-years). Written by `src/model/train_model.py` to `public/data/summary.json`.

| Predictor | R² (%) | RMSE (t/ha) | MAE (t/ha) |
| --- | --- | --- | --- |
| CropPred website model (smoothed base, w = 0) | 93.63 | 0.217 | 0.152 |
| Thesis model (0.75 blend; [details](paper/README.md)) | 93.96 | 0.211 | 0.147 |
| Last year's yield + season drift | 93.71 | 0.215 | 0.146 |
| Last year's yield | 92.94 | 0.228 | 0.160 |
| Trend only, no weather | 87.70 | 0.301 | 0.229 |
| District-season average | 67.58 | 0.489 | 0.414 |

Within a season, R² is 79% for Aus, 86% for Aman and 62% for Boro, and the anomaly R² is 45%. On these four years the model ties persistence with drift: the difference is −0.7% of RMSE with a 90% interval of −7.8% to +3.4% (season-year and district block bootstrap). Against last year's yield it gains 5.0% (−0.2% to +8.8%). Ten season-years are too few to separate bases that differ by a few percent, which is why the base is chosen by CV and the intervals are written to `summary.json` (`test_gain_uncertainty`). The earlier headline of 97.67% was measured on simulated labels; see [docs/REAL_DATA_RESULTS.md](docs/REAL_DATA_RESULTS.md).

**Production**, same held-out years:

| Predictor | WAPE (%) | RMSE (t) |
| --- | --- | --- |
| CropPred (last year's area × CropPred yield) | 5.28 | 20,305 |
| Last year's production | 5.46 | 20,778 |
| 3-year median area × CropPred yield | 5.98 | 22,390 |

WAPE is the share of total production missed, summed over district-seasons (Aus 12.8%, Aman 6.2%, Boro 4.0%). The gain over last year's production is 3.4% of WAPE, 90% interval −0.8% to +7.4%. National season totals are within −6.9% to +6.6%, Boro within ±2.3%. Factor-by-factor results are in [docs/PRODUCTION_AND_FACTORS.md](docs/PRODUCTION_AND_FACTORS.md) and on the Performance page.

## Second test: older district table (2005–2014)

A smaller, older real set is the supplied 2005–2014 district table (`data/raw/crop_2005_2014.csv`): 16 districts, three seasons, 450 usable rows after dropping blank and implausible entries (`src/process/historical_labels.py`). `make historical` trains on 2005–2012 and scores 2013–2014, writing `public/data/historical_evaluation.json`, which the Performance page shows.

| Predictor, test 2013–2014 | R² (%) | RMSE (t/ha) | MAE (t/ha) |
| --- | --- | --- | --- |
| CropPred model (CV picked smoothed, w = 0) | 87.45 | 0.291 | 0.214 |
| Trend only | 85.86 | 0.309 | 0.245 |
| Last year's yield | 85.36 | 0.313 | 0.212 |
| Last year's yield + season drift | 85.41 | 0.314 | 0.211 |
| District-season average | 81.45 | 0.354 | 0.301 |

**On this older set weather still does not help, and the smoothed base does best.** Cross-validation on 2009–2012 picks the smoothed base (CV RMSE 0.2533 vs 0.2737 for bounce-back and 0.2741 for persistence) with w = 0, and it also beats every baseline on 2013–2014. Caveats: only 16 districts and 8 training years, centroid weather, some rows may be greater-district totals, and the table does not say whether `Year` is calendar or fiscal.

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
make check-thesis         # fails if rerunning changes the thesis results in paper/results (CI runs this)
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
make fetch-factors  # HYV/hybrid share, wheat, potato, maize, tobacco, mustard by district; national crop prices
make pipeline
```

`src/fetch/fetch_bbs_factors.py` reads the same PDFs for the factor tests: it writes `data/raw/bbs_district_factors.csv` and `data/raw/bbs_national_prices.csv` (every printed price row with its edition, table and label; year labels that later editions print one column late are realigned by overlap with earlier editions).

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
  fetch/fetch_bbs_factors.py  Variety mix, competing crops, crop prices from the BBS yearbooks
  model/yield_model.py        Base (nine no-weather candidates incl. smoothed level) + weather-anomaly model
  model/production_model.py   Area forecast (last observed area), production = area x yield, scores
  model/factor_study.py       Out-of-sample tests of every candidate area and yield driver
  model/train_model.py        CV, baselines, test scores (yield and production), final fit
  model/export_frontend_data.py, export_performance_data.py   Site JSON
  utils/manifest.py           Source and checksum of raw files
data/raw/                     Committed input snapshot + MANIFEST.json
public/data/                  JSON the site reads (minified)
app/                          Next.js pages: dashboard, performance, methodology, explorer
tests/                        pytest
paper/                        Thesis: manuscript, its own frozen models and scripts, results, figures
```

## Deployment

`.github/workflows/deploy.yml` runs lint, pytest and both reproducibility checks (site data and thesis results) on every push and pull request, then builds the static export and deploys it with `actions/deploy-pages` from `main`. Data URLs carry the build id, so each deploy is fetched fresh and cached until the next one.

## Data sources

1. **Yields, area, production, variety mix, competing crops and crop prices:** Bangladesh Bureau of Statistics, *Yearbook of Agricultural Statistics*, editions 2012–2025 ([BBS page](https://bbs.gov.bd/pages/static-pages/6922e0d6933eb65569e28cbf)). Cross-checked against the BRRI-compiled panel on Mendeley Data (doi:10.17632/h94z4ftts2.1).
2. **NASA POWER** monthly point API (community AG): T2M, T2M_MAX, T2M_MIN, PRECTOTCORR, RH2M, ALLSKY_SFC_PAR_TOT, GWETTOP, GWETROOT, WS2M, TS, EVLAND, T2MDEW, QV2M, ALLSKY_SFC_SW_DWN, WS50M.
3. **National reference:** BBS national totals (sum of the district estimates). `src/fetch/fetch_fao.py` can add FAOSTAT where that API is reachable.
4. **NOAA CPC Oceanic Niño Index** (collected, not used by the model).
5. **District boundaries:** geoBoundaries gbOpen BGD ADM2 (BBS, OCHA ROAP), CC BY 3.0 IGO.

The explorer also shows two older tables, 1995–2014 greater-district rice records and a 2000–2024 division table, committed in `data/raw/` but not used by the model. [docs/DATA_AUDIT.md](docs/DATA_AUDIT.md) records what each supplied file contains, the typos and inconsistencies found, and the December 2026 checks of the Hugging Face and Mendeley sources.

---

Developed by **[tahmidxp96](https://github.com/tahmidxp96)** | Made with **Antigravity**
