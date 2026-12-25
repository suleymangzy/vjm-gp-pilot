import argparse
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd
from scipy.stats import wilcoxon
from sklearn.linear_model import RidgeCV
from sklearn.metrics import r2_score

from .config import Config, DATASET_GROUPS, DATASETS, SEEDS
from .data import load_dataset
from .vjm_gp import StandardGP, VJMGP


def format_mean(values, digits=3):
    a = np.asarray(values, dtype=float)
    if len(a) == 1:
        return f"{a[0]:.{digits}f} ± N/A"
    return f"{a.mean():.{digits}f} ± {a.std(ddof=1):.{digits}f}"


def dataset_group(name):
    return next((group for group, names in DATASET_GROUPS.items() if name in names), "other")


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
            "Grup": dataset_group(dataset),
            "Veri Seti": dataset,
            "τ": format_mean(v.tau, 2),
            "Standart GP Süre (sn)": format_mean(s.t_total, 2),
            "VJM-GP Süre (sn)": format_mean(v.t_total, 2),
            "VJM-GP+Önbellek Süre (sn)": format_mean(c.t_total, 2),
            "Hızlanma (%)": format_mean(speed, 2),
            "Önbellek İsabet Oranı (%)": format_mean(c.hit_rate_pct, 2),
            "Standart GP R²": format_mean(s.test_r2),
            "VJM-GP R²": format_mean(v.test_r2),
            "VJM-GP+Cache R²": format_mean(c.test_r2),
            "RidgeCV Test R²": format_mean(
                group[group.method == "RidgeCV"].test_r2)
            if (group.method == "RidgeCV").any() else "N/A",
        })
    return pd.DataFrame(rows)


def write_results(raw, output):
    output.mkdir(parents=True, exist_ok=True)
    raw = raw.copy()
    labels = raw.dataset.map(dataset_group)
    if "dataset_group" in raw:
        valid = raw.dataset_group.isna() | raw.dataset_group.eq(labels)
        if not valid.all():
            raise ValueError("Dataset group labels do not match configuration")
    raw["dataset_group"] = labels
    table = make_table(raw)
    headers = table.columns.tolist()
    lines = ["| " + " | ".join(headers) + " |",
             "| " + " | ".join(["---"] * len(headers)) + " |"]
    lines.extend("| " + " | ".join(map(str, row)) + " |"
                 for row in table.itertuples(index=False, name=None))
    ridge = raw[raw.method == "RidgeCV"]
    if not ridge.empty:
        lines += ["", "### VJM-GP − RidgeCV: eşli Wilcoxon",
                  "", "Pozitif fark VJM-GP kazanımıdır; tek yönlü alternatif fark > 0.",
                  "Birleştirilmiş test veri seti/tohum çiftlerini havuzlar; "
                  "tohumlar bağımsız veri setleri değildir. SciPy Wilcoxon "
                  "varsayılanları kullanılır; çoklu karşılaştırma düzeltmesi yoktur.", "",
                  "| Veri seti | n | Kazanım/kayıp/beraberlik | p (tek yönlü) | p (çift yönlü) |",
                  "| --- | ---: | ---: | ---: | ---: |"]
        differences = []
        for dataset, group in raw.groupby("dataset", sort=False):
            v = group[group.method == "VJM-GP"].set_index("seed").test_r2.sort_index()
            r = group[group.method == "RidgeCV"].set_index("seed").test_r2.sort_index()
            if not v.index.equals(r.index):
                raise ValueError(f"{dataset}: incomplete or misaligned RidgeCV runs")
            diff = (v - r).to_numpy()
            differences.extend(diff)
            lines.append(wilcoxon_line(dataset, diff))
        for label, group in grouped_runs(raw):
            if label == "Birleştirilmiş":
                continue
            v, r = paired_methods(group, "VJM-GP", "RidgeCV")
            lines.append(wilcoxon_line(label, (v.test_r2 - r.test_r2).to_numpy()))
        lines.append(wilcoxon_line("Birleştirilmiş", np.asarray(differences)))
        lines += group_summary_lines(raw)
    raw.to_csv(output / "pilot_raw.csv", index=False)
    table.to_csv(output / "pilot_summary.csv", index=False)
    (output / "pilot_table.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (output / "pilot_table.tex").write_text(
        table.to_latex(index=False, escape=True), encoding="utf-8")


