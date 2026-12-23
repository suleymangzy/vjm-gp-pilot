import argparse
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd
from sklearn.metrics import r2_score

from .config import Config, DATASETS, SEEDS
from .data import load_dataset
from .vjm_gp import StandardGP, VJMGP


def format_mean(values, digits=3):
    a = np.asarray(values, dtype=float)
    if len(a) == 1:
        return f"{a[0]:.{digits}f} ± N/A"
    return f"{a.mean():.{digits}f} ± {a.std(ddof=1):.{digits}f}"


def make_table(raw):
    rows = []
    for dataset, group in raw.groupby("dataset", sort=False):
        s = group[group.method == "StandardGP"].set_index("seed")
        v = group[group.method == "VJM-GP"].set_index("seed")
        c = group[group.method == "VJM-GP+Cache"].set_index("seed")
        if not s.index.equals(v.index) or not v.index.equals(c.index):
            raise ValueError(f"{dataset}: incomplete or misaligned paired runs")
        speed = 100 * (v.t_total - c.t_total) / v.t_total
        rows.append({
            "Veri Seti": dataset,
            "τ": format_mean(v.tau, 2),
            "Standart GP Süre (sn)": format_mean(s.t_total, 2),
            "VJM-GP Süre (sn)": format_mean(v.t_total, 2),
            "VJM-GP+Önbellek Süre (sn)": format_mean(c.t_total, 2),
            "Hızlanma (%)": format_mean(speed, 2),
            "Önbellek İsabet Oranı (%)": format_mean(c.hit_rate_pct, 2),
            "Standart GP R²": format_mean(s.test_r2),
            "VJM-GP R²": format_mean(v.test_r2),
        })
    return pd.DataFrame(rows)


def write_results(raw, output):
    output.mkdir(parents=True, exist_ok=True)
    raw.to_csv(output / "pilot_raw.csv", index=False)
    table = make_table(raw)
    table.to_csv(output / "pilot_summary.csv", index=False)
    headers = table.columns.tolist()
    lines = ["| " + " | ".join(headers) + " |",
             "| " + " | ".join(["---"] * len(headers)) + " |"]
    lines.extend("| " + " | ".join(map(str, row)) + " |"
                 for row in table.itertuples(index=False, name=None))
    (output / "pilot_table.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (output / "pilot_table.tex").write_text(
        table.to_latex(index=False, escape=True), encoding="utf-8")


def run(datasets, seeds, generations, output):
    config = Config(n_generations=generations)
    rows = []
    for name in datasets:
        for seed in seeds:
            data = load_dataset(name, seed)
            models = [("StandardGP", StandardGP(config, seed)),
                      ("VJM-GP", VJMGP(config, seed, False)),
                      ("VJM-GP+Cache", VJMGP(config, seed, True))]
            for label, model in models:
                print(f"{name}, seed={seed}, {label}", flush=True)
                start = perf_counter()
                model.fit(data.X_train, data.y_train,
                          cv_X=data.X_train_raw, cv_y=data.y_train_raw)
                prediction = data.test_predictions(model.predict(data.X_test))
                elapsed = perf_counter() - start
                vicinal = model.vicinal
                rows.append(dict(
                    dataset=name, seed=seed, method=label, generations=generations,
                    pop_size=config.pop_size, tau=vicinal.tau if vicinal else np.nan,
                    mu=vicinal.mu if vicinal else np.nan,
                    cv_r2=vicinal.cv_r2 if vicinal else np.nan,
                    forced_acceptances=vicinal.forced_acceptances if vicinal else 0,
                    t_total=elapsed, t_fit=model.t_total, t_eval_X=model.cache.t_eval_X,
                    t_eval_Xvic=model.cache.t_eval_Xvic, t_ridge=model.t_ridge,
                    test_r2=r2_score(data.y_test, prediction), o1=model.best.o1,
                    o2=model.best.o2 if vicinal else np.nan,
                    n_trees=len(model.best.trees),
                    total_tree_evals=model.cache.total_tree_evals,
                    cache_hits=model.cache.cache_hits, cache_misses=model.cache.cache_misses,
                    hit_rate_pct=model.cache.hit_rate_pct, unique_trees=model.cache.unique_trees))
                if label == "VJM-GP":
                    reference = (prediction.copy(), model.best.o1, model.best.o2,
                                 len(model.best.trees))
                elif label == "VJM-GP+Cache":
                    if (not np.array_equal(reference[0], prediction)
                            or reference[1:] != (model.best.o1, model.best.o2,
                                                 len(model.best.trees))):
                        raise RuntimeError(f"{name}, seed={seed}: cache changed the result")
            write_results(pd.DataFrame(rows), Path(output))


def main():
    parser = argparse.ArgumentParser(description="Run the VJM-GP pilot experiment")
    parser.add_argument("--datasets", nargs="+", default=DATASETS)
    parser.add_argument("--seeds", nargs="+", type=int, default=SEEDS)
    parser.add_argument("--generations", type=int, default=100)
    parser.add_argument("--output", default="results")
    args = parser.parse_args()
    run(args.datasets, args.seeds, args.generations, args.output)


if __name__ == "__main__":
    main()
