"""Independent, non-mutating verification of the existing VJM-GP pilot."""

import contextlib
import cProfile
import hashlib
import io
import os
from pathlib import Path
import platform
import pstats
import sys
import traceback
from unittest.mock import patch

# Keep BLAS scheduling reproducible and prevent oversubscription on small matrices.
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"

import numpy as np
import pandas as pd
import scipy
from scipy.stats import wilcoxon
import sklearn
from sklearn.metrics import r2_score
from sklearn.model_selection import cross_validate

from vjm_pilot.cache import TreeEvalCache
from vjm_pilot.config import Config, DATASETS, SEEDS
from vjm_pilot.data import load_dataset
from vjm_pilot.objectives import jensen_gap
from vjm_pilot.run_pilot import group_summary_lines
from vjm_pilot.vjm_gp import StandardGP, VJMGP
from scripts.merge_pilot_results import verify_baseline, verify_cache, verify_complete
import vjm_pilot.vjm_gp as gp


ROOT = Path(__file__).resolve().parent
CSV = ROOT / "results" / "pilot_raw.csv"
REPORT = ROOT / "verification_report.md"
results = []
errors = []
dataset_cache = {}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def data(name, seed=0):
    key = (name, seed)
    if key not in dataset_cache:
        dataset_cache[key] = load_dataset(name, seed)
    return dataset_cache[key]


def check(condition, message):
    if not condition:
        errors.append(message)
        print("  KALDI:", message, flush=True)


def experiment(name, model, y=None, raw_y=None):
    d = data(name, model.seed)
    if y is None:
        y, raw_y = d.y_train, d.y_train_raw
    elif raw_y is None:
        raise ValueError("A modified training target requires the matching raw target")
    model.fit(d.X_train, y, cv_X=d.X_train_raw, cv_y=raw_y)
    pred = d.test_predictions(model.predict(d.X_test))
    return model, pred, r2_score(d.y_test, pred)


def run_case(label, function):
    print("\n---", label, "---", flush=True)
    try:
        function()
    except Exception:
        errors.append(label + ": exception; ayrıntı aşağıda")
        traceback.print_exc(file=sys.stdout)


