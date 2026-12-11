# Stage 3 review, Phase 1: Reviewer 1 (Methodology)

Seat: Card 2, forecast-verification statistician (time-series CV, Diebold–Mariano, block bootstrap, ML evaluation on panels).
Manuscript: `paper/manuscript.md` v0.3. I also read `src/model/yield_model.py`, `src/model/train_model.py`, `src/features.py` and `paper/scripts/paper_analysis.py`, and ran read-only analyses on `paper/results/test_predictions.csv` and `data/processed/features.csv`. I wrote nothing except this report.

## 1. Summary

The paper builds a district × season rice-yield panel for Bangladesh (2010–2025) from BBS yearbooks. It compares no-weather baselines with "persistence + w × XGBoost(weather anomalies)", with w and the base chosen by rolling-origin CV on 2010–2021 and a 2022–2025 hold-out. Persistence reaches test RMSE 0.228. Adding weather gives 0.225 (−1.6%), and the authors call this gain small but significant and season-dependent. The time-split design is sound. However, my re-analysis shows that the "weather gain" is a constant drift term absorbed by the XGBoost intercept. A drift-only correction reproduces the gain exactly, and the part of the weather term that actually varies across districts adds nothing. The inference also ignores the fact that this drift component is the same everywhere in the country.

## 2. Strengths

- **A strict time split with an honest one-step-ahead protocol** (§4.3; `train_and_evaluate`). The test model is fitted once on years up to 2021. Climatology and trend slopes come from training years only. Persistence uses only yields from years before the target row (`predict_base`, `history`). Within each fold the CV refits climatology and trends on years before the validation year (`cross_validate`). I found no look-ahead leakage through climatology, persistence or test-year history.
- **The baselines are stated and persistence is used as the reference** (§1, §4.2, Table 1). This is the right benchmark and is uncommon in this literature. The point that a trend line is the weaker reference in a series that moves in steps (§6.1, Fig. 2) is well made and well supported.
- **The weather term is compared with its own base on identical rows** (§5.3, Table 2). The paired loss-difference framing is correct.
- **The test-period weight sensitivity is reported transparently and explicitly not used for selection** (§5.4). The weak CV preference is also stated openly (§5.1: "the evidence for a weather contribution is weak").
- **Spatial dependence is acknowledged** (§4.4, §5.3, §6.3), even though it is not addressed.
- **Reproducibility engineering** (§4.5). Versions are pinned, a CI metrics check runs, the analysis script reuses the pipeline code, an assertion ties the paper numbers to the pipeline (`paper_analysis.py`), and the bootstrap seed is fixed.

## 3. Weaknesses

### W1. The "weather gain" comes from the XGBoost intercept, not from weather. CRITICAL.
*Location:* §4.1 (weather term), §5.3, Table 2, Table 3, §5.4, §6.2, Abstract, §7.

**What is wrong.** With the persistence base, `fit()` trains XGBoost on the residual y_t − y_{t−1}, which is the year-on-year change. XGBoost (≥2.0) sets `base_score` to the mean of the target, so f(x) = mean training Δy + a learned anomaly response, and the season indicators allow season-specific means. In plain terms, the "weather term" includes a drift of the kind that persistence-plus-drift would add. I checked this on the released test predictions (effect = (model − base)/0.25):

| Quantity | Value |
| --- | --- |
| Mean weather effect on test rows | +0.0395 t/ha |
| Mean training-period Δy (2010–2021, consecutive years) | +0.0393 t/ha |
| Mean effect by season (Aus / Aman / Boro) | 0.049 / 0.023 / 0.045 |
| Training mean Δy by season (Aus / Aman / Boro) | 0.061 / 0.031 / 0.028 |
| RMSE, persistence | 0.2283 |
| RMSE, selected model (persistence + 0.25 f) | 0.2246 |
| RMSE, persistence + 0.25 × training mean Δy by season (no weather) | **0.2244** |
| RMSE, persistence + 0.25 × the part of f that varies within each season-year (mean removed) | 0.2285 (worse than persistence) |
| Same, with w = 1 | 0.2307 (worse) |
| Correlation of f with the persistence error, within season-year | −0.019 |
| Correlation of the model's predicted Δy with observed Δy | 0.03; R² of Δy = −0.13 |
| Districts improved: model / drift-only | 54/64 / 61/64 |

