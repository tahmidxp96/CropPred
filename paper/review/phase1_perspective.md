# Stage 3 review, Phase 1: Reviewer 3 (Perspective)

**Seat:** Card 4, a food-security early-warning practitioner (FEWS NET or national food-balance unit background).
**Manuscript:** `manuscript.md` v0.3, with Figures 1–5 (PNG).
**Scope:** decision value, timing and lead time, the cost of weather data against the gain, operational meaning of the persistence result, the dataset as a public good, and stakeholder coverage.

---

## 1. Summary

The paper builds a district-by-season Aus/Aman/Boro yield panel for Bangladesh (2010–2025) from 13 BBS yearbooks. It then asks whether NASA POWER weather anomalies improve end-of-season yield estimates beyond no-weather baselines, using a temporal hold-out (2022–2025). Persistence (last season's official figure) reaches R² 92.9%. Weather lowers RMSE by a further 1.6%, with 4.0% for Aus and 0.4% for Boro. The benchmarking lesson is sound and useful. The practical framing is not developed, however. The paper never names who would use an end-of-season estimate, when they would get it, or what decision it would change. It also never tests whether the estimate gets the shock years right, which are the years that matter for early warning. Finally, it does not ask who gains and who loses from the small average gain.

## 2. Strengths

1. **The paper sets the baseline that practitioners actually use.** Sections 1, 2.2 and 6.1 make persistence the reference. In food-balance work the default "model" is last year's figure adjusted by judgement, so this is the right comparison and it is rarely made. The point that R² 93% "is almost entirely what last year's yield already provides" (Section 6.1) is a useful corrective for donors and agencies that receive ML yield products.
2. **The negative result is reported honestly.** The paper reports the weak cross-validation preference (Section 5.1), the anomaly R² of 40.9% (Section 5.2) and the season split (Table 3, Figure 5b). The season split is directly actionable: weather-based monitoring effort belongs in Aus and Aman, not Boro (Section 6.2, final sentence).
3. **The dataset could be a real public good.** It was extracted from the primary yearbooks, with SHA-256 checksums, cross-edition checks, and a cross-check that found swapped rows in the only other public district panel (Sections 3.1–3.2, 4.5). A byte-for-byte reproducible extraction (Section 4.5) is uncommon and valuable for national statistics users.
4. **The weather inputs are free and global.** NASA POWER (Section 3.3) can be replicated in any country, so the cost side of the cost–gain comparison is close to zero for data acquisition.
5. **The use-case limitation is stated.** Section 6.3 says clearly that the results describe end-of-season estimation, not forecasting.

## 3. Weaknesses

**W1. MAJOR. The decision timeline and the user are undefined, so the decision value of the estimate is unknown.**
*Location:* Section 1 para 1 ("feed food-security planning, import decisions"); Section 4.3 para 3; Section 6.3 "Use case"; Section 7 para 2 ("For practice").
*What is wrong:* The estimate uses full-season weather and targets a number that BBS later publishes. Its only possible value is in the window between harvest and the official release, yet the paper never measures that window or says who acts within it. Press reports say BBS crop estimates often arrive months after harvest. In 2021, BBS aimed for about two months after harvest but took much longer (The Daily Star, 14 Sep 2021). In November 2022, Boro figures were still unpublished and import planning relied on DAE estimates (The Daily Star, 28 Nov 2022). District-level tables appear in the yearbook later still. This gap is in fact the paper's strongest practical argument, but it goes unused. There is a second problem. The persistence input in the test period uses the *revised* later-edition figure (Section 3.1, Section 4.3). In real time, at Aman harvest in December, a desk would have, at best, a first estimate of last year's Aman. It might have only a national figure, not district figures.
*Fix:*
- Add a short "operational timeline" subsection, with a figure if possible. It should show, for each season: harvest months; when BBS national and district estimates become public (cite release dates or the yearbook publication month); when NASA POWER data for the season become available; and when key decisions are taken (Aman and Boro procurement, import tenders, public food distribution planning, FPMU food-balance updates).
- State the lead time the estimate gains over the official figure.
- Re-run persistence using the *first-estimate* vintage the yearbooks provide, so the baseline uses only information available in real time. This could be called a "real-time vintage" baseline. The 99.3% agreement (Section 3.1) suggests little change, but this needs to be shown, not assumed.

**W2. MAJOR. Mean-error skill is reported, but early-warning skill is not tested.**
*Location:* Section 4.4; Tables 1–3; Figure 4c; Section 6.2.
*What is wrong:* Early-warning and food-balance units act on large negative deviations. A gain of 0.004 t/ha in mean RMSE (Section 5.3) says nothing about whether the model flags the district-seasons that collapsed. Persistence is structurally blind to new shocks: it predicts "same as last year" in the year of a flood. That is exactly where weather should add value, and exactly where pooled RMSE dilutes it. The test window contains well-known shocks, for example the June 2022 north-eastern flash floods and the August 2024 eastern floods. Section 6.3 says the reanalysis cannot resolve such events, but the paper never checks how the model behaved in the affected districts.
*Fix:*
- Add event-based verification. Define "below-normal" outcomes, for example a yield more than 10% below the district-season persistence value, or below the 20th percentile of anomalies. Report hit rate, false-alarm ratio and a skill score (e.g., Peirce or Heidke) for persistence and for persistence plus weather.
- Report the gain on the worst decile of district-season-years separately.
- Discuss the named shock events in the districts they affected. If weather adds nothing in shock years, say so plainly. That is the most decision-relevant result the paper could give.

**W3. MAJOR. Who benefits and who loses is not analysed. The district map shows losers, and the text passes over them.**
*Location:* Figure 5a; Section 5.3 ("54 of 64 districts improve"); Section 3.1 (exclusion of <500 ha district-seasons); Section 6.3 "Weather data".
*What is wrong:* Figure 5a shows that the 10 districts where weather *raises* error are clustered. Several sit in the coastal south-west and the south-central delta, and others in the central region. The Chittagong Hill Tracts show near-zero change. These are the cyclone-, salinity- and flood-exposed areas where food insecurity is concentrated, and where a single centroid represents mixed terrain or water. A national recommendation ("the case for adding weather … is strongest for Aus", Section 6.2) based on a pooled gain could make estimates *worse* for vulnerable districts. In addition, excluding district-seasons under 500 ha removes marginal Aus areas by design. Farmers appear nowhere: the panel serves planners and researchers, and the paper should say so.
*Fix:*
- Name the districts that get worse, and label Figure 5a or add a supplementary table.
- Report the gain separately for coastal, hill-tract (Bandarban, Rangamati, Khagrachhari), haor and other districts.
- State explicitly that the method is not recommended where it degrades estimates.
- Add a short stakeholder paragraph to the Discussion. It should cover the intended users (BBS, DAE, Ministry of Food/FPMU, humanitarian agencies, researchers), who bears costs (BBS survey effort, which this work cannot replace and depends on), and who is left out (farmers, upazila-level planning, hill and coastal districts with poorly represented weather, and excluded small-area seasons).

**W4. MAJOR. The meaning for data-poor countries is implied but not argued, and may be the reverse of what readers take away.**
*Location:* Section 6.1; Section 7 para 2; Abstract final sentence.
*What is wrong:* The paper's lesson is "judge weather models against persistence". Readers in other early-warning settings may take a stronger message: "persistence is enough; weather adds 1.6%". But persistence works here only because Bangladesh has a long, sub-national, annually updated official series. In many data-poor countries (the settings FEWS NET and the GEOGLAM Crop Monitor for Early Warning serve), district statistics are missing, late or politically adjusted, and persistence is not available in time. In those settings, weather or remote-sensing information may be the *only* timely signal. The 1.6% figure is therefore the marginal value of weather *conditional on a timely official statistic*, not the value of weather.
*Fix:*
- Add a paragraph in Section 6 stating the conditions under which the persistence result transfers: timely, consistent sub-national statistics with a stable estimation method.
- Show what happens when those conditions fail. A cheap experiment with existing data is to use persistence lagged by two seasons, or the first-estimate vintage, to mimic a slow statistical office, and report how much weather then adds. This would turn a Bangladesh-specific number into a transferable result.

**W5. MAJOR. The size of the gain is not translated into decision units.**
*Location:* Table 2; Section 5.3; Section 6.2.
*What is wrong:* "1.6% of RMSE" and "0.00166 (t/ha)²" mean nothing to a food-balance analyst. The paper does not compare the gain with BBS sampling error (about 50 crop cuts per district-season, Section 6.3), with the size of revisions between editions (largest 0.32 t/ha, Section 3.1), or with national production error in tonnes. A gain smaller than the noise between official vintages has no decision value.
*Fix:*
- Express the national error and the weather gain in thousand tonnes of production, by season, using district areas.
- Set this alongside typical gaps between DAE and BBS estimates, or between first and revised BBS estimates.
- State whether the Aus gain (4.0%) is large enough to change any national balance figure.

**W6. MINOR. There is no cost–benefit statement for running the weather component.**
*Location:* Section 6.2 final sentence; Section 7.
*What is wrong:* The data are free, but running the component is not: someone must maintain the pipeline, retrain each season, handle NASA POWER revisions, and keep staff trained. For Boro, which is about half of national rice output, the paper's own result implies the component is not worth maintaining.
*Fix:* Add two or three sentences giving a "minimum viable system" recommendation. For example: persistence for Boro; persistence plus weather for Aus and Aman; and a stated condition for revisiting this choice, such as better flood information. Note the latency of NASA POWER data for the season just ended.

**W7. MINOR. The estimates carry no uncertainty for users.**
*Location:* Section 4.4; Figure 4.
*What is wrong:* Operational products need ranges, not point estimates. Bootstrap intervals are given for the *gain*, but none for the *estimate* itself.
*Fix:* Report empirical prediction intervals, for example from rolling-origin residual quantiles or split-conformal intervals by season, with their coverage on 2022–2025.

**W8. MINOR. Some steps needed for the dataset to work as a public good are missing.**
*Location:* Declarations (Data and Code availability); Section 4.5.
*What is wrong:*
- The Zenodo DOI is pending.
- No licence is stated for the extracted panel (BBS terms of reuse should be checked).
- No data dictionary or update commitment is mentioned.
- Only the revised vintage appears to be used.
- The swapped rows found in the Islam (2026) compilation (Section 3.2) are not said to have been reported to its maintainer.
*Fix:*
- Mint the DOI and state a licence.
- Release *both* first-estimate and revised vintages. Real-time vintage data are rare and would let others do real-time evaluation.
- Add a data dictionary and a statement on whether and how the panel will be updated when new yearbooks appear.
- Notify the Mendeley dataset maintainer and say so.

**W9. MINOR. The paper does not compare against other operational estimates.**
*Location:* Sections 2 and 6.
*What is wrong:* The estimates that actually compete in Bangladesh are DAE production estimates, USDA FAS forecasts and FAO GIEWS assessments, not a trend line. The paper does not mention them.
*Fix:* At minimum, acknowledge these sources in Section 1 or 6 and say where a district-level end-of-season estimate fits among them. If DAE district estimates can be obtained for some test years, a comparison would be strong evidence.

**W10. MINOR. The paper does not run the in-season forecast that its own data allow.**
*Location:* Section 6.3 "Use case"; Section 7 para 2.
*What is wrong:* The forecast lead time is deferred to future work, but the data already allow it. Truncating each season's weather at month k (for example, Aman through September, or Aus through June) is a small change to the existing pipeline. It would show whether weather has more value *before* harvest, which is the question with real decision value.
*Fix:* Add a lead-time experiment, even a single truncation per season, or explain why it is out of scope.

## 4. Suggested references (verified)

```yaml suggested-references
- title: "Strengthening agricultural decisions in countries at risk of food insecurity: The GEOGLAM Crop Monitor for Early Warning"
  authors: "Becker-Reshef, I., Justice, C., Barker, B., Humber, M., Rembold, F., Bonifacio, R., Zappacosta, M., Budde, M., Magadzire, T., Shitote, C., Pound, J., Constantino, A., Nakalembe, C., Mwangi, K., Sobue, S., Newby, T., Whitcraft, A., Jarvis, I., Verdin, J."
  year: 2020
  venue: "Remote Sensing of Environment (vol. 237, art. 111553 per the published record; volume and article number to be confirmed at citation check)"
  doi_or_url: "https://doi.org/10.1016/j.rse.2019.111553"
  why: "Describes how operational early-warning systems use crop condition information and convergence of evidence. It supports W1, W4 and W9 on the decision context and on settings without timely statistics."
- title: "Recognizing the Famine Early Warning Systems Network: Over 30 years of drought early warning science advances and partnerships promoting global food security"
  authors: "Funk, C., Shukla, S., Thiaw, W. M., Rowland, J., Hoell, A., McNally, A., Husak, G., Novella, N., et al."
  year: 2019
  venue: "Bulletin of the American Meteorological Society, pp. 1011–1027"
  doi_or_url: "https://doi.org/10.1175/BAMS-D-17-0233.1"
  why: "Describes how FEWS NET uses free gridded weather data where official statistics are late or absent. It supports W4 on transferring the persistence result to data-poor countries. Confirm the full author list at citation check."
- title: "BBS failing to publish crop data on time"
  authors: "The Daily Star (news report)"
  year: 2021
  venue: "The Daily Star (Dhaka), 14 September 2021"
  doi_or_url: "https://www.thedailystar.net/node/2176191"
  why: "Grey-literature evidence of the lag between harvest and the release of BBS crop estimates, and of reliance on DAE estimates in the meantime (W1). Use only as context, or replace with an official BBS release calendar if one exists."
- title: "BBS still lacking this year's paddy data"
  authors: "The Daily Star (news report)"
  year: 2022
  venue: "The Daily Star (Dhaka), 28 November 2022"
  doi_or_url: "https://www.thedailystar.net/business/economy/news/bbs-still-lacking-years-paddy-data-3181161"
  why: "Reports Boro 2022 figures still unpublished months after harvest, and the cost to import planning (W1)."
```

All four items were confirmed to exist by web search or fetch on 2026-12-11. For the two journal articles, the author lists above are partial or in an order that should be re-checked against the publisher record before citing.

## 5. Questions for the authors

1. For each season, how many months pass between harvest and public release of (a) the national BBS estimate and (b) the district estimate? Who, specifically, would use a district estimate within that window?
2. In the test period, does the persistence base use the first or the revised estimate of the previous season? What changes if only the vintage available at harvest is used?
3. How did persistence and persistence plus weather perform in the districts hit by the 2022 north-eastern flash floods and the 2024 eastern floods?
4. Which ten districts get worse with weather (Figure 5a)? Do they share a geography, for example coastal, haor or hill?
5. What does the 4.0% Aus gain amount to in national production (thousand tonnes)? How does that compare with typical BBS–DAE differences or with revisions between editions?
6. What is the release latency of NASA POWER data for a season just ended, and are POWER values revised after first release?
7. Will the panel be updated as new yearbooks appear, under what licence, and will both estimate vintages be released?
8. Did you report the swapped rows to the maintainer of the Islam (2026) dataset?

## 6. Criterion judgements

| Criterion | Judgement | Evidence |
| --- | --- | --- |
| Practical relevance | PARTLY_MEETS | The persistence benchmark and the season split (Section 6.2) are directly usable. But the decision timeline, the user, the lead time over BBS releases, real-time data vintages and skill in shock years are all missing (W1, W2, W5). The "for practice" claims in Section 7 rest on mean RMSE alone. |
| Stakeholder coverage | DOES_NOT_MEET | Section 1 names only "food-security planning, import decisions and research". There is no discussion of the users or of BBS survey effort, the cost on which the whole approach rests. Districts made worse (Figure 5a), hill and coastal districts, excluded small-area seasons and farmers are not addressed (W3). |
| Broader implications | PARTLY_MEETS | The benchmarking lesson generalises, and the open, reproducible dataset is a real public good (Strengths 1 and 3). But transfer to data-poor countries is not discussed, and readers could take the opposite of the correct lesson (W4). The public-good release is incomplete (W8). |

## 7. Recommendation signal

**Major revision.**

The analysis is careful and the benchmarking result deserves publication. From an operational perspective, however, the paper claims practical value (Sections 1 and 7) that it never shows. It does not establish when the estimate would be available relative to BBS or who would act on it (W1). It does not test whether weather helps in shock years, the only years early-warning users care about (W2). It does not examine whether the average gain hides worse estimates in vulnerable coastal and other districts (W3). It also leaves open a misreading of the persistence result for data-poor settings (W4).

All of these can be fixed with the existing data and pipeline: a timeline subsection, a real-time vintage baseline, event-based verification, district-group breakdowns, and one transfer experiment with a lagged baseline. None requires new data collection. If the authors prefer not to add these analyses, the alternative is to drop the operational framing and present the paper strictly as a benchmarking study. That would be acceptable, but the paper would be less useful.
