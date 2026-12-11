# How much does weather add? Persistence, trend and reanalysis-weather baselines for district rice yield estimation in Bangladesh

*Draft v0.3 (after Stage 2.5 integrity check), 2026-12-11. General format: IMRaD, APA 7. Target journal to be chosen.*

*Drafting markers: `[CITE: …]` marks a claim that still needs a verified source. `[CHECK]` marks a detail to confirm at the integrity check. Numbers in Sections 5–6 come from `paper/scripts/paper_analysis.py` (outputs in `paper/results/`) and the committed pipeline metrics in `public/data/summary.json`.*

---

## Abstract

Official district rice yields in Bangladesh are often modelled with weather data, but rarely tested against baselines that use no weather at all. We extracted district Aus, Aman and Boro yields for harvest years 2010–2025 from 13 editions of the Bangladesh Bureau of Statistics yearbook (2,861 district-season-years, 64 districts) and checked them against overlapping editions and an independent compilation. We paired them with seasonal weather anomalies from NASA POWER and compared a district-season average, a district trend line, last season's yield (persistence) and persistence plus a gradient-boosted weather term, with model choices made by rolling-origin cross-validation on 2010–2021 and a hold-out of 2022–2025. Persistence explained 92.9% of the variance of held-out yields (RMSE 0.228 t/ha) and clearly beat the trend line (0.301 t/ha). Adding weather lowered RMSE to 0.225 t/ha (R² 93.2%), a 1.6% reduction. The gain was small but consistent: 54 of 64 districts improved, a district-block bootstrap interval excluded zero, and the gain appeared in every test year and season. It was largest for the monsoon-season Aus crop (4.0%) and smallest for Boro (0.4%), which is almost entirely irrigated. Weather-based yield estimates for Bangladesh should therefore be judged against persistence, not a trend line or pooled R².

*(About 230 words. Re-check the word limit once the journal is chosen.)*

**Keywords:** rice yield; Bangladesh; persistence baseline; gridded weather; NASA POWER; out-of-sample evaluation

---

## 1. Introduction

Rice is the staple crop of Bangladesh and occupies about three-quarters of its gross cropped area: about 11.7 of 16.0 million ha in 2020-21 (Bangladesh Bureau of Statistics, 2024). It is grown in three seasons: Aus (pre-monsoon to monsoon), Aman (monsoon) and Boro (dry season, irrigated). The Bangladesh Bureau of Statistics (BBS) publishes area, production and yield for each season and district in its annual *Yearbook of Agricultural Statistics*. These district figures feed food-security planning, import decisions and research. Estimating them as soon as a season ends, and understanding how much of their year-to-year variation weather explains, are therefore practical questions as well as scientific ones.

Two lines of work address these questions, and they rarely meet. The first is explanatory. Time-series and panel regressions relate rice yields in Bangladesh to temperature, rainfall and humidity, usually at the national level or at a few dozen weather stations (Al Mamun et al., 2023; Sarker et al., 2012; Shahrier et al., 2025). These studies estimate effects in-sample; they do not ask whether the weather signal improves an estimate of a season that the model has not seen. The second line is predictive. Machine-learning studies report high accuracy for Bangladeshi rice, but often with random train–test splits of trending series (e.g., Islam et al., 2024). A random split lets the model see later years while predicting earlier ones, and a high pooled R² on a trending series can come almost entirely from the trend (Kaufman et al., 2012; Roberts et al., 2017).

The international benchmarking literature points to a simple test that both lines leave out: compare the weather-driven model against baselines that use no weather at all. Simple benchmarks beat many machine-learning configurations in small-data yield forecasting (Meroni et al., 2021), and a recent global assessment finds that, although data-driven models usually beat a trend line, their skill on yield anomalies is modest (Kallenberg et al., 2026). For an annual series the most obvious benchmark is persistence, the last observed value, which is the standard naive forecast (Hyndman & Koehler, 2006). A weather model that does not beat persistence adds nothing that last season's official statistic did not already provide.

This paper applies that test to official district-by-season rice yields in Bangladesh. We ask two questions:

- **RQ1.** How well do no-weather baselines (the district-season average, a per-district linear trend, and persistence) estimate district rice yields one season ahead, out of sample?
- **RQ2.** Does seasonal weather from a gridded reanalysis product add measurable skill over the best of those baselines?

To answer them we first had to build the data. Most published district-level rice data for Bangladesh are secondary compilations. We extracted district Aus, Aman and Boro yields for harvest years 2010–2025 directly from 13 editions of the BBS yearbook. We kept only records that are internally consistent, and checked them against overlapping editions and against an independent compilation (Islam, 2026). We paired the yields with seasonal weather from NASA POWER at district centroids. We then compared baselines and a weather-anomaly model under rolling-origin cross-validation and a temporal hold-out of 2022–2025.

The paper makes three contributions. First, it provides a verified, reproducible district-season yield panel for 2010–2025 drawn from the primary BBS publications, with the extraction and checks released as code. Second, it gives the first out-of-sample, baseline-anchored assessment of how much gridded weather adds to official district rice yields in Bangladesh. Third, it reports a result that is less flattering than much of the literature but easier to use: persistence carries almost all of the skill (test R² 92.9%), and weather anomalies reduce error by a further 1.6%, a small gain that is consistent across districts, test years and seasons, is largest for the monsoon-season Aus crop, and is statistically distinguishable from zero.

