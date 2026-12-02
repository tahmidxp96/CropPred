import numpy as np

from src.model.train_model import build_model_pipeline


def test_pipeline_fits_and_predicts_on_sample(features_sample):
    pipeline, numeric, categorical = build_model_pipeline()
    assert set(numeric + categorical) <= set(features_sample.columns)

    train = features_sample[features_sample["year"] <= 2019]
    test = features_sample[features_sample["year"] == 2020]
    pipeline.fit(train[numeric + categorical], train["yield_mtha"])
    preds = pipeline.predict(test[numeric + categorical])

    assert preds.shape == (len(test),)
    assert np.isfinite(preds).all()
    rmse = float(np.sqrt(np.mean((preds - test["yield_mtha"].to_numpy()) ** 2)))
    assert rmse < 0.5


def test_pipeline_handles_unseen_district(features_sample):
    pipeline, numeric, categorical = build_model_pipeline()
    X = features_sample[numeric + categorical]
    pipeline.fit(X, features_sample["yield_mtha"])
    unseen = X.iloc[[0]].copy()
    unseen["district"] = "Bandarban"
    assert np.isfinite(pipeline.predict(unseen)).all()