A no-weather correction (0.25 × the training-period mean change by season) matches or beats the headline model. The variation in the weather term across districts within a season-year carries no skill. This also explains three other findings without any reference to weather:

- **The monotone test-RMSE decline with w (§5.4).** A larger w adds more drift in a period when yields stepped up (Fig. 2).
- **The season ranking (Aus 4.0% > Aman 1.9% > Boro 0.4%, §6.2).** Aus has the largest training drift (0.061 t/ha/yr). The irrigation interpretation in §6.2 is therefore confounded with the drift.
- **The CV/test divergence (§6.2, third paragraph).** The test years had a larger level shift than the 2016–2021 folds, so the "stronger weather–yield relationship" explanation is not needed.

**Fix.**
1. Add a *persistence-plus-drift* baseline: last year's yield plus the training mean Δy per district-season or per season, with the drift fraction chosen by the same CV.
2. Re-estimate the weather gain against that baseline.
3. Report the weather term with its intercept removed (fit f to residuals demeaned by season, or set `base_score=0` and remove the season dummies).
4. Decompose the gain into mean shift and within-season-year components, the decomposition I did above.
5. Report the R² of year-on-year change, or a skill score against persistence-plus-drift, as the weather-skill metric.

If the weather gain against persistence-plus-drift is about zero, the answer to RQ2 changes and the Abstract, §6.2 and §7 need rewriting.

### W2. The inference ignores dependence across districts, and the dominant component is common to the whole country. CRITICAL (because of W1).
*Location:* §4.4, Table 2 (CI), §5.3 (DM *t* = 7.0, *p* ≈ 2e−12 in `paper_numbers.json`).

**What is wrong.** The district-block bootstrap and the DM test treat the 64 districts as independent. W1 shows the gain is mostly a nationwide shift of each season's forecast by the same amount. Its success depends on whether the national yield rose in that season-year, which is a single draw per season-year. The effective sample is about 10 season-year cells (4 years), not 64 districts. Clustering by test year, the four year-mean loss differences give *t* ≈ 2.4 on 3 df (two-sided *p* ≈ 0.09). Across the 10 season-year cells, 9 are positive and Boro 2022 is negative (−0.00034), which contradicts the "every season" wording if read at the cell level. The authors note the problem in §5.3 and §6.3 but then report the district-level CI and *t* = 7.0 as the evidence.

**Fix.** Report inference that respects cross-sectional dependence:

- (a) a bootstrap that resamples years or season-year blocks, or a wild cluster bootstrap with year clusters, acknowledging only 3–4 clusters;
- (b) a Driscoll–Kraay or two-way-clustered (district and year) DM-type statistic;
- (c) a spatial block bootstrap over divisions, or contiguous groups of districts;
- (d) cluster-level sign/permutation tests over season-year cells.

Drop or demote the *t* = 7.0 figure, and soften "statistically distinguishable from zero" in the Abstract and §1.

### W3. The baselines are incomplete: no persistence-plus-drift, no trend-plus-persistence blend, no linear weather model. MAJOR.
*Location:* §4.2, Table 1, Fig. 3.

**What is wrong.**
- The "persistence" base is defined with drift only beyond one year (§4.1). At one step ahead it is the pure naive forecast, so no drift baseline exists. This is the root cause of W1. In my check, persistence + the full season mean Δy gives test RMSE 0.2154, better than every model in the paper, including w = 1 (0.2184).
- There is no damped or blended combination of trend and persistence, for example an AR(1) on detrended yields or a local-level model. This is the standard competitor for a series with level shifts.
- There is no linear (ridge or OLS) weather-anomaly model, so the reader cannot tell whether XGBoost with fixed hyperparameters is a reasonable learner for about 2,100 noisy rows with 16 features.