def test_leakage():
    print("""Statik izleme (mevcut modül yolu; notebook run_pilot.run kullanır):
  vjm_pilot/data.py:34-40: ayırma önce, X ve y scaler fit yalnız train;
    X_test sadece transform edilir, y_test scaler fit'e girmez.
  vjm_pilot/run_pilot.py:71-73,84: ham eğitim CV'ye aktarılır; ardından
    test tahmini ve y_test ile R2; test verisi fit'e geçirilmez.
  vjm_pilot/vjm_gp.py:53-72,118-120: fit girdilerinden vicinal ve cache;
    vjm_pilot/vicinal.py:33-44: 5 katlı CV'de X/y scaler'ları kat içinde
    fit edilir; 46-82: Xvic eğitim girdilerinden sentezlenir.
  vjm_pilot/vjm_gp.py:27-38,72-73,86 ve objectives.py:16-28:
    Ridge ve O2 eğitim/vicinal çıktıları ve eğitim y ile hesaplanır.
  CV skoru bağımsız dış genelleme tahmini sayılmaz. CSV'nin hangi kod
  sürümüyle üretildiği yalnız bu statik incelemeyle doğrulanamaz.""")
    # Guard the manually traced entry points against obvious source drift.
    for path, snippet in [
        ("vjm_pilot/data.py", "StandardScaler().fit(X_train)"),
        ("vjm_pilot/data.py", "StandardScaler().fit(y_train.reshape(-1, 1))"),
        ("vjm_pilot/run_pilot.py", "cv_X=data.X_train_raw, cv_y=data.y_train_raw"),
        ("vjm_pilot/vicinal.py", "cv_estimator, cv_X, cv_y, cv=cv"),
        ("vjm_pilot/vjm_gp.py", "ridge_loocv(phi, y,"),
    ]:
        check(snippet in (ROOT / path).read_text(encoding="utf-8"),
              f"Statik inceleme güncel değil: {path}: {snippet}")
    d = data("547_no2")
    folds = []

    def inspect_cv(estimator, X, y, *, cv, scoring, n_jobs, error_score):
        np.testing.assert_array_equal(X, d.X_train_raw)
        np.testing.assert_array_equal(y, d.y_train_raw)
        result = cross_validate(estimator, X, y, cv=cv, scoring=scoring,
                                n_jobs=n_jobs, error_score=error_score,
                                return_estimator=True)
        for (train, _), fitted in zip(cv.split(X, y), result["estimator"]):
            np.testing.assert_allclose(fitted.regressor_[0].mean_, X[train].mean(axis=0))
            np.testing.assert_allclose(fitted.transformer_.mean_, [y[train].mean()])
            folds.append(len(train))
        return result["test_score"]

    with patch("vjm_pilot.vicinal.cross_val_score", inspect_cv):
        experiment("547_no2", VJMGP(Config(pop_size=2, n_generations=0), 0, True))
    print(f"İç CV scaler doğrulaması: eğitim kat boyutları={folds}; "
          "X/y scaler ortalamaları yalnız kat eğitiminden.")
    assert folds == [80] * 5

    config = Config(pop_size=200, n_generations=50)
    for name in ("547_no2", "294_satellite_image"):
        d = data(name)
        order = np.random.default_rng(0).permutation(len(d.y_train))
        shuffled, shuffled_raw = d.y_train[order], d.y_train_raw[order]
        for label, model in (("StandardGP", StandardGP(config, 0)),
                             ("VJM-GP", VJMGP(config, 0, False))):
            def case(model=model, label=label, name=name, shuffled=shuffled,
                     shuffled_raw=shuffled_raw):
                _, _, score = experiment(name, model, shuffled, shuffled_raw)
                print(f"{name} {label}: test_r2={score:.17g}; threshold=0.05")
                try:
                    assert score <= 0.05, f"test_r2={score:.17g} > 0.05"
                except AssertionError as exc:
                    check(False, f"{name} {label} negatif kontrol: {exc}")
            run_case(f"Negatif kontrol {name} {label}", case)


def test_cache():
    original_init = TreeEvalCache.__init__
    original_evaluate = TreeEvalCache.evaluate
    starts = []
    shadow = {"hits": 0, "max": 0.0}

    def init(cache, *args, **kwargs):
        original_init(cache, *args, **kwargs)
        starts.append(len(cache.values))
        assert len(cache.values) == 0

    def evaluate(cache, tree):
        hit = cache.enabled and tree.canonical_key() in cache.values
        result = original_evaluate(cache, tree)
        if hit:
            shadow["hits"] += 1
            fresh = (tree.evaluate(cache.X),
                     tree.evaluate(cache.Xvic) if cache.Xvic is not None else None)
            for cached, actual in zip(result, fresh):
                if cached is None or actual is None:
                    assert cached is None and actual is None
                    continue
                diff = float(np.max(np.abs(cached - actual))) if cached.size else 0.0
                shadow["max"] = max(shadow["max"], diff)
                assert np.allclose(cached, actual, atol=1e-12, rtol=0), (
                    f"cache.py:20-23: hit {shadow['hits']}, diff={diff}")
        return result

    model = VJMGP(Config(pop_size=200, n_generations=20), 0, True)
    with patch.object(TreeEvalCache, "__init__", init), \
            patch.object(TreeEvalCache, "evaluate", evaluate):
        for seed in (0, 1):
            model.seed = seed
            experiment("547_no2", model)
            c = model.cache
            print(f"seed={seed}: start_cache={starts[-1]}, hits={c.cache_hits}, "
                  f"misses={c.cache_misses}, total={c.total_tree_evals}, unique={c.unique_trees}")
            assert c.cache_hits + c.cache_misses == c.total_tree_evals
            assert c.cache_misses == c.unique_trees
    print(f"Shadow: checked_hits={shadow['hits']}, max_abs_diff={shadow['max']:.17g}")
    assert starts == [0, 0] and shadow["hits"] > 0