def grouped_runs(raw):
    labels = raw.dataset.map(dataset_group)
    for label in dict.fromkeys(labels):
        yield label, raw[labels == label]
    yield "Birleştirilmiş", raw


def paired_methods(raw, left, right):
    keys = ["dataset", "seed"]
    a = raw[raw.method == left].set_index(keys).sort_index()
    b = raw[raw.method == right].set_index(keys).sort_index()
    if a.index.has_duplicates or b.index.has_duplicates or not a.index.equals(b.index) or a.empty:
        raise ValueError(f"Incomplete or misaligned paired runs: {left}, {right}")
    return a, b


def group_summary_lines(raw):
    lines = ["", "### Grup özetleri",
             "", "Değerler veri seti/tohum çiftleri üzerinden ortalama ± örnek "
             "standart sapmasıdır; havuzlanmış tohumlar bağımsız veri setleri değildir.",
             "Hızlanma oranı eşli önbelleksiz/önbellekli süre oranıdır.", "",
             "| Grup | Veri seti | n | RidgeCV test R² | StandardGP test R² | "
             "VJM-GP test R² | Cache test R² | τ dağılımı | Hızlanma oranı | Hızlanma (%) |",
             "| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: |"]
    comparisons = []
    for label, group in grouped_runs(raw):
        v, r = paired_methods(group, "VJM-GP", "RidgeCV")
        _, s = paired_methods(group, "VJM-GP", "StandardGP")
        _, c = paired_methods(group, "VJM-GP", "VJM-GP+Cache")
        tau_counts = v.tau.value_counts().sort_index()
        tau = ", ".join(f"{key:g}:{count}" for key, count in tau_counts.items())
        ratio = v.t_total / c.t_total
        speed = 100 * (v.t_total - c.t_total) / v.t_total
        lines.append(f"| {label} | {group.dataset.nunique()} | {len(v)} | "
                     f"{format_mean(r.test_r2)} | {format_mean(s.test_r2)} | "
                     f"{format_mean(v.test_r2)} | {format_mean(c.test_r2)} | {tau} | "
                     f"{format_mean(ratio, 2)} | {format_mean(speed, 2)} |")
        comparisons.extend([
            (f"{label}: VJM-GP − RidgeCV R²", (v.test_r2 - r.test_r2).to_numpy()),
            (f"{label}: VJM-GP − StandardGP R²", (v.test_r2 - s.test_r2).to_numpy()),
            (f"{label}: VJM-GP − Cache süre", (v.t_total - c.t_total).to_numpy()),
        ])
    lines += ["", "### Gruplara göre eşli Wilcoxon",
              "", "Pozitif süre farkı önbelleğin daha hızlı olduğunu gösterir; "
              "tek yönlü alternatif fark > 0.", "",
              "| Karşılaştırma | n | Kazanım/kayıp/beraberlik | p (tek yönlü) | p (çift yönlü) |",
              "| --- | ---: | ---: | ---: | ---: |"]
    lines.extend(wilcoxon_line(label, diff) for label, diff in comparisons)
    return lines


def wilcoxon_line(label, diff):
    if not np.isfinite(diff).all() or len(diff) == 0:
        raise ValueError(f"{label}: invalid paired differences")
    if np.all(diff == 0):
        greater = two_sided = 1.0
    else:
        greater = wilcoxon(diff, alternative="greater").pvalue
        two_sided = wilcoxon(diff, alternative="two-sided").pvalue
    return (f"| {label} | {len(diff)} | "
            f"{np.sum(diff > 0)}/{np.sum(diff < 0)}/{np.sum(diff == 0)} | "
            f"{greater:.6g} | {two_sided:.6g} |")


def fit_ridge(data):
    start = perf_counter()
    model = RidgeCV(alphas=np.logspace(-3, 4, 30))
    model.fit(data.X_train, data.y_train)
    train_prediction = data.test_predictions(model.predict(data.X_train))
    test_prediction = data.test_predictions(model.predict(data.X_test))
    elapsed = perf_counter() - start
    return dict(test_r2=r2_score(data.y_test, test_prediction),
                train_r2=r2_score(data.y_train_raw, train_prediction),
                selected_alpha=float(model.alpha_), t_total=elapsed)


