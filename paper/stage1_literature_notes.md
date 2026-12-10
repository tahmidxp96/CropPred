# CropPred paper: Stage 1 literature notes

Pipeline: academic-pipeline, Stage 1 (RESEARCH). The outline is waiting for confirmation, and full drafting has not started.
Format: general journal article, IMRaD, APA 7.

Verification key: **[V]** means the citation details were checked against the publisher, PMC, arXiv or an indexing page in this session. **[M]** means the citation is from memory (a standard, well-known reference) and must be checked again at the Stage 2.5 integrity check.

## 1. Synthesis by theme

### 1.1 Weather–yield relationships and statistical models
- Climate variation explains about a third of global year-to-year yield variability (Ray et al., 2015). Climate trends since 1980 have measurably reduced global maize and wheat output (Lobell et al., 2011). Statistical models need careful specification and validation before they are used for prediction (Lobell & Burke, 2010). Nonlinear temperature effects matter (Schlenker & Roberts, 2009).
- **Takeaway for us:** weather explains only part of the variability; trend and technology dominate the yield level.

### 1.2 Machine learning for yield prediction and its evaluation
- ML yield studies are numerous, but practices are heterogeneous (van Klompenburg et al., 2020). Random forests beat regression and process models in explaining US maize variability (Leng & Hall, 2020).
- Benchmarks matter. In small-data settings, simple benchmarks outperformed up to 60% of the ML configurations tested (Meroni et al., 2021). Large-scale European forecasting work stresses trend baselines and operational realism (Paudel et al., 2021). A 2026 global benchmark finds that data-driven models beat a trend baseline in 72–78% of countries, but with modest anomaly skill (correlations of about 0.13–0.16), and warns that pooled accuracy misleads (Kallenberg et al., 2026). A Sierra Leone rice study uses persistence as its baseline and finds that crop-statistics-only ML fails to beat it (Fofanah, 2026).
- Evaluation pitfalls include leakage (Kaufman et al., 2012) and random cross-validation on temporally structured data (Roberts et al., 2017). Persistence (naive) forecasts are the standard benchmark in forecasting (Hyndman & Koehler, 2006).
- **Takeaway for us:** our design of rolling-origin CV, a temporal hold-out, and both trend and persistence baselines sits squarely in this best-practice line. Our finding that persistence carries most of the skill is consistent with it.

### 1.3 Rice, climate and yield in Bangladesh
- Earlier studies are mostly national or station-based time series with Aus/Aman/Boro outcomes. Sarker et al. (2012) analysed national time series. Al Mamun et al. (2023) used 35 BMD stations from 1970–2020 with quantile regression, with climate explaining 20–57% of yield variation depending on season. Shahrier et al. (2025) fitted an ARDL model to national Boro data from 1972–2019.
- ML on Bangladesh data: Islam et al. (2024) report R² 0.964 for Aman production with a random 80/20 split on national data from 1970–2022. A random split on a trending series is exactly the evaluation pitfall in 1.2, so we can cite it as an example (stated neutrally).
- Closest prior work: Islam (2026, Mendeley dataset doi:10.17632/h94z4ftts2.1) built a 64-district × 3-season panel for 2015-16 to 2023-24 from BRRI/BBS, combined with CHIRPS and ERA5-Land, and used fixed-effects econometrics to explain yields, not to predict them out of sample. **We must cite it and set our work apart:** (a) a longer panel (2010–2025) taken directly from the BBS yearbook PDFs, with cross-edition verification; (b) out-of-sample predictive evaluation against trend and persistence; (c) we also document swapped rows in that compilation.

### 1.4 Gridded weather inputs
- NASA POWER draws on MERRA-2 meteorology (Gelaro et al., 2017) and is evaluated against surface stations (Mikovitz et al., 2023). Gridded weather products can stand in for missing station data in crop modelling (Van Wart et al., 2015). Its resolution of about 0.5° is a known limitation for district-scale work.

## 2. Gap the paper fills
Out-of-sample, baseline-anchored evaluation of how much gridded weather adds to official **district-level, season-specific** rice yields in Bangladesh, using a verified extraction of the primary BBS yearbooks. Prior Bangladesh work is national, station-based or explanatory (in-sample), or uses random splits.

## 3. Bibliography (APA 7)