Section 2 reviews related work. Section 3 describes the data and Section 4 the methods. Section 5 reports the results, Section 6 discusses them with their limitations, and Section 7 concludes.

## 2. Literature review

### 2.1 Weather and crop yields

Weather is one of several drivers of crop yield variability, and rarely the largest. Ray et al. (2015) estimate that climate variation explains about a third of global year-to-year yield variability, with large differences between regions and crops. Over decades, technology, management and input use set the yield level, and weather moves yields around that level. Lobell et al. (2011) show that climate trends since 1980 have measurably reduced global maize and wheat production even as yields rose overall. Schlenker and Roberts (2009) demonstrate strongly nonlinear temperature effects on US crop yields, with sharp damage above crop-specific thresholds. A practical consequence for statistical modelling is that weather effects are best estimated on yields after the trend has been removed, and that models must be checked carefully before they are used for prediction (Lobell & Burke, 2010).

### 2.2 Machine learning for yield prediction, and how to evaluate it

Machine-learning yield studies have multiplied, but their methods and evaluation practices vary widely (van Klompenburg et al., 2020). Tree ensembles do well in several comparisons; Leng and Hall (2020) find that random forests explain more of the spatial and temporal variability of US maize yields than regression or process-based models. Large-scale operational work stresses that a model should be judged against a trend baseline and under the information that would really be available at forecast time (Paudel et al., 2021).

Two evaluation problems recur. The first is leakage: information about the target reaching the model through the features or the validation design (Kaufman et al., 2012). The second is random cross-validation on data with temporal or spatial structure, which overstates skill because neighbouring years and places are correlated (Roberts et al., 2017). Both inflate accuracy on trending yield series. Benchmarks expose the problem. Meroni et al. (2021) find that in small-data settings, simple benchmarks outperformed up to 60% of the machine-learning configurations they tested. Kallenberg et al. (2026) benchmark data-driven models across many countries and find that they beat a trend baseline in most countries, yet their correlation with yield anomalies is low (about 0.13–0.16); they warn that pooled accuracy measures hide this. Fofanah (2026) uses persistence as the baseline for rice in Sierra Leone and finds that models built only on crop statistics do not beat it.

The forecasting literature has long treated persistence (the naive or random-walk forecast) as the reference that any method must beat (Hyndman & Koehler, 2006). Crop yield studies use it less often than trend baselines, even though, for annual series with level shifts, persistence can be the harder benchmark.

### 2.3 Rice, climate and yield in Bangladesh

Studies of climate and rice yield in Bangladesh are mainly national or station-based. Sarker et al. (2012) analyse national time series of Aus, Aman and Boro yields and find season-specific effects of temperature, rainfall and humidity. Al Mamun et al. (2023) combine 35 Bangladesh Meteorological Department stations for 1970–2020 with quantile regression and report that climate variables explain 20–57% of yield variation, depending on season. Shahrier et al. (2025) fit an autoregressive distributed lag model to national Boro production for 1972–2019. These studies estimate climate effects in-sample; none tests whether weather improves an out-of-sample estimate.

Predictive studies on Bangladeshi rice exist but use national series and random splits. Islam et al. (2024) compare machine-learning models for national Aman production over 1970–2022 and report R² of 0.964 with a random 80/20 split. On a series with a strong trend, this design cannot separate skill from trend-following (Section 2.2).

The closest related work is the panel compiled by Islam (2026) from BBS yearbooks via the Bangladesh Rice Research Institute (BRRI) and released on Mendeley Data. It covers 64 districts and three seasons for 2015-16 to 2023-24, combines yields with CHIRPS rainfall and ERA5-Land temperature, and uses fixed-effects econometrics to estimate the association between growing-season climate anomalies and yield [CHECK: confirm design details against the associated paper once available]. Our study differs in three ways. Its aim is predictive, not explanatory: we measure out-of-sample skill against trend and persistence. Its panel is longer (2010–2025) and taken directly from the yearbook PDFs, with cross-edition checks. And our cross-check identifies a small number of rows that are swapped between neighbouring districts in that compilation (Section 3.2).

District-level remote-sensing approaches, which estimate rice area or yield from MODIS or Sentinel imagery, are a further strand [CITE: one or two Bangladesh district-level remote-sensing yield studies]. They target the same quantity from a different information source and are complementary to the weather-based approach tested here.

### 2.4 Gridded weather data

Where station networks are sparse, gridded products supply weather for every location. NASA POWER provides daily and monthly surface meteorology globally, drawing on the MERRA-2 reanalysis (Gelaro et al., 2017), and has been evaluated against surface stations (Mikovitz et al., 2023). Gridded weather can stand in for missing station data in crop modelling (Van Wart et al., 2015), but at roughly 0.5° resolution it smooths local rainfall extremes and does not resolve flooding, which matters for Aman and Aus rice in Bangladesh.

### 2.5 Gap

No prior study tests out of sample whether gridded weather adds skill to official district-by-season rice yields in Bangladesh beyond trend and persistence baselines. The national and station-based studies estimate effects in-sample; the machine-learning studies use national series and random splits; and the closest district panel is used for explanation. This paper fills that gap.

## 3. Data

### 3.1 Rice yields from the BBS yearbooks

