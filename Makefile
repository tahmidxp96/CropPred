# CropPred pipeline. `make pipeline` rebuilds public/data/ from the committed raw snapshot.
PYTHON ?= python3
PY ?= $(PYTHON)

.PHONY: pipeline features train export historical fetch fetch-yields test check-reproducible

pipeline: features train export historical

features:
	$(PY) -m src.process.build_features

train:
	$(PY) -m src.model.train_model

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