**Fix.** Add these predictors to Table 1 and Fig. 3, each tuned only by the same rolling-origin CV:

- (i) persistence + drift;
- (ii) a CV-weighted trend/persistence blend or an AR(1)-on-detrended baseline;
- (iii) persistence + drift + ridge regression on the same anomalies;
- (iv) the same with XGBoost.

### W4. The weight is chosen on a coarse grid from six folds, with an effectively tied criterion. MAJOR.
*Location:* §4.1, §5.1, §5.4, §6.2.

**What is wrong.** The CV RMSE differs by 0.0002 t/ha between w = 0 and w = 0.25 (0.2339 vs 0.2337, a 0.1% difference). The tie-breaker in `choose_weight` rounds to 6 decimal places, so this tiny margin decides the model. No fold-level variability is reported, and no test shows whether w = 0.25 is distinguishable from w = 0 in CV. "Conservative" (§5.4, §6.2, §7) is a reading of test-period results and is not justified by the design.

**Fix.**
- Report the per-fold RMSE for each w and a paired fold-level comparison.
- Use a finer grid or a closed-form least-squares optimal w on the out-of-fold predictions, with a fold-bootstrap interval.
- Apply a one-standard-error rule.
- Remove "conservative" and "lower bound" unless they are supported by the analyses in W1.

### W5. The anomaly R² mainly measures tracking of the level shift. MAJOR.
*Location:* §4.4, §5.2 ("anomaly R² … 40.9%"), `anomaly_r2` in `train_model.py`.

**What is wrong.** Anomalies are measured from the *training-period* mean of each district-season. Test yields sit on average 0.39 t/ha above those means. About 64% of the mean squared test anomaly is this common offset, which `anomaly_r2` partly removes from the denominator (by subtracting the test mean) but not from the numerator. The metric therefore rewards following the 2010–2025 rise, not explaining year-to-year weather variation. Persistence alone scores 38.9%, the model 40.9% and the trend line −6.4%. Calling this "the share of the year-to-year signal captured" is misleading.

**Fix.**
- Define the anomaly against a detrended or one-step reference. Report the R² of year-on-year change (currently −0.13 for the model) or the MSE skill score against persistence-plus-drift.
- Give the anomaly R² for every predictor, not only the model.
- State that pooled and anomaly R² use the test-sample mean in the denominator.

### W6. Hyperparameters are fixed and there is no seed or learner sensitivity check. MINOR.
*Location:* §4.1; `XGB_PARAMS` (random_state=42, subsample=0.8, colsample=0.8).

**What is wrong.** "Fixed in advance" cannot be verified because there is no pre-registration or commit history cited. With row and column subsampling, a 0.004 t/ha effect may depend on the seed.

**Fix.**
- Report the gain across about 20 seeds.
- Report a small CV-tuned grid (depth 2–4, 100–500 trees), tuned inside the folds only.
- Cite the commit at which the hyperparameters were frozen, relative to the first test-set evaluation.

### W7. Minor design details. MINOR.
1. **In-sample persistence residuals in the first year.** For the first training year of each district-season, `predict_base` falls back to a trend line fitted on all training years, including that row. That row's XGBoost target is therefore an in-sample trend residual. The effect is small. *Fix:* drop rows without a lag from the XGBoost training set.
2. **Unexplained difference in the error-feedback CV RMSE.** §4.3 and §5.1 give 0.245 for the error-feedback comparison, but the selected configuration's CV RMSE is 0.2337. The difference is that `evaluate_kalman` drops the first fold (2016), the easiest one. *Fix:* say so, or compare on the same rows.
3. **Flood and drought thresholds.** The thresholds (0.82, 0.50) and the ×50 scaling were not chosen in CV. Their origin should be stated, and if they were chosen after looking at the data, it should be shown that they were not tuned on the test years.
4. **Wording of the persistence definition.** Section 4.1 calls the base "persistence" while Table 1 calls it "last year's yield". They are identical one step ahead, which should be stated, together with how many test rows use the lookback or drift branch (Boro 2025 and gaps).
5. **Figure 5b shows the gain only as the change in RMSE.** Adding error bars from a year-block bootstrap, and a bar for persistence-plus-drift, would make the weak evidence visible.
6. **No forecast-encompassing or MAE-based check.** Report a DM test on absolute loss and an encompassing regression, given the heavy-tailed Boro errors (Fig. 4c).

