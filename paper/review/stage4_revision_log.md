# Stage 4 revision log (response to the Stage 3 review)

Manuscript: `paper/manuscript.md`, v0.3 → v0.4, 2026-12-11.
Decision being answered: MAJOR REVISION (`phase2_editorial_decision.md`).
Author decision before revising: "Fix the model, then report result" (run R-1 and the other analyses first, then write whatever result comes out).
New analysis: `paper/scripts/revision_analysis.py` → `paper/results/revision/revision_numbers.json`, `test_predictions_revision.csv`. Figures: `paper/scripts/make_figures.py`.

## Headline change

The paper's main claim is reversed. v0.3 said weather adds a small, consistent 1.6% gain over persistence. v0.4 says persistence with drift (and a 3:1 blend with the trend line, the CV-selected base, test RMSE 0.211 t/ha, R² 94.0%) is the benchmark, and monthly NASA POWER weather adds no detectable skill beyond it. The 1.6% gain is shown to be the weather model learning the season drift (Section 5.3, Figure 5a).

## Item-by-item

| Item | Status | What was done | Where |
| --- | --- | --- | --- |
| R-1 Weather gain is drift (CRITICAL) | Addressed | Added persistence-with-drift base. Weather term refitted on season-de-meaned residuals (no level offset), XGBoost and ridge without intercept, with and without year-on-year change inputs. Within-season-year permutation test (1,000). Original gain decomposed: drift alone 0.2244 vs weather term 0.2246 at w = 0.25. | §4.1–4.4, §5.3–5.4, Table 2, Fig 5 |
| R-2 Inference unit (CRITICAL) | Addressed | Season-year block bootstrap over the 10 test cells; effective number of cells stated; district bootstrap dropped from the headline and explained as the cause of the false significance. | §4.4, §5.3, §6.3 |
| R-3 Baselines | Addressed | Table 1 now has persistence with drift, with slope, and three persistence/trend blends; ridge added as a weather learner. | Table 1, Table 2 |
| R-4 Overclaiming | Addressed | "Conservative", "understates" and "consistent" claims removed with the result they described. | Abstract, §5–7 |
| R-5 Omitted older table | Addressed | One-sentence disclosure of the 16-district 2005–2014 table of undocumented provenance. | §3.1 |
| R-6 Use case / timeline | Addressed | First-estimate persistence (unchanged, 0.2154) and two-season lag (0.290, near trend). Limitation on publication lag added, with a `[CHECK]`. | §4.5, §5.5, Table 3, §6.1, §6.4 |
| R-7 Season windows and indices | Addressed | Alternative calendar (Aus Mar–Jul, Aman Jul–Nov, Boro Dec–Apr): no significant weather gain (p 0.48–0.70). Flood index enters as an anomaly; Boro drought index dropped. Window choice cited to Gumma et al. (2014). The haor/north-west Boro split and daily extreme indices were not run. | §3.3, §4.5, §5.5 |
| R-8 Shocks and losing districts | Addressed | Errors by coastal, haor and hill groups, by season-year cell, and for the worst decile, with and without weather. | §5.5, Table 4, Fig 5b |
| R-9 Literature | Addressed | Ten references verified by the domain reviewer added (remote sensing, crop models, floods, salinity, BBS vs DAE). Remote-sensing `[CITE]` closed. Rahman et al. (2017) season ordering discussed. Two bibliographic details left as `[CHECK]` (Rahman author list, Clarke page range). | §2.3–2.4, §6.2, References |
| R-10 BBS method changes | Limitation | Not investigated; stated as a limitation, with what would be needed. | §6.4 |
| R-11 Practical framing | Addressed | Errors in tonnes (district median about 3,900 t; national season error 2.1% on average). Two-season-lag experiment added. | §5.2, §5.5 |
| R-12 Hyperparameters and seeds | Limitation | Not run; second learner (ridge) added instead and the gap stated. Kalman fold count is not used in the paper and was left unchanged. | §6.4 |
| R-13 Sampling noise | Limitation | Discussed qualitatively; not quantified. | §6.2, §6.4 |
| R-14 PET label | Addressed | Relabelled as a Hargreaves-type index using surface solar radiation instead of extraterrestrial radiation. | §3.3 |

## Not changed

- Sections 3.1–3.2 data extraction and cross-check, except the R-5 sentence and the timeline note.
- Figures 1 and 2.

## Open before submission

- `[CHECK]` items: Islam (2026) design, Zenodo DOI, BBS preliminary-estimate lag, Rahman et al. (2017) author list, Clarke et al. (2015) page range.
- The CropPred README, MODEL_CARD, website and `docs/REAL_DATA_RESULTS.md` still describe the 1.6% weather gain. They are outside the paper and were not changed.

## v0.5 (2026-12-13): shock-indicator test

Added at Tahmid's request: does local-shock information explain what persistence with drift leaves unexplained?

| Change | Where |
| --- | --- |
| Methods paragraph on four pre-specified indicator sets (haor flash flood, inundation, cyclone, NDVI) from NASA POWER daily, NOAA CDR NDVI and geoBoundaries, tested with the v0.4 design; secondary test on harvested area and production | §4.5 |
| New results subsection and Table 5: no set adds skill; floods show up as lost harvested area, not lower yield; residual structure (7% common, about 46% of change variance transitory) | §5.6 |
| One sentence each in the abstract, §6.2, §6.4 and §7; data and code availability; three new references (Runfola et al., 2020; Vermote, 2019, 2022), marked `[CHECK]` | — |

Source: `scripts/shocks/` (run inside CropPred as `paper/shocks/`), outputs in `results/shocks/`. R-13 (sampling noise) is now partly quantified via the autocorrelation of yield changes.
