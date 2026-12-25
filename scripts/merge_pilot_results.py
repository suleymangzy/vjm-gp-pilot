"""Merge completed pilot groups after checking baseline and paired equivalence."""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from vjm_pilot.config import NONLINEAR_4, ORIGINAL_4, SEEDS
from vjm_pilot.run_pilot import dataset_group, write_results

KEYS = ["dataset", "seed", "method"]
METHODS = ("RidgeCV", "StandardGP", "VJM-GP", "VJM-GP+Cache")


def verify_complete(frame, datasets):
    expected = pd.MultiIndex.from_product([datasets, SEEDS, METHODS], names=KEYS)
    if frame.duplicated(KEYS).any() or set(map(tuple, frame[KEYS].to_numpy())) != set(expected):
        raise ValueError(f"Incomplete or duplicated runs for {datasets}")


def verify_cache(frame):
    keys = ["dataset", "seed"]
    cols = ["test_r2", "o1", "o2", "total_tree_evals"]
    plain = frame[frame.method == "VJM-GP"].set_index(keys)[cols].sort_index()
    cached = frame[frame.method == "VJM-GP+Cache"].set_index(keys)[cols].sort_index()
    pd.testing.assert_frame_equal(plain, cached, check_exact=True)


def verify_baseline(original, baseline):
    gp = original[original.method != "RidgeCV"].set_index(KEYS).sort_index()
    expected = baseline.set_index(KEYS).sort_index()
    pd.testing.assert_frame_equal(gp[expected.columns], expected,
                                  check_dtype=False, check_exact=True)


def main():
    results = ROOT / "results"
    current = pd.read_csv(results / "pilot_raw.csv", float_precision="round_trip")
    original = current[current.dataset.isin(ORIGINAL_4)].copy()
    extra = current[~current.dataset.isin(ORIGINAL_4)]
    new = pd.read_csv(results / "nonlinear_runs" / "pilot_raw.csv",
                      float_precision="round_trip")
    baseline = pd.read_csv(results / "pilot_original_gp.csv", float_precision="round_trip")
    selected = pd.read_csv(results / "dataset_screening_extended.csv")
    if set(selected.loc[selected.selected, "dataset"]) != set(NONLINEAR_4):
        raise ValueError("Configured datasets do not match exploratory selection")
    verify_complete(original, ORIGINAL_4)
    verify_complete(new, NONLINEAR_4)
    verify_baseline(original, baseline)
    verify_cache(pd.concat([original, new], ignore_index=True))
    if not ((new.generations == 100) & (new.pop_size == 200)).all():
        raise ValueError("New runs do not use the full pilot configuration")
    if not extra.empty:
        old_extra = extra.set_index(KEYS).sort_index()
        new_extra = new.set_index(KEYS).sort_index()
        pd.testing.assert_frame_equal(old_extra[new_extra.columns], new_extra,
                                      check_dtype=False, check_exact=True)
    combined = pd.concat([original, new], ignore_index=True)
    combined["dataset_group"] = combined.dataset.map(dataset_group)
    write_results(combined, results)
    print(f"Preserved {len(baseline)} original GP rows; merged {len(new)} new rows.")
    print("Both groups have complete paired runs and exact VJM/cache results.")


if __name__ == "__main__":
    main()
