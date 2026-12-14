# Stage 3 review, Phase 1: Reviewer 2 (Domain)

Seat: Card 3, agronomist and agricultural statistician working on rice in Bangladesh (BBS crop-cut surveys, BRRI, season calendars).
Manuscript: `paper/manuscript.md` v0.3, Figures 1–5 (PNG). Season calendar and feature code checked in `src/features.py` and `src/model/yield_model.py` (read-only).

## 1. Summary

The paper builds a district-by-season rice yield panel (Aus, Aman and Boro, 2010–2025, 64 districts) from 13 BBS yearbooks. It then tests whether seasonal NASA POWER weather anomalies, sampled at district centroids, improve on no-weather baselines. Persistence reaches a test R² of 92.9%. Weather lowers RMSE by 1.6% overall: 4.0% for Aus, 1.9% for Aman and 0.4% for Boro. The data work is careful and useful to the field. From the domain side, though, the weather representation is too coarse to support the agronomic reading the paper gives it. It uses one fixed national calendar, a GWETTOP "flood index" in place of inundation, a soil-moisture drought index applied to irrigated Boro, and centroid sampling in hill and coastal districts. The paper also leaves out the Bangladesh remote-sensing, crop-model and flood–yield literature. Possible changes in BBS methods are mentioned but never examined.

## 2. Strengths

- **The yield panel is built from the primary source** (Sections 3.1–3.2). The authors used redundancy checks inside each row (acres vs ha, maunds/acre vs t/ha, production vs area × yield). They also checked revisions across editions (99.3% identical) and found district swaps (Narsingdi/Narayanganj, Meherpur/Moulvibazar) in the BRRI/Mendeley compilation. Agricultural statisticians working in Bangladesh will value this, and it is the paper's most lasting contribution.
- **Harvest years are assigned correctly** (Section 3.1): Aus and Aman go to calendar year *Y* of crop year *Y*–(*Y*+1), and Boro to *Y*+1. This matches the BBS July–June crop year, and `SEASON_MONTHS` in `src/features.py` implements it consistently.
- **Small-area district-seasons (<500 ha) are excluded** (Section 3.1). This is the right agronomic call, because crop-cut estimates for marginal Aus in urban or Boro-dominated districts are unreliable.
- **The season ranking has a sensible agronomic reading** (Section 6.2). Irrigated Boro gains least. The paper backs this with the BBS irrigation statistic (about 4.7 Mha of irrigated Boro) rather than asserting it.
- **Limitations are stated candidly** (Section 6.3). The paper notes that NASA POWER cannot represent flash floods, cyclones or short heat and cold spells. It also states that the BBS sampling design (about 50 crop cuts per district and season) limits how much variation any model can explain.
- **Figure 1b** (Boro share) is an informative study-area map. Its pattern is agronomically right: Boro dominates in the haor and central floodplains and is scarce in the saline coastal south and the Chittagong Hill Tracts.

## 3. Weaknesses

**W1. MAJOR: One fixed national season calendar, with windows that include post-harvest and off-season months.**
*Location:* Section 3.3, paragraph 2; `src/features.py` `SEASON_MONTHS`.
*Problem:* The windows are Aus April–August, Aman July–December and Boro December–May, applied the same way to every district.
- *Aman:* transplanted Aman in most districts is harvested from mid-November to early December. December is therefore mostly post-harvest, while July covers only seedbeds and early transplanting.
- *Aus:* broadcast Aus is sown in March–April, so March is missing. Transplanted Aus is harvested in July–August, so July and August overlap with Aman establishment. In those two months the same weather is credited to two different crops.
- *Boro:* the haor basin (Sunamganj, Kishoreganj, Netrokona, Habiganj) plants early and harvests in April. Late Boro in the north-west is harvested into May and June. One window cannot represent both.
- *Monthly averages:* averaging over whole months also blurs the stages where rice is sensitive. These are cold injury at the seedling and booting stages of Boro (December–February), heat at anthesis (the April 2021 heat shock in the haor), and terminal drought for T. Aman in the Barind tract (October).

