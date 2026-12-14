# Stage 3 review, Phase 0: field analysis and reviewer configuration cards

Manuscript: `manuscript.md` v0.3 (passed Stage 2.5). Mode: full (5 seats).

## Field analysis
- **Primary discipline:** agricultural and forest meteorology / crop yield estimation.
- **Secondary disciplines:** forecast verification (statistics), agricultural statistics (official crop surveys), and South Asian agronomy.
- **Paradigm:** quantitative and predictive. This is an out-of-sample benchmark study with a data contribution, not a causal or explanatory study.
- **Methods:** a time-split hold-out, rolling-origin CV, gradient boosting on weather anomalies, a district-block bootstrap and a Diebold–Mariano-type test.
- **Target tier:** Q1 journal, for example *Agricultural and Forest Meteorology*, *Computers and Electronics in Agriculture*, *Field Crops Research* or *Environmental Research Letters*.
- **Maturity:** a complete first draft (v0.3). One citation gap and one detail to confirm remain.

## Coverage
| Part | Status |
| --- | --- |
| Title, Abstract, Sections 1–7, Declarations, References | read |
| Tables 1–3 (inline) | read |
| Figures 1–5 (PNG files in `figures/`) | read |
| Analysis outputs (`results/paper_numbers.json`), code repository | available to reviewers for spot checks; not part of the manuscript |

## Reviewer configuration cards
**Card 1: Journal-Fit Reviewer (EIC).** Handling editor at an agricultural-meteorology journal who has handled many yield-forecasting papers. Asks whether a "small weather gain" result is publishable and novel enough for a Q1 readership. Asks whether the framing and contribution match the evidence, and whether the paper reads as more than a regional case study. Their likely concern is that a 1.6% gain may look incremental unless the benchmarking lesson is generalised.

**Card 2: Reviewer 1 (Methodology).** Forecast-verification statistician with a background in time-series cross-validation, forecast comparison tests (Diebold–Mariano, block bootstrap) and ML evaluation on panel data. Focus areas:
- leakage through climatology, persistence or test-year history;
- selecting the weight on a coarse grid with six folds;
- whether the inference accounts for spatial correlation;
- persistence versus "persistence plus drift";
- the fairness of the baselines, including whether trend-plus-persistence and a linear weather model are missing;
- the hyperparameter choice;
- what anomaly R² means.

**Card 3: Reviewer 2 (Domain).** Agronomist and agricultural statistician working on rice in Bangladesh, familiar with BBS crop-cut surveys, BRRI and the season calendars. Focus areas:
- the validity of the season windows (especially the Aman–Aus overlap and the Boro December);
- the effects of floods, cyclones and salinity;
- changes in BBS methods;
- the missing literature on remote sensing, crop models (e.g., ORYZA/DSSAT) and Bangladesh flood-yield studies;
- whether centroid NASA POWER data can represent the hill and coastal districts.

**Card 4: Reviewer 3 (Perspective).** Food-security early-warning practitioner, for example from FEWS NET or a national food-balance unit, with an interest in decision value. Focus areas:
- whether end-of-season estimation is useful when the BBS figure is released anyway;
- timing and lead time;
- the cost of collecting weather data versus the gain;
- what the persistence result means for operational systems in data-poor countries;
- the release of the dataset as a public good.

**Seat 5: Devil's Advocate (fixed).** Challenges the core claim that "weather adds a small but significant gain". This covers the weak CV preference and test-set luck, the size of the gain against BBS sampling error, the framing choices, and alternative explanations for the gain.

## Stakeholder coverage
Card 4 (Perspective) checks who the manuscript assumes benefits (planners and researchers), who bears the costs (BBS survey effort and data users), and who is left out (farmers, and districts with poor centroid weather such as the Chittagong Hill Tracts and the coast). Card 3 covers the farmers' and agronomic side.
