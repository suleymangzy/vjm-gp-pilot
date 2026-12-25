"""Screen the preregistered candidates without loading any GP results."""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import urlopen

import numpy as np
import pandas as pd
import requests
from pmlb import dataset_names, fetch_data
from pmlb.pmlb import GITHUB_URL, suffix
from sklearn.compose import TransformedTargetRegressor
from sklearn.ensemble import ExtraTreesRegressor
from sklearn.linear_model import RidgeCV
from sklearn.model_selection import KFold, cross_val_score, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = ROOT / "docs" / "dataset_selection_protocol.md"
OUTPUT = ROOT / "results" / "dataset_screening.csv"
METADATA = ROOT / "results" / "dataset_screening_metadata.json"
SEEDS = range(100, 105)


def candidates(protocol):
    match = re.search(r"<!-- CANDIDATES START -->\s*```text\s*(.*?)\s*```"
                      r"\s*<!-- CANDIDATES END -->", protocol, re.S)
    if not match:
        raise ValueError("Missing candidate block")
    names = match.group(1).splitlines()
    if len(names) != 53 or len(set(names)) != len(names):
        raise ValueError("Candidate block must contain 53 distinct PMLB names")
    return names


def family(name):
    suffix = name.split("_", 1)[1]
    for prefix in ("BNG_", "analcatdata_", "sleuth_", "visualizing_"):
        if suffix.startswith(prefix):
            return prefix[:-1].lower()
    if suffix in ("cpu", "cpu_act", "cpu_small", "machine_cpu"):
        return "cpu"
    if suffix in ("house_8L", "houses"):
        return "house"
    if suffix in ("auto_price", "autoPrice"):
        return "auto_price"
    if suffix == "pwLinear":
        return "bng"
    return name


def source_metadata(name):
    identifier = name.split("_", 1)[0]
    with urlopen(f"https://www.openml.org/api/v1/json/data/{identifier}", timeout=45) as response:
        data = json.load(response)["data_set_description"]
    tags = data.get("tag", [])
    tags = [tags] if isinstance(tags, str) else tags
    description = data.get("description", "")
    if not isinstance(tags, list) or not isinstance(description, (str, list)):
        raise ValueError(f"{name}: malformed source metadata")
    if isinstance(description, list):
        if description:
            raise ValueError(f"{name}: unexpected description format")
        description = ""
    if not description and not tags:
        raise ValueError(f"{name}: missing source metadata")
    tag_set = {str(tag).strip().lower() for tag in tags}
    text = " ".join(description.lower().split())
    synthetic = (bool(tag_set & {"synthetic", "artificial", "simulated"})
                 or name.split("_", 1)[1].startswith("BNG_")
                 or bool(re.search(r"\b(?:synthetic(?:ally)?|artificial(?:ly)?|"
                                   r"simulated|simulation)\b", text)))
    return {"tags": tags, "description": description, "synthetic": synthetic}


def screen(name, fetcher=None):
    try:
        if fetcher is None:
            X, y = fetch_data(name, return_X_y=True)
        else:
            X, y = fetcher(name)
    except ValueError as error:
        if str(error) != "Dataset not found in PMLB.":
            raise
        url = f"{GITHUB_URL}/{name}/{name}{suffix}"
        response = requests.get(url, timeout=45)
        if response.status_code == 404:
            return {"status": "ineligible_loader", "error": "PMLB URL returned HTTP 404"}
        raise
    X, y = np.asarray(X, dtype=float), np.asarray(y, dtype=float)
    if X.ndim != 2 or y.ndim != 1 or len(X) != len(y):
        raise ValueError("Invalid dataset dimensions")
    n, d = X.shape
    if not np.isfinite(X).all() or not np.isfinite(y).all():
        raise ValueError("Nonfinite data")
    result = {"n": n, "d": d}
    if n < 200 or d > 50:
        return {**result, "status": "ineligible_dimensions"}
    et_scores, ridge_scores = [], []
    for seed in SEEDS:
        X_train, _, y_train, _ = train_test_split(X, y, train_size=100, random_state=seed)
        cv = KFold(n_splits=5, shuffle=True, random_state=seed)
        estimators = (
            ExtraTreesRegressor(n_estimators=100, random_state=seed, n_jobs=1),
            RidgeCV(alphas=np.logspace(-3, 4, 30)),
        )
        for estimator, scores in zip(estimators, (et_scores, ridge_scores)):
            wrapped = TransformedTargetRegressor(
                regressor=make_pipeline(StandardScaler(), estimator),
                transformer=StandardScaler())
            folds = cross_val_score(wrapped, X_train, y_train, cv=cv, scoring="r2",
                                    n_jobs=1, error_score="raise")
            if not np.isfinite(folds).all():
                raise ValueError(f"{name}: nonfinite CV R²")
            scores.extend(folds.tolist())
    result.update(status="screened", et_cv_r2=float(np.mean(et_scores)),
                  ridge_cv_r2=float(np.mean(ridge_scores)),
                  delta_r2=float(np.mean(et_scores) - np.mean(ridge_scores)),
                  et_folds=json.dumps(et_scores), ridge_folds=json.dumps(ridge_scores))
    result["eligible"] = result["et_cv_r2"] >= 0.55 and result["delta_r2"] >= 0.10
    return result


