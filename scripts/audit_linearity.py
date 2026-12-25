"""Reproduce selected VJM-GP models and audit their unclipped predictions."""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.metrics import r2_score
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from vjm_pilot.config import Config, ORIGINAL_4, SEEDS
from vjm_pilot.data import load_dataset
from vjm_pilot.tree import Node
from vjm_pilot.vjm_gp import VJMGP


def describe(node):
    children = [describe(child) for child in node.children]
    operators = {node.op} if node.children else set()
    degeneracies = []
    for child in children:
        operators.update(child[1])
        degeneracies.extend(child[2])
    kinds = [child[0] for child in children]
    if node.op == "const":
        kind = "constant"
    elif node.op == "x":
        kind = "affine"
    elif all(k == "constant" for k in kinds):
        kind = "constant"
        degeneracies.append(f"{node.op}: all arguments constant")
    elif node.op == "mul" and any(
            kind == "constant" and child.evaluate(np.zeros((1, 1)))[0] == 0
            for kind, child in zip(kinds, node.children)):
        kind = "constant"
        degeneracies.append("mul: zero constant factor")
    elif node.op in ("add", "sub", "neg") and all(k != "nonlinear" for k in kinds):
        kind = "affine"
    elif node.op == "mul" and "constant" in kinds:
        kind = "nonlinear" if "nonlinear" in kinds else "affine"
        degeneracies.append("mul: constant factor")
    elif node.op == "aq" and kinds[1] == "constant":
        kind = kinds[0]
        degeneracies.append("aq: constant denominator argument")
    elif (node.op in ("min", "max")
          and node.children[0].canonical_key() == node.children[1].canonical_key()):
        kind = kinds[0]
        degeneracies.append(f"{node.op}: identical arguments")
    else:
        kind = "nonlinear"
    return kind, operators, degeneracies


def node_json(node):
    return {"op": node.op, "value": node.value,
            "children": [node_json(child) for child in node.children]}


def node_from_json(value):
    return Node(value["op"], tuple(node_from_json(child) for child in value["children"]),
                value["value"])


def audit(name, seed, baseline):
    data = load_dataset(name, seed)
    model = VJMGP(Config(), seed, False).fit(
        data.X_train, data.y_train, cv_X=data.X_train_raw, cv_y=data.y_train_raw)
    test_prediction = data.test_predictions(model.predict(data.X_test))
    expected = baseline[(baseline.dataset == name) & (baseline.seed == seed)
                        & (baseline.method == "VJM-GP")]
    if len(expected) != 1:
        raise ValueError(f"{name}/{seed}: expected exactly one baseline row")
    expected = expected.iloc[0]
    observed = {"test_r2": r2_score(data.y_test, test_prediction),
                "o1": model.best.o1, "o2": model.best.o2,
                "tau": model.tau, "n_trees": len(model.best.trees),
                "total_tree_evals": model.cache.total_tree_evals}
    for key, value in observed.items():
        if value != expected[key]:
            raise RuntimeError(f"{name}/{seed}: baseline mismatch {key}: "
                               f"{value!r} != {expected[key]!r}")

    xs = StandardScaler().fit(data.X_train_raw)
    X_test_raw = xs.inverse_transform(data.X_test)
    train_pred = data.y_scaler.inverse_transform(
        model.predict(data.X_train).reshape(-1, 1)).ravel()
    test_pred = data.y_scaler.inverse_transform(
        model.predict(data.X_test).reshape(-1, 1)).ravel()
    linear = LinearRegression().fit(data.X_train_raw, train_pred)
    train_approx = linear.predict(data.X_train_raw)
    test_approx = linear.predict(X_test_raw)
    train_r2 = r2_score(train_pred, train_approx, force_finite=False)
    test_r2 = r2_score(test_pred, test_approx, force_finite=False)
    combined_r2 = r2_score(np.r_[train_pred, test_pred],
                           np.r_[train_approx, test_approx], force_finite=False)
    residual = float(np.max(np.abs(np.r_[train_pred - train_approx,
                                         test_pred - test_approx])))
    trees = []
    for tree, weight in zip(model.best.trees, model.best.fit.weights):
        kind, operators, degeneracies = describe(tree)
        trees.append({"expression": tree.canonical_key(), "tree": node_json(tree),
                      "ridge_weight": float(weight), "structural_kind": kind,
                      "operators": sorted(operators), "degeneracies": degeneracies})
    def finite_or_none(value):
        return float(value) if np.isfinite(value) else None

    worst_r2 = min(train_r2, test_r2) if np.isfinite(train_r2) and np.isfinite(test_r2) else np.nan
    return dict(dataset=name, seed=seed, **observed,
                intercept=float(model.best.fit.intercept), trees=trees,
                train_r2_linear_approx=finite_or_none(train_r2),
                test_r2_linear_approx=finite_or_none(test_r2),
                combined_r2_linear_approx=finite_or_none(combined_r2),
                r2_linear_approx=finite_or_none(worst_r2), max_abs_residual=residual,
                effectively_linear=bool(np.isfinite(worst_r2) and worst_r2 >= 0.9999))


