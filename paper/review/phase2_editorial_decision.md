# Stage 3 review, Phase 2: editorial decision and revision roadmap

Manuscript: v0.3. Panel: five seats in full mode, each run as a separate subagent working from its own card. No seat read another seat's report before committing its own. All seats share one model family, so their errors may be correlated: agreement between seats is not independent confirmation. Status: `NOT_CALIBRATED`.

## Decision: MAJOR REVISION

| Seat | Recommendation |
| --- | --- |
| Journal-Fit Reviewer (EIC) | Major revision |
| R1 Methodology | Major revision, bordering on Reject in the current form |
| R2 Domain | Major revision |
| R3 Perspective | Major revision |
| Devil's Advocate | 2 CRITICAL, 6 MAJOR, 4 MINOR |

The data contribution (the verified BBS panel) and the persistence-first benchmark are valued by every seat. The second research question, whether gridded weather adds skill, does not survive scrutiny in its current form.

## Devil's Advocate CRITICAL issues (adjudicated)

**DA-1 / R1-W1: the "weather gain" is a drift term. VALIDATED.**
Two seats found this independently. The editor re-checked the numbers from `results/test_predictions.csv` and `features.csv`:
- The persistence base adds no drift one step ahead, so the XGBoost residual model learns the mean year-on-year rise. That rise is Aus 0.062, Aman 0.030 and Boro 0.030 t/ha on the training years.
- The mean weather effect on test rows is +0.040 t/ha. Persistence under-predicts the test years by 0.088 t/ha on average.
- Persistence plus 0.25 × the training drift for each season, with no weather, gives RMSE **0.2244**. The weather model gives 0.2246.
- At full weight, drift alone gives **0.2153**. The weather model gives 0.2184.
- The part of the weather term that varies across districts within a season-year makes things worse: 0.2285 at w = 0.25 and 0.2307 at w = 1, against 0.2283 for persistence.

This also explains the season ranking (Aus has the largest drift), why test RMSE falls as the weight rises, and why the gain looks consistent.

**This blocks acceptance.** The abstract, Results 5.3–5.4, Discussion 6.2 and the Conclusion all depend on it.

**DA-2 / R1-W2: the inference treats 64 districts as independent. VALIDATED.**
The gain is essentially one shift per season-year, which gives about 10 cells over 4 years. R1 reports t ≈ 2.4 on 3 df (p ≈ 0.09) when the test is clustered by year. The district-block bootstrap and the DM-type t = 7.0 overstate certainty.

**EIC-W1: an earlier-period test was omitted. ADJUDICATED IN PART.**
The 2005–2014 table was removed on the author's instruction because its provenance is undocumented. That is a legitimate exclusion criterion, and the editor does not require the analysis to be reinstated. Leaving it out silently is not acceptable in a paper whose message is "be honest about baselines". **Minimum remedy:** one sentence in Section 3 saying that an older 16-district table of undocumented provenance was not used, and that weather did not improve on the baselines in it. The JSON outputs should either say the same or drop the table.

## Consensus issues (raised by 3 or more seats)

1. **Baselines are missing.** Persistence plus drift, a blend of persistence and trend, shrunk persistence, and a linear (ridge) model on the same anomalies are all absent. Raised by EIC, R1 and DA.
2. **The claim language goes too far.** "Consistent", "likely conservative" and "understates" are not supported. Raised by EIC, R1 and DA.
3. **The use case and timeline are undefined.** It is unclear who uses an end-of-season estimate, or when relative to the BBS release. Persistence uses the revised figure, which is not available at harvest. Raised by EIC, R3 and DA.
4. **Shock years and the districts that lose are not examined.** This covers the 2022 haor floods, the cyclones Sitrang, Mocha and Remal, the 2024 eastern floods, and the coastal south-west district that gets worse with weather. Raised by R2, R3 and DA.

## Other major issues