### W8. The reproducibility claims cannot yet be verified. MINOR.
*Location:* §4.5, Declarations.

**What is wrong.** "Reproduced every reported metric exactly on a separate machine" is asserted without a log or CI link, and the Zenodo DOI is a `[CHECK]`. The code is clear and the paper numbers are tied to the pipeline by an assertion, which is good.

**Fix.** Archive the tagged release and cite the CI run ID or the hashes of the reproduced outputs. Record the XGBoost `base_score` and the library version, because the default behaviour of `base_score` changed between XGBoost versions and directly affects W1.

## 4. Questions for the authors

1. Were you aware that, under the persistence base, the XGBoost intercept (and the season dummies) encode the mean year-on-year change? What is the weather gain when f is fitted with `base_score=0` and no season indicators, or against persistence-plus-drift?
2. Was the persistence base designed without one-step drift for a specific reason? It is inconsistent with the drift applied beyond one year.
3. What are the per-fold CV RMSEs for w = 0 and w = 0.25, and in how many of the six folds does w = 0.25 win?
4. With year-clustered or spatially blocked inference, does the 95% interval for the MSE reduction still exclude zero?
5. When and how were the hyperparameters and the flood and drought thresholds fixed, relative to the first look at the 2022–2025 results?
6. How does a linear (ridge) anomaly model compare with XGBoost under the same protocol?
7. Can you report skill on year-on-year changes (or detrended anomalies) for each predictor, instead of anomalies from the training mean?
8. How many test rows use the lookback or drift branch of the persistence base, and does the gain differ for them?

## 5. Criterion judgements

| Criterion | Judgement | Evidence |
| --- | --- | --- |
| Design rigour | PARTLY_MEETS | The time split, rolling-origin CV and one-step-ahead protocol are clean, with no look-ahead leakage found (§4.3, code). However, the weather term is not separated from a drift/intercept term (W1), and the weight is chosen from a near-tie on 6 folds (W4). |
| Validity of inference | DOES_NOT_MEET | The headline claims of "statistically distinguishable" and "consistent" rest on a district bootstrap and a DM test that treat districts as independent, while the gain is a nationwide common shift (W2). With year clustering the evidence is weak (*t* ≈ 2.4, 3 df). The attribution to weather is not supported (W1). The anomaly R² is misinterpreted (W5). |
| Reproducibility | PARTLY_MEETS | Pinned versions, CI, scripted numbers and a fixed seed are all present. The archive DOI and the evidence of independent reproduction are pending, and the dependence on XGBoost `base_score` is undocumented (W8). |
| Baseline fairness | PARTLY_MEETS | Including persistence is a real strength. But the decisive persistence-plus-drift baseline is missing and beats every reported model (0.2154 vs 0.2246). Trend/persistence blends and a linear weather model are also missing (W3). |

## 6. Recommendation signal

**Major revision** (bordering on Reject in its current form).

The data contribution and the persistence-first framing are valuable and publishable. The central RQ2 claim, that gridded weather adds a small, consistent, significant and season-dependent gain, does not survive a basic decomposition. The gain is reproduced by a no-weather drift correction, the weather term's variation across districts has no skill, and the significance comes from treating a common national shift as 64 independent tests.

A revision that adds persistence-plus-drift and linear-model baselines, removes the intercept from the weather term, uses cluster- or space-aware inference and redefines the anomaly skill metric could still be a useful (possibly negative) benchmarking paper. However, the Abstract, §5.3–5.4, §6.2 and §7 will probably need to be rewritten around the finding that weather adds little or nothing beyond persistence-plus-drift.