*Fix:*
1. Justify the windows with a cited calendar, such as the BRRI crop calendar or Gumma et al. (2014) for MODIS-derived seasonal phenology.
2. Run a sensitivity analysis: Aman July–November, Aus March–July, and Boro January–April for haor districts versus February–May for the north-west.
3. Better still, split each season into vegetative, reproductive and ripening sub-windows and add extreme indices from daily POWER data: days with Tmax above 35 °C at heading, days with Tmin below 15 °C in Boro December–February, and dry spells for Aman in October.
4. Report whether the Aus gain survives once the July–August overlap is removed.

**W2. MAJOR: The "flood index" does not measure floods, and as a raw feature it can encode district identity.**
*Location:* Section 3.3 (flood index: mean GWETTOP > 0.82); Section 4.1 ("cannot learn which district it is"); `RAW_FEATURES` in `src/model/yield_model.py`.
*Problem:* GWETTOP is the relative saturation of the top few centimetres of soil in the MERRA-2 land model. During the monsoon it sits near saturation over most of the Bengal delta every year. What damages rice is riverine and flash-flood inundation: how deep it is, how long it lasts, and when it arrives. Submergence of more than about 10–14 days kills non-*Sub1* Aman. A seasonal mean of top-soil wetness at one grid point cannot represent this.

Because the index is fed raw, not as an anomaly, districts that are always wet get systematically positive values. That gives *f* a district fingerprint, which contradicts the Section 4.1 claim.

The drought index is applied only to Boro. Boro is about 98% irrigated by the paper's own figure, so root-zone soil moisture there mostly reflects irrigation that the land model does not simulate. The season where drought actually matters agronomically is Aman, through terminal drought in the north-west.

*Fix:*
- Rename the index (e.g., "top-soil wetness excess") or replace it with real flood information: Sentinel-1/MODIS inundation extent and duration per district-season, or Flood Forecasting and Warning Centre water-level exceedance.
- Enter both threshold indices as anomalies, or show that dropping them leaves the gain unchanged.
- Move the drought index to Aman, or justify its use for Boro.
- Report feature importance or SHAP values by season so readers can see which variables drive the Aus gain.

**W3. MAJOR: Centroid sampling of NASA POWER cannot represent hill, coastal and haor districts, and Figure 5a hints at this.**
*Location:* Sections 2.4, 3.3 and 6.3; Figure 5a.
*Problem:* MERRA-2 meteorology in POWER has a native resolution of about 0.5° × 0.625°, and the solar fields are coarser. These problems follow:
- *Hill Tracts.* In Rangamati, Bandarban and Khagrachhari the centroid may fall on Kaptai Lake or on forested ridges. Rice there (much of it jhum Aus on slopes, plus valley-bottom Aman) grows under quite different conditions.
- *Coastal districts.* For Bhola, Patuakhali, Barguna, Cox's Bazar and Satkhira, the grid cell blends land and sea. Yields are also governed by soil and water salinity and tidal surges that no weather variable captures (Clarke et al., 2015).
- *Haor districts.* Here Boro losses come from pre-monsoon flash floods driven by rainfall in Meghalaya, outside the district (Ahmed et al., 2017).

Figure 5a appears to show the clearest deterioration in the south-western coastal district (apparently Satkhira) and several south-central coastal districts. The Hill Tracts show only marginal gains. The paper treats the 54/64 districts that improve as reassurance, but never examines which 10 do not, or why.

*Fix:*
- Use area-weighted means over rice cropland in each district (e.g., masking with Singha et al., 2019, or Gumma et al., 2014) rather than centroids. At minimum, report where each centroid falls and flag those on water or forest.
- Stratify the weather gain by agro-ecological group (hill, coastal-saline, haor, floodplain, Barind) and discuss the districts that get worse.
- Since Section 6.3 already names CHIRPS and ERA5-Land, a single comparison run with CHIRPS rainfall (0.05°) would directly test the "lower bound" claim.

