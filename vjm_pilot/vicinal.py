from dataclasses import dataclass

import numpy as np
from sklearn.compose import TransformedTargetRegressor
from sklearn.ensemble import ExtraTreesRegressor
from sklearn.model_selection import KFold, cross_val_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


@dataclass(frozen=True)
class VicinalData:
    X: np.ndarray
    partners: np.ndarray
    lambdas: np.ndarray
    tau: int
    mu: float
    cv_r2: float
    forced_acceptances: int


def synthesize(X, y, rng, seed, K=10, gamma=0.5, *, cv_X=None, cv_y=None):
    n = len(y)
    if n < 5:
        raise ValueError("At least five training samples are needed for five-fold CV")
    if (cv_X is None) != (cv_y is None):
        raise ValueError("cv_X and cv_y must be provided together")
    if cv_X is None:
        cv_X, cv_y = X, y
    cv_X, cv_y = np.asarray(cv_X), np.asarray(cv_y)
    if cv_X.shape != X.shape or cv_y.shape != y.shape:
        raise ValueError("CV data must have the same shape and order as training data")
    estimator = ExtraTreesRegressor(n_estimators=100, random_state=seed, n_jobs=1)
    cv_estimator = TransformedTargetRegressor(
        regressor=make_pipeline(StandardScaler(), estimator),
        transformer=StandardScaler())
    cv = KFold(n_splits=5, shuffle=True, random_state=seed)
    score = float(np.mean(cross_val_score(
        cv_estimator, cv_X, cv_y, cv=cv, scoring="r2", n_jobs=1, error_score="raise")))
    if not np.isfinite(score):
        raise ValueError("Extra Trees CV R² is not finite")
    tau, mu = (1, 0.05) if score >= 0.5 else (10, np.inf)
    if np.isfinite(mu):
        estimator.fit(X, y)

    logp = -gamma * (y[:, None] - y[None, :]) ** 2
    np.fill_diagonal(logp, -np.inf)
    logp -= np.max(logp, axis=1, keepdims=True)
    weights = np.exp(logp)
    cdf = np.cumsum(weights / weights.sum(axis=1, keepdims=True), axis=1)
    cdf[:, -1] = 1.0
    rows = np.tile(np.arange(n), K)
    out = np.empty((K * n, X.shape[1]))
    partners = np.empty(K * n, dtype=int)
    lambdas = np.empty(K * n)
    pending = np.arange(K * n)
    forced = 0
    for attempt in range(100):
        if not len(pending):
            break
        indices = rows[pending]
        u = rng.random(len(pending))
        j = (cdf[indices] <= u[:, None]).sum(axis=1)
        lam = rng.beta(10.0 * 10.0 ** (attempt // 10), 10.0, len(pending))
        candidate = lam[:, None] * X[indices] + (1 - lam[:, None]) * X[j]
        if np.isfinite(mu):
            prediction = estimator.predict(candidate)
            a = (lam - mu) * y[indices] + (1 - lam + mu) * y[j]
            b = (lam + mu) * y[indices] + (1 - lam - mu) * y[j]
            accept = (prediction >= np.minimum(a, b)) & (prediction <= np.maximum(a, b))
        else:
            accept = np.ones(len(pending), dtype=bool)
        if attempt == 99:
            forced = int((~accept).sum())
            accept[:] = True
        selected = pending[accept]
        out[selected] = candidate[accept]
        partners[selected] = j[accept]
        lambdas[selected] = lam[accept]
        pending = pending[~accept]
    return VicinalData(out, partners.reshape(K, n), lambdas.reshape(K, n),
                       tau, mu, score, forced)
