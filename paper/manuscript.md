# Does gridded weather add skill beyond persistence? An out-of-sample test on official district rice yields in Bangladesh

*Draft v0.5 (v0.4 plus the shock-indicator test in Sections 4.5 and 5.6; re-reviewed, integrity-checked, humanizer pass, AI declaration), 2026-12-14. General format: IMRaD, APA 7. Target journal to be chosen.*

*Drafting markers: `[CHECK]` marks a detail to confirm before submission. Numbers in Sections 5–6 come from `paper/scripts/revision_analysis.py` (outputs in `paper/results/revision/`), and those in Section 5.6 from `paper/shocks/shock_analysis.py` (outputs in `paper/results/shocks/`); the original specification is reproduced by `paper/scripts/paper_analysis.py` (outputs in `paper/results/`).*

---

## Abstract

Official district rice yields in Bangladesh are often modelled with weather data but rarely tested against baselines that use none. We extracted district Aus, Aman and Boro yields for harvest years 2010–2025 from 13 editions of the Bangladesh Bureau of Statistics yearbook (2,861 district-season-years, 64 districts), checked them against overlapping editions and an independent compilation, and paired them with seasonal weather anomalies from NASA POWER. Model choices were made by rolling-origin cross-validation on 2010–2021 and scored on a hold-out of 2022–2025. Last season's yield (persistence) explained 92.9% of the variance of held-out yields (RMSE 0.228 t/ha) and beat a district trend line (0.301 t/ha). Adding each season's mean annual yield increase (drift) lowered RMSE to 0.215 t/ha, and a 3:1 blend of persistence-with-drift and the trend line, the base chosen by cross-validation, lowered it to 0.211 t/ha (R² 94.0%). Weather anomalies, fitted by gradient boosting or ridge regression to de-meaned yield changes, added no detectable skill. Cross-validation set the weather weight to zero or 0.25, the best weather model changed test RMSE by less than 0.1%, and permutation tests that reassigned weather among districts within each season-year gave p = 0.19–0.68. An apparent 1.6% weather gain in an earlier specification came from the weather model learning the drift. The result held under an alternative crop calendar and in coastal, haor and hill districts. Daily-rainfall flood indicators, coastal wind and satellite NDVI added no skill either, partly because flood losses appear in BBS area rather than in yield. Weather-based estimates of district yields should be benchmarked against persistence with drift.

*(About 250 words. Re-check the word limit once the journal is chosen.)*

**Keywords:** rice yield; Bangladesh; persistence baseline; gridded weather; NASA POWER; out-of-sample evaluation

---

## 1. Introduction

Rice is the staple crop of Bangladesh and occupies about three-quarters of its gross cropped area: about 11.7 of 16.0 million ha in 2020-21 (Bangladesh Bureau of Statistics, 2024). It is grown in three seasons: Aus (pre-monsoon to monsoon), Aman (monsoon) and Boro (dry season, irrigated). The Bangladesh Bureau of Statistics (BBS) publishes area, production and yield for each season and district in its annual *Yearbook of Agricultural Statistics*. These district figures feed food-security planning, import decisions and research. Estimating them soon after a season ends, and knowing how much of their year-to-year variation weather explains, are therefore practical questions as well as scientific ones.

Two lines of work address these questions, and they rarely meet. The first is explanatory. Time-series and panel regressions relate rice yields in Bangladesh to temperature, rainfall and humidity, usually at the national level or at a few dozen weather stations (Al Mamun et al., 2023; Rahman et al., 2017; Sarker et al., 2012; Shahrier et al., 2025). These studies estimate effects in-sample; they do not ask whether the weather signal improves an estimate of a season that the model has not seen. The second line is predictive. Machine-learning studies report high accuracy for Bangladeshi rice, but often with random train–test splits of trending series (e.g., Islam et al., 2024). A random split lets the model see later years while predicting earlier ones, and a high pooled R² on a trending series can come almost entirely from the trend (Kaufman et al., 2012; Roberts et al., 2017).

The international benchmarking literature points to a simple test that both lines leave out: compare the weather-driven model against baselines that use no weather at all. Simple benchmarks beat many machine-learning configurations in small-data yield forecasting (Meroni et al., 2021), and a recent global assessment finds that, although data-driven models usually beat a trend line, their skill on yield anomalies is modest (Kallenberg et al., 2026). For an annual series the most obvious benchmark is persistence, the last observed value, which is the standard naive forecast (Hyndman & Koehler, 2006). A weather model that does not beat persistence adds nothing that last season's official statistic did not already provide.

This paper applies that test to official district-by-season rice yields in Bangladesh. We ask two questions:

- **RQ1.** How well do no-weather baselines (the district-season average, a per-district linear trend, persistence, persistence with drift, and blends of persistence and trend) estimate district rice yields one season ahead, out of sample?
- **RQ2.** Does seasonal weather from a gridded reanalysis product add measurable skill over the best of those baselines?

To answer them we first had to build the data. Most published district-level rice data for Bangladesh are secondary compilations. We extracted district Aus, Aman and Boro yields for harvest years 2010–2025 directly from 13 editions of the BBS yearbook. We kept only records that are internally consistent, and checked them against overlapping editions and against an independent compilation (Islam, 2026). We paired the yields with seasonal weather from NASA POWER at district centroids. We then compared baselines and weather-anomaly models under rolling-origin cross-validation and a temporal hold-out of 2022–2025.

The paper makes three contributions. First, it provides a verified, reproducible district-season yield panel for 2010–2025 drawn from the primary BBS publications, with the extraction and checks released as code. Second, it gives the first out-of-sample, baseline-anchored assessment of how much gridded weather adds to official district rice yields in Bangladesh. Third, it shows how easily a weather gain can be manufactured. In our first specification the weather model appeared to reduce error by 1.6%, consistently across districts, years and seasons. Once the base included the mean annual yield increase, the gain disappeared: the weather model had learned the drift, not the weather. With a persistence-with-drift base, monthly reanalysis weather adds no detectable skill, and the inference that made the earlier gain look significant treated 64 districts as independent when the weather signal varies mainly between about ten season-years.

Section 2 reviews related work. Section 3 describes the data and Section 4 the methods. Section 5 reports the results, Section 6 discusses them with their limitations, and Section 7 concludes.

## 2. Literature review

### 2.1 Weather and crop yields

Weather is one of several drivers of crop yield variability, and rarely the largest. Ray et al. (2015) estimate that climate variation explains about a third of global year-to-year yield variability, with large differences between regions and crops. Over decades, technology, management and input use set the yield level, and weather moves yields around that level. Lobell et al. (2011) show that climate trends since 1980 have measurably reduced global maize and wheat production even as yields rose overall. Schlenker and Roberts (2009) demonstrate strongly nonlinear temperature effects on US crop yields, with sharp damage above crop-specific thresholds. A practical consequence for statistical modelling is that weather effects are best estimated on yields after the trend has been removed, and that models must be checked carefully before they are used for prediction (Lobell & Burke, 2010).

### 2.2 Machine learning for yield prediction, and how to evaluate it

Machine-learning yield studies have multiplied, but their methods and evaluation practices vary widely (van Klompenburg et al., 2020). Tree ensembles do well in several comparisons; Leng and Hall (2020) find that random forests explain more of the spatial and temporal variability of US maize yields than regression or process-based models. Large-scale operational work stresses that a model should be judged against a trend baseline and under the information that would really be available at forecast time (Paudel et al., 2021).

Two evaluation problems recur. The first is leakage: information about the target reaching the model through the features or the validation design (Kaufman et al., 2012). The second is random cross-validation on data with temporal or spatial structure, which overstates skill because neighbouring years and places are correlated (Roberts et al., 2017). Both inflate accuracy on trending yield series, and comparisons with simple benchmarks show by how much. Meroni et al. (2021) find that in small-data settings, simple benchmarks outperformed up to 60% of the machine-learning configurations they tested. Kallenberg et al. (2026) benchmark data-driven models across many countries and find that they beat a trend baseline in most countries, yet their correlation with yield anomalies is low (about 0.13–0.16); they warn that pooled accuracy measures hide this. Fofanah (2026) uses persistence as the baseline for rice in Sierra Leone and finds that models built only on crop statistics do not beat it.

The forecasting literature has long treated persistence (the naive or random-walk forecast) as the reference that any method must beat, and the random walk with drift as its natural extension for trending series (Hyndman & Koehler, 2006). Crop yield studies use either less often than trend baselines, even though, for annual series with level shifts, persistence can be the harder benchmark.

### 2.3 Rice, climate and yield in Bangladesh