def test_equivalence():
    config = Config(pop_size=200, n_generations=50)
    for name in ("547_no2", "1028_SWD"):
        def case(name=name):
            plain, pp, rp = experiment(name, VJMGP(config, 0, False))
            cached, pc, rc = experiment(name, VJMGP(config, 0, True))
            pairs = {
                "cv_r2": (plain.vicinal.cv_r2, cached.vicinal.cv_r2),
                "test_r2": (rp, rc), "o1": (plain.best.o1, cached.best.o1),
                "o2": (plain.best.o2, cached.best.o2),
                "total_tree_evals": (plain.cache.total_tree_evals,
                                     cached.cache.total_tree_evals),
                "trees": (tuple(t.canonical_key() for t in plain.best.trees),
                          tuple(t.canonical_key() for t in cached.best.trees)),
            }
            for key, (a, b) in pairs.items():
                print(f"{name} {key}: plain={a!r}; cache={b!r}; equal={a == b}")
                check(a == b, f"{name} eşdeğerlik: {key}")
            diff = float(np.max(np.abs(pp - pc)))
            print(f"{name} predictions max_abs_diff={diff:.17g}; "
                  f"array_equal={np.array_equal(pp, pc)}")
            check(diff < 1e-12 and np.array_equal(pp, pc),
                  f"{name} tahminler birebir eşit değil: max_abs_diff={diff}")
        run_case(name, case)


def test_o2():
    original_archive = VJMGP._archive
    original_nsga = gp.nsga2
    records = []
    examples = []

    def stats(generation, individuals):
        values = np.asarray([ind.o2 for ind in individuals])
        records.append((generation, float(np.mean(values > 1e-12)),
                        float(values.min()), float(np.median(values)), float(values.max())))
        examples.append(max(individuals, key=lambda ind: ind.o2))

    def archive(model, individuals):
        if not records:
            stats(0, individuals)
        return original_archive(model, individuals)

    def nsga(values, size):
        indices = original_nsga(values, size)
        selected = np.asarray(values)[indices, 1]
        records.append((len(records), float(np.mean(selected > 1e-12)),
                        float(selected.min()), float(np.median(selected)), float(selected.max())))
        return indices

    with patch.object(VJMGP, "_archive", archive), patch.object(gp, "nsga2", nsga):
        model, _, score = experiment("1028_SWD", VJMGP(
            Config(pop_size=200, n_generations=20), 0, True))
    print(f"cv_r2={model.vicinal.cv_r2:.17g}, tau={model.tau}, "
          f"mu={model.vicinal.mu}, test_r2={score:.17g}")
    print("Nesil 0 başlangıç popülasyonu, diğerleri NSGA-II sonrası sağ kalanlar.")
    print("generation | proportion(O2>1e-12) | min | median | max")
    for row in records:
        print(f"{row[0]:2d} | {row[1]:.6f} | {row[2]:.17g} | "
              f"{row[3]:.17g} | {row[4]:.17g}")
    assert len(records) == 21 and model.tau == 10 and np.isinf(model.vicinal.mu)
    assert any(row[4] > 1e-12 for row in records)
    # Independent formula for a nonzero individual, not a call to jensen_gap.
    individual = examples[0]
    d = data("1028_SWD")
    vic = model.vicinal
    phi = np.column_stack([t.evaluate(d.X_train) for t in individual.trees])
    phi_vic = np.column_stack([t.evaluate(vic.X) for t in individual.trees])
    p = phi @ individual.fit.weights + individual.fit.intercept
    pv = (phi_vic @ individual.fit.weights + individual.fit.intercept).reshape(vic.partners.shape)
    independent = np.mean(np.max((pv - (vic.lambdas * p[None, :] +
                                  (1 - vic.lambdas) * p[vic.partners])) ** 2, axis=0))
    print(f"Başlangıçtaki max O2 bağımsız={independent:.17g}; "
          f"kayıtlı={individual.o2:.17g}; tau*O2={model.tau * individual.o2:.17g}")
    assert np.isclose(independent, individual.o2, atol=1e-12, rtol=1e-12)
    assert individual.o2 > 1e-12
    assert jensen_gap(individual.fit, phi, phi_vic, vic.partners, vic.lambdas) == individual.o2
    best = model.best
    min_o1 = min(model.archive, key=lambda ind: ind.o1)
    print(f"Arşiv seçimi: count={len(model.archive)}, best O1={best.o1:.17g}, "
          f"O2={best.o2:.17g}, O1+tau*O2={best.o1 + model.tau * best.o2:.17g}; "
          f"min-O1 O1={min_o1.o1:.17g}, O2={min_o1.o2:.17g}, "
          f"O1+tau*O2={min_o1.o1 + model.tau * min_o1.o2:.17g}")
    assert best is min(model.archive, key=lambda ind: ind.o1 + model.tau * ind.o2)
    check(best.o2 <= 1e-12, f"Son arşiv seçiminin O2 değeri > 1e-12: {best.o2}")
    check(min_o1.o1 < best.o1 and min_o1.o2 > 1e-12
          and min_o1.o1 + model.tau * min_o1.o2 > best.o1 + model.tau * best.o2,
          "Arşivde O2 cezasının seçimi değiştirdiği bu koşuda gösterilemedi.")
    print("Yorum: mu sonsuzken vicinal.py:67-72 kabul sınırını kaldırır; "
          "O2 doğrusal karışımdan karesel sapmadır, mu sınırı ihlali değildir. "
          "NSGA-II O2'yi ikinci amaç olarak kullanır; son seçim arşivde "
          "O1+tau*O2 en küçüğüdür (vjm_gp.py:91-100). Bu yumuşak amaç, "
          "bütün gelecekteki seçimler için O2<=1e-12 garantilemez.")