- **Season windows (R2-W1).** One fixed national calendar is used. Aman includes the post-harvest December, Aus and Aman share July–August, and haor and north-west Boro use the same window.
- **Flood and drought indices (R2-W2).** The flood index is top-soil wetness above 0.82 rather than flooding, and its raw value can encode district identity. The drought index is applied to Boro, which is almost entirely irrigated.
- **Centroid weather (R2-W3).** A single centroid point cannot represent hill, coastal or haor districts.
- **Literature (R2-W6).** Bangladesh remote-sensing, crop-model, flood-yield and salinity studies are missing. Rahman et al. (2017) find Aman the most weather-sensitive season, which conflicts with the paper's season ranking.
- **BBS method changes (R2-W5).** The steps in the yield series could be traced using the yearbook's rows by variety type.
- **Decision units and data-poor transfer (R3-W4, W5).** The gain should be expressed in decision units, and a lagged-persistence experiment would show what happens where official statistics arrive late.
- **Sampling noise (DA).** The gain should be compared with BBS crop-cut sampling noise.
- **Fixed settings (R1).** The hyperparameters, seed and index thresholds were never tested for sensitivity. The Kalman comparison drops the 2016 fold.

## Revision roadmap (immutable core)

Severity, source and minimum remedy for each item. The author decides which to address.

| # | Sev | Source | Item | Minimum remedy |
| --- | --- | --- | --- | --- |
| R-1 | CRITICAL | DA-1, R1-W1 | The weather gain is drift | Add a persistence-plus-drift base. Refit the weather term on de-meaned year-on-year change, without an intercept or season offsets. Run a within-season-year permutation test (shuffle weather across districts). Report whatever the result is. |
| R-2 | CRITICAL | DA-2, R1-W2 | Inference unit | Use a year-clustered or season-year-block bootstrap, or Driscoll–Kraay errors, and report the effective number of independent cells. |
| R-3 | MAJOR | EIC, R1, DA | Baselines | Add persistence + drift, a persistence/trend blend, and ridge on the anomalies to Table 1. |
| R-4 | MAJOR | EIC, R1, DA | Overclaiming | Remove "conservative" and "understates". Make "consistent" conditional on R-1 and R-2. |
| R-5 | MAJOR | EIC-W1 | Omitted older test | Add a one-sentence disclosure (see above). |
| R-6 | MAJOR | EIC, R3, DA | Use case | Add a timeline subsection. Run persistence with first-estimate figures, as available at harvest. |
| R-7 | MAJOR | R2-W1, W2 | Season windows and indices | Run a sensitivity test with Aman ending in November and Aus starting in March. Express the flood index as an anomaly, or drop it. Drop the drought index for Boro. |
| R-8 | MAJOR | R2-W3, W4, R3-W2, W3 | Shocks and the districts that lose | Show errors in shock years and districts, and break results down by district group (coastal, haor, hill). |
| R-9 | MAJOR | R2-W6 | Literature | Add the verified references R2 suggested, and resolve the `[CITE]` gap. |
| R-10 | MAJOR | R2-W5 | BBS method changes | Investigate the steps in the yield series using the per-type yearbook rows, or state this as a limitation with evidence. |
| R-11 | MAJOR | R3-W4, W5 | Practical framing | Express errors in tonnes. Add a lagged-persistence experiment for transfer to data-poor settings. |
| R-12 | MINOR | R1 | Sensitivity checks | Test sensitivity to hyperparameters and seeds. Fix the Kalman fold count. |
| R-13 | MINOR | DA | Sampling noise | Compare the gain with BBS crop-cut sampling noise. |
| R-14 | MINOR | R2-W8 | PET | Label the PET input correctly, or use extraterrestrial radiation. |

## Editor's note to the author

The strongest paper available from this data may not be "weather adds a small gain". It may be the following: in official district yields, persistence with drift is the benchmark to beat, and gridded reanalysis weather at monthly resolution adds no detectable skill once drift is accounted for. That would be a clean, honest benchmark result. It matches the modest anomaly skill reported internationally, and the evaluation lessons are general. R-1 decides between the two framings and should be done first.
