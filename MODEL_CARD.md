# Model card: CropPred district rice yield model

## Summary

| | |
| --- | --- |
| Task | Estimate rice yield (t/ha) per district (64), season (Aus, Aman, Boro) and harvest year in Bangladesh |
| Model | Linear trend per district and season + XGBoost on seasonal weather anomalies, combined with a CV-chosen weight |
| Inputs | NASA POWER monthly weather at district centroids, aggregated per season |
| Labels | **Currently simulated** (`src/fetch/simulate_bbs.py`); intended: BBS Yearbook of Agricultural Statistics |
| Code | `src/model/yield_model.py`, `src/model/train_model.py` |
| Outputs | `public/data/yield_data.json`, `summary.json`, `performance_metrics.json` |

## Intended use

Exploring how weather anomalies relate to district rice yields, and producing end-of-season estimates and multi-year scenarios with uncertainty bands, once real yield labels are in place.

**Not intended** for operational food-security decisions, pre-season forecasting, or any use while the labels are simulated.

## Data

- **Labels.** 1,728 rows (64 districts × 3 seasons × 2015–2023). Simulated: season base yield × one of 14 district factors (others 1.0) × a national year factor × N(1, 0.02). No weather dependence. A Sylhet 2022 shock (−18%) is the only local event.
- **Weather.** NASA POWER, 2015–2024, 15 monthly variables per district. Boro uses the previous December; the December before the first year is filled with that district's December mean.
- **Provenance.** `data/raw/MANIFEST.json` records source and SHA-256 for each raw file.

## Training and evaluation

- Rolling-origin CV: validate on 2018, 2019, 2020, 2021, each trained on all earlier years. Picks the weather weight and tests the error-feedback correction on out-of-fold errors.
- Held-out test: train ≤ 2021, score 2022–2023, compared with no-weather baselines.
- Final model refit on 2015–2023 for forecasting.

### Results on simulated labels (test 2022–2023)

| Predictor | R² (%) | RMSE (t/ha) | MAE (t/ha) |
| --- | --- | --- | --- |
| CropPred model (w = 0) | 97.67 | 0.144 | 0.089 |
| Trend only | 97.67 | 0.144 | 0.089 |
| District-season average | 96.99 | 0.163 | 0.122 |
| Last year's yield | 95.24 | 0.205 | 0.128 |

R² within season: Aus 67.2%, Aman 68.6%, Boro 65.0%. Anomaly R²: −3.6%. Weather weight: 0 (CV RMSE rises from 0.199 at w = 0 to 0.210 at w = 1). Error-feedback correction: CV RMSE 0.172 with vs 0.156 without, not applied.

These are the expected results for labels that contain no weather signal. A unit test (`tests/test_model_pipeline.py::test_weather_signal_is_picked_up`) checks that the same procedure does pick up a weather effect when one exists.

### Real labels (2005–2014)

`src/model/evaluate_historical.py` repeats the procedure on the supplied BBS district table: 16 districts × 3 seasons, 450 rows, train 2005–2012, CV on 2009–2012, test 2013–2014. Without weather: trend R² 85.86% / RMSE 0.309, last year's yield 85.36% / 0.313, district-season average 81.45% / 0.354. With NASA POWER weather for 2004–2014, CV picks weather weight 0 (CV RMSE 0.311 at w = 0 vs 0.322 at w = 1), so the model equals the trend. Forcing w = 1 raises test RMSE to 0.329, and raises it in every season. Anomaly R² is 3.9%. Weather shows no skill on these real yields. Caveats: the table does not say whether `Year` is a calendar or fiscal year, and some rows may be greater-district totals while weather is taken at the current district's centroid.

## Forecasts and uncertainty

- **Nowcast** (2024): real 2024 weather; band = 10th–90th percentile of held-out errors for the season.
- **Scenarios** (2025–2029): extended trend + weather effect of each past weather year; band combines analog spread with held-out errors scaled by √(years ahead). Area = median of the last three observed years.
- Bands are empirical and approximate; they assume future errors look like 2018–2023 errors.

## Limitations

- Labels are simulated; no result here measures real-world skill.
- Each prediction uses the whole season's weather, so it is an end-of-season estimate.
- Centroid weather ignores within-district variation; NASA POWER is a ~0.5° grid.
- Not modelled: soil, salinity, irrigation, varieties, inputs, prices, and single-day shocks (flash floods, cyclones at harvest).
- A per-district linear trend fitted to 9 years can drift over a 6-year horizon; the widening band reflects this only roughly.

## Changes from the previous model

The three-model voting ensemble, the division-level prior, `area_ha` and the 1995–2014 baseline features, the injected random weather noise for 2025–2029, and the always-on Kalman correction were removed. The previous headline test R² of 97.64% matched a weather-free trend line (97.67%).
