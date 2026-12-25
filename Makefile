# CropPred pipeline. `make pipeline` rebuilds public/data/ from the committed raw snapshot.
PYTHON ?= python3
PY ?= $(PYTHON)

.PHONY: pipeline features train factors export historical fetch fetch-yields fetch-factors test check-reproducible \
	analysis analysis-figures check-analysis

pipeline: features train factors export historical

features:
	$(PY) -m src.process.build_features

train:
	$(PY) -m src.model.train_model

# Out-of-sample tests of prices, COVID, variety mix, competing crops and lags for
# area and yield (writes public/data/factor_tests.json).
factors:
	$(PY) -m src.model.factor_study

export:
	$(PY) -m src.model.export_frontend_data
	$(PY) -m src.model.export_performance_data

# Refresh raw inputs from the APIs (needs network). Each fetcher fails rather than
# writing placeholder data.
fetch:
	$(PY) -m src.fetch.fetch_nasa
	$(PY) -m src.fetch.fetch_fao
	$(PY) -m src.fetch.fetch_oni

# District Aus/Aman/Boro yields from the BBS Yearbooks of Agricultural Statistics
# (downloads the PDFs into data/external/, needs poppler's pdftotext).
fetch-yields:
	$(PY) -m src.fetch.fetch_bbs_yearbooks

# HYV/hybrid rice area, wheat, potato, maize, tobacco and mustard by district, and
# national crop prices, from the same yearbooks.
fetch-factors:
	$(PY) -m src.fetch.fetch_bbs_factors

test:
	$(PY) -m pytest

# Fails if rerunning the pipeline changes the committed site data (dates and
# last-digit float noise excluded).
check-reproducible: pipeline
	$(PY) scripts/check_reproducible.py

# Test on the real 2005-2014 district yields. Baselines only until
# data/raw/nasa_weather_2004_2014.csv exists (python -m src.fetch.fetch_nasa --start 2004 --end 2014 --historical).
historical:
	$(PY) -m src.model.evaluate_historical

# ---- Analysis scripts (paper/) ----
# Reruns every analysis in paper/ from the committed data and writes
# paper/results/. Independent of the site's model in src/model/.
analysis: features
	$(PY) -m paper.scripts.paper_analysis
	$(PY) -m paper.scripts.revision_analysis
	$(PY) -m paper.scripts.benchmark_numbers
	$(PY) -m paper.shocks.shock_analysis

# Needs matplotlib: pip install -r requirements-figures.txt
analysis-figures:
	$(PY) -m paper.scripts.make_figures

# Fails if the rerun does not reproduce the committed analysis results.
check-analysis: analysis
	$(PY) scripts/check_analysis.py