Yields come from the *Yearbook of Agricultural Statistics of Bangladesh* published by BBS (Bangladesh Bureau of Statistics, 2012–2025). Each edition reports, for every district, the area, production and yield of Total Aus, Total Aman and Total Boro rice for the two most recent crop years. We used the 13 editions published from 2012 to 2025. The link to the 2021 edition on the BBS website is broken, but its two crop years (2019-20 and 2020-21) also appear in the 2020 and 2022 editions, so no year is missing. The download URLs and SHA-256 checksums of all PDFs are recorded in the repository.

We read the text layer of each PDF and parsed one row per district for each season table and crop year. District names vary in spelling across editions; we mapped all variants to the 64 current district names and reviewed fuzzy matches by hand. Each row reports area twice (acres and hectares), yield twice (maunds per acre and t/ha) and production once. This redundancy allows an internal check: we kept a record only if its yield lay between 0.3 and 9 t/ha and either production agreed with area × yield or the two yield figures agreed with each other. Of 4,966 extracted records, 4,933 passed. The 33 failures are blank Aus entries in northern districts and a block of Boro rows in the 2014 edition whose columns are shifted in the PDF.

Each crop year appears in two consecutive editions, first as an estimate and then possibly revised. We kept the later (revised) figure. Crop year 2019-20 has only a first estimate, because the 2021 edition, which would have revised it, could not be obtained. For the 2,087 district-season-years found in both editions, 99.3% are identical; the largest revision is 0.32 t/ha.

Seasons were assigned to harvest years following the crop calendar. For crop year *Y*–(*Y*+1), Aus and Aman are harvested in calendar year *Y* and Boro in *Y*+1. Yield was computed as production divided by area, which reproduces the published t/ha figure to within 0.001 t/ha except for small-area rows and an apparent transcription error in one published yield. The result is a panel of 2,861 district-season-years covering harvest years 2010–2025 and all 64 districts; Aus and Aman run to 2024 and Boro to 2025. We excluded from modelling the 85 district-season-years with less than 500 ha of the season's rice, mostly Aus in urban or Boro-dominated districts, whose yields rest on very small samples. The modelling panel has 2,776 rows.

National yields by season are shown in Figure 2 (Section 5.2). Figure 1 shows the study area: the distribution of rice area across the 64 districts and the share of it under Boro, which is highest in the central and north-eastern floodplains and lowest in the coastal south and the Chittagong Hill Tracts.

![Figure 1](figures/fig1_study_area.png)

**Figure 1.** Study area. (a) Mean annual rice area of all three seasons, 2011–2021, by district, with division names. (b) Boro share of district rice area. District boundaries: geoBoundaries (BBS, OCHA ROAP), CC BY 3.0 IGO.

### 3.2 Cross-check against an independent compilation

We compared the extraction with the BRRI panel released by Islam (2026), which covers 64 districts × 3 seasons × 2015-16 to 2023-24 (1,728 rows). Of these, 1,700 match a district-season-year in our extraction. For 97.8% of the matched rows, yield agrees exactly (absolute difference ≤ 0.001 t/ha) and area agrees within 0.5%. The remaining rows are pairs of neighbouring districts whose values are exchanged in the BRRI compilation: Narsingdi with Narayanganj, and Meherpur with Moulvibazar, for Aus 2019-20 to 2021-22. In every case the BBS PDF agrees with our extraction. For example, the 2020 yearbook gives Narsingdi Aus 2019-20 as 2.579 t/ha.

### 3.3 Weather

Monthly weather for 2009–2025 was taken from NASA POWER (Gelaro et al., 2017; Mikovitz et al., 2023) at the centroid of each district (13,056 district-months). The variables are mean, maximum and minimum 2-m air temperature, precipitation, relative and specific humidity, dew point, all-sky surface solar radiation, surface and root-zone soil wetness, evapotranspiration, skin temperature and wind speed.

Monthly values were aggregated to seasons using a fixed calendar: Aus April–August, Aman July–December, and Boro December of the previous year to May. For each season we computed mean temperature, total rainfall, mean relative humidity, mean solar radiation, growing degree days above 10 °C, mean diurnal temperature range, mean surface and root-zone soil wetness, mean specific humidity, total actual evapotranspiration and Hargreaves–Samani potential evapotranspiration. We added two threshold indices: a flood index for Aus and Aman that is positive when mean surface soil wetness exceeds 0.82, and a drought index for Boro that is positive when mean root-zone wetness falls below 0.50. The 64 district-months needed before January 2009 (the December preceding Boro 2009) were filled with each district's monthly climatology; they affect no modelled season, because modelled Boro seasons start in harvest year 2010.

## 4. Methods

### 4.1 Model

Let *y*<sub>*d,s,t*</sub> be the yield of district *d*, season *s* and harvest year *t*. The estimate is the sum of a base and a weighted weather term:

ŷ<sub>*d,s,t*</sub> = *b*<sub>*d,s,t*</sub> + *w* · *f*(**x**<sub>*d,s,t*</sub>),

where *b* uses no weather, *f* is a model of the weather anomaly and *w* ∈ {0, 0.25, 0.5, 0.75, 1} is a shrinkage weight chosen by cross-validation. Setting *w* = 0 recovers the base alone, so the procedure can conclude that weather adds nothing.

**Bases.** Two bases are candidates:

