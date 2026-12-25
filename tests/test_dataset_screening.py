import io
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from scripts import screen_nonlinear_datasets as screening
from scripts.screen_extended_datasets import extension_family
from vjm_pilot import data


def test_synthetic_source_filter_and_family(monkeypatch):
    metadata = {"data_set_description": {
        "tag": ["synthetic"], "description": "A generated benchmark."}}
    monkeypatch.setattr(screening, "urlopen",
                        lambda *args, **kwargs: io.BytesIO(json.dumps(metadata).encode()))
    assert screening.source_metadata("215_2dplanes")["synthetic"]
    metadata["data_set_description"] = {
        "tag": [], "description": "Synthetically generated from a simulation."}
    assert screening.source_metadata("225_puma8NH")["synthetic"]
    assert screening.family("197_cpu_act") == screening.family("562_cpu_small")
    assert screening.family("556_analcatdata_apnea2") == screening.family(
        "557_analcatdata_apnea1")


def test_screen_uses_five_seeded_samples_and_cv(monkeypatch):
    X = np.arange(600, dtype=float).reshape(200, 3)
    y = np.arange(200, dtype=float)
    monkeypatch.setattr(screening, "fetch_data", lambda *args, **kwargs: (X, y))
    calls = []

    def scores(estimator, X_train, y_train, *, cv, scoring, n_jobs, error_score):
        assert X_train.shape == (100, 3)
        assert y_train.shape == (100,)
        assert cv.n_splits == 5 and cv.shuffle
        assert scoring == "r2" and error_score == "raise"
        assert estimator.regressor.steps[0][0] == "standardscaler"
        calls.append((cv.random_state, type(estimator.regressor.steps[-1][1]).__name__))
        return np.full(5, 0.8 if calls[-1][1] == "ExtraTreesRegressor" else 0.6)

    monkeypatch.setattr(screening, "cross_val_score", scores)
    result = screening.screen("dummy")
    assert len(calls) == 10
    assert [calls[i][0] for i in range(0, 10, 2)] == list(range(100, 105))
    assert result["eligible"]
    np.testing.assert_allclose([result["et_cv_r2"], result["ridge_cv_r2"],
                                result["delta_r2"]], [0.8, 0.6, 0.2])


def test_missing_pmlb_file_is_not_treated_as_transient_error(monkeypatch):
    def missing(*args, **kwargs):
        raise ValueError("Dataset not found in PMLB.")

    class Response:
        status_code = 404

    monkeypatch.setattr(screening, "fetch_data", missing)
    monkeypatch.setattr(screening.requests, "get", lambda *args, **kwargs: Response())
    assert screening.screen("195_auto_price")["status"] == "ineligible_loader"


def test_extended_loader_preserves_original_and_drops_missing(monkeypatch):
    calls = []
    monkeypatch.setattr(data, "fetch_data", lambda name, return_X_y: calls.append(
        (name, return_X_y)) or (np.array([[1.0]]), np.array([2.0])))
    data.fetch_pmlb_data("547_no2")
    assert calls == [("547_no2", True)]
    def read_csv(url, **kwargs):
        assert data.PMLB_REVISION in url
        assert kwargs == {"sep": "\t", "compression": "gzip"}
        return pd.DataFrame({"x": [1.0, np.nan], "target": [2.0, 3.0]})

    monkeypatch.setattr(data.pd, "read_csv", read_csv)
    X, y = data.fetch_pmlb_data("nikuradse_1")
    np.testing.assert_array_equal(X, [[1.0]])
    np.testing.assert_array_equal(y, [2.0])
    assert extension_family("nikuradse_1") == extension_family("nikuradse_2")


def test_locked_exploratory_selection_follows_prespecified_ranking():
    root = Path(__file__).resolve().parents[1]
    text = (root / "docs" / "dataset_selection_extension.md").read_bytes().decode("utf-8")
    locked, marker, result = text.partition("\n## Seçim sonucu")
    assert marker and hashlib.sha256(locked.encode("utf-8")).hexdigest() in result
    data = pd.read_csv(root / "results" / "dataset_screening_extended.csv")
    eligible = data[data.eligible].sort_values(
        ["delta_r2", "dataset"], ascending=[False, True], kind="stable")
    chosen = eligible.drop_duplicates("family").head(4)
    assert len(chosen) == 4 and chosen.family.nunique() == 4
    assert set(chosen.dataset) == set(data.loc[data.selected, "dataset"])
    assert (chosen.et_cv_r2 >= 0.55).all() and (chosen.delta_r2 >= 0.10).all()
    np.testing.assert_allclose(chosen.delta_r2, chosen.et_cv_r2 - chosen.ridge_cv_r2)