def test_profile():
    d = data("547_no2")
    model = VJMGP(Config(pop_size=200, n_generations=30), 0, True)
    profile = cProfile.Profile()
    profile.enable()
    model.fit(d.X_train, d.y_train, cv_X=d.X_train_raw, cv_y=d.y_train_raw)
    pred = d.test_predictions(model.predict(d.X_test))
    profile.disable()
    print(f"test_r2={r2_score(d.y_test, pred):.17g}; t_fit={model.t_total:.6f}; "
          f"t_eval_X={model.cache.t_eval_X:.6f}; t_eval_Xvic={model.cache.t_eval_Xvic:.6f}; "
          f"t_ridge={model.t_ridge:.6f}; fit_remainder="
          f"{model.t_total - model.cache.t_eval_X - model.cache.t_eval_Xvic - model.t_ridge:.6f}")
    output = io.StringIO()
    pstats.Stats(profile, stream=output).strip_dirs().sort_stats("cumulative").print_stats(10)
    print(output.getvalue())
    output = io.StringIO()
    pstats.Stats(profile, stream=output).strip_dirs().sort_stats("tottime").print_stats(10)
    print("Ek: öz-süreye göre ilk 10 (çağrılan fonksiyonlar hariç):")
    print(output.getvalue())
    print("Not: cProfile etkinleştirme ve shadow olmayan ayrı koşu süreleri "
          "ölçümü etkiler; kümülatif süreler iç içedir ve toplanamaz. "
          "t_fit farkı duvar saati artık süresidir, fonksiyonların salt "
          "öz-süreleriyle özdeş değildir.")


def paired_tests(diff):
    diff = np.asarray(diff, dtype=float)
    assert np.isfinite(diff).all()
    if np.all(diff == 0):
        return 1.0, 1.0
    return (float(wilcoxon(diff, alternative="greater").pvalue),
            float(wilcoxon(diff, alternative="two-sided").pvalue))