- *Trend*: a least-squares line in year, fitted separately for each district and season on the training years.
- *Persistence*: the most recent observed yield of the same district and season within the previous three years, plus the district-season trend slope for each year beyond the first. One year ahead this is last year's yield. If no observation exists within three years, the most recent older observation is drifted by the slope; if none exists at all, the trend line is used.

**Weather term.** *f* is a gradient-boosted tree model (XGBoost; Chen & Guestrin, 2016) fitted to the residuals of the chosen base on the training data. Its inputs are the 11 continuous seasonal variables expressed as anomalies from each district-season's mean over the training years, the flood and drought indices, and season indicators. Using anomalies from a district's own climatology means that *f* can learn that a season was hotter or wetter than usual for that district, but cannot learn which district it is. The hyperparameters were fixed in advance and kept small to limit overfitting: 300 trees, learning rate 0.03, maximum depth 3, minimum child weight 5, row and column subsampling of 0.8 and L2 regularisation of 5.

### 4.2 Baselines

We compare the model with three predictors that use no weather:

1. the *district-season average* of the training years;
2. the *trend only* line described above;
3. *last year's yield* for the same district and season.

### 4.3 Validation design

The data are split by time. Harvest years 2010–2021 form the training period and 2022–2025 the held-out test period (632 district-season-years; 2025 contains Boro only).

Model choices are made on the training years only, by rolling-origin cross-validation (Roberts et al., 2017). For each validation year *v* from 2016 to 2021, the model is fitted on all years before *v* and evaluated on *v*, so every fold has at least six training years and never sees the future. The cross-validation selects, jointly, the base (trend or persistence) and the weather weight *w*, by the lowest out-of-fold root mean squared error (RMSE). We also tested an error-feedback correction that adds a fraction of the previous year's out-of-fold error to the estimate; it raised cross-validation RMSE (from 0.245 to 0.272 t/ha) and was not used.

In the test period, the model is fitted once on 2010–2021. For each test year, the persistence base may use the observed yields of earlier test years. This is the same one-step-ahead information that the last-year baseline uses, and it matches the intended use: estimating a season shortly after harvest, when the previous season's official figure is known. The weather anomalies in the test period are computed against the training-period climatology.

### 4.4 Metrics and inference

We report the coefficient of determination (R²), RMSE and mean absolute error (MAE) on the test period, pooled and by season. Because pooled R² is dominated by differences between districts and seasons, we also report an *anomaly R²*: the share of the variance of yields around each district-season's training-period mean that the estimate explains.

The key comparison is between the full model and its own base without the weather term, evaluated on the same rows. We measure the weather gain as the mean reduction in squared error and assess its uncertainty with a district-block bootstrap: we resample the 64 districts with replacement 10,000 times, keeping all test rows of each sampled district together, and take the 2.5th and 97.5th percentiles of the mean squared-error reduction. Resampling whole districts respects the correlation of errors within a district across seasons and years. We also report the share of districts whose test MSE falls when weather is added. As a second test we compute a Diebold–Mariano-type statistic on the district-mean loss differences, treating districts as independent units. Because weather anomalies are spatially correlated, both the bootstrap and this test may understate uncertainty. We therefore also report the gain separately for each test year and each season, as a check on its consistency. Finally, for transparency, we report test-period RMSE for every weight on the grid; this is not used for model choice.

### 4.5 Software and reproducibility

The pipeline is written in Python (pandas, NumPy, XGBoost 3.4.1) with pinned package versions. All raw inputs, the extraction code, the model and the analysis script for this paper are in the public repository [CHECK: archive a tagged release on Zenodo and cite its DOI]. A continuous-integration check reruns the pipeline and fails if the published metrics change. Rerunning the pipeline from the committed raw data on a separate machine (Python 3.13 with the pinned packages) reproduced every reported metric exactly, and re-downloading the 13 yearbook PDFs and re-running the extraction reproduced the yield panel byte for byte.

## 5. Results

### 5.1 Model selection on the training years

Rolling-origin cross-validation on 2016–2021 preferred persistence over the trend line as the base (out-of-fold RMSE 0.234 vs 0.249 t/ha). With the persistence base, the out-of-fold RMSE was almost flat across small weather weights: 0.2339 t/ha for *w* = 0, 0.2337 for *w* = 0.25, then rising to 0.2353, 0.2387 and 0.2439 for *w* = 0.5, 0.75 and 1. The procedure therefore selected *w* = 0.25. The margin over *w* = 0 is small, and on the training years alone the evidence for a weather contribution is weak. The mean out-of-fold R² of the selected configuration was 93.0%, ranging from 88.7% (2020) to 97.7% (2016). The error-feedback correction increased out-of-fold RMSE from 0.245 to 0.272 t/ha and was discarded.

### 5.2 Held-out performance, 2022–2025

Table 1 compares the selected model with the three no-weather baselines on the 632 held-out district-season-years.

**Table 1.** Out-of-sample performance on harvest years 2022–2025 (n = 632; the last-year baseline is scored on the 631 rows with an observation in the previous year).

| Predictor | R² (%) | RMSE (t/ha) | MAE (t/ha) |
| --- | ---: | ---: | ---: |
| District-season average | 67.58 | 0.489 | 0.414 |
| Trend only | 87.70 | 0.301 | 0.229 |
| Last year's yield (persistence) | 92.94 | 0.228 | 0.160 |
| Persistence + 0.25 × weather (selected model) | 93.16 | 0.225 | 0.156 |

