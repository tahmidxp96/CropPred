# Stage 3 review, Phase 1: Journal-Fit Reviewer (EIC), Card 1

Manuscript: `manuscript.md` v0.3, "How much does weather add? Persistence, trend and reanalysis-weather baselines for district rice yield estimation in Bangladesh".
Reviewer role: handling editor, Q1 agricultural-meteorology journal (*Agricultural and Forest Meteorology* / *Computers and Electronics in Agriculture* profile). I focus on fit, originality, significance and whether the claims match the evidence; I go into methodology only where it affects these.

Material read: the full manuscript, Figures 1–5 (PNG), and spot checks of `results/paper_numbers.json`.

---

## 1. Summary of the paper

The authors extract a district × season (Aus, Aman, Boro) rice yield panel for Bangladesh, covering harvest years 2010–2025, from 13 editions of the BBS yearbook (2,861 records; 2,776 modelled). They cross-check it against overlapping editions and an independent compilation. Using a time-split design (rolling-origin CV on 2010–2021, hold-out 2022–2025), they compare no-weather baselines (the district-season mean, a district trend, persistence) with persistence plus a shrunken XGBoost term on NASA POWER seasonal anomalies. Persistence reaches a test R² of 92.9% and clearly beats the trend. Weather lowers RMSE by a further 1.6% (4.0% for Aus, 0.4% for Boro). The gain is consistent across districts, years and seasons. The authors conclude that weather models should be judged against persistence.

## 2. Strengths

1. **The question is right and the framing is honest** (Abstract; Sections 1, 6.1). The paper asks what weather adds over a no-weather baseline instead of reporting a pooled R². It reports a deflationary answer without dressing it up. Many papers submitted to this journal skip the persistence comparison, and the field does need this kind of correction.
2. **The data contribution is credible and reusable** (Sections 3.1–3.2, 4.5). The panel is extracted from the primary PDFs. Redundant columns are used to check each record internally, revisions are checked across editions (99.3% identical), the panel is cross-checked against an independent compilation (97.8% exact agreement, with the swapped district pairs identified), checksums are recorded, and the extraction reproduces byte for byte. For Bangladesh this is a real public good.
3. **The time-respecting validation design** (Section 4.3). It uses rolling-origin CV for model choice, a single untouched hold-out, and a shrinkage weight in which w = 0 is an admissible outcome. The authors also report what CV chose (a nearly flat curve, Section 5.1) rather than hiding it.
4. **Transparent reporting of the weak parts** (Sections 5.1, 5.4, 6.3). The paper acknowledges the weak CV preference for w = 0.25, reports the test RMSE for every weight while stating it was not used for selection, and admits that the DM test and bootstrap ignore spatial correlation. Anomaly R² (40.9%) is reported next to the pooled R².
5. **The season contrast is agronomically coherent** (Table 3, Figure 5b, Section 6.2). The Aus > Aman > Boro ordering of the gain lines up with irrigation shares. This is the most interesting scientific result in the paper.
6. **Figures are clean and fit for purpose.** Figure 2 explains in one panel why persistence beats the trend line. Figure 5 combines the spatial and stratified views of the gain well.

## 3. Weaknesses

**W1. CRITICAL: An existing out-of-period evaluation contradicts the generalisation, and the manuscript does not mention it.** *Location:* Abstract, Sections 6.1–6.2 and 7; compare `results/paper_numbers.json` → `historical_2005_2014`.
The project's own results file contains a second evaluation on a BBS 2005–2014 table (16 districts, 450 rows, test years 2013–2014) using the same model family. There, persistence plus weather (test RMSE 0.320) is *worse* than both the trend (0.309) and persistence (0.3125). Persistence does not beat the trend. CV prefers w = 0.25 only marginally, as in the main study. Test anomaly R² is −3.0%, and the flag `weather_beats_trend` is `false`. The abstract and conclusion state general lessons ("should therefore be judged against persistence"; the gain is "consistent… and likely conservative"), which this second period does not support. I accept that the historical set comes from a different source table with fewer districts, but leaving it out completely reads as selective reporting. A Q1 editor would expect it either reported or explicitly excluded with a pre-stated reason.
*Fix:* Report the 2005–2014 evaluation, at least in a supplementary section with a short summary in the Results, and discuss why the ordering of predictors differs (different districts, a different source table, smoother trends before the step changes, two test years). Then temper the abstract and conclusion: the persistence > trend lesson and the weather gain hold for 2022–2025, and the generality across periods is unsettled. If there are principled reasons to exclude the set (data quality, non-comparable source), state them in Section 3.