def add_ridge_results(raw, datasets, seeds):
    keys = ["dataset", "seed", "method"]
    if raw.duplicated(keys).any():
        raise ValueError("Duplicate existing runs")
    requested = {(name, seed) for name in datasets for seed in seeds}
    for label in ("StandardGP", "VJM-GP", "VJM-GP+Cache"):
        available = set(raw.loc[raw.method == label, ["dataset", "seed"]]
                        .itertuples(index=False, name=None))
        if not requested.issubset(available):
            raise ValueError(f"{label}: missing GP runs for requested RidgeCV pairs")
    existing = set(raw.loc[raw.method == "RidgeCV", ["dataset", "seed"]]
                   .itertuples(index=False, name=None))
    if requested & existing:
        raise ValueError("RidgeCV rows already exist")
    rows = []
    for name in datasets:
        for seed in seeds:
            print(f"{name}, seed={seed}, RidgeCV", flush=True)
            data = load_dataset(name, seed)
            rows.append(dict(dataset=name, seed=seed, method="RidgeCV",
                             **fit_ridge(data)))
    new = pd.DataFrame(rows)
    return pd.concat([raw, new], ignore_index=True)


def run(datasets, seeds, generations, output, resume=False, overwrite=False):
    config = Config(n_generations=generations)
    rows = []
    completed = set()
    existing = Path(output) / "pilot_raw.csv"
    if resume and overwrite:
        raise ValueError("resume and overwrite cannot be combined")
    if existing.exists() and not resume and not overwrite:
        raise FileExistsError(f"{existing} exists; choose another output, resume, or explicitly overwrite")
    if resume:
        saved = pd.read_csv(existing, float_precision="round_trip")
        if saved.duplicated(["dataset", "seed", "method"]).any():
            raise ValueError("Duplicate saved runs")
        if (not set(saved.dataset).issubset(datasets)
                or not set(saved.seed).issubset(seeds)
                or not (saved.generations == generations).all()
                or not (saved.pop_size == config.pop_size).all()):
            raise ValueError("Saved runs do not match requested experiment")
        methods = {"RidgeCV", "StandardGP", "VJM-GP", "VJM-GP+Cache"}
        for key, group in saved.groupby(["dataset", "seed"], sort=False):
            if set(group.method) != methods:
                raise ValueError(f"{key}: incomplete saved runs")
            completed.add(key)
        rows = saved.to_dict("records")
    for name in datasets:
        for seed in seeds:
            if (name, seed) in completed:
                print(f"{name}, seed={seed}, already complete", flush=True)
                continue
            data = load_dataset(name, seed)
            print(f"{name}, seed={seed}, RidgeCV", flush=True)
            rows.append(dict(dataset=name, seed=seed, method="RidgeCV",
                             generations=generations, pop_size=config.pop_size,
                             **fit_ridge(data)))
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
                                 len(model.best.trees), model.cache.total_tree_evals)
                elif label == "VJM-GP+Cache":
                    if (not np.array_equal(reference[0], prediction)
                            or reference[1:] != (model.best.o1, model.best.o2,
                                                 len(model.best.trees),
                                                 model.cache.total_tree_evals)):
                        raise RuntimeError(f"{name}, seed={seed}: cache changed the result")
            write_results(pd.DataFrame(rows), Path(output))


def main():
    parser = argparse.ArgumentParser(description="Run the VJM-GP pilot experiment")
    parser.add_argument("--datasets", nargs="+", default=DATASETS)
    parser.add_argument("--seeds", nargs="+", type=int, default=SEEDS)
    parser.add_argument("--generations", type=int, default=100)
    parser.add_argument("--output", default="results_new")
    parser.add_argument("--ridge-input", help="Existing pilot CSV to augment with RidgeCV only")
    parser.add_argument("--resume", action="store_true", help="Resume complete saved dataset/seed runs")
    parser.add_argument("--overwrite", action="store_true", help="Explicitly replace existing output")
    args = parser.parse_args()
    if args.ridge_input:
        if args.resume:
            parser.error("--resume cannot be used with --ridge-input")
        if (Path(args.output) / "pilot_raw.csv").exists() and not args.overwrite:
            raise FileExistsError("Output already exists; choose another directory or use --overwrite")
        raw = pd.read_csv(args.ridge_input, float_precision="round_trip")
        write_results(add_ridge_results(raw, args.datasets, args.seeds), Path(args.output))
    else:
        run(args.datasets, args.seeds, args.generations, args.output,
            resume=args.resume, overwrite=args.overwrite)


if __name__ == "__main__":
    main()