The ordering of the baselines answers RQ1. The district-season average, which ignores time, explains two-thirds of the variance, because most of the pooled variance lies between districts and seasons. A per-district linear trend raises R² to 87.7%. Persistence is clearly better than the trend: its RMSE is 24% lower (0.228 vs 0.301 t/ha). Figure 2 shows why. National yields of Aus and Aman rose faster in 2022–2024 than over the training period, and a trend line fitted to 2010–2021 falls behind such a shift, whereas last year's value follows it.

![Figure 2](figures/fig2_national_yield.png)

**Figure 2.** National area-weighted rice yield by season, 2010–2025, computed from all district records. The shaded band marks the held-out test years.

The selected model has the lowest error on all three metrics. Within seasons, its test R² is 77.2% for Aus, 85.6% for Aman and 59.3% for Boro. Its anomaly R², the share of the variance around each district-season's training mean that it explains, is 40.9%. Pooled R² therefore overstates how much of the year-to-year signal is captured: well over half of the variation of yields around their district-season means remains unexplained.

The ranking of predictors is the same in every season (Figure 3). Persistence beats the trend line in all three seasons, by the widest margin in Boro (0.263 vs 0.341 t/ha) and Aman (0.197 vs 0.285 t/ha), and the selected model is marginally better than persistence in each. Boro has the largest errors in absolute terms and the lowest within-season R², with a few large misses in both directions (Figure 4c).

![Figure 3](figures/fig3_skill_by_season.png)

**Figure 3.** Test RMSE (2022–2025) of the four predictors, pooled and by season. Values are printed for the two persistence-based predictors.

![Figure 4](figures/fig4_observed_vs_predicted.png)

**Figure 4.** Observed against predicted yield for the selected model on the test years, by season: (a) Aus, (b) Aman, (c) Boro. The dashed line is the 1:1 line.

### 5.3 How much weather adds

RQ2 asks whether weather adds skill beyond the best baseline. Because the selected model is the persistence base plus a weighted weather term, the cleanest test compares it with the same base without the weather term, on identical rows (Table 2).

**Table 2.** Weather gain over the persistence base on the test years.

| Quantity | Value |
| --- | --- |
| RMSE, persistence base without weather | 0.2283 t/ha |
| RMSE, with weather (*w* = 0.25) | 0.2246 t/ha |
| Change in RMSE | −1.6% |
| Mean reduction in squared error | 0.00166 (t/ha)² |
| 95% CI, district-block bootstrap (10,000 draws) | [0.00121, 0.00212] |
| Districts whose test MSE falls | 54 of 64 (84%) |
| District-season-years whose squared error falls | 68% |

The gain is small. Adding weather reduces RMSE by 1.6%, or about 0.004 t/ha, against a mean test yield of 3.34 t/ha. It is, however, consistent. The bootstrap interval for the mean squared-error reduction excludes zero, 54 of the 64 districts improve (Figure 5a), and a Diebold–Mariano-type test on district-mean loss differences gives *t* = 7.0. This test treats districts as independent. Weather anomalies are spatially correlated, so the effective number of independent units is smaller than 64 and the test statistic is optimistic; we therefore put more weight on the consistency across years and seasons below.

![Figure 5](figures/fig5_weather_gain.png)

**Figure 5.** Weather gain over the persistence base on the test years. (a) Change in each district's test MSE from adding the weather term; blue districts improve, red districts get worse. (b) Change in test RMSE by season, by test year and overall.

**Table 3.** Weather gain by season and by test year (change in RMSE relative to the persistence base; share of rows improved).

| Group | n | RMSE without weather | RMSE with weather | Change | Rows improved |
| --- | ---: | ---: | ---: | ---: | ---: |
| Aus | 184 | 0.206 | 0.197 | −4.0% | 75% |
| Aman | 192 | 0.197 | 0.193 | −1.9% | 74% |
| Boro | 256 | 0.263 | 0.262 | −0.4% | 57% |
| 2022 | 189 | 0.219 | 0.215 | −1.7% | 65% |
| 2023 | 189 | 0.243 | 0.236 | −2.7% | 83% |
| 2024 | 190 | 0.143 | 0.141 | −1.4% | 60% |
| 2025 (Boro only) | 64 | 0.371 | 0.370 | −0.2% | 52% |

The gain appears in every test year and every season (Table 3, Figure 5b), so it does not come from a single unusual season. Its size, though, differs sharply by season. Weather lowers Aus error by 4.0% and Aman error by 1.9%, but Boro error by only 0.4%; the small 2025 gain reflects the fact that 2025 contains only Boro.

### 5.4 Sensitivity to the weather weight

The weight was chosen on the training years, where the choice was close (Section 5.1). Scoring the other grid values on the test years, for transparency only, shows that the selection was conservative. Test RMSE falls steadily as the weight rises: 0.2283 (*w* = 0), 0.2246 (0.25), 0.2217 (0.5), 0.2196 (0.75) and 0.2184 t/ha (1.0). A full weather term would have reduced test RMSE by 4.3% rather than 1.6%. Because this comparison uses the test years, it cannot be used to choose the weight. It does, however, indicate that the 1.6% headline understates rather than overstates the weather signal in 2022–2025, and that cross-validation over 2016–2021 found less weather signal than the test years contained.

