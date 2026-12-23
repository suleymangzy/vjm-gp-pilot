from dataclasses import dataclass

import numpy as np
from pmlb import fetch_data
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler


@dataclass
class Dataset:
    X_train: np.ndarray
    X_test: np.ndarray
    y_train: np.ndarray
    y_test: np.ndarray
    y_scaler: StandardScaler
    y_min: float
    y_max: float
    X_train_raw: np.ndarray
    y_train_raw: np.ndarray

    def test_predictions(self, standardized_predictions):
        predictions = self.y_scaler.inverse_transform(
            np.asarray(standardized_predictions).reshape(-1, 1)).ravel()
        return np.clip(predictions, self.y_min, self.y_max)


def load_dataset(name, seed):
    X, y = fetch_data(name, return_X_y=True)
    X = np.asarray(X, dtype=float)
    y = np.asarray(y, dtype=float)
    if not np.isfinite(X).all() or not np.isfinite(y).all():
        raise ValueError(f"{name}: data contains nonfinite values")
    n_train = 100 if len(y) - 100 >= 100 else len(y) // 2
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, train_size=n_train, random_state=seed)
    xs = StandardScaler().fit(X_train)
    ys = StandardScaler().fit(y_train.reshape(-1, 1))
    return Dataset(xs.transform(X_train), xs.transform(X_test),
                   ys.transform(y_train.reshape(-1, 1)).ravel(), y_test, ys,
                   float(y_train.min()), float(y_train.max()), X_train, y_train)
