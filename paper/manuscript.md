# How much does weather add? Persistence, trend and reanalysis-weather baselines for district rice yield estimation in Bangladesh

*Draft v0.1 (Stage 2), 2026-12-10. General format: IMRaD, APA 7. Target journal to be chosen.*

*Drafting markers: `[CITE: …]` marks a claim that still needs a verified source. `[CHECK]` marks a detail to confirm at the integrity check. Numbers in Sections 5–6 come from `paper/scripts/paper_analysis.py` (outputs in `paper/results/`) and the committed pipeline metrics in `public/data/summary.json`.*

---

## Abstract

*To be written after Results and Discussion are final.*

**Keywords:** rice yield; Bangladesh; persistence baseline; gridded weather; NASA POWER; out-of-sample evaluation

---

## 1. Introduction

Rice is the staple crop of Bangladesh. It is grown in three seasons: Aus (pre-monsoon to monsoon), Aman (monsoon) and Boro (dry season, irrigated) [CITE: rice share of cropland and calories, e.g., BRRI or FAOSTAT]. The Bangladesh Bureau of Statistics (BBS) publishes area, production and yield for each season and district in its annual *Yearbook of Agricultural Statistics*. These district figures feed food-security planning, import decisions and research. Estimating them as soon as a season ends, and understanding how much of their year-to-year variation weather explains, are therefore practical questions as well as scientific ones.

Two lines of work address these questions, and they rarely meet. The first is explanatory. Time-series and panel regressions relate rice yields in Bangladesh to temperature, rainfall and humidity, usually at the national level or at a few dozen weather stations (Al Mamun et al., 2023; Sarker et al., 2012; Shahrier et al., 2025). These studies estimate effects in-sample; they do not ask whether the weather signal improves an estimate of a season that the model has not seen. The second line is predictive. Machine-learning studies report high accuracy for Bangladeshi rice, but often with random train–test splits of trending series (e.g., Islam et al., 2024). A random split lets the model see later years while predicting earlier ones, and a high pooled R² on a trending series can come almost entirely from the trend (Kaufman et al., 2012; Roberts et al., 2017).

The international benchmarking literature points to a simple test that both lines leave out: compare the weather-driven model against baselines that use no weather at all. Simple benchmarks beat many machine-learning configurations in small-data yield forecasting (Meroni et al., 2021), and a recent global assessment finds that, although data-driven models usually beat a trend line, their skill on yield anomalies is modest (Kallenberg et al., 2026). For an annual series the most obvious benchmark is persistence, the last observed value, which is the standard naive forecast (Hyndman & Koehler, 2006). A weather model that does not beat persistence adds nothing that last season's official statistic did not already provide.

This paper applies that test to official district-by-season rice yields in Bangladesh. We ask two questions:

- **RQ1.** How well do no-weather baselines (the district-season average, a per-district linear trend, and persistence) estimate district rice yields one season ahead, out of sample?
- **RQ2.** Does seasonal weather from a gridded reanalysis product add measurable skill over the best of those baselines?

To answer them we first had to build the data. Most published district-level rice data for Bangladesh are secondary compilations. We extracted district Aus, Aman and Boro yields for harvest years 2010–2025 directly from 13 editions of the BBS yearbook. We kept only records that are internally consistent, and checked them against overlapping editions and against an independent compilation (Islam, 2026). We paired the yields with seasonal weather from NASA POWER at district centroids. We then compared baselines and a weather-anomaly model under rolling-origin cross-validation and a temporal hold-out of 2022–2025.

The paper makes three contributions. First, it provides a verified, reproducible district-season yield panel for 2010–2025 drawn from the primary BBS publications, with the extraction and checks released as code. Second, it gives the first out-of-sample, baseline-anchored assessment of how much gridded weather adds to official district rice yields in Bangladesh. Third, it reports a result that is less flattering than much of the literature but easier to use: persistence carries almost all of the skill (test R² 92.9%), and weather anomalies reduce error by a further 1.6%, a small gain that is consistent across districts and statistically distinguishable from zero.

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

Each crop year appears in two consecutive editions, first as an estimate and then possibly revised. We kept the later (revised) figure. For the 2,087 district-season-years found in both editions, 99.3% are identical; the largest revision is 0.32 t/ha.