- Al Mamun, M. A., Islam Nihad, S. A., Sarkar, M. A. R., Sarker, M. R., Skalicka, J., & Skalicky, M. (2023). Spatio-temporal variability of climatic variables and its impacts on rice yield in Bangladesh. *Frontiers in Sustainable Food Systems, 7*, 1290055. https://doi.org/10.3389/fsufs.2023.1290055 **[V]**
- Bangladesh Bureau of Statistics. (2012–2025). *Yearbook of agricultural statistics of Bangladesh* (editions 2012–2025). Statistics and Informatics Division, Ministry of Planning. https://bbs.gov.bd/pages/static-pages/6922e0d6933eb65569e28cbf **[V]**
- Chen, T., & Guestrin, C. (2016). XGBoost: A scalable tree boosting system. In *Proceedings of the 22nd ACM SIGKDD International Conference on Knowledge Discovery and Data Mining* (pp. 785–794). https://doi.org/10.1145/2939672.2939785 **[M]**
- Fofanah, I. D. (2026). *Can machine learning forecast rice yields in data-constrained settings? Satellite climate data, national crop statistics, and lessons from Sierra Leone* (arXiv:2606.13959). arXiv. **[V]**
- Gelaro, R., et al. (2017). The Modern-Era Retrospective Analysis for Research and Applications, Version 2 (MERRA-2). *Journal of Climate, 30*(14), 5419–5454. https://doi.org/10.1175/JCLI-D-16-0758.1 **[M]**
- Hyndman, R. J., & Koehler, A. B. (2006). Another look at measures of forecast accuracy. *International Journal of Forecasting, 22*(4), 679–688. https://doi.org/10.1016/j.ijforecast.2006.03.001 **[M]**
- Islam, M. M. (2026). *Replication materials for "Growing-season climate anomalies and regional rice productivity in Bangladesh"* (Version 1) [Data set]. Mendeley Data. https://doi.org/10.17632/h94z4ftts2.1 **[V]**
- Islam, T., Mazumder, T., Roni, M. N. S., & Nur, M. S. (2024). A comparative study of machine learning models for predicting Aman rice yields in Bangladesh. *Heliyon, 10*(23), e40764. https://doi.org/10.1016/j.heliyon.2024.e40764 **[V]**
- Kallenberg, M., Janz, P., Jörges, C., Saxena, V., Poudel, P., Rafi, M. M., & Athanasiadis, I. N. (2026). Benchmarking the state of AI for crop yield forecasting: A global assessment across modeling paradigms. arXiv:2611.19330 (to appear, KDD '27). **[V]**
- Kaufman, S., Rosset, S., Perlich, C., & Stitelman, O. (2012). Leakage in data mining: Formulation, detection, and avoidance. *ACM Transactions on Knowledge Discovery from Data, 6*(4), Article 15. https://doi.org/10.1145/2382577.2382579 **[V: DOI; author list M]**
- Leng, G., & Hall, J. W. (2020). Predicting spatial and temporal variability in crop yields: An inter-comparison of machine learning, regression and process-based models. *Environmental Research Letters, 15*(4), 044027. https://doi.org/10.1088/1748-9326/ab7b24 **[V]**
- Lobell, D. B., & Burke, M. B. (2010). On the use of statistical models to predict crop yield responses to climate change. *Agricultural and Forest Meteorology, 150*(11), 1443–1452. https://doi.org/10.1016/j.agrformet.2010.07.008 **[M]**
- Lobell, D. B., Schlenker, W., & Costa-Roberts, J. (2011). Climate trends and global crop production since 1980. *Science, 333*(6042), 616–620. https://doi.org/10.1126/science.1204531 **[V: title; details M]**
- Meroni, M., Waldner, F., Seguini, L., Kerdiles, H., & Rembold, F. (2021). Yield forecasting with machine learning and small data: What gains for grains? *Agricultural and Forest Meteorology, 308–309*, 108555. https://doi.org/10.1016/j.agrformet.2021.108555 **[V: preprint; journal details M]**
- Mikovitz, J. C., Stackhouse, P., Jr., Patadia, F., Macpherson, B., & Khadka, N. (2023). *A global agroclimatology solar insolation and meteorological parameter data base: Meteorological evaluation and application updates to NASA POWER* [Poster]. ASA-CSSA-SSSA International Annual Meeting, St. Louis, MO. NTRS 20230015396. **[V]**
- Paudel, D., Boogaard, H., de Wit, A., Janssen, S., Osinga, S., Pylianidis, C., & Athanasiadis, I. N. (2021). Machine learning for large-scale crop yield forecasting. *Agricultural Systems, 187*, 103016. https://doi.org/10.1016/j.agsy.2020.103016 **[V: journal/volume; author list M]**
- Ray, D. K., Gerber, J. S., MacDonald, G. K., & West, P. C. (2015). Climate variation explains a third of global crop yield variability. *Nature Communications, 6*, 5989. https://doi.org/10.1038/ncomms6989 **[V: DOI; details M]**
- Roberts, D. R., Bahn, V., Ciuti, S., Boyce, M. S., Elith, J., Guillera-Arroita, G., … Dormann, C. F. (2017). Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure. *Ecography, 40*(8), 913–929. https://doi.org/10.1111/ecog.02881 **[V: title/journal; details M]**
- Sarker, M. A. R., Alam, K., & Gow, J. (2012). Exploring the relationship between climate change and rice yield in Bangladesh: An analysis of time series data. *Agricultural Systems, 112*, 11–16. https://doi.org/10.1016/j.agsy.2012.06.004 **[V: journal/pages; DOI M]**
- Schlenker, W., & Roberts, M. J. (2009). Nonlinear temperature effects indicate severe damages to U.S. crop yields under climate change. *Proceedings of the National Academy of Sciences, 106*(37), 15594–15598. https://doi.org/10.1073/pnas.0906865106 **[M]**
- Shahrier, R., Hasan, M. N., Ankita, S. Y., Tasnim, I., & Rahman, K. T. (2025). Impact of climate change on Boro rice production in Bangladesh: Evidence from time series modeling. *PLOS ONE, 20*(7), e0328699. https://doi.org/10.1371/journal.pone.0328699 **[V]**
- van Klompenburg, T., Kassahun, A., & Catal, C. (2020). Crop yield prediction using machine learning: A systematic literature review. *Computers and Electronics in Agriculture, 177*, 105709. https://doi.org/10.1016/j.compag.2020.105709 **[V: title/journal; DOI M]**
- Van Wart, J., Grassini, P., Yang, H., Claessens, L., Jarvis, A., & Cassman, K. G. (2015). Creating long-term weather data from thin air for crop simulation modeling. *Agricultural and Forest Meteorology, 209–210*, 49–58. https://doi.org/10.1016/j.agrformet.2015.02.020 **[V: title/journal; details M]**

## 4. Still to find in Stage 2 (writing)
- A source for rice's share of Bangladesh's calories and cropland (e.g., BRRI or FAO).
- A source on BBS crop-cut estimation methods (BBS yearbook methodology chapter).
- One or two district-level remote-sensing yield studies for Bangladesh (MODIS/Sentinel), for the related-work section.