Studies of climate and rice yield in Bangladesh are mainly national, regional or station-based. Sarker et al. (2012) analyse national time series of Aus, Aman and Boro yields and find season-specific effects of temperature, rainfall and humidity. Rahman et al. (2017) relate rice yields in three major ecosystems to rainfall and temperature indices and find that a drought index and diurnal temperature range explain about 41–49% of Aman yield variability, with weaker relationships for Aus and Boro. Al Mamun et al. (2023) combine 35 Bangladesh Meteorological Department stations for 1970–2020 with quantile regression and report that climate variables explain 20–57% of yield variation, depending on season. Shahrier et al. (2025) fit an autoregressive distributed lag model to national Boro production for 1972–2019. Banerjee (2010) estimates the effect of floods on agricultural output across districts. These studies estimate effects in-sample; none tests whether weather improves an out-of-sample estimate.

Process-based crop models are a second strand. DSSAT simulations for Bangladesh project Boro yield losses under warming and quantify the sensitivity of rice to temperature and carbon dioxide (Basak et al., 2010, 2013). Such models need field-level management and soil inputs and are used mainly for scenarios, not for estimating official district yields.

Remote sensing is a third strand. MODIS and Sentinel-1 imagery have been used to map the extent and phenology of Aus, Aman and Boro rice (Gumma et al., 2014; Singha et al., 2019), to forecast Boro production from vegetation indices (Faisal et al., 2019), and to quantify Boro losses from flash floods in the north-eastern haor basin (Ahmed et al., 2017). These approaches target the same quantity from a different information source and can observe shocks, such as inundation, that monthly weather at a single point cannot.

Predictive studies on Bangladeshi rice exist but use national series and random splits. Islam et al. (2024) compare machine-learning models for national Aman production over 1970–2022 and report R² of 0.964 with a random 80/20 split. On a series with a strong trend, this design cannot separate skill from trend-following (Section 2.2).

The closest related work is the panel compiled by Islam (2026) from BBS yearbooks via the Bangladesh Rice Research Institute (BRRI) and released on Mendeley Data. It covers 64 districts and three seasons for 2015-16 to 2023-24 and combines yields with CHIRPS rainfall and ERA5-Land temperature. Its documentation describes fixed-effects regressions of yield on growing-season climate anomalies, including heavy-rainfall measures, with district × crop and crop × crop-year fixed effects and errors clustered by district; the associated manuscript had not been published when we checked (December 2026). Our study differs in three ways. We measure out-of-sample skill against no-weather baselines instead of estimating associations. Our panel is longer (2010–2025) and taken directly from the yearbook PDFs, with cross-edition checks. And our cross-check identifies a small number of rows that are swapped between neighbouring districts in that compilation (Section 3.2).

Finally, the official figures themselves are estimates. BBS and the Department of Agricultural Extension (DAE) publish different rice production figures for the same seasons, partly because their crop-cut protocols differ (Kabir et al., 2016). This bounds how closely any model can track the official series.

### 2.4 Gridded weather data

Where station networks are sparse, gridded products supply weather for every location. NASA POWER provides daily and monthly surface meteorology globally, drawing on the MERRA-2 reanalysis (Gelaro et al., 2017), and has been evaluated against surface stations (Mikovitz et al., 2023). Gridded weather can stand in for missing station data in crop modelling (Van Wart et al., 2015), but at roughly 0.5° resolution it smooths local rainfall extremes and does not resolve flooding, which matters for Aman and Aus rice in Bangladesh. In coastal districts, salinity and tidal surges also control yields in ways no weather variable captures (Clarke et al., 2015).

### 2.5 Gap

No prior study tests out of sample whether gridded weather adds skill to official district-by-season rice yields in Bangladesh beyond trend and persistence baselines. The national and station-based studies estimate effects in-sample, the machine-learning studies use national series and random splits, and the closest district panel is used for explanation.

## 3. Data

### 3.1 Rice yields from the BBS yearbooks

Yields come from the *Yearbook of Agricultural Statistics of Bangladesh* published by BBS (Bangladesh Bureau of Statistics, 2012–2025). Each edition reports, for every district, the area, production and yield of Total Aus, Total Aman and Total Boro rice for the two most recent crop years. We used the 13 editions published from 2012 to 2025. The link to the 2021 edition on the BBS website is broken, but its two crop years (2019-20 and 2020-21) also appear in the 2020 and 2022 editions, so no year is missing. The download URLs and SHA-256 checksums of all PDFs are recorded in the repository.

We read the text layer of each PDF and parsed one row per district for each season table and crop year. District names vary in spelling across editions; we mapped all variants to the 64 current district names and reviewed fuzzy matches by hand. Each row reports area twice (acres and hectares), yield twice (maunds per acre and t/ha) and production once. This redundancy allows an internal check: we kept a record only if its yield lay between 0.3 and 9 t/ha and either production agreed with area × yield or the two yield figures agreed with each other. Of 4,966 extracted records, 4,933 passed. The 33 failures are blank Aus entries in northern districts and a block of Boro rows in the 2014 edition whose columns are shifted in the PDF.

Each crop year appears in two consecutive editions, first as an estimate and then possibly revised. We kept the later (revised) figure, and kept the first estimate for the timeline check in Section 5.5. Crop year 2019-20 has only a first estimate, because the 2021 edition, which would have revised it, could not be obtained. For the 2,087 district-season-years found in both editions, 99.3% are identical; the largest revision is 0.32 t/ha.

Seasons were assigned to harvest years following the crop calendar. For crop year *Y*–(*Y*+1), Aus and Aman are harvested in calendar year *Y* and Boro in *Y*+1. Yield was computed as production divided by area, which reproduces the published t/ha figure to within 0.001 t/ha except for small-area rows and an apparent transcription error in one published yield. The result is a panel of 2,861 district-season-years covering harvest years 2010–2025 and all 64 districts; Aus and Aman run to 2024 and Boro to 2025. We excluded from modelling the 85 district-season-years with less than 500 ha of the season's rice, mostly Aus in urban or Boro-dominated districts, whose yields rest on very small samples. The modelling panel has 2,776 rows.

The repository also contains an older table of yields for 16 districts covering 2005–2014, whose source is not documented. We did not use it in this paper. In an exploratory check made before it was set aside, weather did not improve on the no-weather baselines in that table either.

National yields by season are shown in Figure 2 (Section 5.2). Figure 1 shows the study area: the distribution of rice area across the 64 districts and the share of it under Boro, which is highest in the central and north-eastern floodplains and lowest in the coastal south and the Chittagong Hill Tracts.

![Figure 1](figures/fig1_study_area.png)

**Figure 1.** Study area. (a) Mean annual rice area of all three seasons, 2011–2021, by district, with division names. (b) Boro share of district rice area. District boundaries: geoBoundaries (BBS, OCHA ROAP), CC BY 3.0 IGO.

### 3.2 Cross-check against an independent compilation

We compared the extraction with the BRRI panel released by Islam (2026), which covers 64 districts × 3 seasons × 2015-16 to 2023-24 (1,728 rows). Of these, 1,700 match a district-season-year in our extraction. For 97.8% of the matched rows, yield agrees exactly (absolute difference ≤ 0.001 t/ha) and area agrees within 0.5%. The remaining rows are pairs of neighbouring districts whose values are exchanged in the BRRI compilation: Narsingdi with Narayanganj, and Meherpur with Moulvibazar, for Aus 2019-20 to 2021-22. In every case the BBS PDF agrees with our extraction. For example, the 2020 yearbook gives Narsingdi Aus 2019-20 as 2.579 t/ha.

### 3.3 Weather

Monthly weather for 2009–2025 was taken from NASA POWER (Gelaro et al., 2017; Mikovitz et al., 2023) at the centroid of each district (13,056 district-months). The variables are mean, maximum and minimum 2-m air temperature, precipitation, relative and specific humidity, dew point, all-sky surface solar radiation, surface and root-zone soil wetness, evapotranspiration, skin temperature and wind speed.

Monthly values were aggregated to seasons using a fixed national calendar: Aus April–August, Aman July–December, and Boro December of the previous year to May. These windows span sowing to harvest in the main growing areas, following the seasonal phenology mapped by Gumma et al. (2014), and Section 5.5 tests a narrower alternative. For each season we computed mean temperature, total rainfall, mean relative humidity, mean solar radiation, growing degree days above 10 °C, mean diurnal temperature range, mean surface and root-zone soil wetness, mean specific humidity, total actual evapotranspiration, and a Hargreaves-type potential evapotranspiration index that uses surface solar radiation in place of extraterrestrial radiation. We added a flood index for Aus and Aman that is positive when mean surface soil wetness exceeds 0.82. Like the other variables, it enters the weather models as an anomaly from the district's own climatology (Section 4.2). A drought index for Boro, defined on root-zone wetness, was used in the original specification but is dropped in the revised one, because Boro is almost entirely irrigated. The 64 district-months needed before January 2009 (the December preceding Boro 2009) were filled with each district's monthly climatology; they affect no modelled season, because modelled Boro seasons start in harvest year 2010.