## 6. Discussion

### 6.1 Persistence carries most of the skill

The first finding is that last season's official figure is a strong estimator of district rice yields in Bangladesh: it reaches a test R² of 92.9%, and no model in this study improves on it by much. Persistence beat a district trend line in cross-validation and on the test years, by a wide margin on the latter. This agrees with forecasting practice, where the naive forecast is the reference any method must beat (Hyndman & Koehler, 2006), and with crop-yield benchmarks in which simple baselines are hard to outperform when data are short (Meroni et al., 2021; Fofanah, 2026). It also shows why pooled accuracy needs a baseline before it is reported. A model scoring R² 93% could be presented as highly accurate; here, the same figure is almost entirely what last year's yield already provides. High R² values reported for Bangladeshi rice with random splits (e.g., Islam et al., 2024) cannot be read as weather skill without a comparison of this kind.

Persistence outperforms the trend because yields in this panel do not rise smoothly. They move in steps (Figure 2), such as the Aus jump around 2017 and the faster rise of Aus and Aman in 2022–2024. A straight line fitted to earlier years lags each step, while persistence adopts the new level after one season. Whether these steps reflect varietal change, input prices or changes in BBS estimation methods cannot be determined from the data (Section 6.3), but their existence makes persistence the more demanding baseline for Bangladesh, and studies that compare only with a trend line risk overstating the value of weather.

### 6.2 Weather adds a small, consistent and season-dependent gain

The second finding is that seasonal weather from a gridded reanalysis does add skill beyond persistence, but little: 1.6% of RMSE at the selected weight. The gain is consistent across districts, test years and seasons, and the bootstrap interval excludes zero, so it is unlikely to be noise. This mirrors the global picture of modest anomaly skill in data-driven yield models (Kallenberg et al., 2026) and the estimate that climate explains only part of yield variability (Ray et al., 2015).

The ranking of seasons is consistent with how rice is grown in Bangladesh. Boro is grown in the dry season under irrigation: the BBS irrigation statistics put the irrigated Boro area in 2020-21 at about 4.7 million ha, nearly the whole Boro area, compared with about a fifth of the Aman area (Bangladesh Bureau of Statistics, 2024). Seasonal rainfall and soil moisture therefore matter less for Boro, and its yield is shaped more by irrigation, inputs and short heat or cold spells that monthly data do not resolve. Aus is grown from the pre-monsoon into the early monsoon and has no irrigation entry of its own in those statistics. It shows the largest gain, which suggests that its yield depends most directly on the seasonal rainfall, humidity and radiation the model sees; Aman, mostly rain-fed but with some irrigation, lies between the two. This interpretation is consistent with the irrigation figures but is not tested directly here. Because the season effects are this different, a pooled gain hides most of the useful information: the case for adding weather to an operational estimate is strongest for Aus and weakest for Boro.

The weight-sensitivity analysis adds a caution in the other direction. Cross-validation on 2016–2021 chose a light weather weight, but larger weights would have done better in 2022–2025. One possible reason is that the weather–yield relationship was stronger in the test years than in the validation years; another is that six validation years are too few to estimate the optimal weight precisely. Either way, the reported 1.6% should be read as a conservative estimate of what the weather data can contribute, not as an upper bound.

### 6.3 Limitations

Several limitations qualify these results.

*Weather data.* NASA POWER is a coarse (about 0.5°) reanalysis product, sampled here at district centroids and aggregated to months. It smooths local rainfall, cannot represent flash floods, cyclone landfalls or short heat and cold spells, and samples a single point for districts that may span several climatic zones. These are the shocks most likely to damage rice in Bangladesh, so the weather gain measured here is a lower bound for what better weather information could add. Station data, higher-resolution products such as CHIRPS or ERA5-Land, or flood maps could be tested in the same framework.

*Model specification.* With a persistence base, the weather term models the year-on-year change in yield, yet its inputs describe only the current season's weather anomaly. The previous season's anomaly, which is embedded in last year's yield, is not included. Adding it, or using the change in anomalies, is a natural extension that may increase the weather gain. The weather weight was chosen from a coarse grid with few validation years.

*Yield data.* BBS district yields are estimated from crop-cutting surveys: about 50 crop-cut plots of 20 m² per district and season under a stratified two-stage design, combined as area-weighted upazila means (Bangladesh Bureau of Statistics, 2024). With so few plots per district, part of the year-to-year variation in the official figures is sampling error, which no weather model can explain; this also bounds the achievable anomaly R². Changes in estimation procedure between editions cannot be ruled out, and part of the 2022–2024 rise may be methodological rather than agronomic. We use the revised figure where two editions report a crop year; crop year 2019-20 has only a first estimate because the 2021 edition could not be obtained. Yields are computed as production divided by area, which matches the published yields to within 0.001 t/ha for all modelled rows except where the published yield appears to contain a transcription error. District-seasons with under 500 ha were excluded.

*Evaluation.* The test period covers four harvest years, one of which contains only Boro, so year-to-year variation in the gain is estimated from very few independent seasons. Districts are not independent, because neighbouring districts share weather, so the bootstrap and the Diebold–Mariano-type test likely understate uncertainty.

*Use case.* One-step-ahead persistence assumes that last season's official estimate is available. This holds for estimating a season shortly after harvest but not for pre-season or in-season forecasting, where persistence would be weaker and weather possibly more valuable. The weather inputs here also cover the full season, so the results describe end-of-season estimation, not forecasting.

