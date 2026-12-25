# Production forecasts and the factors tested (December 2026)

> This note is about the website's model. The thesis uses a different yield model, the 0.75
> blend below; see [paper/README.md](../paper/README.md).

CropPred now forecasts district rice **production** as well as yield:

```
production(district, season, year) = area forecast × yield forecast
area forecast  = the district-season's last observed area (up to 3 years back)
yield forecast = base chosen by CV (currently a smoothed level with drift) (+ weather, weight chosen by CV; currently 0)
```

About 85% of the year-to-year change in district production is a change in planted
area, so the area forecast matters more than the yield model. Every candidate driver of
area and yield was tested out of sample with the same rules as the yield model, and only
what held up was kept. The tests are in `src/model/factor_study.py` (`make factors`),
their results in `public/data/factor_tests.json`, and both tables are on the site's
Performance page.

## New data

All from the same 13 BBS *Yearbook of Agricultural Statistics* editions (2012–2025) as
the rice labels, extracted by `src/fetch/fetch_bbs_factors.py` (`make fetch-factors`):

| File | Contents | Coverage |
| --- | --- | --- |
| `data/raw/bbs_district_factors.csv` | District area and production of HYV Aus, HYV Aman, HYV Boro, hybrid Boro, wheat, potato (five-number tables, checked for internal consistency like the rice labels), maize, tobacco, rape and mustard ("by District" tables, acres and tons) | crop years 2010–2024 (maize, tobacco, mustard from 2012) |
| `data/raw/bbs_national_prices.csv` | Every printed row of the harvest-time price table (10.3.1 / 10.5.1) and the farmers' monthly price table (10.3.2 / 10.5.2) for Aman, Boro and Aus paddy, wheat, maize, jute, mustard and potato, with edition, table and label | crop years 2007–2024 |

Two things in the price tables needed care:

* **Grade change.** The paddy series switch from "HYV" to "medium" grade in 2018-19.
  Year-to-year changes are only computed inside one printed series (same edition, table
  and label), so the switch does not create a fake jump. The 2017-18 to 2018-19 change
  has no source and is left missing.
* **Shifted year labels.** The 2024 and 2025 editions print the farmers' price table, and
  the 2025 edition the harvest-time table, one column later than the 2022 and 2023
  editions print the same numbers (Aman medium 1,759, 1,900, 2,842, 2,639 appear under
  2018-19 to 2021-22 in 2022 and under 2019-20 to 2022-23 in 2024). `align_years` checks
  each printed series against earlier editions and shifts it when the numbers match
  exactly at another year. The 2022 edition's labels are taken as right: the 2020-21
  jump to 2,842 is the known 2020 rice price spike.

Partial coverage: the tobacco and mustard tables are missing or incomplete for some
districts and years (for example mustard in the 2015–2016 editions), so the competing-
crop change uses only the crops a district reports in both years.

## How factors were judged

* Everything is known before planting: last harvest's prices, last year's variety mix,
  last year's competing-crop area, last year's changes.
* Rolling-origin CV, 2016–2021 (each year predicted from earlier years only), decides.
  A factor is kept only if it lowers the CV error by at least 1%; smaller gains are within
  the noise of six folds.
* The held-out years 2022–2025 are reported for every factor, kept or not.
* Each block gets its own coefficient per season (ridge regression on standardized
  features); districts with at least 500 ha, as in the yield model.

## Area (target: change in log area from last year)

| Factor | CV log RMSE | Test log RMSE | Kept |
| --- | --- | --- | --- |
| Last year's area (no factors) | 0.2054 | 0.1598 | yes |
| + season average change | 0.2092 | 0.1603 | no |
| Last year's change, distance from 3-year average | 0.2132 | 0.1609 | no |
| Last harvest's paddy price change, competing-crop price change (jute for Aus; wheat, maize, potato, mustard for Boro) | 0.2048 | 0.1662 | no (CV −0.3%, test +4%) |
| 2020 COVID planting season | 0.2081 | 0.1583 | no |
| Last year's HYV/hybrid share and its change | 0.2120 | 0.1642 | no |
| Last year's change in wheat, maize, potato, tobacco and mustard area (Boro) | 0.2095 | 0.1603 | no |

Rows are selected on last year's area (at least 500 ha), not this year's, so a district
whose area collapsed stays in the test. Aman uses the Boro paddy price harvested in May
of the same year, the latest price known when Aman is planted.

Last year's area misses 2.8% of total district area on 2022–2025 (Aus 12%, Aman 2.6%,
Boro 1.5%). The site used to forecast area as the median of the last three years, which
misses 3.8%; it now uses last year's area.

The earlier production-drivers study (project notes, Dec 2026) found that prices and a
2020 flag cut 2022–2025 area error by about 3%. With the prices re-extracted from the
yearbooks and the shifted 2024–2025 year labels corrected, prices lower the CV error by
only 0.3% and raise the test error by 4%, so they are not used.

## Yield (target: change in log yield from last year)

| Factor | CV RMSE (t/ha) | Test RMSE (t/ha) | Kept |
| --- | --- | --- | --- |
| Last year's yield | 0.2342 | 0.2283 | – |
| **Bounce-back base**: season average gain + share of last year's change | 0.2224 | 0.2182 | **yes** |
| + paddy and competing-crop prices | 0.2264 | 0.2187 | no |
| + 2020 COVID season | 0.2228 | 0.2184 | no |
| + last year's HYV/hybrid share and change | 0.2240 | 0.2261 | no |
| + competing rabi crops (Boro) | 0.2226 | 0.2182 | no |
| + last year's area change | 0.2232 | 0.2181 | no |

