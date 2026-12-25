"""Exploratory extension of the locked, GP-independent dataset screening."""
import hashlib
import json
import re
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError

import numpy as np
import pandas as pd
import requests
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.screen_nonlinear_datasets import screen
from vjm_pilot.data import EXTENDED_PMLB_DATASETS, PMLB_REVISION, fetch_pmlb_data

PROTOCOL = ROOT / "docs" / "dataset_selection_extension.md"
ORIGINAL_PROTOCOL = ROOT / "docs" / "dataset_selection_protocol.md"
ORIGINAL_RESULTS = ROOT / "results" / "dataset_screening.csv"
OUTPUT = ROOT / "results" / "dataset_screening_extended.csv"
SOURCES = ROOT / "results" / "dataset_screening_extended_sources.json"
WORK_OUTPUT = OUTPUT.with_name("dataset_screening_extended.inprogress.csv")
WORK_SOURCES = SOURCES.with_name("dataset_screening_extended_sources.inprogress.json")


def extension_family(name):
    if name.startswith("auto_insurance_"):
        return "auto_price"
    if name.startswith("nikuradse_"):
        return "nikuradse"
    if name.startswith("first_principles_supernovae_"):
        return "supernovae"
    return name


def source_metadata(name):
    url = (f"https://raw.githubusercontent.com/EpistasisLab/pmlb/{PMLB_REVISION}/"
           f"datasets/{name}/metadata.yaml")
    response = requests.get(url, timeout=45)
    response.raise_for_status()
    source = yaml.safe_load(response.text)
    if not isinstance(source, dict) or source.get("dataset") != name:
        raise ValueError(f"{name}: invalid PMLB metadata")
    if not source.get("description") or not source.get("source"):
        raise ValueError(f"{name}: missing provenance")
    text = " ".join((str(source["description"]) + " "
                     + " ".join(map(str, source.get("keywords") or []))).lower().split())
    excluded = source.get("task") != "regression" or bool(re.search(
        r"\b(?:synthetic(?:ally)?|artificial(?:ly)?|simulated|simulation)\b", text))
    return {"url": url, "metadata": source, "excluded": excluded}


def main():
    original = PROTOCOL.read_bytes()
    text = original.decode("utf-8")
    locked_text, marker, recorded = text.partition("\n## Seçim sonucu")
    match = re.search(r"<!-- CANDIDATES START -->\s*```text\s*(.*?)\s*```"
                      r"\s*<!-- CANDIDATES END -->", locked_text, re.S)
    if not match or tuple(match.group(1).splitlines()) != EXTENDED_PMLB_DATASETS:
        raise ValueError("Exploratory candidate list does not match the loader")
    digest = hashlib.sha256(locked_text.encode("utf-8")).hexdigest()
    if marker and digest not in recorded:
        raise ValueError("Locked exploratory protocol does not match recorded hash")
    old_digest = hashlib.sha256(ORIGINAL_PROTOCOL.read_bytes()).hexdigest()
    old = pd.read_csv(ORIGINAL_RESULTS, float_precision="round_trip")
    if len(old) != 53 or set(old.protocol_sha256) != {old_digest}:
        raise ValueError("Original screening does not match its protocol")
    old["screening_stage"] = "original"
    old["selected"] = False
    rows, sources = [], {}
    for name in EXTENDED_PMLB_DATASETS:
        print(f"Exploratory screening {name}", flush=True)
        row = {"dataset": name, "family": extension_family(name),
               "protocol_sha256": digest, "screening_stage": "extension",
               "eligible": False, "error": "", "selected": False}
        try:
            source = source_metadata(name)
            sources[name] = source
            if source["excluded"]:
                row["status"] = "excluded_synthetic_or_nonregression"
            else:
                row.update(screen(name, fetcher=fetch_pmlb_data))
        except (HTTPError, URLError, OSError, ValueError, KeyError, TypeError,
                requests.RequestException, yaml.YAMLError, pd.errors.ParserError,
                np.linalg.LinAlgError) as error:
            row.update(status="error", error=f"{type(error).__name__}: {error}")
            print(f"  ERROR {row['error']}", file=sys.stderr, flush=True)
        rows.append(row)
        pd.concat([old, pd.DataFrame(rows)], ignore_index=True).to_csv(WORK_OUTPUT, index=False)
        WORK_SOURCES.write_text(json.dumps(sources, ensure_ascii=False, indent=2) + "\n",
                                encoding="utf-8")
        print(f"  {row['status']}", flush=True)
    if PROTOCOL.read_bytes() != original:
        raise RuntimeError("Exploratory protocol changed during screening")
    frame = pd.concat([old, pd.DataFrame(rows)], ignore_index=True)
    if (frame.status == "error").any():
        raise RuntimeError("Candidate errors must be resolved before selection")
    eligible = frame[frame.eligible].sort_values(
        ["delta_r2", "dataset"], ascending=[False, True], kind="stable")
    selected = eligible.drop_duplicates("family").head(4)
    frame = frame.sort_values(["eligible", "delta_r2", "dataset"],
                              ascending=[False, False, True], na_position="last")
    if len(selected) != 4:
        frame.to_csv(WORK_OUTPUT, index=False)
        raise RuntimeError(f"Only {len(selected)} eligible families; no selection locked")
    if marker:
        recorded_names = re.findall(r"^\| [1-4] \| ([^|]+?) \|", recorded, re.M)
        if recorded_names != selected.dataset.tolist():
            raise RuntimeError("Recomputed selection differs from the locked selection")
    frame["selected"] = frame.dataset.isin(selected.dataset)
    frame.to_csv(WORK_OUTPUT, index=False)
    lines = ["", "## Seçim sonucu", "",
             f"Ek tarama öncesi protokol SHA-256: `{digest}`.", "",
             "| Sıra | Veri seti | Kaynak tarama | Aile | ET CV R² | Ridge CV R² | ΔR²_NL |",
             "| ---: | --- | --- | --- | ---: | ---: | ---: |"]
    for rank, row in enumerate(selected.itertuples(), 1):
        lines.append(f"| {rank} | {row.dataset} | {row.screening_stage} | {row.family} | "
                     f"{row.et_cv_r2:.6f} | {row.ridge_cv_r2:.6f} | {row.delta_r2:.6f} |")
    lines.append("\nTüm adaylar ve dışlama nedenleri "
                 "`results/dataset_screening_extended.csv` dosyasındadır.")
    if not marker:
        with PROTOCOL.open("a", encoding="utf-8", newline="\n") as file:
            file.write("\n".join(lines) + "\n")
    WORK_OUTPUT.replace(OUTPUT)
    WORK_SOURCES.replace(SOURCES)
    print("Selected:", ", ".join(selected.dataset), flush=True)


if __name__ == "__main__":
    main()
