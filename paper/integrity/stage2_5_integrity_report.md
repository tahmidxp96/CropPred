# Stage 2.5 integrity report (pre-review), 2026-12-11

Manuscript: `paper/manuscript.md`, version v0.3.
**Verdict: PASS with 2 open flags.** Neither flag concerns a result.

## Phase A: references (24 entries)
- 24 of 24 exist. Existence, title and venue were confirmed by web search or by the primary PDF. Volume and page details come from Stage 1 and are confirmed only where noted.
- All 24 are cited in the text, and every in-text citation has an entry. No orphans.
- One reference was added: BBS (2024) yearbook, used for the rice area share, the irrigated Boro and Aman area, and the crop-cut method. It was checked against the PDF.

## Phase B: citation context
- Claims attributed to Ray et al. (2015), Lobell et al. (2011), Schlenker & Roberts (2009), Hyndman & Koehler (2006), Roberts et al. (2017), Kaufman et al. (2012), Meroni et al. (2021) and Kallenberg et al. (2026) match the Stage 1 notes. The Meroni and Kallenberg figures are quoted from the Stage 1 reading and should be re-read before submission.
- Four `[CITE]` gaps were closed with BBS (2024) primary data: rice area share, Boro irrigation, BBS crop-cut method, and the Aman irrigated share.
- The Aus "largely rain-fed" claim had no source, so it was softened to what the data support. The text now gives it as an interpretation.

## Phase C: reported numbers
Every number in the Abstract and in Sections 1, 4, 5, 6 and 7 was traced to `results/paper_numbers.json`, `results/*.csv` or `public/data/summary.json`. That covers 39 numbers in all, including the 3 tables. All match after rounding. The mean test yield (3.34 t/ha) was computed and added. The number of districts improving (54 of 64) was recomputed and matches.

## Phase D: originality
The text was newly written for this paper, and no passages were copied from sources.

## Phase E: claims
- The Methods originally said reruns "can differ in the fourth decimal". That statement was untested and has been replaced with the observed result: an exact reproduction on a second machine, and a byte-identical re-extraction.
- The weather-gain significance claims are qualified. Spatial correlation is acknowledged, and the claims rest on consistency across years and seasons.

## AI research failure-mode checklist (7 modes)
| Mode | Status | Evidence |
| --- | --- | --- |
| 1 Implementation bug | CLEAR | The pipeline reproduces exactly and 51 tests pass. The analysis script asserts that it matches the pipeline headline. |
| 2 Hallucinated results | CLEAR | All numbers trace to committed outputs (Phase C). |
| 3 Shortcut / leakage | CLEAR | Time split. Climatology, trend and weight come from training years only. Test-year persistence uses only earlier years. |
| 4 Bug as insight | CLEAR | The weather gain was checked per year and per season, not only pooled. |
| 5 Methodology fabrication | CLEAR after fix | The reproducibility sentence was corrected (Phase E). |
| 6 Hallucinated data | CLEAR | Yields were re-extracted from the official PDFs (checksums match). NASA POWER was spot-checked. |
| 7 Frame lock | CLEAR | The weight sensitivity and the weak cross-validation preference are reported against the headline framing. |

## Open flags
1. `[CITE]`: a Bangladesh district-level remote-sensing yield study is still needed for Section 2.3. No verified source has been found yet.
2. `[CHECK]`: the design details of the closest related work (Islam, 2026) should be confirmed against the associated paper once it is available.