## 7. Conclusion

We built a verified district-by-season rice yield panel for Bangladesh for 2010–2025 directly from 13 editions of the BBS yearbook, and used it to ask how much gridded weather adds to simple baselines out of sample. Last season's official yield explains 92.9% of the variance of 2022–2025 district yields and beats a district trend line by a wide margin. Adding seasonal weather anomalies from NASA POWER lowers the error by a further 1.6%. The gain is small but consistent across districts, years and seasons, is largest for monsoon-season Aus and smallest for irrigated Boro, and is likely conservative.

For practice, this means that a weather-based district yield estimate for Bangladesh should be judged against persistence, not against a trend line or a pooled R², and that the value of weather information lies mainly in the monsoon seasons. For research, it points to two next steps: richer weather information that resolves floods and short extremes, and evaluation at forecast lead times where last season's figure is not yet the dominant signal. The data, extraction code and analysis are released so that both can be tested against the same baselines.

---

## Declarations

**Data availability.** District rice yields were extracted from the *Yearbook of Agricultural Statistics of Bangladesh*, editions 2012–2025 (Bangladesh Bureau of Statistics), available at https://bbs.gov.bd/pages/static-pages/6922e0d6933eb65569e28cbf; the PDF URLs and SHA-256 checksums are listed in the repository. Weather data are from the NASA POWER project (https://power.larc.nasa.gov/). The cross-check panel is available from Mendeley Data (https://doi.org/10.17632/h94z4ftts2.1, CC BY 4.0). The extracted panel is included in the code repository. [CHECK: Zenodo DOI for the tagged release.]

**Code availability.** All code for data extraction, modelling and the analyses in this paper is available at https://github.com/tahmidxp96/CropPred (analysis script `paper/scripts/paper_analysis.py`). [CHECK: archive a tagged release on Zenodo.]

**Ethics.** This study uses published aggregate statistics and public reanalysis data. It involves no human participants.

**Author contributions (CRediT).** *[To complete.]*

**Funding.** *[To complete.]*

**Conflicts of interest.** *[To complete.]*

**Use of AI tools.** *[To complete at the disclosure stage. Draft text: An AI assistant (Claude, Anthropic) was used to help with code, data extraction checks and drafting of the manuscript text. The author verified all data, analyses, citations and text and takes full responsibility for the content.]*

---

## References

*Verification markers (Stage 2.5 integrity check, 2026-12-11) are kept until the final citation check and are removed before submission.*