def write_report(records, output):
    rows = []
    for record in records:
        row = {key: value for key, value in record.items()
               if key not in ("trees", "intercept")}
        row["tree_expressions"] = json.dumps(
            [tree["expression"] for tree in record["trees"]], ensure_ascii=False)
        row["ridge_weights"] = json.dumps([tree["ridge_weight"] for tree in record["trees"]])
        row["intercept"] = record["intercept"]
        row["structural_analysis"] = json.dumps([
            {key: tree[key] for key in ("operators", "structural_kind", "degeneracies")}
            for tree in record["trees"]], ensure_ascii=False)
        rows.append(row)
    frame = pd.DataFrame(rows)
    frame.to_csv(output / "linearity_audit.csv", index=False)
    tau10 = frame[frame.tau == 10]
    small = tau10[tau10.o2 < 1e-12]
    lines = ["# VJM-GP doğrusallık denetimi", "",
             f"İncelenen koşu: {len(frame)}; τ=10: {len(tau10)}; "
             f"τ=10 ve O2<1e-12: {len(small)}; bunlardan eğitim ve testte "
             f"R²≥0.9999: {int(small.effectively_linear.sum())}.", "",
             "OLS, ham eğitim özelliklerinden kırpılmamış VJM-GP tahminlerine "
             "uydurulur; eğitim ve test R² değerlerinin ikisi de eşik üzerinde "
             "olmalıdır. CSV'deki r2_linear_approx bu iki R²'nin küçüğüdür; "
             "birleştirilmiş R² ayrı sütundadır. R² tanımsızsa model doğrusal olarak işaretlenmez. "
             "Kalıntılar orijinal hedef ölçeğindedir.", "",
             "Ağaçlar standartlaştırılmış girişlerde, Ridge katsayıları ve "
             "kesişim standartlaştırılmış hedef ölçeğindedir. Yapısal sınıflama "
             "korunumlu bir sözdizimsel denetimdir; ara işlemlerdeki sayısal "
             "güvenlik kırpmaları küresel doğrusallığı engelleyebilir. "
             "Ayrıntılar CSV ve selected_models JSON dosyalarındadır.", "",
             "| Veri seti | Seed | τ | O2 | Eğitim R² | Test R² | Maks. kalıntı | Etkin doğrusal |",
             "| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |"]
    def fmt(value):
        return "N/A" if value is None or pd.isna(value) else f"{value:.6g}"

    for row in frame.itertuples():
        lines.append(f"| {row.dataset} | {row.seed} | {row.tau:g} | {row.o2:.4g} | "
                     f"{fmt(row.train_r2_linear_approx)} | {fmt(row.test_r2_linear_approx)} | "
                     f"{row.max_abs_residual:.6g} | {row.effectively_linear} |")
    (output / "linearity_audit.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--datasets", nargs="+", default=ORIGINAL_4)
    parser.add_argument("--seeds", nargs="+", type=int, default=SEEDS)
    parser.add_argument("--baseline", type=Path, default=ROOT / "results" / "pilot_raw.csv")
    parser.add_argument("--output", type=Path, default=ROOT / "results" / "selected_models")
    parser.add_argument("--report-only", action="store_true",
                        help="Rebuild the report from previously exported models")
    args = parser.parse_args()
    baseline = pd.read_csv(args.baseline, float_precision="round_trip")
    args.output.mkdir(parents=True, exist_ok=True)
    records = []
    for name in args.datasets:
        for seed in args.seeds:
            print(f"{name}, seed={seed}", flush=True)
            path = args.output / f"{name}_{seed}.json"
            if args.report_only:
                result = json.loads(path.read_text(encoding="utf-8"))
                if "combined_r2_linear_approx" not in result:
                    result["combined_r2_linear_approx"] = result["r2_linear_approx"]
                train_r2 = result["train_r2_linear_approx"]
                test_r2 = result["test_r2_linear_approx"]
                result["r2_linear_approx"] = (min(train_r2, test_r2)
                                                if train_r2 is not None and test_r2 is not None
                                                else None)
                result["effectively_linear"] = (result["r2_linear_approx"] is not None
                                                 and result["r2_linear_approx"] >= 0.9999)
                for tree in result["trees"]:
                    kind, operators, degeneracies = describe(node_from_json(tree["tree"]))
                    tree.update(structural_kind=kind, operators=sorted(operators),
                                degeneracies=degeneracies)
            else:
                result = audit(name, seed, baseline)
            records.append(result)
            path.write_text(
                json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
            print(f"  tau={result['tau']}, o2={result['o2']:.6g}, "
                  f"train/test linear R2={result['train_r2_linear_approx']}/"
                  f"{result['test_r2_linear_approx']}", flush=True)
    write_report(records, args.output.parent)


if __name__ == "__main__":
    main()