def save(rows, metadata):
    pd.DataFrame(rows).to_csv(OUTPUT, index=False)
    METADATA.write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--resume", action="store_true",
                        help="Reuse completed candidate rows and retry errors")
    args = parser.parse_args()
    original = PROTOCOL.read_bytes()
    text = original.decode("utf-8")
    if "Ön-tarama öncesinde kilitlenen kurallar" not in text or "## Seçim sonucu" in text:
        raise ValueError("Protocol must be locked and not already contain a selection")
    digest = hashlib.sha256(original).hexdigest()
    names = candidates(text)
    rows, metadata = [], {}
    if args.resume:
        previous = pd.read_csv(OUTPUT, float_precision="round_trip")
        if (previous.duplicated("dataset").any()
                or set(previous.protocol_sha256) != {digest}
                or not set(previous.dataset).issubset(names)):
            raise ValueError("Saved screening rows do not match this protocol")
        rows = previous[previous.status != "error"].replace({np.nan: None}).to_dict("records")
        metadata = json.loads(METADATA.read_text(encoding="utf-8"))
    completed = {row["dataset"] for row in rows}
    for name in names:
        if name in completed:
            continue
        print(f"Screening {name}", flush=True)
        row = {"dataset": name, "family": family(name), "protocol_sha256": digest,
               "eligible": False, "error": ""}
        try:
            source = source_metadata(name)
            metadata[name] = source
            if source["synthetic"]:
                row["status"] = "excluded_synthetic"
            elif name not in dataset_names:
                row["status"] = "ineligible_loader"
            else:
                row.update(screen(name))
        except (HTTPError, URLError, OSError, ValueError, KeyError, TypeError,
                requests.RequestException,
                pd.errors.ParserError, np.linalg.LinAlgError) as error:
            row.update(status="error", error=f"{type(error).__name__}: {error}")
            print(f"  ERROR {row['error']}", file=sys.stderr, flush=True)
        rows.append(row)
        save(rows, metadata)
        print(f"  {row['status']}", flush=True)
    if PROTOCOL.read_bytes() != original:
        raise RuntimeError("Protocol changed during screening; selection not written")
    frame = pd.DataFrame(rows)
    if (frame.status == "error").any():
        raise RuntimeError("Some candidates failed; resolve errors before locking selection")
    eligible = frame[frame.eligible].sort_values(
        ["delta_r2", "dataset"], ascending=[False, True], kind="stable")
    selected = eligible.drop_duplicates("family").head(4)
    frame = frame.sort_values(["eligible", "delta_r2", "dataset"],
                              ascending=[False, False, True], na_position="last")
    if len(selected) != 4:
        frame["selected"] = False
        frame.to_csv(OUTPUT, index=False)
        raise RuntimeError(f"Only {len(selected)} eligible families; "
                           "no selection locked and thresholds remain unchanged")
    frame["selected"] = frame.dataset.isin(selected.dataset)
    frame.to_csv(OUTPUT, index=False)
    lines = ["", "## Seçim sonucu", "",
             f"Ön-tarama öncesi protokol SHA-256: `{digest}`.", "",
             "| Sıra | Veri seti | Aile | ET CV R² | Ridge CV R² | ΔR²_NL |",
             "| ---: | --- | --- | ---: | ---: | ---: |"]
    for rank, row in enumerate(selected.itertuples(), 1):
        lines.append(f"| {rank} | {row.dataset} | {row.family} | "
                     f"{row.et_cv_r2:.6f} | {row.ridge_cv_r2:.6f} | {row.delta_r2:.6f} |")
    lines.append("\nTüm adaylar ve dışlama nedenleri `results/dataset_screening.csv` "
                 "dosyasındadır.")
    with PROTOCOL.open("a", encoding="utf-8", newline="\n") as file:
        file.write("\n".join(lines) + "\n")
    print("Selected:", ", ".join(selected.dataset), flush=True)


if __name__ == "__main__":
    main()
