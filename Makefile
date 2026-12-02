# CropPred pipeline. `make pipeline` rebuilds public/data/ from the committed raw snapshot.
PY ?= python3

.PHONY: pipeline features train export fetch simulate-yields test check-reproducible

pipeline: features train export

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

# Placeholder labels until real BBS yields are imported with
# `python -m src.fetch.import_bbs <csv>`.
simulate-yields:
	$(PY) -m src.fetch.simulate_bbs

test:
	$(PY) -m pytest

# Fails if rerunning the pipeline changes the committed site data (dates excluded).
check-reproducible: pipeline
	git diff --exit-code -I '"(generated_at|run_date)"' -- public/data