## 4. Methods

### 4.1 Model structure

Let *y*<sub>*d,s,t*</sub> be the yield of district *d*, season *s* and harvest year *t*. Every estimate is the sum of a base and a weighted weather term:

ŷ<sub>*d,s,t*</sub> = *b*<sub>*d,s,t*</sub> + *w* · *f*(**x**<sub>*d,s,t*</sub>),

where *b* uses no weather, *f* is a model of the weather anomaly and *w* ∈ {0, 0.25, 0.5, 0.75, 1} is a shrinkage weight chosen by cross-validation. Setting *w* = 0 recovers the base alone, so the procedure can conclude that weather adds nothing.

**Bases.** Seven candidate bases use no weather. Let *P*<sub>*d,s,t*</sub> be the most recent observed yield of the same district and season within the previous three years, and *g* the number of years since that observation (one year ahead, *g* = 1 and *P* is last year's yield).

- *Trend*: a least-squares line in year, fitted separately for each district and season on the training years.
- *Persistence*: *P*. If no observation exists within three years, the most recent older observation is drifted by the district trend slope; if none exists at all, the trend line is used.
- *Persistence with drift*: *P* + *g* · δ<sub>*s*</sub>, where δ<sub>*s*</sub> is the mean annual change in yield of season *s* across all districts over the training years. This is the random walk with drift applied to each district, with one drift per season.
- *Persistence with slope*: *P* plus *g* times the district-season trend slope.
- *Blends*: α · (*P* + *g* · δ<sub>*s*</sub>) + (1 − α) · trend, for α ∈ {0.25, 0.5, 0.75}.

**Original specification.** Our first specification used only the trend and persistence bases and fitted *f* to the raw residual of the base. Because persistence one year ahead adds no drift, that residual had a positive mean in every season, and a weather model fitted to it could reduce error by learning that mean. We report this specification in Section 5.3 because it shows how a weather gain can be produced without weather.

### 4.2 Weather term

The weather term is fitted to the residuals of the chosen base on the training rows. Before fitting, we subtract each season's mean training residual, so *f* models only the deviation of a district-season-year from the season's average residual and cannot carry a level offset or a drift. Its inputs are the 11 continuous seasonal variables and the flood index, each expressed as an anomaly from the district-season's mean over the training years. Using anomalies from a district's own climatology means that *f* can learn that a season was hotter or wetter than usual for that district, but cannot learn which district it is.

With a persistence-type base the residual is close to the year-on-year change in yield, which depends on this season's weather relative to last season's. We therefore also fit a *lag* version whose inputs add the change in each variable from the same season of the previous year.

We fit two learners, giving four weather specifications:

- *XGBoost* (Chen & Guestrin, 2016) with hyperparameters fixed in advance and kept small to limit overfitting: 300 trees, learning rate 0.03, maximum depth 3, minimum child weight 5, row and column subsampling of 0.8 and L2 regularisation of 5.
- *Ridge regression* on standardised inputs, without an intercept, with the penalty chosen by internal cross-validation over 30 values from 0.1 to 10<sup>4</sup>.

### 4.3 Validation design and model selection

The data are split by time. Harvest years 2010–2021 form the training period and 2022–2025 the held-out test period (632 district-season-years; 2025 contains Boro only).

All model choices are made on the training years only, by rolling-origin cross-validation (Roberts et al., 2017). For each validation year *v* from 2016 to 2021, the model is fitted on all years before *v* and evaluated on *v*, so every fold has at least six training years and never sees the future. Selection has two steps. First, the base with the lowest out-of-fold root mean squared error (RMSE) is chosen. Second, for each of the four weather specifications, the weight *w* with the lowest out-of-fold RMSE on that base is chosen. The specification and weight with the lowest out-of-fold RMSE overall form the selected weather model.

In the test period, each model is fitted once on 2010–2021. For each test year, the persistence-type bases may use the observed yields of earlier test years. This is the same one-step-ahead information that the persistence baseline uses, and it matches end-of-season estimation, when the previous season's figure is known. The weather anomalies in the test period are computed against the training-period climatology. We also tested an error-feedback correction that adds a fraction of the previous year's out-of-fold error to the estimate; it raised cross-validation RMSE (from 0.245 to 0.272 t/ha) and was not used.

### 4.4 Metrics and inference

We report R², RMSE, mean absolute error (MAE) and mean error on the test period, pooled and by season. Because pooled R² is dominated by differences between districts and seasons, we also report an *anomaly R²*: the share of the variance of yields around each district-season's training-period mean, after removing its test-period average, that the estimate explains. To give errors a practical scale, we multiply each district-season-year error by the season's rice area in that district and year, and report the resulting production error in tonnes, for each district and summed to the national total for each season. This conversion assumes the area is known, so it describes yield error only.

The key comparison is between a base and the same base plus the weather term, on identical rows. We assess it in four ways.

1. *Selected weight.* The test RMSE at the weight chosen by cross-validation.
2. *Full weight.* The test RMSE at *w* = 1. This gives the weather term every chance to show a signal, and it is not used for model choice.
3. *Season-year block bootstrap.* Weather anomalies are strongly correlated across districts within a season and year, so the 64 districts are not independent units. The test period has ten season-year cells (three each for Aus and Aman, four for Boro). We resample whole cells with replacement 10,000 times and take the 2.5th and 97.5th percentiles of the mean reduction in squared error at *w* = 1. With ten cells, this interval is wide, and the test has little power against a signal common to a whole season.
4. *Within-cell permutation test.* Within each season-year cell we shuffle the rows of the weather input matrix across districts, 1,000 times, and score the fitted model on the shuffled inputs at *w* = 1. The cell-average weather is unchanged, so the test asks whether matching each district to its own weather improves the estimate. The p-value is the share of permutations whose RMSE is at or below the observed RMSE.

For the original specification, we compare the fitted weather term with two substitutes added to the same base at the same weights: the season drift δ<sub>*s*</sub> alone, which contains no weather, and the part of the weather term that varies within each season-year cell (the term minus its cell mean). This shows where the original gain came from.

### 4.5 Sensitivity analyses

*Crop calendar.* We refit all four weather specifications with narrower windows: Aus March–July, Aman July–November and Boro December–April. This removes December from Aman, which is mostly after harvest, and reduces the months shared by Aus and Aman.

*Information timeline.* The revised yearbook figure for a season appears a year or more after harvest. We re-score persistence with drift using, for the previous season, the first estimate as published in the earlier edition. We also score persistence with drift using the yield from two seasons earlier, as a proxy for settings where the latest figure is not yet available.

*District groups and shock seasons.* We report test errors for three groups of districts defined in advance: 19 coastal districts, 7 haor (wetland basin) districts in the north-east and the 3 Chittagong Hill Tracts districts. We also report errors for each season-year cell and for the worst-predicted decile of rows, with and without the weather term.

*Shock indicators.* To test whether local shocks that monthly weather cannot resolve explain the remainder, we built four indicator sets from free public data, specified before testing (not preregistered). (i) Haor flash flood (Boro, 7 haor districts): rainfall over the upstream Meghalaya hills and Barak basin from 15 March to 15 May (total and maximum 5-day), local maximum 3-day rainfall, and the satellite surface-water fraction. (ii) Inundation (Aus and Aman): upstream Brahmaputra, Teesta, Ganges and Meghalaya rainfall (season total and maximum 5-day), local maximum 3- and 5-day rainfall, days above 50 mm and surface-water fraction. (iii) Cyclone (coastal districts): season maximum daily wind and days with wind of at least 12 m/s. (iv) Vegetation: season peak, mean and late-season NDVI. Daily rainfall and wind are NASA POWER daily values at district centroids and ten upstream points. NDVI is the NOAA Climate Data Record (AVHRR to 2013, VIIRS from 2014; Vermote, 2019, 2022) at 0.05°, composited over 16 days from clear-sky days and averaged over each district's vegetated pixels within geoBoundaries upazila polygons (Runfola et al., 2020); surface water is the share of those pixels with NDVI below 0.05. Because the NDVI record shifts by about 0.15 when the sensor changes in 2014, satellite indicators enter as anomalies from the all-district mean of the same season and year. The windows and thresholds (50 mm, 12 m/s, NDVI 0.05) were fixed choices and were not tuned. Each set enters exactly like the weather term (Section 4.2): as anomalies from the district-season training climatology, fitted by ridge regression or XGBoost to the de-meaned residual of the selected base, with the weight chosen by cross-validation and the same bootstrap and permutation tests. Because crop lost before harvest appears to drop out of the yearbook's area as well as its production (Section 5.6), we repeated the test with the log change in reported area and in production as targets, against a no-change baseline.

### 4.6 Software and reproducibility

The pipeline is written in Python (pandas, NumPy, scikit-learn, XGBoost 3.4.1) with pinned package versions. All raw inputs, the extraction code, the model and the analysis scripts for this paper are in the public repository [CHECK: archive a tagged release on Zenodo and cite its DOI]. A continuous-integration check reruns the pipeline and fails if the published metrics change. Rerunning the pipeline from the committed raw data on a separate machine (Python 3.13 with the pinned packages) reproduced every reported metric exactly, and re-downloading the 13 yearbook PDFs and re-running the extraction reproduced the yield panel byte for byte. Random seeds for the bootstrap and permutation tests are fixed in the scripts. The analysis code was written with the help of an AI coding assistant (Claude, Anthropic; see Declarations); all code is public, and every reported result is regenerated by running it.

## 5. Results

### 5.1 Model selection on the training years

Rolling-origin cross-validation on 2016–2021 ranked the bases as shown in Table 1. Persistence beat the trend line (out-of-fold RMSE 0.232 vs 0.247 t/ha), adding the season drift improved persistence slightly (0.229), and the blend with α = 0.75 had the lowest error (0.223). It was selected as the base.

On the selected base, cross-validation gave the weather term little or no weight. Both XGBoost specifications chose *w* = 0, and their out-of-fold RMSE rose steadily with the weight, to 0.235 (plain) and 0.231 t/ha (lag) at *w* = 1. Both ridge specifications chose *w* = 0.25, but the gain over *w* = 0 was at most 0.0002 t/ha. The selected weather model was ridge with lag inputs at *w* = 0.25 (out-of-fold RMSE 0.2230, against 0.2232 for the base alone). On the persistence-with-drift base, three of the four specifications chose *w* = 0, and the fourth chose *w* = 0.25 with no change in RMSE at three decimals.

### 5.2 Held-out performance, 2022–2025

Table 1 compares the bases on the 632 held-out district-season-years.

**Table 1.** Cross-validation and out-of-sample performance of the no-weather bases. CV: mean out-of-fold RMSE over 2016–2021. Test: harvest years 2022–2025 (n = 632). Mean error is predicted minus observed.

| Predictor | CV RMSE (t/ha) | Test R² (%) | Test RMSE (t/ha) | Test MAE (t/ha) | Mean error (t/ha) |
| --- | ---: | ---: | ---: | ---: | ---: |
| District-season average | — | 67.58 | 0.489 | 0.414 | — |
| Trend | 0.247 | 87.70 | 0.301 | 0.229 | −0.113 |
| Persistence | 0.232 | 92.94 | 0.228 | 0.160 | −0.088 |
| Persistence with slope | 0.243 | 93.48 | 0.219 | 0.150 | −0.049 |
| Persistence with drift | 0.229 | 93.71 | 0.215 | 0.146 | −0.049 |
| Blend, α = 0.25 | 0.233 | 90.95 | 0.259 | 0.196 | −0.097 |
| Blend, α = 0.5 | 0.225 | 93.03 | 0.227 | 0.166 | −0.081 |
| **Blend, α = 0.75 (selected base)** | **0.223** | **93.96** | **0.211** | **0.147** | −0.065 |
| Selected base + ridge-lag weather (*w* = 0.25) | 0.223 | 93.97 | 0.211 | 0.147 | −0.066 |

The ordering answers RQ1. The district-season average, which ignores time, explains two-thirds of the variance, because most of the pooled variance lies between districts and seasons. A per-district linear trend raises R² to 87.7%. Persistence is clearly better than the trend: its RMSE is 24% lower (0.228 vs 0.301 t/ha). Figure 2 shows why. National yields of Aus and Aman rose faster in 2022–2024 than over the training period, and a trend line fitted to 2010–2021 falls behind such a shift, whereas last year's value follows it.

![Figure 2](figures/fig2_national_yield.png)

**Figure 2.** National area-weighted rice yield by season, 2010–2025, computed from all district records. The shaded band marks the held-out test years.

Persistence still lags a rising series by one year of growth: it under-predicts test yields by 0.088 t/ha on average. Adding the season drift (0.030 t/ha per year for Aman, 0.060 for Aus and 0.029 for Boro) removes about half of this bias and lowers RMSE by 5.7%, to 0.215 t/ha. The selected blend lowers it a little further, to 0.211 t/ha (R² 94.0%). Its anomaly R² is 47.7%, against 38.9% for persistence. Pooled R² therefore overstates how much of the year-to-year signal is captured: about half of the variation of yields around their district-season means remains unexplained.

In production terms, the median absolute error of the selected base for one district and season is about 3,900 t (persistence: 4,200 t). Summed over districts, the error in national production of a season averages 2.1% across the ten test season-years (largest 6.5%); for persistence with drift it averages 1.7%, and for persistence 2.8%.

The ranking of predictors is similar in every season (Figure 3). Persistence beats the trend line in all three seasons, by the widest margin in Boro (0.263 vs 0.341 t/ha) and Aman (0.197 vs 0.285 t/ha). Adding drift helps most in Aus (0.206 to 0.176 t/ha), the season with the fastest growth. The blend is best in Aus (0.172) and Boro (0.249), while persistence with drift is best in Aman (0.183 vs 0.190). Boro has the largest errors and the lowest within-season R² (63.4% for the selected base, against 82.7% for Aus and 86.0% for Aman), with a few large misses in both directions (Figure 4c).

![Figure 3](figures/fig3_skill_by_season.png)

**Figure 3.** Test RMSE (2022–2025) of trend, persistence, persistence with drift, the selected blend (α = 0.75) and the selected weather model, pooled and by season.

![Figure 4](figures/fig4_observed_vs_predicted.png)

**Figure 4.** Observed against predicted yield for the selected base (blend, α = 0.75) on the test years, by season: (a) Aus, (b) Aman, (c) Boro. The dashed line is the 1:1 line.

### 5.3 Where the original weather gain came from

In the original specification, persistence plus an XGBoost weather term at the cross-validated weight *w* = 0.25 reduced test RMSE from 0.2283 to 0.2246 t/ha (−1.6%). The gain looked consistent: 54 of 64 districts improved, a district-block bootstrap interval for the mean squared-error reduction excluded zero, and the gain appeared in every test year and season, with Aus largest (−4.0%) and Boro smallest (−0.4%).

The substitutes show that this gain was drift (Figure 5a). Adding the season drift itself, a constant per season that contains no information about any district's weather, scored 0.2244 t/ha at *w* = 0.25, slightly better than the weather term. The within-season-year part of the weather term, the only part that responds to a district's own weather relative to other districts, scored 0.2285 t/ha, slightly worse than persistence. At *w* = 1 the pattern was the same (season drift 0.2153, weather term 0.2184, within-cell part 0.2307 t/ha). The weather model had learned that yields rise each year, at the rate of each season's drift. The season ranking of the old gain, largest in Aus, matches the season ranking of the drift, which is also largest in Aus. The district-block bootstrap treated districts as independent, but the drift is shared by all districts in a season, so the 54-of-64 count and the narrow interval measured one common shift many times.

### 5.4 Does weather add skill beyond persistence with drift?

Table 2 reports the four weather specifications, fitted to de-meaned residuals, on the selected base and on persistence with drift.

**Table 2.** Weather terms on two bases, test years 2022–2025 (n = 632). *w*<sub>CV</sub>: weight chosen by cross-validation. Gain: mean reduction in squared error at *w* = 1, ×10<sup>−3</sup> (t/ha)², with a 95% season-year block bootstrap interval (10 cells, 10,000 draws); negative values mean the weather term increases error. *p*: within-cell permutation test at *w* = 1 (1,000 permutations).

| Base | Weather term | *w*<sub>CV</sub> | RMSE, base | RMSE at *w*<sub>CV</sub> | RMSE at *w* = 1 | Gain at *w* = 1 [95% CI] | *p* |
| --- | --- | ---: | ---: | ---: | ---: | --- | ---: |
| Blend, α = 0.75 | XGBoost | 0 | 0.2112 | 0.2112 | 0.2144 | −1.37 [−3.03, 0.04] | 0.59 |
| | XGBoost, lag | 0 | 0.2112 | 0.2112 | 0.2171 | −2.53 [−5.12, −0.42] | 0.68 |
| | Ridge | 0.25 | 0.2112 | 0.2116 | 0.2138 | −1.12 [−2.80, 0.64] | 0.21 |
| | Ridge, lag | 0.25 | 0.2112 | 0.2110 | 0.2112 | −0.02 [−1.77, 1.83] | 0.19 |
| Persistence with drift | XGBoost | 0 | 0.2154 | 0.2154 | 0.2178 | −1.03 [−2.67, 0.19] | 0.62 |
| | XGBoost, lag | 0 | 0.2154 | 0.2154 | 0.2212 | −2.52 [−5.84, 0.17] | 0.63 |
| | Ridge | 0 | 0.2154 | 0.2154 | 0.2180 | −1.15 [−2.72, 0.34] | 0.68 |
| | Ridge, lag | 0.25 | 0.2154 | 0.2154 | 0.2163 | −0.39 [−1.90, 1.22] | 0.39 |

The answer to RQ2 is no. At the cross-validated weights, the weather term changes test RMSE by at most 0.0004 t/ha in either direction; the selected model (ridge with lag inputs) lowers it from 0.2112 to 0.2110 t/ha, by 0.1%. At the full weight, every one of the eight combinations has a higher test RMSE than its base or, for ridge with lag inputs on the blend, the same RMSE. None of the bootstrap intervals lies above zero, and one lies below it. The permutation tests find no benefit from matching each district to its own weather (p = 0.19–0.68): weather reassigned at random among the districts of the same season-year does as well as the true weather.

Figure 5b shows the effect of the full-weight weather term in each of the ten season-year cells. It lowers RMSE in three cells, all in harvest year 2023 (by 0.006 t/ha in Aman, 0.017 in Aus and 0.006 in Boro), and raises it in the other seven. This is the kind of season-wide signal the permutation test cannot detect and the ten-cell bootstrap cannot separate from chance; one good year among four is not evidence of skill.

![Figure 5](figures/fig5_weather_test.png)

**Figure 5.** Testing the weather term. (a) Test RMSE against the weather weight on the persistence base for the original weather term, the season drift alone (no weather) and the within-season-year part of the weather term. (b) Change in test RMSE in each season-year cell from adding the de-meaned weather term (ridge, lag inputs) at *w* = 1 to the selected base; negative values are improvements.

### 5.5 Sensitivity analyses

**Crop calendar.** With the narrower windows (Aus March–July, Aman July–November, Boro December–April), cross-validation chose *w* = 0.25 for three specifications and 0.75 for ridge with lag inputs. The best test RMSE at the chosen weight was 0.2103 t/ha (XGBoost), against 0.2112 for the base, a 0.4% reduction. None of the permutation tests found a benefit from district-specific weather (p = 0.48–0.70; Table 3).

**Information timeline.** Using the first-estimate figure for the previous season instead of the revised one left persistence with drift unchanged at 0.2154 t/ha; only 5% of the previous-season values differ between the two editions. Using the yield from two seasons earlier raised RMSE to 0.290 t/ha, close to the trend line (0.301). The advantage of persistence over the trend therefore depends on having the latest season's figure.

**Table 3.** Sensitivity of the main results (test years 2022–2025, RMSE in t/ha).

| Check | Result |
| --- | --- |
| Alternative calendar, XGBoost | *w*<sub>CV</sub> = 0.25; 0.2112 → 0.2103; *p* = 0.54 |
| Alternative calendar, XGBoost lag | *w*<sub>CV</sub> = 0.25; 0.2112 → 0.2112; *p* = 0.70 |
| Alternative calendar, ridge | *w*<sub>CV</sub> = 0.25; 0.2112 → 0.2109; *p* = 0.48 |
| Alternative calendar, ridge lag | *w*<sub>CV</sub> = 0.75; 0.2112 → 0.2114; *p* = 0.66 |
| Persistence with drift, revised previous figure | 0.2154 |
| Persistence with drift, first-estimate previous figure | 0.2154 |
| Persistence with drift, two seasons earlier | 0.2895 |
| Trend, for reference | 0.3013 |

**District groups and shock seasons.** Table 4 breaks errors down by district group. Coastal and haor districts have the largest errors, and the hill districts the smallest. Within every group, persistence with drift improves on persistence, and the full-weight weather term changes RMSE by at most 0.002 t/ha: slightly better in the haor districts, slightly worse elsewhere. In the worst-predicted tenth of rows, where shocks such as floods should show, the weather term did not help (0.523 t/ha without, 0.524 with). Persistence under-predicted most in Aman 2023 (mean error 0.196 t/ha) and Aus 2022–2023 (0.158 and 0.170), the season-years in which yields rose fastest; adding drift reduced, but did not remove, these errors.

**Table 4.** Test RMSE (t/ha) by district group. Weather: ridge with lag inputs at *w* = 1 added to the selected base.

| Group | n | Persistence | Persistence with drift | Selected base | Selected base + weather |
| --- | ---: | ---: | ---: | ---: | ---: |
| Coastal (19 districts) | 180 | 0.256 | 0.245 | 0.238 | 0.238 |
| Haor (7) | 68 | 0.264 | 0.251 | 0.253 | 0.251 |
| Hill (3) | 30 | 0.171 | 0.162 | 0.152 | 0.153 |
| Other (35) | 354 | 0.210 | 0.195 | 0.191 | 0.191 |
| Worst-predicted decile | 64 | — | — | 0.523 | 0.524 |

### 5.6 Do flood, cyclone or satellite indicators explain the remainder?

None of the four indicator sets added skill (Table 5). Cross-validation set the weight to zero for seven of the ten models; where it did not, test RMSE was unchanged or higher. At full weight every set raised test RMSE, from 0.2112 to between 0.2113 and 0.2150 t/ha, no block-bootstrap interval for the gain lay above zero, and permutation p-values were 0.08–0.96. The same held in the rows each hypothesis targets: haor Boro (n = 28; 0.333 t/ha with the base, 0.335 with the haor term), Aus and Aman for inundation (n = 376; 0.181 and 0.184) and coastal districts for cyclones (n = 180; 0.238 and 0.238). As a looser, explanatory check, a ridge model fitted on all other years explained none of the one-step base residuals of each year from 2013 to 2025 (leave-one-year-out R² between −0.04 and 0.00 for every set), and no single indicator correlated with the residual by more than |r| = 0.11.

The indicators do capture the events: upstream rainfall over the haor catchment in the 2017 and 2022 flash-flood seasons (893 and 840 mm, against a median near 450 mm) and coastal wind during cyclones Amphan (2020) and Remal (2024) stand out clearly. The reason they do not explain yield is visible in the yearbook itself. BBS estimates area from the plot records of sample clusters visited four times a year and yield from crop cuts (Bangladesh Bureau of Statistics, 2024, Sections 1.2.6–1.2.8); the yearbook does not say how fields lost before harvest are counted, but the figures show that they leave the reported area. In 2017, Boro area in Sunamganj fell by 71% (from 189,000 to 54,000 ha) and production by 71%, while yield stayed at 3.61 t/ha. Across the panel, the 73 district-seasons whose reported area fell by more than 26% had a mean yield change of −0.005 t/ha, against +0.051 t/ha overall, and yield changes are uncorrelated with log area changes (r = 0.04). Crop lost to floods leaves the denominator together with the numerator, so the official yield behaves as production per harvested area. The indicators did not predict reported area or production out of sample either (test RMSE of log area change 0.159 without them, 0.159–0.182 with them), mainly because the one large haor loss in the training years (2017) does not generalise: upstream rainfall in 2022 was nearly as heavy, but the yearbook records no loss of area.

**Table 5.** Shock indicators added to the selected base (test years 2022–2025, n = 632, RMSE in t/ha; base 0.2112). Gain: MSE reduction at *w* = 1 with a 95% season-year block-bootstrap interval (×10⁻³). *p*: permutation test at *w* = 1.

| Indicator set | Learner | *w*<sub>CV</sub> | RMSE at *w*<sub>CV</sub> | RMSE at *w* = 1 | Gain [95% CI] | *p* |
| --- | --- | ---: | ---: | ---: | --- | ---: |
| Haor flash flood | Ridge | 0 | 0.2112 | 0.2113 | [−0.46, 0.25] | 0.68 |
| Haor flash flood | XGBoost | 0 | 0.2112 | 0.2117 | [−0.69, 0.07] | 0.69 |
| Inundation | Ridge | 0 | 0.2112 | 0.2125 | [−1.42, 0.20] | 0.45 |
| Inundation | XGBoost | 0 | 0.2112 | 0.2139 | [−2.59, 0.37] | 0.96 |
| Cyclone (coastal) | Ridge | 1 | 0.2114 | 0.2114 | [−0.63, 0.54] | 0.23 |
| Cyclone (coastal) | XGBoost | 0 | 0.2112 | 0.2116 | [−0.89, 0.79] | 0.08 |
| NDVI | Ridge | 1 | 0.2120 | 0.2120 | [−0.69, −0.04] | 0.87 |
| NDVI | XGBoost | 0 | 0.2112 | 0.2144 | [−2.29, −0.45] | 0.85 |
| All sets | Ridge | 0 | 0.2112 | 0.2138 | [−2.17, 0.04] | 0.63 |
| All sets | XGBoost | 0.25 | 0.2112 | 0.2150 | [−3.16, −0.36] | 0.38 |

The residual that remains is mostly local and partly transitory. Only 7% of its variance is common to a season-year, and year-to-year yield changes have a lag-1 autocorrelation of −0.23. Read as a random walk with independent noise, this implies that about 46% of the variance of yearly changes reverses in the following year, which is consistent with crop-cut sampling error or one-off local shocks. Some changes are lasting steps instead, such as the rise of Sunamganj Boro from 3.71 to 4.38 t/ha in 2022.

## 6. Discussion

### 6.1 Persistence with drift is the benchmark

The first finding is that last season's official figure, adjusted for the season's average annual increase, is a strong estimator of district rice yields in Bangladesh. Persistence alone reaches a test R² of 92.9%, persistence with drift 93.7%, and a blend with the trend line 94.0%. Persistence beat a district trend line in cross-validation and on the test years, by a wide margin on the latter. This agrees with forecasting practice, where the naive forecast and its drift version are the references any method must beat (Hyndman & Koehler, 2006), and with crop-yield benchmarks in which simple baselines are hard to outperform when data are short (Meroni et al., 2021; Fofanah, 2026). It also shows why pooled accuracy needs a baseline before it is reported. A model scoring R² 94% could be presented as highly accurate; here, the same figure is what last year's yield and the average growth rate already provide. High R² values reported for Bangladeshi rice with random splits (e.g., Islam et al., 2024) cannot be read as weather skill without a comparison of this kind.

Persistence outperforms the trend because yields in this panel do not rise smoothly. They move in steps (Figure 2), such as the Aus jump around 2017 and the faster rise of Aus and Aman in 2022–2024. A straight line fitted to earlier years lags each step, while persistence adopts the new level after one season. The drift then corrects the one-year lag that persistence has on a rising series. Whether the steps reflect varietal change, input prices or changes in BBS estimation methods cannot be determined from these data (Section 6.3), but their existence makes persistence with drift the more demanding baseline, and studies that compare only with a trend line risk crediting weather with skill that comes from tracking the level.

The two-season-lag check sets a boundary on this result. When the latest figure is not available, persistence loses most of its advantage over the trend. The benchmark is strong for end-of-season estimation from a timely official series, not for settings where statistics arrive late.

### 6.2 Gridded monthly weather adds no detectable skill

The second finding is that seasonal weather from NASA POWER, at district centroids and monthly resolution, adds no detectable skill once the base includes drift. Cross-validation gave it zero or minimal weight, a full-weight term made test errors slightly worse in almost every specification, and reassigning weather among districts within a season-year made no difference. This holds for a tree ensemble and a penalised linear model, with and without year-on-year changes in the weather inputs, under two crop calendars and in coastal, haor and hill districts.

The result is consistent with the modest anomaly skill of data-driven yield models reported internationally (Kallenberg et al., 2026), and it does not contradict the in-sample climate–yield associations reported for Bangladesh (Al Mamun et al., 2023; Rahman et al., 2017; Sarker et al., 2012). Those studies explain variation around a trend over long national or regional series; our test asks whether this season's weather improves an estimate that already knows last season's yield and the average growth rate. Several reasons, which we cannot separate, could explain why it does not here.

- *The information that matters is not in the inputs.* The most damaging events for rice in Bangladesh are floods, flash floods in the haor basin driven by rainfall upstream of the district (Ahmed et al., 2017), cyclone surges and salinity in the coastal south (Clarke et al., 2015), and short heat or cold spells at sensitive growth stages. A 0.5° reanalysis sampled at one point and averaged over months resolves none of these well. Flood effects on output are documented at district level (Banerjee, 2010), and remote sensing can observe inundation directly (Ahmed et al., 2017; Faisal et al., 2019). Section 5.6 tests this directly and finds that daily upstream and local rainfall, coastal wind and satellite NDVI do not help either, in part because flood losses show up in the yearbook as lost area rather than lower yield.
- *The target is noisy.* BBS district yields rest on about 50 crop-cut plots of 20 m² per district and season (Bangladesh Bureau of Statistics, 2024), and BBS and DAE estimates differ because their protocols differ (Kabir et al., 2016). Part of the year-to-year variation in the official figures is therefore sampling error, which no weather model can explain.
- *Irrigation decouples Boro from seasonal weather.* Nearly all of the Boro area is irrigated, against about a fifth of the Aman area (Bangladesh Bureau of Statistics, 2024).
- *Ten season-years are few.* Weather anomalies are largely shared by the districts of a season and year. A signal common to a whole season, such as the improvement in all three seasons of 2023, is tested by only ten cells, and with this few a real but small signal cannot be told apart from chance.

The season ordering of our original, drift-driven gain (Aus largest, Boro smallest) differed from that of Rahman et al. (2017), who find Aman yields the most weather-sensitive. Once drift is removed, no season shows a detectable weather gain, so our results do not support a season ordering of weather sensitivity in either direction.

### 6.3 A lesson for evaluating weather models

The original specification is a cautionary example. A weather model fitted to the residuals of a no-drift persistence base produced a gain that was small, consistent across 84% of districts, present in every test year and season, statistically significant under a district bootstrap, and plausible by season, yet it came from the season drift and not from weather. Two choices produced it: a base that left a predictable mean in the residual, and an inference unit (the district) far more numerous than the independent units of the weather signal (the season-year). Neither choice is visible in a results table. Weather-based yield models should therefore be compared with a base that already includes drift, should model de-meaned residuals, should be tested with permutation or season-year resampling rather than district resampling, and should report the result with the full weather term as well as at the selected weight.

### 6.4 Limitations

*Weather data.* NASA POWER is a coarse reanalysis product, sampled here at district centroids rather than over rice cropland, and aggregated to months. It cannot represent flash floods, cyclone landfalls or short heat and cold spells, and samples a single point for districts that may span several climatic zones or fall partly on water. Our result therefore concerns this kind of weather information. The shock-indicator test (Section 5.6) adds daily rainfall extremes, upstream catchment rainfall, wind and 0.05° NDVI, but it too uses point weather from a coarse product, optical water detection that clouds limit in the monsoon, and cross-district NDVI anomalies that remove any nationwide signal. Radar flood maps (e.g., Sentinel-1), river-discharge reanalysis such as GloFAS, area-weighted weather using rice maps (Gumma et al., 2014; Singha et al., 2019) and higher-resolution products such as CHIRPS or ERA5-Land remain untested, as do salinity, pests and input prices, for which no free district time series exists. Because flood losses appear in the reported area, such indicators may be better judged against area or production, or against the yearbook's own crop-damage estimates (Chapter 4 of each edition), than against yield.

*Model specification.* We tested two learners with fixed or internally tuned settings and a coarse weight grid. We did not search XGBoost hyperparameters or repeat the fits over random seeds, and a more flexible model might find a signal that these miss. The cross-validated weights and the permutation tests give no indication that one exists.

*Yield data.* With about 50 crop-cut plots per district and season, part of the variation in the official figures is sampling error, which bounds the achievable anomaly R². A random-walk-plus-noise reading of the residuals (Section 5.6) puts the share of yearly changes that reverses the following year near one half; this bounds crop-cut sampling error but does not identify it, because one-off local shocks also revert. We have not compared it directly with the size of a plausible weather effect. The steps in the yield series could be partly methodological. We did not examine the per-type yearbook rows or the methodology sections of each edition for changes in plot size, number of crop cuts or aggregation, and a change in estimation procedure between editions cannot be ruled out. We use the revised figure where two editions report a crop year; crop year 2019-20 has only a first estimate. District-seasons with under 500 ha were excluded.

*Evaluation.* The test period covers four harvest years, one of which contains only Boro, giving ten season-year cells. Inference about weather signals common to a whole season is therefore weak in both directions: we cannot rule out a small season-wide weather effect, and we cannot confirm one.

*Use case.* One-step-ahead persistence assumes that last season's official estimate is available. The first-estimate check shows that the yearbook's preliminary figure serves as well as the revised one, but even that appears months after harvest: the national Boro estimate for 2022, for example, was published in February 2023, more than seven months after the harvest ended (The Daily Star, 2023). The weather inputs also cover the full season. The results therefore describe end-of-season estimation, not pre-season or in-season forecasting, where persistence would be weaker and weather possibly more valuable.

## 7. Conclusion

We built a verified district-by-season rice yield panel for Bangladesh for 2010–2025 directly from 13 editions of the BBS yearbook, and used it to ask how much gridded weather adds to simple baselines out of sample. Last season's official yield explains 92.9% of the variance of 2022–2025 district yields and beats a district trend line by a wide margin. Adding each season's mean annual increase, and blending with the trend line, lowers the error further, to an RMSE of 0.211 t/ha (R² 94.0%). Seasonal weather anomalies from NASA POWER add no detectable skill to this base under any of the specifications, calendars and district groups we tested, and neither do daily flood and cyclone indicators or satellite NDVI, partly because flood losses reduce the reported area rather than yield in the official series. An earlier 1.6% weather gain came from the weather model learning the drift, and looked significant only because districts were treated as independent.

For practice, this means that a weather-based district yield estimate for Bangladesh should be judged against persistence with drift, not against a trend line or a pooled R². For research, it points to radar-based flood mapping judged against area and production as well as yield, to the sampling error of the official figures, and to evaluation at lead times where last season's figure is not yet available. The data, extraction code and analysis are released so that each can be tested against the same baselines.

---

## Declarations

**Data availability.** District rice yields were extracted from the *Yearbook of Agricultural Statistics of Bangladesh*, editions 2012–2025 (Bangladesh Bureau of Statistics), available at https://bbs.gov.bd/pages/static-pages/6922e0d6933eb65569e28cbf; the PDF URLs and SHA-256 checksums are listed in the repository. Weather data are from the NASA POWER project (https://power.larc.nasa.gov/). NDVI is the NOAA Climate Data Record from the NOAA Open Data Dissemination program on AWS (s3://noaa-cdr-ndvi-pds), and district boundaries are from geoBoundaries gbOpen (ADM2 for Figure 1; ADM3 simplified, commit 9469f09, for Section 5.6), derived from BBS and OCHA ROAP data under CC BY 3.0 IGO [CHECK: confirm the licence in the geoBoundaries metadata]. For Section 5.6, the 118 of 544 upazila polygons without a district name were assigned to the district of the nearest named upazila. The cross-check panel is available from Mendeley Data (https://doi.org/10.17632/h94z4ftts2.1, CC BY 4.0). The extracted panel is included in the code repository. [CHECK: Zenodo DOI for the tagged release.]

**Code availability.** All code is openly available in the public repository https://github.com/tahmidxp96/CropPred. It covers downloading and checking the BBS yearbook PDFs, extracting the yield panel, fetching the weather and satellite inputs, the models, and every analysis, table and figure in this paper (`paper/scripts/revision_analysis.py`, `paper/scripts/paper_analysis.py`, `paper/scripts/make_figures.py` and, for Section 5.6, `paper/shocks/`). The extracted yield panel and the input snapshots are committed with the code, and a single command sequence in the repository regenerates every reported number (Section 4.6). [CHECK: add the open-source licence once chosen, and the Zenodo DOI of the tagged release used for this paper.]

**Declaration of generative AI and AI-assisted technologies.** During the preparation of this work the author used Claude (Anthropic; Claude Opus 5.5 and earlier Claude models, through Claude Code, 2026). It was used to write and debug the data-extraction, modelling and analysis code; to check the extracted yields against the yearbook PDFs and the independent compilation; to search for and summarise literature; to draft and edit the manuscript text; to run simulated peer reviews and integrity checks; and to check references against publisher and catalogue records. The AI tool did not create any data. Every number in the paper comes from scripts in the public repository that run on official or public data, and those scripts reproduce the reported results. After using the tool, the author reviewed and edited the content as needed and takes full responsibility for the content of the publication. [CHECK: adapt to the target journal's required wording and placement.]

**Ethics.** This study uses published aggregate statistics and public reanalysis data. It involves no human participants.

**Author contributions (CRediT).** *[To complete.]*

**Funding.** *[To complete.]*

**Conflicts of interest.** *[To complete.]*


---

## References

*Verification markers (Stage 2.5 integrity check, 2026-12-11) are kept until the final citation check and are removed before submission.*

Ahmed, M. R., Rahaman, K. R., Kok, A., & Hassan, Q. K. (2017). Remote sensing-based quantification of the impact of flash flooding on the rice production: A case study over northeastern Bangladesh. *Sensors, 17*(10), 2347. https://doi.org/10.3390/s17102347 **[V: checked by web search 2026-12-11, Stage 3 domain review]**
Al Mamun, M. A., Islam Nihad, S. A., Sarkar, M. A. R., Sarker, M. R., Skalicka, J., & Skalicky, M. (2023). Spatio-temporal variability of climatic variables and its impacts on rice yield in Bangladesh. *Frontiers in Sustainable Food Systems, 7*, 1290055. https://doi.org/10.3389/fsufs.2023.1290055 **[V]**
Banerjee, L. (2010). Effects of flood on agricultural productivity in Bangladesh. *Oxford Development Studies, 38*(3), 339–356. https://doi.org/10.1080/13600818.2010.505681 **[V: checked by web search 2026-12-11, Stage 3 domain review]**
Bangladesh Bureau of Statistics. (2012–2025). *Yearbook of agricultural statistics of Bangladesh* (editions 2012–2025). Statistics and Informatics Division, Ministry of Planning. https://bbs.gov.bd/pages/static-pages/6922e0d6933eb65569e28cbf **[V]**
Bangladesh Bureau of Statistics. (2024). *Yearbook of agricultural statistics 2024*. Statistics and Informatics Division, Ministry of Planning. https://bbs.gov.bd/pages/static-pages/6922e0d6933eb65569e28cbf **[V: methodology section 1.2.8, land utilisation table and Table 7.8.1 checked in the PDF]**
Basak, J. K., Ali, M. A., Islam, M. N., & Rashid, M. A. (2010). Assessment of the effect of climate change on boro rice production in Bangladesh using DSSAT model. *Journal of Civil Engineering (IEB), 38*(2), 95–108. https://www.jce-ieb.org/doc_file/3802001.pdf **[V: checked by web search 2026-12-11, Stage 3 domain review]**
Basak, J. K., Titumir, R. A. M., Biswas, J. K., & Mohinuzzaman, M. (2013). Impacts of temperature and carbon dioxide on rice yield in Bangladesh. *Bangladesh Rice Journal, 17*(1–2), 15–25. https://doi.org/10.3329/brj.v17i1-2.20897 **[V: checked by web search 2026-12-11, Stage 3 domain review]**
Chen, T., & Guestrin, C. (2016). XGBoost: A scalable tree boosting system. In *Proceedings of the 22nd ACM SIGKDD International Conference on Knowledge Discovery and Data Mining* (pp. 785–794). https://doi.org/10.1145/2939672.2939785 **[V: existence, title and venue confirmed by search 2026-12-11; volume/pages from Stage 1]**
Clarke, D., Williams, S., Jahiruddin, M., Parks, K., & Salehin, M. (2015). Projections of on-farm salinity in coastal Bangladesh. *Environmental Science: Processes & Impacts, 17*(6), 1127–1136. https://doi.org/10.1039/C4EM00682H **[V: checked by web search 2026-12-11; page range from the RSC landing page 2026-12-13]**
Faisal, B. M. R., Rahman, H., Sharifee, N. H., Sultana, N., Islam, M. I., & Ahammad, T. (2019). Remotely sensed boro rice production forecasting using MODIS-NDVI: A Bangladesh perspective. *AgriEngineering, 1*(3), 356–375. https://doi.org/10.3390/agriengineering1030027 **[V: checked by web search 2026-12-11, Stage 3 domain review]**
Fofanah, I. D. (2026). *Can machine learning forecast rice yields in data-constrained settings? Satellite climate data, national crop statistics, and lessons from Sierra Leone* (arXiv:2606.13959). arXiv. **[V]**
Gelaro, R., et al. (2017). The Modern-Era Retrospective Analysis for Research and Applications, Version 2 (MERRA-2). *Journal of Climate, 30*(14), 5419–5454. https://doi.org/10.1175/JCLI-D-16-0758.1 **[V: existence, title and venue confirmed by search 2026-12-11; volume/pages from Stage 1]**
Gumma, M. K., Thenkabail, P. S., Maunahan, A., Islam, S., & Nelson, A. (2014). Mapping seasonal rice cropland extent and area in the high cropping intensity environment of Bangladesh using MODIS 500 m data for the year 2010. *ISPRS Journal of Photogrammetry and Remote Sensing, 91*, 98–113. https://doi.org/10.1016/j.isprsjprs.2014.02.007 **[V: checked by web search 2026-12-11, Stage 3 domain review]**
Hyndman, R. J., & Koehler, A. B. (2006). Another look at measures of forecast accuracy. *International Journal of Forecasting, 22*(4), 679–688. https://doi.org/10.1016/j.ijforecast.2006.03.001 **[V: existence, title and venue confirmed by search 2026-12-11; volume/pages from Stage 1]**
Islam, M. M. (2026). *Replication materials for "Growing-season climate anomalies and regional rice productivity in Bangladesh"* (Version 1) [Data set]. Mendeley Data. https://doi.org/10.17632/h94z4ftts2.1 **[V]**
Islam, T., Mazumder, T., Roni, M. N. S., & Nur, M. S. (2024). A comparative study of machine learning models for predicting Aman rice yields in Bangladesh. *Heliyon, 10*(23), e40764. https://doi.org/10.1016/j.heliyon.2024.e40764 **[V]**
Kabir, M. S., Paul, D. N. R., Hossain, M. I., & Rahman, N. M. F. (2016). Estimating area and production of rice under different crop-cut methods in Bangladesh. *Bangladesh Rice Journal, 20*(1), 11–16. https://doi.org/10.3329/brj.v20i1.30624 **[V: checked by web search 2026-12-11, Stage 3 domain review]**
Kallenberg, M., Janz, P., Jörges, C., Saxena, V., Poudel, P., Rafi, M. M., & Athanasiadis, I. N. (2026). Benchmarking the state of AI for crop yield forecasting: A global assessment across modeling paradigms. arXiv:2611.19330 (to appear, KDD '27). **[V]**
Kaufman, S., Rosset, S., Perlich, C., & Stitelman, O. (2012). Leakage in data mining: Formulation, detection, and avoidance. *ACM Transactions on Knowledge Discovery from Data, 6*(4), Article 15. https://doi.org/10.1145/2382577.2382579 **[V: existence, title and venue confirmed by search 2026-12-11; volume/pages from Stage 1]**
Leng, G., & Hall, J. W. (2020). Predicting spatial and temporal variability in crop yields: An inter-comparison of machine learning, regression and process-based models. *Environmental Research Letters, 15*(4), 044027. https://doi.org/10.1088/1748-9326/ab7b24 **[V]**
Lobell, D. B., & Burke, M. B. (2010). On the use of statistical models to predict crop yield responses to climate change. *Agricultural and Forest Meteorology, 150*(11), 1443–1452. https://doi.org/10.1016/j.agrformet.2010.07.008 **[V: existence, title and venue confirmed by search 2026-12-11; volume/pages from Stage 1]**
Lobell, D. B., Schlenker, W., & Costa-Roberts, J. (2011). Climate trends and global crop production since 1980. *Science, 333*(6042), 616–620. https://doi.org/10.1126/science.1204531 **[V: existence, title and venue confirmed by search 2026-12-11; volume/pages from Stage 1]**
Meroni, M., Waldner, F., Seguini, L., Kerdiles, H., & Rembold, F. (2021). Yield forecasting with machine learning and small data: What gains for grains? *Agricultural and Forest Meteorology, 308–309*, 108555. https://doi.org/10.1016/j.agrformet.2021.108555 **[V: existence, title and venue confirmed by search 2026-12-11; volume/pages from Stage 1]**
Mikovitz, J. C., Stackhouse, P., Jr., Patadia, F., Macpherson, B., & Khadka, N. (2023). *A global agroclimatology solar insolation and meteorological parameter data base: Meteorological evaluation and application updates to NASA POWER* [Poster]. ASA-CSSA-SSSA International Annual Meeting, St. Louis, MO. NTRS 20230015396. **[V]**
Paudel, D., Boogaard, H., de Wit, A., Janssen, S., Osinga, S., Pylianidis, C., & Athanasiadis, I. N. (2021). Machine learning for large-scale crop yield forecasting. *Agricultural Systems, 187*, 103016. https://doi.org/10.1016/j.agsy.2020.103016 **[V: existence, title and venue confirmed by search 2026-12-11; volume/pages from Stage 1]**
Rahman, M. A., Kang, S., Nagabhatla, N., & Macnee, R. (2017). Impacts of temperature and rainfall variation on rice productivity in major ecosystems of Bangladesh. *Agriculture & Food Security, 6*, 10. https://doi.org/10.1186/s40066-017-0089-5 **[V: checked by web search 2026-12-11, Stage 3 domain review]**
Ray, D. K., Gerber, J. S., MacDonald, G. K., & West, P. C. (2015). Climate variation explains a third of global crop yield variability. *Nature Communications, 6*, 5989. https://doi.org/10.1038/ncomms6989 **[V: existence, title and venue confirmed by search 2026-12-11; volume/pages from Stage 1]**
Roberts, D. R., Bahn, V., Ciuti, S., Boyce, M. S., Elith, J., Guillera-Arroita, G., … Dormann, C. F. (2017). Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure. *Ecography, 40*(8), 913–929. https://doi.org/10.1111/ecog.02881 **[V: existence, title and venue confirmed by search 2026-12-11; volume/pages from Stage 1]**
Runfola, D., Anderson, A., Baier, H., Crittenden, M., Dowker, E., Fuhrig, S., Goodman, S., Grimsley, G., Layko, R., Melville, G., Mulder, M., Oberman, R., Panganiban, J., Peck, A., Seitz, L., Shea, S., Slevin, H., Youngerman, R., & Hobbs, L. (2020). geoBoundaries: A global database of political administrative boundaries. *PLOS ONE, 15*(4), e0231866. https://doi.org/10.1371/journal.pone.0231866 **[V: author list from RePEc/IDEAS 2026-12-13]**
Sarker, M. A. R., Alam, K., & Gow, J. (2012). Exploring the relationship between climate change and rice yield in Bangladesh: An analysis of time series data. *Agricultural Systems, 112*, 11–16. https://doi.org/10.1016/j.agsy.2012.06.004 **[V: existence, title and venue confirmed by search 2026-12-11; volume/pages from Stage 1]**
Schlenker, W., & Roberts, M. J. (2009). Nonlinear temperature effects indicate severe damages to U.S. crop yields under climate change. *Proceedings of the National Academy of Sciences, 106*(37), 15594–15598. https://doi.org/10.1073/pnas.0906865106 **[V: existence, title and venue confirmed by search 2026-12-11; volume/pages from Stage 1]**
Shahrier, R., Hasan, M. N., Ankita, S. Y., Tasnim, I., & Rahman, K. T. (2025). Impact of climate change on Boro rice production in Bangladesh: Evidence from time series modeling. *PLOS ONE, 20*(7), e0328699. https://doi.org/10.1371/journal.pone.0328699 **[V]**
Singha, M., Dong, J., Zhang, G., & Xiao, X. (2019). High resolution paddy rice maps in cloud-prone Bangladesh and Northeast India using Sentinel-1 data. *Scientific Data, 6*, 26. https://doi.org/10.1038/s41597-019-0036-3 **[V: checked by web search 2026-12-11, Stage 3 domain review]**
The Daily Star. (2023, February 24). *BBS finally releases Boro output data, nearly to no avail*. https://www.thedailystar.net/node/3255941 **[V: read 2026-12-13]**
van Klompenburg, T., Kassahun, A., & Catal, C. (2020). Crop yield prediction using machine learning: A systematic literature review. *Computers and Electronics in Agriculture, 177*, 105709. https://doi.org/10.1016/j.compag.2020.105709 **[V: existence, title and venue confirmed by search 2026-12-11; volume/pages from Stage 1]**
Van Wart, J., Grassini, P., Yang, H., Claessens, L., Jarvis, A., & Cassman, K. G. (2015). Creating long-term weather data from thin air for crop simulation modeling. *Agricultural and Forest Meteorology, 209–210*, 49–58. https://doi.org/10.1016/j.agrformet.2015.02.020 **[V: existence, title and venue confirmed by search 2026-12-11; volume/pages from Stage 1]**
Vermote, E., & NOAA CDR Program. (2019). *NOAA Climate Data Record (CDR) of AVHRR Normalized Difference Vegetation Index (NDVI), Version 5* [Data set]. NOAA National Centers for Environmental Information. https://doi.org/10.7289/V5ZG6QH9 **[V: DOI and 2019 release from the data.gov record 2026-12-13]**
Vermote, E., & NOAA CDR Program. (2022). *NOAA Climate Data Record (CDR) of VIIRS Normalized Difference Vegetation Index (NDVI), Version 1* [Data set]. NOAA National Centers for Environmental Information. https://doi.org/10.25921/gakh-st76 **[V: DOI and 2022 release from the data.gov record 2026-12-13; DOI corrected]**
