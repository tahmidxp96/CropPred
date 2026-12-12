# Do flood, cyclone or satellite indicators explain what persistence + trend misses?

Date: 2026-12-12. Code: `paper/shocks/` (CropPred branch `claude/project-thread-jfdvgm`). Numbers: `paper/results/shocks/shock_numbers.json`.

## Short answer

No. None of the indicators adds out-of-sample skill to the v0.4 benchmark. That benchmark blends persistence with drift (75%) and the trend line (25%) and has a test RMSE of 0.2112 t/ha on 2022–2025. The indicators also fail a looser in-sample-style check: they explain essentially none of the base's residuals even when every other year is used to fit them. A likely reason is that BBS yield is production per *harvested* area. A field lost to a flood drops out of the area as well as the production, so the shock barely moves the yield.

## Design (same as v0.4)

- Base: the CV-selected no-weather benchmark (`blend_0.75`). Train 2010–2021, test 2022–2025 (n = 632), one step ahead.
- Each indicator set is fitted to the base residual by ridge or XGBoost, after removing the season mean so it cannot learn a level offset. Inputs are anomalies from the district-season training climatology.
- The weight w ∈ {0, 0.25, 0.5, 0.75, 1} on the indicator term is chosen by rolling-origin CV on 2016–2021.
- Each model is tested three ways: test RMSE at the chosen w and at w = 1; a season-year block bootstrap of the MSE gain (10,000 draws); and a permutation test that shuffles indicators across districts within each test season-year (1,000 draws).

## Indicators (all free and public)

| Set | Applies to | Indicators | Source |
| --- | --- | --- | --- |
| Haor flash flood | Boro, 7 haor districts | Upstream rain over Meghalaya and the Barak basin, 15 Mar–15 May (total and max 5-day); local max 3-day rain; satellite surface-water fraction | NASA POWER daily; NOAA CDR NDVI |
| Inundation | Aus, Aman, all districts | Upstream Brahmaputra, Teesta, Ganges and Meghalaya rain (season total, max 5-day); local max 3-day and 5-day rain; days over 50 mm; surface-water fraction (max, mean) | NASA POWER daily; NOAA CDR NDVI |
| Cyclone | All seasons, 19 coastal districts | Season max daily wind; days with wind ≥ 12 m/s | NASA POWER daily |
| Vegetation | All | Season peak, mean and late-season NDVI (16-day clear-sky composites) | NOAA CDR NDVI (AVHRR to 2013, VIIRS from 2014), AWS open data |

District pixels come from geoBoundaries ADM3 (CC BY 4.0). The NDVI record changes sensor in 2014, which shifts it by about +0.15. NDVI and water indicators are therefore used as cross-district anomalies within each season and year. This removes sensor offsets, and it also removes any signal that is common to the whole country.

Sanity checks: upstream haor rainfall picks out the known flash-flood years (2017: 893 mm, 2022: 840 mm, median about 450 mm), and coastal wind picks out Amphan (Satkhira, May 2020: 16.9 m/s) and Remal (May 2024: 14.5 m/s).

## Results: yield

| Indicator set | Model | CV weight | Test RMSE at CV weight | Test RMSE at w = 1 | 95% CI of MSE gain at w = 1 | Permutation p |
| --- | --- | --- | --- | --- | --- | --- |
| (base) | | | 0.2112 | | | |
| Haor flash flood | ridge | 0 | 0.2112 | 0.2113 | [−0.00046, 0.00025] | 0.68 |
| Haor flash flood | xgb | 0 | 0.2112 | 0.2117 | [−0.00069, 0.00007] | 0.69 |
| Inundation | ridge | 0 | 0.2112 | 0.2125 | [−0.00142, 0.00020] | 0.45 |
| Inundation | xgb | 0 | 0.2112 | 0.2139 | [−0.00259, 0.00037] | 0.96 |
| Cyclone | ridge | 1 | 0.2114 | 0.2114 | [−0.00063, 0.00054] | 0.23 |
| Cyclone | xgb | 0 | 0.2112 | 0.2116 | [−0.00089, 0.00079] | 0.08 |
| NDVI | ridge | 1 | 0.2120 | 0.2120 | [−0.00069, −0.00004] | 0.87 |
| NDVI | xgb | 0 | 0.2112 | 0.2144 | [−0.00229, −0.00045] | 0.85 |
| All | ridge | 0 | 0.2112 | 0.2138 | [−0.00217, 0.00004] | 0.63 |
| All | xgb | 0.25 | 0.2112 | 0.2150 | [−0.00316, −0.00036] | 0.38 |

