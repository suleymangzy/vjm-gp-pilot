"""Reproduce the original StandardGP and cached VJM-GP deterministic results."""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import r2_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from vjm_pilot.config import Config, ORIGINAL_4, SEEDS
from vjm_pilot.data import load_dataset
from vjm_pilot.vjm_gp import StandardGP, VJMGP

METHODS = ("StandardGP", "VJM-GP+Cache")
COLUMNS = ("test_r2", "o1", "o2", "n_trees", "total_tree_evals",
           "tau", "mu", "cv_r2", "forced_acceptances",
           "cache_hits", "cache_misses", "unique_trees")
KEYS = ["dataset", "seed", "method"]


def verify_row(row, baseline):
    key = (row["dataset"], row["seed"], row["method"])
    expected = baseline.loc[key]
    for column in COLUMNS:
        actual, old = row[column], expected[column]
        if not (actual == old or (pd.isna(actual) and pd.isna(old))):
            raise RuntimeError(f"{key}: {column} differs: {actual!r} != {old!r}")


def reproduce(name, seed, method):
    data = load_dataset(name, seed)
    if method == "StandardGP":
        model = StandardGP(Config(), seed)
    else:
        model = VJMGP(Config(), seed, use_cache=True)
    model.fit(data.X_train, data.y_train, cv_X=data.X_train_raw, cv_y=data.y_train_raw)
    vic = model.vicinal
    return dict(dataset=name, seed=seed, method=method,
                test_r2=r2_score(data.y_test, data.test_predictions(model.predict(data.X_test))),
                o1=model.best.o1, o2=model.best.o2 if vic else np.nan,
                n_trees=len(model.best.trees), total_tree_evals=model.cache.total_tree_evals,
                tau=vic.tau if vic else np.nan, mu=vic.mu if vic else np.nan,
                cv_r2=vic.cv_r2 if vic else np.nan,
                forced_acceptances=vic.forced_acceptances if vic else 0,
                cache_hits=model.cache.cache_hits, cache_misses=model.cache.cache_misses,
                unique_trees=model.cache.unique_trees)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--datasets", nargs="+", default=ORIGINAL_4)
    parser.add_argument("--seeds", nargs="+", type=int, default=SEEDS)
    parser.add_argument("--output", type=Path, default=ROOT / "results" / "original_gp_reproduced.csv")
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    baseline = pd.read_csv(ROOT / "results" / "pilot_original_gp.csv",
                           float_precision="round_trip").set_index(KEYS)
    if baseline.index.has_duplicates:
        raise ValueError("Duplicate original baseline keys")
    rows = []
    if args.resume:
        saved = pd.read_csv(args.output, float_precision="round_trip")
        if saved.duplicated(KEYS).any():
            raise ValueError("Duplicate saved regression runs")
        rows = saved.to_dict("records")
        for row in rows:
            verify_row(row, baseline)
    elif args.output.exists():
        raise FileExistsError(f"{args.output} already exists; use --resume")
    complete = {(r["dataset"], r["seed"], r["method"]) for r in rows}
    for name in args.datasets:
        for seed in args.seeds:
            for method in METHODS:
                if (name, seed, method) in complete:
                    continue
                print(f"{name}, seed={seed}, {method}", flush=True)
                row = reproduce(name, seed, method)
                verify_row(row, baseline)
                rows.append(row)
                args.output.parent.mkdir(parents=True, exist_ok=True)
                pd.DataFrame(rows).to_csv(args.output, index=False)
                print("  exact match", flush=True)
    print(f"{len(rows)} deterministic regression runs matched.", flush=True)


if __name__ == "__main__":
    main()