def test_statistics():
    raw = pd.read_csv(CSV)
    raw = raw[raw.method.isin(("StandardGP", "VJM-GP", "VJM-GP+Cache"))]
    required = {"dataset", "seed", "method", "test_r2", "t_total", "cv_r2",
                "o1", "o2", "total_tree_evals", "cache_hits", "cache_misses",
                "unique_trees", "tau", "mu", "pop_size", "generations"}
    assert required.issubset(raw.columns), f"eksik sütunlar: {required - set(raw.columns)}"
    assert not raw.duplicated(["dataset", "seed", "method"]).any(), "yinelenen eşli anahtar"
    assert set(raw.dataset) == set(DATASETS), "beklenmeyen/eksik veri seti"
    assert set(raw.method) == {"StandardGP", "VJM-GP", "VJM-GP+Cache"}
    assert (raw.pop_size == 200).all() and (raw.generations == 100).all()
    pooled = {"R2": [], "time": []}
    print("Yön: R2=VJM-GP-StandardGP; time=VJM-GP-VJM-GP+Cache. "
          "Pozitif fark kazanım; sıfır beraberlik. Tek yönlü H1: fark > 0.")
    print("Wilcoxon: scipy.varsayılan zero_method=wilcox, method=auto; "
          "bağımsızlık varsayımı ve çoklu karşılaştırma dikkate alınmalı.")
    print("dataset | comparison | n | wins/losses/ties | p(greater) | p(two-sided)")
    for name in DATASETS:
        sub = raw[raw.dataset == name]
        methods = {}
        for method in ("StandardGP", "VJM-GP", "VJM-GP+Cache"):
            part = sub[sub.method == method].set_index("seed").sort_index()
            assert set(part.index) == set(SEEDS), f"{name} {method}: eksik seed"
            methods[method] = part
        s, v, c = (methods[x] for x in ("StandardGP", "VJM-GP", "VJM-GP+Cache"))
        for col in ("cv_r2", "test_r2", "o1", "o2", "total_tree_evals", "tau", "mu"):
            check(np.array_equal(v[col].to_numpy(), c[col].to_numpy(), equal_nan=True),
                  f"CSV eşdeğerlik {name}: {col}")
        check(bool((c.cache_hits + c.cache_misses == c.total_tree_evals).all()),
              f"CSV cache sayaç toplamı: {name}")
        check(bool((c.cache_misses == c.unique_trees).all()),
              f"CSV cache unique: {name}")
        for key, diff in (("R2", v.test_r2 - s.test_r2), ("time", v.t_total - c.t_total)):
            arr = diff.to_numpy()
            pg, pt = paired_tests(arr)
            print(f"{name} | {key} | {len(arr)} | "
                  f"{np.sum(arr > 0)}/{np.sum(arr < 0)}/{np.sum(arr == 0)} | "
                  f"{pg:.12g} | {pt:.12g}")
            pooled[key].extend(arr)
    for key, diff in pooled.items():
        assert len(diff) == len(DATASETS) * len(SEEDS)
        pg, pt = paired_tests(diff)
        arr = np.asarray(diff)
        print(f"POOLED | {key} | {len(arr)} | "
              f"{np.sum(arr > 0)}/{np.sum(arr < 0)}/{np.sum(arr == 0)} | "
              f"{pg:.12g} | {pt:.12g}")
    print(f"Pooled n={len(DATASETS) * len(SEEDS)}, {len(DATASETS)} veri setindeki "
          "tohumların eşli farklarını birleştirir; bunlar bağımsız veri setleri değildir ve genel p-değeri "
          "veri seti düzeyinde genelleme kanıtı değildir.")


def test_original_regression():
    raw = pd.read_csv(CSV, float_precision="round_trip")
    baseline = pd.read_csv(ROOT / "results" / "pilot_original_gp.csv",
                           float_precision="round_trip")
    verify_complete(raw, DATASETS)
    verify_baseline(raw[raw.dataset.isin(baseline.dataset.unique())], baseline)
    verify_cache(raw)
    print(f"{len(baseline)} özgün GP satırı birebir korundu; "
          f"{len(DATASETS) * len(SEEDS)} VJM/cache çifti eşleşti.")


class Tee:
    def __init__(self):
        self.buffer = io.StringIO()

    def write(self, text):
        sys.__stdout__.write(text)
        self.buffer.write(text)

    def flush(self):
        sys.__stdout__.flush()