Al Mamun, M. A., Islam Nihad, S. A., Sarkar, M. A. R., Sarker, M. R., Skalicka, J., & Skalicky, M. (2023). Spatio-temporal variability of climatic variables and its impacts on rice yield in Bangladesh. *Frontiers in Sustainable Food Systems, 7*, 1290055. https://doi.org/10.3389/fsufs.2023.1290055 **[V]**
Bangladesh Bureau of Statistics. (2024). *Yearbook of agricultural statistics 2024*. Statistics and Informatics Division, Ministry of Planning. https://bbs.gov.bd/pages/static-pages/6922e0d6933eb65569e28cbf **[V: methodology section 1.2.8, land utilisation table and Table 7.8.1 checked in the PDF]**
Bangladesh Bureau of Statistics. (2012–2025). *Yearbook of agricultural statistics of Bangladesh* (editions 2012–2025). Statistics and Informatics Division, Ministry of Planning. https://bbs.gov.bd/pages/static-pages/6922e0d6933eb65569e28cbf **[V]**
Chen, T., & Guestrin, C. (2016). XGBoost: A scalable tree boosting system. In *Proceedings of the 22nd ACM SIGKDD International Conference on Knowledge Discovery and Data Mining* (pp. 785–794). https://doi.org/10.1145/2939672.2939785 **[V: existence, title and venue confirmed by search 2026-12-11; volume/pages from Stage 1]**
Fofanah, I. D. (2026). *Can machine learning forecast rice yields in data-constrained settings? Satellite climate data, national crop statistics, and lessons from Sierra Leone* (arXiv:2606.13959). arXiv. **[V]**
Gelaro, R., et al. (2017). The Modern-Era Retrospective Analysis for Research and Applications, Version 2 (MERRA-2). *Journal of Climate, 30*(14), 5419–5454. https://doi.org/10.1175/JCLI-D-16-0758.1 **[V: existence, title and venue confirmed by search 2026-12-11; volume/pages from Stage 1]**
Hyndman, R. J., & Koehler, A. B. (2006). Another look at measures of forecast accuracy. *International Journal of Forecasting, 22*(4), 679–688. https://doi.org/10.1016/j.ijforecast.2006.03.001 **[V: existence, title and venue confirmed by search 2026-12-11; volume/pages from Stage 1]**
Islam, M. M. (2026). *Replication materials for "Growing-season climate anomalies and regional rice productivity in Bangladesh"* (Version 1) [Data set]. Mendeley Data. https://doi.org/10.17632/h94z4ftts2.1 **[V]**
Islam, T., Mazumder, T., Roni, M. N. S., & Nur, M. S. (2024). A comparative study of machine learning models for predicting Aman rice yields in Bangladesh. *Heliyon, 10*(23), e40764. https://doi.org/10.1016/j.heliyon.2024.e40764 **[V]**
Kallenberg, M., Janz, P., Jörges, C., Saxena, V., Poudel, P., Rafi, M. M., & Athanasiadis, I. N. (2026). Benchmarking the state of AI for crop yield forecasting: A global assessment across modeling paradigms. arXiv:2611.19330 (to appear, KDD '27). **[V]**
Kaufman, S., Rosset, S., Perlich, C., & Stitelman, O. (2012). Leakage in data mining: Formulation, detection, and avoidance. *ACM Transactions on Knowledge Discovery from Data, 6*(4), Article 15. https://doi.org/10.1145/2382577.2382579 **[V: existence, title and venue confirmed by search 2026-12-11; volume/pages from Stage 1]**
Leng, G., & Hall, J. W. (2020). Predicting spatial and temporal variability in crop yields: An inter-comparison of machine learning, regression and process-based models. *Environmental Research Letters, 15*(4), 044027. https://doi.org/10.1088/1748-9326/ab7b24 **[V]**
Lobell, D. B., & Burke, M. B. (2010). On the use of statistical models to predict crop yield responses to climate change. *Agricultural and Forest Meteorology, 150*(11), 1443–1452. https://doi.org/10.1016/j.agrformet.2010.07.008 **[V: existence, title and venue confirmed by search 2026-12-11; volume/pages from Stage 1]**
Lobell, D. B., Schlenker, W., & Costa-Roberts, J. (2011). Climate trends and global crop production since 1980. *Science, 333*(6042), 616–620. https://doi.org/10.1126/science.1204531 **[V: existence, title and venue confirmed by search 2026-12-11; volume/pages from Stage 1]**
Meroni, M., Waldner, F., Seguini, L., Kerdiles, H., & Rembold, F. (2021). Yield forecasting with machine learning and small data: What gains for grains? *Agricultural and Forest Meteorology, 308–309*, 108555. https://doi.org/10.1016/j.agrformet.2021.108555 **[V: existence, title and venue confirmed by search 2026-12-11; volume/pages from Stage 1]**
Mikovitz, J. C., Stackhouse, P., Jr., Patadia, F., Macpherson, B., & Khadka, N. (2023). *A global agroclimatology solar insolation and meteorological parameter data base: Meteorological evaluation and application updates to NASA POWER* [Poster]. ASA-CSSA-SSSA International Annual Meeting, St. Louis, MO. NTRS 20230015396. **[V]**
Paudel, D., Boogaard, H., de Wit, A., Janssen, S., Osinga, S., Pylianidis, C., & Athanasiadis, I. N. (2021). Machine learning for large-scale crop yield forecasting. *Agricultural Systems, 187*, 103016. https://doi.org/10.1016/j.agsy.2020.103016 **[V: existence, title and venue confirmed by search 2026-12-11; volume/pages from Stage 1]**
Ray, D. K., Gerber, J. S., MacDonald, G. K., & West, P. C. (2015). Climate variation explains a third of global crop yield variability. *Nature Communications, 6*, 5989. https://doi.org/10.1038/ncomms6989 **[V: existence, title and venue confirmed by search 2026-12-11; volume/pages from Stage 1]**
Roberts, D. R., Bahn, V., Ciuti, S., Boyce, M. S., Elith, J., Guillera-Arroita, G., … Dormann, C. F. (2017). Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure. *Ecography, 40*(8), 913–929. https://doi.org/10.1111/ecog.02881 **[V: existence, title and venue confirmed by search 2026-12-11; volume/pages from Stage 1]**
Sarker, M. A. R., Alam, K., & Gow, J. (2012). Exploring the relationship between climate change and rice yield in Bangladesh: An analysis of time series data. *Agricultural Systems, 112*, 11–16. https://doi.org/10.1016/j.agsy.2012.06.004 **[V: existence, title and venue confirmed by search 2026-12-11; volume/pages from Stage 1]**
Schlenker, W., & Roberts, M. J. (2009). Nonlinear temperature effects indicate severe damages to U.S. crop yields under climate change. *Proceedings of the National Academy of Sciences, 106*(37), 15594–15598. https://doi.org/10.1073/pnas.0906865106 **[V: existence, title and venue confirmed by search 2026-12-11; volume/pages from Stage 1]**
Shahrier, R., Hasan, M. N., Ankita, S. Y., Tasnim, I., & Rahman, K. T. (2025). Impact of climate change on Boro rice production in Bangladesh: Evidence from time series modeling. *PLOS ONE, 20*(7), e0328699. https://doi.org/10.1371/journal.pone.0328699 **[V]**
van Klompenburg, T., Kassahun, A., & Catal, C. (2020). Crop yield prediction using machine learning: A systematic literature review. *Computers and Electronics in Agriculture, 177*, 105709. https://doi.org/10.1016/j.compag.2020.105709 **[V: existence, title and venue confirmed by search 2026-12-11; volume/pages from Stage 1]**
Van Wart, J., Grassini, P., Yang, H., Claessens, L., Jarvis, A., & Cassman, K. G. (2015). Creating long-term weather data from thin air for crop simulation modeling. *Agricultural and Forest Meteorology, 209–210*, 49–58. https://doi.org/10.1016/j.agrformet.2015.02.020 **[V: existence, title and venue confirmed by search 2026-12-11; volume/pages from Stage 1]**