**W2. MAJOR: The headline contribution is incremental unless the benchmarking lesson is generalised beyond Bangladesh.** *Location:* Title, Abstract last sentence, Section 1 (contributions), Section 7.
As written, the paper is a single-country case study. Its central number (a 1.6% RMSE reduction, about 0.004 t/ha) is small, and its main practical message (judge against persistence) is already established in forecasting (Hyndman & Koehler, 2006) and partly in crop yields (Meroni et al., 2021; Kallenberg et al., 2026; Fofanah, 2026). What the paper adds for an international readership is an explanation of *when* persistence beats the trend (step-like yield series, Section 6.1) and of *where* weather matters (rain-fed vs irrigated seasons, Section 6.2). Both points are currently tucked into the Discussion.
*Fix:* Reframe the contribution around these two transferable mechanisms. (a) Formalise the step-change argument, for example by quantifying how much of the persistence advantage comes from the 2022–2024 level shift, or by showing the persistence-minus-trend gap across CV folds. (b) Make the irrigation gradient an explicit, testable hypothesis. District irrigation share is available from BBS, so regress the district-season weather gain on irrigated share instead of only interpreting the season ordering. Reword the title and abstract so the general lesson leads and Bangladesh is the test bed.

**W3. MAJOR: The stated use case weakens the significance of RQ2, and the paper does not confront this.** *Location:* Sections 1 (para. 1), 4.3 (last para.), 6.3 "Use case".
The design is end-of-season *estimation*. Full-season weather is used, and persistence needs last season's official figure. In this setting BBS publishes the target itself within months, so the decision value of a 1.6% improvement is unclear. Readers of *Agric. For. Meteorol.* will ask what practical question is being answered. The Introduction asserts practical relevance ("feed food-security planning, import decisions") but never shows that an estimate made before BBS releases its figure, at the stated accuracy, would change a decision. Section 6.3 concedes that the results do not describe forecasting.
*Fix:* Either (a) add an in-season variant, with weather truncated at one or two months before harvest, so the paper speaks to forecasting, the case that matters operationally; or (b) state the use case precisely (the lag between harvest and BBS release, what is decided in that window) and present the paper explicitly as a benchmarking and evaluation-practice contribution rather than an operational one. Option (a) would raise significance considerably.

**W4. MAJOR: The claims about the weather gain go further than the evidence.** *Location:* Abstract ("consistent", "appeared in every test year and season"), Sections 5.4, 6.2 (para. 3), 7 ("likely conservative").
(i) "Consistent… in every test year" rests on four test years, one of them Boro only, where the gain is −0.2% with 52% of rows improved, which is effectively a coin flip. (ii) Calling 1.6% "conservative" relies on the test-set weight sweep (Section 5.4). The paper rightly says that this sweep cannot be used for selection, yet it then uses it to make a directional claim about the size of the effect. Combined with the flat CV curve, the honest reading is that the weight is poorly identified, not that the gain is understated. (iii) The size of the gain is not compared with BBS crop-cut sampling error (Section 6.3 notes about 50 plots per district-season). A 0.004 t/ha improvement may be well below the noise floor of the target.
*Fix:* Drop "likely conservative" from the abstract and conclusion, or replace it with "the weather weight is weakly identified; larger weights performed better in the test years". Describe the 2025 result as no gain. Add a rough estimate of the BBS sampling standard error per district-season, from the design in Section 6.3 or from published CVs, and put the RMSE gain in that context.

**W5. MAJOR: The baseline set is too thin to support "persistence is the benchmark".** *Location:* Sections 4.1–4.2, Table 1.
The persistence "base" is itself persistence plus a trend-slope drift where gaps exist (Section 4.1), whereas the "last year's yield" baseline is plain persistence. The two differ on some rows, which is confusing for readers. More importantly, no simple linear weather model (for example ridge regression on the same anomalies) is reported. That leaves open whether the 1.6% is specific to XGBoost or reflects the information content of the weather data. For a paper whose contribution is benchmarking, the benchmark set has to be complete. I leave the details to the methodology reviewer.
*Fix:* Add a persistence-plus-linear-weather row and a trend-plus-persistence (damped) row to Table 1. Clarify in Table 1 whether the "persistence base" row of Table 2 and "last year's yield" row of Table 1 are identical on the 631 shared rows.