def main():
    before = digest(CSV)
    tee = Tee()
    tests = [
        ("1. Veri sızıntısı ve negatif kontrol", test_leakage),
        ("2. Shadow cache ve tohum izolasyonu", test_cache),
        ("3. Birebir eşdeğerlik", test_equivalence),
        ("4. tau=10, mu=inf O2 davranışı", test_o2),
        ("5. cProfile", test_profile),
        ("6. CSV ve Wilcoxon", test_statistics),
        ("7. Özgün sonuç regresyonu", test_original_regression),
    ]
    with contextlib.redirect_stdout(tee):
        print(f"Python={platform.python_version()}, numpy={np.__version__}, "
              f"scipy={scipy.__version__}, sklearn={sklearn.__version__}")
        print(f"CSV SHA256 başlangıç={before}; BLAS threads=1")
        for title, test in tests:
            start_errors = len(errors)
            run_case(title, test)
            status = "KALDI (FAIL)" if len(errors) > start_errors else "GEÇTİ"
            results.append((title, status))
            print(f"SONUÇ {title}: {status}", flush=True)
        after = digest(CSV)
        print(f"\nCSV SHA256 bitiş={after}; unchanged={before == after}")
        if before != after:
            errors.append("pilot_raw.csv yürütme sırasında değişti")
        print("\nÖZET")
        for title, status in results:
            print(f"{title}: {status}")
    summary = "\n".join(f"| {title} | {status} |" for title, status in results)
    raw = pd.read_csv(CSV, float_precision="round_trip")
    grouped = "\n".join(group_summary_lines(raw))
    audit_path = ROOT / "results" / "linearity_audit.csv"
    if audit_path.exists():
        audit = pd.read_csv(audit_path)
        small = audit[(audit.tau == 10) & (audit.o2 < 1e-12)]
        audit_summary = (f"τ=10 olan {int((audit.tau == 10).sum())} koşudan "
                         f"{len(small)} tanesinde O2<1e-12; bunların "
                         f"{int(small.effectively_linear.sum())} tanesi etkin doğrusaldır. "
                         "[Ayrıntılı rapor](results/linearity_audit.md).")
    else:
        audit_summary = "Doğrusallık denetimi çıktısı bulunamadı."
    report = ("# Pilot doğrulama raporu\n\n"
              "Kaynak ve mevcut CSV değiştirilmeden, bağımsız doğrulama betiği "
              "ile çalıştırılmıştır. Ayrıntılar ve hata izleri aşağıdaki gerçek "
              "terminal çıktısındadır. Bir negatif kontrolün tek tohumda geçmesi "
              "sızıntı yokluğunun matematiksel kanıtı değildir.\n\n"
              "| Test | Sonuç |\n| --- | --- |\n" + summary +
              "\n\n" + grouped + "\n\n## Doğrusallık\n\n" + audit_summary +
              "\n\n## Veri seti seçimi\n\n"
              "İlk tarama dört aile sağlamadı; nihai seçim, kullanıcı onayıyla "
              "yapılan [keşifsel ek taramaya](docs/dataset_selection_extension.md) "
              "dayanır. Süpernova setinin rastgele bölmesi farklı olay veya "
              "gelecek zaman genellemesini ölçmez.\n\n"
              "## Komutlar\n\n"
              "- Ridge: `python -m vjm_pilot.run_pilot --ridge-input "
              "results\\pilot_original_gp.csv --datasets 547_no2 294_satellite_image "
              "1028_SWD 574_house_16H --output results_ridge`\n"
              "- Doğrusallık: `python scripts\\audit_linearity.py`\n"
              "- Tarama: `python scripts\\screen_nonlinear_datasets.py`; "
              "`python scripts\\screen_extended_datasets.py`\n"
              "- Birleştirme ve regresyon: `python scripts\\merge_pilot_results.py`; "
              "`python scripts\\verify_original_regression.py --resume`; "
              "`python -m pytest -q tests`\n" +
              "\n\n## Terminal çıktısı\n\n```text\n" + tee.buffer.getvalue() + "```\n")
    REPORT.write_text(report, encoding="utf-8")
    print(f"\nRapor: {REPORT}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