Seasons were assigned to harvest years following the crop calendar. For crop year *Y*–(*Y*+1), Aus and Aman are harvested in calendar year *Y* and Boro in *Y*+1. The result is a panel of 2,861 district-season-years covering harvest years 2010–2025 and all 64 districts; Aus and Aman run to 2024 and Boro to 2025. We excluded from modelling the 85 district-season-years with less than 500 ha of the season's rice, mostly Aus in urban or Boro-dominated districts, whose yields rest on very small samples. The modelling panel has 2,776 rows.

[Figure 1 about here: national area-weighted yield by season, 2010–2025.]

### 3.2 Cross-check against an independent compilation

We compared the extraction with the BRRI panel released by Islam (2026), which covers 64 districts × 3 seasons × 2015-16 to 2023-24 (1,728 rows). Of these, 1,700 match a district-season-year in our extraction. For 97.8% of the matched rows, yield agrees exactly (absolute difference ≤ 0.001 t/ha) and area agrees within 0.5%. The remaining rows are pairs of neighbouring districts whose values are exchanged in the BRRI compilation: Narsingdi with Narayanganj, and Meherpur with Moulvibazar, for Aus 2019-20 to 2021-22. In every case the BBS PDF agrees with our extraction. For example, the 2020 yearbook gives Narsingdi Aus 2019-20 as 2.579 t/ha.

### 3.3 Weather

Monthly weather for 2009–2025 was taken from NASA POWER (Gelaro et al., 2017; Mikovitz et al., 2023) at the centroid of each district (13,056 district-months). The variables are mean, maximum and minimum 2-m air temperature, precipitation, relative and specific humidity, dew point, all-sky surface solar radiation, surface and root-zone soil wetness, evapotranspiration, skin temperature and wind speed.

Monthly values were aggregated to seasons using a fixed calendar: Aus April–August, Aman July–December, and Boro December of the previous year to May. For each season we computed mean temperature, total rainfall, mean relative humidity, mean solar radiation, growing degree days above 10 °C, mean diurnal temperature range, mean surface and root-zone soil wetness, mean specific humidity, total actual evapotranspiration and Hargreaves–Samani potential evapotranspiration. We added two threshold indices: a flood index for Aus and Aman that is positive when mean surface soil wetness exceeds 0.82, and a drought index for Boro that is positive when mean root-zone wetness falls below 0.50. The 64 district-months needed before January 2009 (the December preceding Boro 2009) were filled with each district's monthly climatology; they affect no modelled season, because modelled Boro seasons start in harvest year 2010.

### 3.4 An older test set

As a second, independent check we used a district table for 2005–2014 covering the 16 former (greater) districts and three seasons (450 rows), with NASA POWER weather for 2004–2014 aggregated in the same way. It starts five years before the yearbook panel above, uses the older greater-district boundaries and has a different provenance [CHECK: document the source of this table], so it is analysed separately: training 2005–2012, cross-validation on 2009–2012 and test 2013–2014.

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

The key comparison is between the full model and its own base without the weather term, evaluated on the same rows. We measure the weather gain as the mean reduction in squared error and assess its uncertainty with a district-block bootstrap: we resample the 64 districts with replacement 10,000 times, keeping all test rows of each sampled district together, and take the 2.5th and 97.5th percentiles of the mean squared-error reduction. Resampling whole districts respects the correlation of errors within a district across seasons and years. We also report the share of districts whose test MSE falls when weather is added.

### 4.5 Software and reproducibility

The pipeline is written in Python (pandas, NumPy, XGBoost 3.4.1) with pinned package versions. All raw inputs, the extraction code, the model and the analysis script for this paper are in the public repository [CHECK: archive a tagged release on Zenodo and cite its DOI]. A continuous-integration check reruns the pipeline and fails if the published metrics change. Reruns on different hardware can differ in the fourth decimal of RMSE because of floating-point differences in tree fitting; we report the values from the committed reference run.

## 5. Results

*[Drafting after the analysis outputs are verified.]*

## 6. Discussion

*[Drafting after Results.]*

### 6.1 Limitations

*[Drafting after Results.]*

## 7. Conclusion

*[Drafting after Discussion.]*

---

## Declarations

**Data availability.** *[To complete: repository URL, Zenodo DOI, BBS yearbook URLs, Mendeley dataset DOI.]*

**Code availability.** *[To complete.]*

**Ethics.** This study uses published aggregate statistics and public reanalysis data. It involves no human participants.

**Author contributions (CRediT).** *[To complete.]*

**Funding.** *[To complete.]*

**Conflicts of interest.** *[To complete.]*

**Use of AI tools.** *[To complete at the disclosure stage.]*

---

## References

*[To be assembled from the Stage 1 bibliography after the citation check.]*
