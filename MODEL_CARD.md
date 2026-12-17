# Model card: CropPred district rice yield and production model

## Summary

| | |
| --- | --- |
| Task | Estimate rice yield (t/ha) and production (t) per district (64), season (Aus, Aman, Boro) and harvest year in Bangladesh |
| Model | Yield: base (bounce-back, persistence or per-district linear trend, chosen by CV) + XGBoost on seasonal weather anomalies with a CV-chosen weight (currently 0). Production: last observed area × yield |
| Inputs | NASA POWER monthly weather at district centroids, aggregated per season; the district's earlier yields |
| Labels | BBS *Yearbook of Agricultural Statistics*, editions 2012–2025 (harvest years 2010–2025) |
| Code | `src/model/yield_model.py`, `src/model/production_model.py`, `src/model/train_model.py`, `src/model/factor_study.py`; labels from `src/fetch/fetch_bbs_yearbooks.py`, factors from `src/fetch/fetch_bbs_factors.py` |
| Outputs | `public/data/yield_data.json`, `summary.json`, `performance_metrics.json` |

## Intended use

End-of-season district yield estimates, research on how weather anomalies relate to district rice yields, and multi-year scenarios with uncertainty bands.

**Not intended** for operational food-security decisions or pre-season forecasting.

## Data

- **Labels.** 2,861 district-season-years extracted from the Total Aus / Total Aman / Total Boro district tables of 13 BBS yearbook editions. The revised figure is kept where two editions report a year, and records whose area, yield and production disagree are dropped. Aus and Aman cover 2010–2024 and Boro 2011–2025. 99.3% of the figures reported in two editions are identical, and 97.8% match the independent BRRI panel on Mendeley Data exactly. See [docs/REAL_DATA_RESULTS.md](docs/REAL_DATA_RESULTS.md).
- **Modelling rows.** 2,776: district-seasons with at least 500 ha.
- **Weather.** NASA POWER, 2009–2025, 15 monthly variables per district. Boro uses the previous December.
- **Provenance.** `data/raw/MANIFEST.json` records the source and SHA-256 of each raw file; `data/raw/bbs_yearbook_sources.csv` lists the PDF URLs and checksums.

## Training and evaluation

- Rolling-origin CV: validate on 2016–2021, each fold trained on all earlier years. Picks the base (bounce-back: CV RMSE 0.2203; persistence: 0.2337; trend: 0.2486) and the weather weight (0), and tests the error-feedback correction (not applied: it raised CV RMSE from 0.2317 to 0.2500).
- Factor tests (`src/model/factor_study.py`): prices, COVID, HYV/hybrid share, competing rabi crops and lags for area and yield, kept only if they cut CV error by ≥ 1%. Only the bounce-back yield base passed. See [docs/PRODUCTION_AND_FACTORS.md](docs/PRODUCTION_AND_FACTORS.md).
- Held-out test: train ≤ 2021, score 2022–2025 (632 rows). Each test year may use the earlier test years' observed yields, as the last-year baseline does.
- Final model refit on all observed years for forecasting.

### Results (test 2022–2025)

| Predictor | R² (%) | RMSE (t/ha) | MAE (t/ha) |
| --- | --- | --- | --- |
| CropPred model | 93.44 | 0.220 | 0.151 |
| Last year's yield | 92.94 | 0.228 | 0.160 |
| Trend only | 87.70 | 0.301 | 0.229 |
| District-season average | 67.58 | 0.489 | 0.414 |

R² within season: Aus 78.6%, Aman 86.3%, Boro 60.4%. Anomaly R²: 43.3%. The previous model (persistence + 0.25 × weather) scored RMSE 0.2246. With the bounce-back base, weather does not lower the error (0.2204 with w = 0.25).

Production (last year's area × yield): WAPE 5.25% vs 5.46% for last year's production and 5.97% for the 3-year median area the site used before; RMSE 20,307 t. Last year's area misses 2.8% of total area.

A unit test (`tests/test_model_pipeline.py::test_weather_signal_is_picked_up`) checks that the procedure picks up a weather effect when one is planted in synthetic test data.

### Older district table (2005–2014)

`src/model/evaluate_historical.py` repeats the procedure on the supplied 16-district table (450 rows, test 2013–2014). CV picks the bounce-back base by a hair with w = 0 (RMSE 0.327; persistence scored 0.320), but the trend line does best on the test years (0.309). Weather shows no skill on that set.

## Forecasts and uncertainty

- **Nowcast** (Aus and Aman 2025): real 2025 weather; band = 10th–90th percentile of held-out errors for the season.
- **Scenarios** (2026–2029): base drifted by the district trend + weather effect of each past weather year; the band combines analog spread with held-out errors scaled by √(years ahead).
- **Production**: last observed area × the yield prediction; band = 10th–90th percentile of held-out production log errors for the season, scaled by √(years ahead).
- Bands are empirical and approximate; they assume future errors look like the 2016–2025 held-out errors.

## Limitations

- Most of the skill is persistence (with bounce-back); weather currently adds nothing.
- Area is last year's area: a sudden shift in planting (a price shock, a flood that stops planting) is not anticipated.
- Each prediction uses the whole season's weather and last season's official yield, so it is an end-of-season estimate.
- Centroid weather ignores within-district variation; NASA POWER is a ~0.5° grid.
- BBS estimation methods may change between editions; the 2022–2024 rise may partly reflect that.
- Tested and not kept: national crop prices, the 2020 COVID season, HYV/hybrid share, competing rabi crops. Not modelled: soil, salinity, irrigation, fertilizer, wages, pests, and single-day shocks (flash floods, cyclones at harvest).

## History

Until December 2026 the labels were simulated by a formula (`simulate_bbs.py`, now deleted) and the published test R² of 97.67% measured nothing real. Before that, a three-model voting ensemble, a division-level prior, `area_ha` and 1995–2014 baseline features, injected random weather noise and an always-on Kalman correction were removed.