**W4. MAJOR: The test period's major weather shocks are not examined.**
*Location:* Sections 5.2–5.3; Figure 4c; Table 3.
*Problem:* The 2022–2025 test window contains well-known rice shocks:
- the April 2022 haor flash floods and the June 2022 Sylhet–Sunamganj floods;
- Cyclone Sitrang (October 2022, Aman near harvest);
- Cyclone Mocha (May 2023, Cox's Bazar);
- Cyclone Remal (May 2024, coastal south);
- the August 2024 eastern floods (Feni, Noakhali, Cumilla, during Aman establishment).

Figure 4c shows two large Boro misses: observed about 4.35 vs predicted about 2.4 t/ha, and observed about 2.4 vs predicted about 3.05 t/ha. The Aman panel also has points around observed 1.8 vs predicted 2.3 t/ha. These are exactly the cases where weather should help, and the paper does not identify them. If persistence carried a shock year into the next season (for example a flood-hit 2022 Boro predicting 2023 Boro), the "persistence" baseline would itself be hurt by weather. The weather term would then be correcting persistence's memory of last year's shock, not reading this year's weather.

*Fix:*
- Tabulate the 10–20 largest absolute test errors, giving district, season, year, any known event, and errors with and without weather.
- State whether the weather term helped in the Feni/Noakhali Aman 2024 and haor Boro 2022 cases.
- Related to the Section 6.3 point on model specification: include last season's anomaly so that recovery from a shock can be modelled.

**W5. MAJOR: Possible changes in BBS methods are raised but not investigated, although they could explain the steps that drive the main result.**
*Location:* Sections 6.1, 6.3; Figure 2.
*Problem:* The conclusion that persistence beats trend depends on step changes: the Aus jump at harvest year 2017 and the faster rise of Aus and Aman in 2022–2024. The authors say they "cannot be determined from the data". Several of these can in fact be checked from the documents the authors already hold:
1. Each yearbook has a methodology section. Comparing them across editions would show any changes in the crop-cut sampling frame, plot size, or how upazila figures are aggregated to districts.
2. "Total Aus/Aman/Boro" combines local, HYV and hybrid sub-types (and broadcast vs transplanted Aus), which the yearbook reports separately. A shift in composition, such as HYV Aus replacing local broadcast Aus, raises the total yield with no change in the yield of any sub-type.
3. BBS and DAE publish different production figures because their crop-cut protocols differ (Kabir et al., 2016). This discrepancy has been widely discussed and bears directly on how far the "official" target can be trusted.

*Fix:*
- Decompose the Aus 2017 and 2022–2024 changes into within-type yield change and composition change, using the sub-type rows.
- Document any change in methodology text between editions.
- Cite Kabir et al. (2016) and discuss DAE vs BBS.
- If composition explains the steps, say so. That strengthens the persistence argument with an agronomic mechanism.

**W6. MAJOR: Key Bangladesh literature is missing, and the `[CITE]` placeholder is still open.**
*Location:* Section 2.3 (line with `[CITE: one or two Bangladesh district-level remote-sensing yield studies]`), Section 2.4.
*Problem:* The review has no Bangladesh studies of:
- remote-sensing rice mapping and yield or production forecasting (Gumma et al., 2014; Singha et al., 2019; Faisal et al., 2019; Ahmed et al., 2017);
- process-based crop models such as DSSAT or ORYZA (Basak et al., 2010; Basak et al., 2013);
- flood effects on agricultural output (Banerjee, 2010);
- regional climate–yield analysis by ecosystem (Rahman et al., 2017);
- salinity (Clarke et al., 2015).

For a domain journal (Field Crops Research, AFM) this is a noticeable gap. Rahman et al. (2017) also bears directly on the paper's interpretation: they find Aman yield variability explained by SPI and DTR at about 41–49%, with weak relationships for Aus and Boro. That ordering differs from this paper's Aus > Aman, so it needs discussing.

*Fix:* Add the verified references in Section 4 of this review. Fill the `[CITE]`. Add one paragraph contrasting process-based and remote-sensing approaches with the statistical approach, and one sentence noting how this paper's season ordering compares with Rahman et al. (2017).

**W7. MINOR: The Aus interpretation is not tested and may confound weather with trend recovery.**
*Location:* Section 6.2, paragraph 2.
*Problem:* Aus shows the largest weather gain, and the paper reads this as Aus depending most on seasonal weather. But Aus also has the largest structural shifts (Figure 2), and the persistence base for Aus carries a drift term. A weather term trained on residuals could partly be learning a systematic under-prediction in rising years. The statement that Aus "has no irrigation entry of its own in those statistics" is also unclear. Transplanted HYV Aus increasingly receives supplementary irrigation, and some BBS tables do report irrigated Aus. This needs checking against Table 7.8.1.
*Fix:* Report the mean signed residual of the persistence base by season in the test years, with and without weather. Verify and cite the irrigation statement for Aus precisely, or remove it.

**W8. MINOR: The Hargreaves–Samani PET is computed incorrectly.**
*Location:* Section 3.3; `src/features.py` `_aggregate`.
*Problem:* The Hargreaves–Samani equation uses extraterrestrial radiation Ra, converted to mm/day (× 0.408). The code uses all-sky surface solar radiation in MJ m⁻² d⁻¹ with no conversion. The variable is therefore neither Hargreaves PET nor in mm, and it largely duplicates the solar and temperature features. Because the model uses anomalies, the effect on skill is probably small, but naming it Hargreaves–Samani PET is inaccurate.
*Fix:* Use Ra (computed from latitude and day of year), or rename the variable and describe it accurately.

**W9. MINOR: Small factual and consistency points.**
- The abstract and Section 3.1 say harvest years run 2010–2025, but Boro starts in 2011 (Figure 2; the first edition, 2012, covers crop years 2010-11 and 2011-12). Section 3.3 says "modelled Boro seasons start in harvest year 2010". Reconcile these.
- Section 2.4: give the MERRA-2 resolution as 0.5° × 0.625°, and say which POWER precipitation product and version were used. POWER has changed its precipitation source between versions.
- Section 1 describes Aus as "pre-monsoon to monsoon". Add that it covers both broadcast (upland, rain-fed) and transplanted types, which respond differently to weather.
- GDD base 10 °C: cite a source for rice (base temperatures of 8–10 °C are common). Note that GDD and mean temperature are nearly collinear in anomaly space.
- Section 6.3, use case: say which BBS release (preliminary crop estimate vs yearbook) would supply "last season's official figure" and with what delay. The yearbook appears more than a year after harvest.

## 4. Missing key references (verified only)

Each entry below was checked by web search on 2026-12-11. I confirmed title, authors, year, venue and DOI or URL on the publisher, PubMed Central, ICRISAT repository, RePEc or BanglaJOL page.

```yaml suggested-references
- title: "Mapping seasonal rice cropland extent and area in the high cropping intensity environment of Bangladesh using MODIS 500 m data for the year 2010"
  authors: "Gumma, M. K.; Thenkabail, P. S.; Maunahan, A.; Islam, S.; Nelson, A."
  year: 2014
  venue: "ISPRS Journal of Photogrammetry and Remote Sensing, 91, 98-113"
  doi_or_url: "https://doi.org/10.1016/j.isprsjprs.2014.02.007"
  why: "Season-specific (Aus/Aman/Boro) rice extent and phenology for Bangladesh; supports a cited season calendar (W1) and a rice-cropland mask for area-weighted weather (W3); fills the remote-sensing [CITE]."
- title: "High resolution paddy rice maps in cloud-prone Bangladesh and Northeast India using Sentinel-1 data"
  authors: "Singha, M.; Dong, J.; Zhang, G.; Xiao, X."
  year: 2019
  venue: "Scientific Data, 6, 26"
  doi_or_url: "https://doi.org/10.1038/s41597-019-0036-3"
  why: "10-m paddy mask for weighting gridded weather by rice area instead of district centroids (W3); remote-sensing strand (W6)."
- title: "Remotely Sensed Boro Rice Production Forecasting Using MODIS-NDVI: A Bangladesh Perspective"
  authors: "Faisal, B. M. R.; Rahman, H.; Sharifee, N. H.; Sultana, N.; Islam, M. I.; Ahammad, T."
  year: 2019
  venue: "AgriEngineering, 1(3), 356-375"
  doi_or_url: "https://doi.org/10.3390/agriengineering1030027"
  why: "Directly comparable Bangladesh study forecasting Boro production from satellite data; needed for the remote-sensing [CITE] in Section 2.3 and as a competing information source."
- title: "Remote Sensing-Based Quantification of the Impact of Flash Flooding on the Rice Production: A Case Study over Northeastern Bangladesh"
  authors: "Ahmed, M. R.; Rahaman, K. R.; Kok, A.; Hassan, Q. K."
  year: 2017
  venue: "Sensors, 17(10), 2347"
  doi_or_url: "https://doi.org/10.3390/s17102347"
  why: "Quantifies haor flash-flood Boro damage with Landsat/MODIS; shows that the damaging shock is inundation driven from outside the district, which centroid NASA POWER cannot see (W2, W3)."
- title: "Assessment of the effect of climate change on boro rice production in Bangladesh using DSSAT model"
  authors: "Basak, J. K.; Ali, M. A.; Islam, M. N.; Rashid, M. A."
  year: 2010
  venue: "Journal of Civil Engineering (IEB), 38(2), 95-108"
  doi_or_url: "https://www.jce-ieb.org/doc_file/3802001.pdf"
  why: "Process-based (DSSAT) Boro simulation for Bangladesh; the crop-model strand is absent from the review (W6), and it documents Boro temperature sensitivity relevant to W1."
- title: "Impacts of Temperature and Carbon dioxide on Rice yield in Bangladesh"
  authors: "Basak, J. K.; Titumir, R. A. M.; Biswas, J. K.; Mohinuzzaman, M."
  year: 2013
  venue: "Bangladesh Rice Journal, 17(1-2), 15-25"
  doi_or_url: "https://doi.org/10.3329/brj.v17i1-2.20897"
  why: "DSSAT-based rice yield sensitivity to temperature in Bangladesh, published in BRRI's journal; second crop-model reference (W6)."
- title: "Impacts of temperature and rainfall variation on rice productivity in major ecosystems of Bangladesh"
  authors: "Rahman, M. A.; Kang, S.; Nagabhatla, N.; et al."
  year: 2017
  venue: "Agriculture & Food Security, 6, 10"
  doi_or_url: "https://doi.org/10.1186/s40066-017-0089-5"
  why: "Regional (dry, terrace, coastal ecosystem) climate-yield analysis; finds Aman most explained by SPI/DTR and Aus/Boro weakly, which contrasts with this paper's Aus > Aman ordering (W6, W7)."
- title: "Effects of Flood on Agricultural Productivity in Bangladesh"
  authors: "Banerjee, L."
  year: 2010
  venue: "Oxford Development Studies, 38(3), 339-356"
  doi_or_url: "https://doi.org/10.1080/13600818.2010.505681"
  why: "District-level evidence on flood effects on agricultural output in Bangladesh; the Bangladesh flood-yield literature is missing (W2, W4, W6)."
- title: "Projections of on-farm salinity in coastal Bangladesh"
  authors: "Clarke, D.; Williams, S.; Jahiruddin, M.; Parks, K.; Salehin, M."
  year: 2015
  venue: "Environmental Science: Processes & Impacts, 17(6)"
  doi_or_url: "https://doi.org/10.1039/C4EM00682H"
  why: "Salinity as a non-weather yield control in coastal districts, consistent with the deterioration seen in the south-western coastal district in Figure 5a (W3)."
- title: "Estimating Area and Production of Rice under Different Crop-cut Methods in Bangladesh"
  authors: "Kabir, M. S.; Paul, D. N. R.; Hossain, M. I.; Rahman, N. M. F."
  year: 2016
  venue: "Bangladesh Rice Journal, 20(1), 11-16"
  doi_or_url: "https://doi.org/10.3329/brj.v20i1.30624"
  why: "Documents that DAE and BBS rice estimates differ because their crop-cut methods differ; directly relevant to how far the BBS target can be trusted and to possible method effects (W5)."
```

## 5. Questions for the authors

1. Which districts' centroids fall on water bodies (e.g., Kaptai Lake), forest or coastal or estuarine cells? Does the weather gain differ for these districts?
2. Which district is the deteriorating south-western coastal district in Figure 5a? Does its yield series show salinity- or cyclone-related shocks in 2022–2025?
3. What are the two large Boro misses and the low Aman outliers in Figure 4? Do they match the 2022 haor flash floods, Cyclone Sitrang, or the August 2024 eastern floods? Did the weather term move these estimates in the right direction?
4. Is the Aus step at harvest year 2017 present in each sub-type (local, HYV; broadcast, transplanted), or is it caused by a change in composition or classification?
5. Do the yearbook methodology sections change between the 2012 and 2025 editions, in plot size, number of crop cuts, or district aggregation?
6. Does the Aus gain survive if July and August are removed from the Aus window, so that no months are shared with Aman?
7. How much of the gain comes from `flood_index` and `drought_index`, which are fed raw? Does the gain persist when they are dropped or converted to anomalies?
8. Which NASA POWER version and precipitation source were used? Were the data downloaded at one time, so that all years share one product version?
9. Are the Chittagong Hill Tracts' Aus records mainly jhum (upland shifting) rice? If so, should they be modelled separately or excluded?
10. Which official release would an operational user have in hand for "last season's figure" (BBS preliminary estimate, DAE estimate, or yearbook), and how many months after harvest?

## 6. Criterion judgements

| Criterion | Judgement | Evidence |
| --- | --- | --- |
| Literature coverage | **DOES_NOT_MEET** | Section 2.3 has an open `[CITE]` for remote sensing. There are no crop-model (DSSAT/ORYZA), flood–yield, salinity or BBS-vs-DAE references. Rahman et al. (2017), whose season ordering differs, is not discussed. The international benchmarking literature is well covered, but the Bangladesh agronomic literature is thin (W6). |
| Domain accuracy | **PARTLY_MEETS** | Harvest-year assignment, the irrigated-Boro reasoning and the Figure 1 patterns are correct. However, the windows are fixed nationally and overlap (W1). The "flood index" does not measure floods, and the drought index is applied to irrigated Boro (W2). Hargreaves–Samani is computed with surface radiation (W8). The Aus irrigation statement is unclear (W7), and the Boro start year is inconsistent across sections (W9). |
| Contribution to field | **PARTLY_MEETS** | The verified BBS panel and the persistence benchmark are real, citable contributions for Bangladesh rice statistics (Sections 3.1–3.2, Table 1). The agronomic insight into *how* weather matters is limited by coarse and partly mis-specified weather features. The steps that drive the persistence result are not explained, although they could be (W5). |

## 7. Recommendation signal

**Major revision.**

The data contribution and the benchmarking message are sound and worth publishing. The statistical design is reasonable, and I defer to Reviewer 1 on inference. From the domain side, however, the paper's agronomic interpretation rests on a weather representation that does not fit Bangladesh rice:
- a single national calendar with overlapping windows;
- a top-soil wetness proxy in place of flood information;
- a drought index applied to irrigated Boro;
- unweighted centroids in hill and coastal districts;
- no look at the major 2022–2024 flood and cyclone events in the test window.

The missing literature and the uninvestigated BBS composition and method issues must also be addressed for a Q1 agronomy or agrometeorology readership. None of this requires new data collection beyond what is public, so the revision is feasible. Without it, the season-level conclusions (Aus > Aman > Boro) and the "lower bound" claim are not yet defensible.