Yields bounce back after a bad year and give back part of a jump. The fitted share of
last year's change taken back is about 16% (Aman), 27% (Aus) and 25% (Boro), on top of an
average yearly gain of 0.05, 0.09 and 0.04 t/ha. This is now a third base in
`yield_model.py` (`"reverting"`). In the full pipeline CV picks it over persistence
(CV RMSE 0.2203 vs 0.2337), and on 2022–2025 it scores RMSE 0.2200 against 0.2246 for
the previous model (persistence + 0.25 × weather) and 0.2283 for last year's yield.

**Yield base in the full pipeline (December 2026 audit).** The factor study's
bounce-back base wins CV but not the 2022–2025 test, where persistence with the season's
mean yearly gain (drift) scores 0.2154 and the bounce-back 0.2200: most of its gain over
last year's yield was the drift. `yield_model.py` now offers the manuscript's seven bases
(trend, persistence, persistence with drift, persistence with district slope, three
blends of persistence-with-drift and trend), the bounce-back base, and a smoothed level
with drift. About 70–85% of each district's yearly change is not shared with its own
division and partly reverses the next year, the signature of crop-cut and area survey
noise; the textbook forecast for a level seen through noise is exponential smoothing.
The gain (share of each new figure taken into the level) is fitted per season on the
training years: 0.5 Aus, 0.8 Aman, 0.6 Boro.

| Base | CV RMSE (t/ha) | Test RMSE (t/ha) |
| --- | --- | --- |
| **Smoothed level with drift** (chosen) | **0.2159** | 0.2168 |
| Bounce-back | 0.2203 | 0.2200 |
| Blend 0.75 persistence-with-drift + 0.25 trend (the thesis model) | 0.2253 | 0.2112 |
| Persistence with drift | 0.2309 | 0.2154 |
| Persistence | 0.2339 | 0.2283 |
| Trend | 0.2486 | 0.3013 |

The smoothed base has the lowest CV error; the thesis's blend has the lowest error on
2022–2025. All candidates beyond trend and persistence were added after 2022–2025 scores had
been seen, so those years are not a fully independent test. On the older 2005–2014 table
CV also picks it and it is best on 2013–2014 (RMSE 0.291 vs 0.309 trend, 0.313 last year).
On 2022–2025 its difference from persistence with drift is −0.7% of RMSE, 90% interval
−7.8% to +3.4% (bootstrap over season-years and districts): four test years cannot rank
bases that differ by a few percent. A division-level drift instead of one drift per
season did not help (CV 0.2159 → 0.2159–0.2184).

**Weather.** The weather model is now fitted to the base residual minus its season
mean, as in the manuscript, so it cannot learn the drift as weather. CV gives it weight
0 (CV RMSE 0.2159 at 0 and at 0.25). Weather stays in the pipeline and is re-weighed by
CV on every run.

## Production (2022–2025, 631 district-season-years)

| Predictor | WAPE (%) | RMSE (t) | R² (%) |
| --- | --- | --- | --- |
| CropPred: last year's area × CropPred yield | 5.28 | 20,305 | 99.15 |
| Last year's production | 5.46 | 20,778 | 99.11 |
| 3-year median area × CropPred yield | 5.98 | 22,390 | 98.97 |

WAPE is the share of total production missed, summed over district-seasons. By season:
Aus 12.8%, Aman 6.2%, Boro 4.0%. National season totals are within −6.9% to +6.6%
(Boro within ±2.3%). The R² is high only because big districts produce far more than
small ones; the useful comparison is with last year's production, which CropPred beats
by 3.4% of its error, 90% interval −0.8% to +7.4% (block bootstrap over the ten
season-years and the districts; `model_metrics.production.test_gain_vs_last_production`).

Forecast bands for production are the 10th–90th percentile of held-out log errors
(log actual / predicted) for the season, scaled by √(years ahead).

## What moves together in the same year (not usable for forecasting)

* **Competing rabi crops.** District Boro area change vs the same season's change in
  wheat + maize + potato + tobacco + mustard area: r = −0.02 (wheat −0.02, maize +0.08,
  potato −0.01). Nationally, wheat fell from about 445,000 ha (2015-16) to 238,000 ha
  (2024-25) while maize rose from 335,000 to 539,000 ha and Boro stayed near 4.8 million
  ha. In the BBS figures land moved from wheat to maize, not out of Boro.
* **Variety mix.** Yield change vs the same year's change in HYV/hybrid share: r = 0.44
  (Aus), 0.12 (Aman), 0.18 (Boro). Switching Aus land from local to HYV varieties goes
  with higher Aus yields, but BBS publishes the share with the yields, and last year's
  share does not predict next year's change.

## Factors raised but not tested here, and why

| Factor | Status |
| --- | --- |
| Region- and season-specific weather, floods, cyclones, NDVI | Tested earlier (manuscript §5.6, `paper/shocks/`, production-drivers study): no skill for yield or area; region-by-season models did worse out of sample |
| Inflation / real prices | Tested in the production-drivers study: no gain. National nominal prices did not help either (above) |
| Agricultural wages | The yearbook wage table (7.5) changes layout every few editions (region vs district rows, meal categories) and is missing from the 2025 edition; a national series would vary only by year, like prices, which did not help. Not extracted |
| Pests and diseases | No public district-level series; news reports are too local and sparse (production-drivers study) |
| ENSO (ONI) | NOAA's server is not reachable from the build environment; ONI is fetched by `make fetch` where it is, but is not a model input |
| BBS method changes | Persistence-type bases adapt to a level shift after one year; no documented district-level break dates to test |
