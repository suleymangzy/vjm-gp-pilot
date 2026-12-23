import numpy as np
import pytest
from sklearn.metrics import r2_score
from sklearn.model_selection import cross_validate

from vjm_pilot.cache import TreeEvalCache
from vjm_pilot.config import Config
from vjm_pilot.objectives import jensen_gap, nondominated_fronts, ridge_loocv
from vjm_pilot.tree import Node
from vjm_pilot.vicinal import synthesize
from vjm_pilot.vjm_gp import VJMGP


def test_vjm_cache_equivalence():
    rng = np.random.default_rng(42)
    X = rng.normal(size=(70, 3))
    y = X[:, 0] + 0.3 * X[:, 1] ** 2 + rng.normal(0, 0.1, len(X))
    config = Config(pop_size=24, n_generations=3, K=3)
    plain = VJMGP(config, seed=7, use_cache=False).fit(X[:50], y[:50])
    cached = VJMGP(config, seed=7, use_cache=True).fit(X[:50], y[:50])
    pred_plain = np.clip(plain.predict(X[50:]), y[:50].min(), y[:50].max())
    pred_cached = np.clip(cached.predict(X[50:]), y[:50].min(), y[:50].max())
    np.testing.assert_array_equal(pred_plain, pred_cached)
    assert r2_score(y[50:], pred_plain) == r2_score(y[50:], pred_cached)
    assert plain.best.o1 == cached.best.o1
    assert plain.best.o2 == cached.best.o2
    assert len(plain.best.trees) == len(cached.best.trees)
    assert cached.cache.cache_hits > 0
    assert cached.cache.total_tree_evals == cached.cache.cache_hits + cached.cache.cache_misses
    assert cached.cache.unique_trees == cached.cache.cache_misses


def test_ridge_loocv_matches_explicit_fits():
    rng = np.random.default_rng(10)
    X = rng.normal(size=(20, 3))
    y = rng.normal(size=20)
    alpha = 0.1
    fit = ridge_loocv(X, y, alpha)
    errors = []
    for i in range(len(y)):
        mask = np.arange(len(y)) != i
        loo = ridge_loocv(X[mask], y[mask], alpha)
        errors.append((y[i] - loo.predict(X[i:i + 1])[0]) ** 2)
    np.testing.assert_allclose(fit.errors, errors, atol=1e-10)


def test_cache_commutative_and_fronts():
    x, y = Node("x", value=0), Node("x", value=1)
    left = Node("add", (x, y))
    right = Node("add", (y, x))
    data = np.array([[1.0, 2.0], [3.0, 4.0]])
    cache = TreeEvalCache(data, data, True)
    np.testing.assert_array_equal(cache.evaluate(left)[0], cache.evaluate(right)[0])
    assert cache.cache_hits == 1
    fronts = nondominated_fronts(np.array([[0, 2], [1, 1], [2, 2], [3, 3]]))
    assert [set(front) for front in fronts] == [{0, 1}, {2}, {3}]


@pytest.mark.parametrize("cv_score,expected_tau,forced", [(0.8, 1, 12), (0.2, 10, 0)])
def test_vicinal_sampling_and_attempt_limit(monkeypatch, cv_score, expected_tau, forced):
    class Reference:
        def __init__(self, **kwargs):
            pass

        def fit(self, X, y):
            return self

        def predict(self, X):
            return np.full(len(X), 1e9)

    monkeypatch.setattr("vjm_pilot.vicinal.ExtraTreesRegressor", Reference)
    monkeypatch.setattr("vjm_pilot.vicinal.cross_val_score",
                        lambda *args, **kwargs: np.full(5, cv_score))
    X = np.arange(12, dtype=float).reshape(6, 2)
    y = np.arange(6, dtype=float)
    vic = synthesize(X, y, np.random.default_rng(42), 42, K=2)
    assert vic.tau == expected_tau
    assert vic.forced_acceptances == forced
    assert np.all(vic.partners != np.arange(6)[None, :])
    expected = (vic.lambdas[:, :, None] * X[None, :, :]
                + (1 - vic.lambdas[:, :, None]) * X[vic.partners])
    np.testing.assert_array_equal(vic.X, expected.reshape(-1, 2))
    fit = ridge_loocv(X, y, alpha=0.1)
    assert jensen_gap(fit, X, vic.X, vic.partners, vic.lambdas) < 1e-25


def test_vicinal_cv_fits_scalers_within_each_raw_training_fold(monkeypatch):
    rng = np.random.default_rng(42)
    X_raw = rng.normal(size=(20, 2)) * [3, 10] + [100, 1000]
    y_raw = rng.normal(size=20) * 7 + 50
    X = (X_raw - X_raw.mean(axis=0)) / X_raw.std(axis=0)
    y = (y_raw - y_raw.mean()) / y_raw.std()
    observed = []

    def inspect_cv(estimator, cv_X, cv_y, *, cv, scoring, n_jobs, error_score):
        np.testing.assert_array_equal(cv_X, X_raw)
        np.testing.assert_array_equal(cv_y, y_raw)
        output = cross_validate(estimator, cv_X, cv_y, cv=cv, scoring=scoring,
                                n_jobs=n_jobs, error_score=error_score,
                                return_estimator=True)
        for (train, _), fitted in zip(cv.split(cv_X, cv_y), output["estimator"]):
            np.testing.assert_allclose(fitted.regressor_[0].mean_, X_raw[train].mean(axis=0))
            np.testing.assert_allclose(fitted.transformer_.mean_, [y_raw[train].mean()])
            observed.append(len(train))
        return output["test_score"]

    monkeypatch.setattr("vjm_pilot.vicinal.cross_val_score", inspect_cv)
    synthesize(X, y, np.random.default_rng(0), 0, K=2, cv_X=X_raw, cv_y=y_raw)
    assert observed == [16] * 5


def test_vicinal_rejects_misaligned_cv_data():
    X = np.arange(20, dtype=float).reshape(10, 2)
    y = np.arange(10, dtype=float)
    with pytest.raises(ValueError, match="provided together"):
        synthesize(X, y, np.random.default_rng(0), 0, cv_X=X)
    with pytest.raises(ValueError, match="same shape"):
        synthesize(X, y, np.random.default_rng(0), 0, cv_X=X[:-1], cv_y=y[:-1])