- CV sets the weight to zero for 7 of the 10 models. Where it doesn't, test RMSE is the same or worse.
- At full weight, every set makes the test RMSE worse. No bootstrap interval lies above zero.
- The rows each hypothesis targets show the same result. Haor Boro (n = 28): base 0.333, best term 0.335. Aus and Aman for inundation (n = 376): 0.181 → 0.184. Coastal for cyclone (n = 180): 0.238 → 0.238.
- **As an explanation, not a forecast:** for each year from 2013 to 2025 we took one-step base residuals and fitted a ridge model on all the other years. The share of residual variance explained (leave-one-year-out R²) is ≤ 0 for every set (−0.04 to 0.00). The largest correlation between any indicator and the residual is |r| = 0.11.

## Why floods don't show up in yield

BBS yield is production divided by harvested area. In the 2017 haor flash flood, Sunamganj Boro area fell 71% (189k → 54k ha) and production fell 71%, but yield stayed at 3.61 t/ha (3.62 the year before). Netrokona and Kishoreganj show the same pattern. Across the panel, the 73 district-seasons whose area fell by more than 26% had a mean yield change of −0.005 t/ha, compared with +0.051 overall. The correlation between yield change and log area change is 0.04.

**Secondary check on harvested area and production.** The same indicators were tested on log changes in area and in production. They do not help out of sample there either: test RMSE for area changes rises from 0.159 under a no-change baseline to between 0.159 and 0.182. Leave-one-year-out R² is ≤ 0. The haor case shows why. Upstream rainfall in 2022 was nearly as heavy as in 2017, but BBS recorded no area loss in 2022. Possible reasons are earlier harvesting, embankments or the timing of the flood. With one large event in 16 years, a model cannot learn when rain turns into loss.

## What the unexplained part looks like

- **Mostly local:** only 7% of the residual variance is common to a season-year. The other 93% is specific to a district.
- **Partly transitory:** year-to-year yield changes have a lag-1 autocorrelation of −0.23. Under a random-walk-plus-noise reading, about 46% of the variance of yearly changes is a blip that reverses the next year. That is consistent with sampling error in crop-cut surveys or with one-off local shocks. The 25% trend weight in the base already uses some of this reversal.
- **Some step changes:** Sunamganj Boro rose from 3.71 to 4.38 t/ha in 2022 and has stayed there. That looks like a change in varieties, management or measurement, not a weather shock.

## Limitations

- **No radar flood maps.** Sentinel-1, GloFAS and the MODIS flood products are not reachable from this environment without an account (Copernicus, ASF, Earth Engine). Water fraction from optical NDVI is cloud-limited in the monsoon and coarse at 0.05°.
- **Coarse, point-based weather.** Daily rainfall and wind come from NASA POWER (MERRA-2 based, about 0.5°) at district centroids and 10 upstream points. A second source, ERA5 via Open-Meteo, hit its shared daily quota after 47 of 74 points, so it was not used.
- **Untested drivers.** No free district time series exists for salinity, pests or input prices, so these were not tested. Cyclone tracks (IBTrACS) were not reachable; maximum wind stands in for them.
- **Small test samples.** The haor test has 28 rows, and the test period holds only one notable haor flood year (2022), with no recorded loss.

## Reproduce

```
python -m paper.shocks.fetch_power_daily      # snapshot committed as data/raw/shocks/power_daily.csv.gz
python -m paper.shocks.fetch_ndvi_cdr         # ~8 min, ~140 MB local cache, not committed
make features
python -m paper.shocks.build_indicators       # copy committed as paper/results/shocks/shock_indicators.csv
python -m paper.shocks.shock_analysis
```
