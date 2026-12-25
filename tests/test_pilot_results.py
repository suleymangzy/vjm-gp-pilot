from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from sklearn.linear_model import RidgeCV
from sklearn.metrics import r2_score
from sklearn.preprocessing import StandardScaler

from scripts.merge_pilot_results import verify_cache, verify_complete
from scripts.verify_original_regression import (
    COLUMNS as REGRESSION_COLUMNS, METHODS as REGRESSION_METHODS,
)
from vjm_pilot.config import DATASETS, ORIGINAL_4
from vjm_pilot.data import Dataset
from vjm_pilot.run_pilot import (
    add_ridge_results, dataset_group, fit_ridge, group_summary_lines, paired_methods, run,
)

ROOT = Path(__file__).resolve().parents[1]


def test_original_gp_results_remain_unchanged():
    baseline = pd.read_csv(ROOT / "results" / "pilot_original_gp.csv",
                           float_precision="round_trip")
    raw = pd.read_csv(ROOT / "results" / "pilot_raw.csv", float_precision="round_trip")
    keys = ["dataset", "seed", "method"]
    assert not raw.duplicated(keys).any()
    actual = raw.set_index(keys).loc[pd.MultiIndex.from_frame(baseline[keys]),
                                      baseline.columns.difference(keys)]
    expected = baseline.set_index(keys)[actual.columns]
    pd.testing.assert_frame_equal(actual, expected, check_dtype=False, check_exact=True)


def test_ridge_uses_training_scalers_and_original_scale_clipping():
    rng = np.random.default_rng(42)
    x = rng.normal(size=(25, 3))
    y = 10 + 3 * x[:, 0] + rng.normal(size=25)
    xs = StandardScaler().fit(x[:20])
    ys = StandardScaler().fit(y[:20, None])
    data = Dataset(xs.transform(x[:20]), xs.transform(x[20:]),
                   ys.transform(y[:20, None]).ravel(), y[20:], ys,
                   y[:20].min(), y[:20].max(), x[:20], y[:20])
    result = fit_ridge(data)
    model = RidgeCV(alphas=np.logspace(-3, 4, 30)).fit(data.X_train, data.y_train)
    prediction = np.clip(ys.inverse_transform(model.predict(data.X_test)[:, None]).ravel(),
                         data.y_min, data.y_max)
    assert result["selected_alpha"] == model.alpha_
    assert result["test_r2"] == r2_score(y[20:], prediction)
    assert np.isfinite(result["train_r2"])
    assert result["t_total"] >= 0


def test_recorded_vjm_cache_equivalence():
    raw = pd.read_csv(ROOT / "results" / "pilot_raw.csv", float_precision="round_trip")
    keys = ["dataset", "seed"]
    columns = ["test_r2", "o1", "o2", "total_tree_evals"]
    plain = raw[raw.method == "VJM-GP"].set_index(keys)[columns].sort_index()
    cached = raw[raw.method == "VJM-GP+Cache"].set_index(keys)[columns].sort_index()
    pd.testing.assert_frame_equal(plain, cached, check_exact=True)


def test_all_pilot_results_are_complete_and_grouped():
    raw = pd.read_csv(ROOT / "results" / "pilot_raw.csv", float_precision="round_trip")
    verify_complete(raw, DATASETS)
    assert (raw.dataset_group == raw.dataset.map(dataset_group)).all()
    ridge = raw[raw.method == "RidgeCV"]
    assert np.isfinite(ridge[["test_r2", "train_r2", "selected_alpha", "t_total"]]).all().all()


def test_group_summaries_require_complete_pairs():
    raw = pd.read_csv(ROOT / "results" / "pilot_raw.csv", float_precision="round_trip")
    summary = "\n".join(group_summary_lines(raw))
    assert "original_4" in summary and "Birleştirilmiş" in summary
    reduced = raw.drop(raw[raw.method == "RidgeCV"].index[0])
    with pytest.raises(ValueError, match="misaligned"):
        paired_methods(reduced, "VJM-GP", "RidgeCV")


def test_merge_checks_complete_pairs_and_cache():
    raw = pd.read_csv(ROOT / "results" / "pilot_raw.csv", float_precision="round_trip")
    original = raw[raw.dataset.isin(ORIGINAL_4)].copy()
    verify_complete(original, ORIGINAL_4)
    verify_cache(original)
    with pytest.raises(ValueError, match="Incomplete"):
        verify_complete(original.iloc[1:], ORIGINAL_4)
    index = original[original.method == "VJM-GP+Cache"].index[0]
    original.loc[index, "o2"] += 1
    with pytest.raises(AssertionError):
        verify_cache(original)


def test_reproduced_vjm_models_match_original_gp_results():
    audit = pd.read_csv(ROOT / "results" / "linearity_audit.csv", float_precision="round_trip")
    baseline = pd.read_csv(ROOT / "results" / "pilot_original_gp.csv",
                           float_precision="round_trip")
    cols = ["test_r2", "o1", "o2", "tau", "n_trees", "total_tree_evals"]
    actual = audit.set_index(["dataset", "seed"])[cols].sort_index()
    expected = baseline[baseline.method == "VJM-GP"].set_index(
        ["dataset", "seed"])[cols].sort_index()
    pd.testing.assert_frame_equal(actual, expected, check_dtype=False, check_exact=True)
    np.testing.assert_array_equal(audit.effectively_linear,
                                  audit.r2_linear_approx >= 0.9999)


def test_reproduced_standard_and_cached_models_match_baseline():
    actual = pd.read_csv(ROOT / "results" / "original_gp_reproduced.csv",
                         float_precision="round_trip")
    baseline = pd.read_csv(ROOT / "results" / "pilot_original_gp.csv",
                           float_precision="round_trip")
    keys = ["dataset", "seed", "method"]
    expected = baseline[baseline.method.isin(REGRESSION_METHODS)].set_index(keys).sort_index()
    actual = actual.set_index(keys).sort_index()
    pd.testing.assert_frame_equal(actual[list(REGRESSION_COLUMNS)],
                                  expected[list(REGRESSION_COLUMNS)],
                                  check_dtype=False, check_exact=True)


def test_resume_skips_complete_runs_and_rejects_partial_runs(tmp_path, monkeypatch):
    raw = pd.read_csv(ROOT / "results" / "pilot_raw.csv", float_precision="round_trip")
    saved = raw[(raw.dataset == "547_no2") & (raw.seed == 0)].copy()
    saved["generations"] = 100
    saved["pop_size"] = 200
    path = tmp_path / "pilot_raw.csv"
    saved.to_csv(path, index=False)
    with pytest.raises(FileExistsError):
        run(["547_no2"], [0], 100, tmp_path)
    monkeypatch.setattr("vjm_pilot.run_pilot.load_dataset",
                        lambda *args: pytest.fail("completed run was repeated"))
    run(["547_no2"], [0], 100, tmp_path, resume=True)
    saved.iloc[:-1].to_csv(path, index=False)
    with pytest.raises(ValueError, match="incomplete saved runs"):
        run(["547_no2"], [0], 100, tmp_path, resume=True)


def test_ridge_augmentation_rejects_missing_or_existing_pairs():
    raw = pd.read_csv(ROOT / "results" / "pilot_raw.csv", float_precision="round_trip")
    with pytest.raises(ValueError, match="already exist"):
        add_ridge_results(raw, ["547_no2"], [0])
    with pytest.raises(ValueError, match="missing GP"):
        add_ridge_results(raw, ["not_a_dataset"], [0])
