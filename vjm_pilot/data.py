from dataclasses import dataclass

import numpy as np
import pandas as pd
from pmlb import fetch_data
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

PMLB_REVISION = "7c1f4bdc00136dc2e55c87fa6b8ba6e8af6d1a68"
EXTENDED_PMLB_DATASETS = (
    "auto_insurance_losses", "auto_insurance_price",
    "first_principles_absorption", "first_principles_bode",
    "first_principles_hubble", "first_principles_ideal_gas",
    "first_principles_kepler", "first_principles_leavitt",
    "first_principles_newton", "first_principles_planck",
    "first_principles_rydberg", "first_principles_schechter",
    "first_principles_supernovae_zg", "first_principles_supernovae_zr",
    "first_principles_tully_fisher", "nikuradse_1", "nikuradse_2", "solar_flare",
)


def fetch_pmlb_data(name):
    if name not in EXTENDED_PMLB_DATASETS:
        return fetch_data(name, return_X_y=True)
    url = (f"https://media.githubusercontent.com/media/EpistasisLab/pmlb/{PMLB_REVISION}/"
           f"datasets/{name}/{name}.tsv.gz")
    frame = pd.read_csv(url, sep="\t", compression="gzip").dropna()
    return frame.drop("target", axis=1).to_numpy(), frame["target"].to_numpy()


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
    X, y = fetch_pmlb_data(name)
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