**W6. MINOR: Gaps in the literature that a Q1 handling editor will notice.** *Location:* Section 2.3 (`[CITE]` marker for remote sensing), Section 2.4.
The remote-sensing citation is still a placeholder. Bangladesh flood and rice-yield studies, process-based crop-model work (ORYZA, DSSAT) for Bangladesh, and the operational yield-forecasting systems that routinely use trend or persistence benchmarks (MARS/JRC, GEOGLAM, FEWS NET) are absent. Without them the paper looks less connected to the journal's core readership.
*Fix:* Fill the `[CITE]` marker, add two or three operational-system references and one or two Bangladesh crop-model or flood-yield references, and shorten Section 2.1, which is generic.

**W7. MINOR: Presentation issues for submission.** *Location:* Abstract, Declarations, Figure 3.
The abstract is about 230 words, while *Agric. For. Meteorol.* and *Comput. Electron. Agric.* allow about 250 and 200–300 respectively, so check the target. The `[CHECK]` markers (Zenodo DOI, Islam 2026 design), the CRediT, funding and COI declarations, and the verification tags in the reference list must be resolved. In Figure 3 the y-axis label "Test RMSE, 2022–2025" is fine, but the bar values are printed only for two predictors, so add them for all four or none. Highlights and a graphical abstract are required by both target journals.
*Fix:* Resolve the markers and add highlights. Choose the target journal now: for the current framing *Comput. Electron. Agric.* or *Field Crops Research* (data and benchmarking) fits better than *Agric. For. Meteorol.*, unless W3(a) is done.

## 4. Questions for the authors

1. Why is the 2005–2014 historical evaluation in `paper_numbers.json` not reported? Was it planned as a replication? What explains the opposite ordering of predictors there (trend ≥ persistence, weather model worst)?
2. What is the typical lag between the end of a season and BBS publication of district yields? Who would use an estimate produced in that window?
3. Does the weather gain vary with district irrigation share *within* a season? That would test your Section 6.2 interpretation directly.
4. How large is the BBS crop-cut sampling error per district-season compared with the 0.004 t/ha RMSE gain?
5. Is the Aus gain robust to dropping the 2017 Aus step (Figure 2)? If the step reflects a methodological change at BBS, persistence may be benefiting from an artefact.
6. Would a linear weather model on the same anomalies reproduce the gain?
7. Which journal is targeted? The required framing differs between *Agric. For. Meteorol.* (process and weather signal) and *Comput. Electron. Agric.* (data and method benchmark).

## 5. Criterion judgements

| Criterion | Judgement | Evidence |
| --- | --- | --- |
| Originality | PARTLY_MEETS | It is the first out-of-sample, persistence-anchored test for Bangladeshi district rice, with a new verified panel. The benchmarking lesson itself is established (Meroni 2021; Kallenberg 2026; Fofanah 2026). |
| Significance | PARTLY_MEETS | The data panel and the evaluation-practice message have value. The 1.6% end-of-season gain has unclear decision value (W3), and the claim of generality is undermined by the unreported 2005–2014 result (W1). |
| Fit | PARTLY_MEETS | The topic is squarely within scope for *Comput. Electron. Agric.* and *Agric. For. Meteorol.*. As written it reads as a regional case study with an end-of-season use case, which is weaker for *Agric. For. Meteorol.* without forecasting lead times or a tested mechanism. |
| Clarity of contribution | PARTLY_MEETS | The three contributions are stated clearly (Section 1). Contribution 3 is overstated ("consistent", "conservative", W4), and the transferable insights (step changes, irrigation gradient) are buried in the Discussion. |

## 6. Recommendation signal

**Major revision.**

The paper asks a question the field needs asked, is unusually transparent about weak evidence, and contributes a carefully verified public dataset, so I would not reject it. However, the project's own results contain an out-of-period evaluation (2005–2014) in which the main conclusions do not hold, and the manuscript omits it. Combined with a small end-of-season gain whose decision value is not established, this means the current framing overclaims generality. To be competitive for a Q1 journal, the revision must report and reconcile the historical evaluation, temper the "consistent/conservative" language, and recast the contribution around transferable mechanisms (step-change persistence, the irrigation gradient), ideally adding an in-season lead-time variant.
