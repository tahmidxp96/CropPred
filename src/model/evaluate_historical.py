"""Evaluate the model on the real 2005-2014 district yields.

A second, older test set: 16 (greater) districts x 3 seasons x 2005-2014 from the
supplied table (see src/process/historical_labels.py). The main pipeline uses the BBS
yearbook district yields for 2010-2025 (src/fetch/fetch_bbs_yearbooks.py).

* Always: scores the no-weather baselines (trend, district-season average, last year)
  on held-out 2013-2014, trained on 2005-2012.
* When data/raw/nasa_weather_2004_2014.csv exists: runs the full procedure from
  train_model.py (rolling CV on 2009-2012 picks the weather weight, then the held-out
  test), so the result says whether weather beats the baselines on real yields.
  Create that file with:  python -m src.fetch.fetch_nasa --start 2004 --end 2014 --historical

Writes public/data/historical_evaluation.json

Usage: python -m src.model.evaluate_historical
"""
import json
import os

import pandas as pd

from src.features import seasonal_weather
from src.model.train_model import baseline_predictions, fmt, scores, train_and_evaluate
from src.process.historical_labels import load_historical_labels

WEATHER = "data/raw/nasa_weather_2004_2014.csv"
OUTPUT = "public/data/historical_evaluation.json"
TRAIN_END_YEAR = 2012
FIRST_CV_YEAR = 2009
FETCH_COMMAND = "python -m src.fetch.fetch_nasa --start 2004 --end 2014 --historical"


def baselines_only(labels):
    train = labels[labels["year"] <= TRAIN_END_YEAR]
    test = labels[labels["year"] > TRAIN_END_YEAR]
    base = baseline_predictions(train, test)
    out = []
    for name in base.columns:
        ok = base[name].notna().to_numpy()
        out.append({"name": name, **fmt(scores(test["yield_mtha"][ok], base[name][ok]))})
    return out


def with_weather(labels, nasa):
    weather = seasonal_weather(nasa, verbose=False)
    df = labels.merge(weather, on=["district", "year", "season"], how="inner")
    missing = len(labels) - len(df)
    if missing:
        raise ValueError(f"{missing} label rows have no weather in {WEATHER}")
    _, metrics, _, _ = train_and_evaluate(df, train_end_year=TRAIN_END_YEAR, first_cv_year=FIRST_CV_YEAR)
    metrics["source"] = "src/model/evaluate_historical.py"
    metrics.pop("generated_at", None)
    model, trend = metrics["baselines"][0], next(b for b in metrics["baselines"] if b["name"].startswith("Trend"))
    metrics["model_beats_trend"] = bool(model["rmse"] < trend["rmse"])
    return metrics


def evaluate():
    labels, dropped = load_historical_labels(return_dropped=True)
    result = {
        "labels": "BBS district yields, supplied 2005-2014 table (acres and long tons converted)",
        "districts": sorted(labels["district"].unique()),
        "rows": len(labels),
        "years": [int(labels["year"].min()), int(labels["year"].max())],
        "train_years": [int(labels["year"].min()), TRAIN_END_YEAR],
        "test_years": [TRAIN_END_YEAR + 1, int(labels["year"].max())],
        "dropped": [
            {"district": r.district, "season": r.season, "year": int(r.year),
             "yield_mtha": None if pd.isna(r.yield_mtha) else round(float(r.yield_mtha), 2), "reason": r.reason}
            for r in dropped.itertuples()
        ],
        "baselines_no_weather": baselines_only(labels),
    }
    if os.path.exists(WEATHER):
        result["status"] = "evaluated"
        result["model_metrics"] = with_weather(labels, pd.read_csv(WEATHER))
    else:
        result["status"] = "awaiting_weather"
        result["next_step"] = f"Run `{FETCH_COMMAND}` (needs access to power.larc.nasa.gov), then `make historical`."
    return result


def main():
    result = evaluate()
    os.makedirs(os.path.dirname(OUTPUT), exist_ok=True)
    with open(OUTPUT, "w") as f:
        json.dump(result, f, separators=(",", ":"))
    print(f"{result['rows']} rows, {len(result['districts'])} districts; test {result['test_years']}")
    for b in result["baselines_no_weather"]:
        print(f"  {b['name']:<28} R² {b['r2']:6.2f}%  RMSE {b['rmse']:.4f}  MAE {b['mae']:.4f}")
    if result["status"] == "evaluated":
        m = result["model_metrics"]
        print(f"Weather weight {m['weather_weight']}  CV RMSE {m['weather_weight_cv_rmse']}")
        for b in m["baselines"]:
            print(f"  {b['name']:<28} R² {b['r2']:6.2f}%  RMSE {b['rmse']:.4f}  MAE {b['mae']:.4f}")
        print(f"  anomaly R² {m['test_anomaly_r2']}%  model beats trend: {m['model_beats_trend']} (weather weight {m['weather_weight']})")
    else:
        print(result["next_step"])
    print(f"Wrote {OUTPUT}")


if __name__ == "__main__":
    main()
