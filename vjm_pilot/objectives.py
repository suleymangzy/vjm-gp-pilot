from dataclasses import dataclass

import numpy as np


@dataclass
class RidgeFit:
    weights: np.ndarray
    intercept: float
    errors: np.ndarray

    def predict(self, features):
        return features @ self.weights + self.intercept


def ridge_loocv(features, y, alpha):
    if alpha <= 0:
        raise ValueError("ridge alpha must be positive")
    mean = features.mean(axis=0)
    target_mean = float(y.mean())
    centered = features - mean
    u, s, vt = np.linalg.svd(centered, full_matrices=False)
    weights = vt.T @ ((s / (s * s + alpha)) * (u.T @ (y - target_mean)))
    intercept = target_mean - mean @ weights
    fitted = features @ weights + intercept
    leverage = 1.0 / len(y) + (u * u) @ (s * s / (s * s + alpha))
    errors = ((y - fitted) / np.maximum(1.0 - leverage, 1e-8)) ** 2
    return RidgeFit(weights, float(intercept), errors)


def jensen_gap(fit, phi, phi_vic, partners, lambdas):
    n = len(phi)
    pred = fit.predict(phi)
    pred_vic = fit.predict(phi_vic).reshape(partners.shape)
    mix = lambdas * pred[None, :] + (1 - lambdas) * pred[partners]
    return float(np.mean(np.max((pred_vic - mix) ** 2, axis=0)))


def lexicase(errors, rng, epsilon=None):
    if epsilon is None:
        median = np.median(errors, axis=0)
        epsilon = np.median(np.abs(errors - median), axis=0)
    candidates = np.arange(errors.shape[0])
    for case in rng.permutation(errors.shape[1]):
        values = errors[candidates, case]
        candidates = candidates[values <= values.min() + epsilon[case]]
        if len(candidates) == 1:
            break
    return int(rng.choice(candidates))


def nondominated_fronts(values):
    values = np.asarray(values)
    dominates = (values[:, None, :] <= values[None, :, :]).all(axis=2)
    dominates &= (values[:, None, :] < values[None, :, :]).any(axis=2)
    count = dominates.sum(axis=0)
    fronts = []
    current = np.flatnonzero(count == 0)
    while len(current):
        fronts.append(current)
        count[current] = -1
        count -= dominates[current].sum(axis=0)
        current = np.flatnonzero(count == 0)
    return fronts


def crowding(values, front):
    distances = np.zeros(len(front))
    if len(front) <= 2:
        distances[:] = np.inf
        return distances
    for axis in range(values.shape[1]):
        order = np.argsort(values[front, axis], kind="stable")
        sorted_values = values[front[order], axis]
        span = sorted_values[-1] - sorted_values[0]
        if span == 0:
            continue
        distances[order[0]] = distances[order[-1]] = np.inf
        distances[order[1:-1]] += (sorted_values[2:] - sorted_values[:-2]) / span
    return distances


def nsga2(values, size):
    values = np.asarray(values)
    result = []
    for front in nondominated_fronts(values):
        if len(result) + len(front) <= size:
            result.extend(front.tolist())
        else:
            order = np.argsort(-crowding(values, front), kind="stable")
            result.extend(front[order[:size - len(result)]].tolist())
            break
    return result
