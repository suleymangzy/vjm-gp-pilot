# VJM-GP Pilot Deneyi

Bu proje, çok ağaçlı genetik programlamada vicinal Jensen-gap minimizasyonunu
ve ağaç değerlendirme önbelleğini karşılaştıran bir pilot deneydir. Dört yöntem
aynı veri bölümleri ve tohumlarla değerlendirilir:

- **StandardGP:** Lexicase seçimi, nesilsel değiştirme ve elitizm.
- **VJM-GP:** Lexicase seçimi, NSGA-II ile hayatta kalma ve Pareto arşivi.
- **VJM-GP+Cache:** VJM-GP ile aynı algoritma; eğitim ve vicinal veri üzerindeki
  ağaç çıktıları koşu başına bir önbellekte saklanır.
- **RidgeCV:** Standartlaştırılmış özellik ve hedeflerle, 30 log-aralıklı
  `10⁻³`–`10⁴` alpha arasından seçilen doğrusal baz model.

## Yapılanlar ve deney protokolü

Pilot, beş tohum (`0–4`), 200 birey ve 100 nesil kullanır; dört yöntemle
toplam **160 koşu** vardır. Gruplar:

- `original_4`: `547_no2`, `294_satellite_image`, `1028_SWD`, `574_house_16H`.
- `nonlinear_4`: `197_cpu_act`, `nikuradse_2`, `201_pol`,
  `first_principles_supernovae_zr`.

Veriler tohuma göre eğitim ve test kümelerine ayrılır: yeterli örnek varsa
100 eğitim örneği, aksi halde verinin yarısı kullanılır.

Ön-kayıtlı ilk taramada yalnız iki aile koşulları sağladı. Kullanıcı onayıyla
güncel PMLB ve ortak yükleyici kullanılarak kapsam genişletildi; nihai dört
veri seti bu nedenle **keşifsel** seçimin sonucudur. Önceki tarama ve ek
seçim kuralları [ilk protokolde](docs/dataset_selection_protocol.md) ve
[ek protokolde](docs/dataset_selection_extension.md) ayrı kaydedilmiştir.
Yeni PMLB adları sabit bir Git sürümünden yüklenir.

Özellikler ve hedefler yalnız dış eğitim kümesinden öğrenilen ölçekleyicilerle
standartlaştırılır. Tahminler özgün hedef ölçeğine geri çevrilir ve eğitim
hedeflerinin aralığına kırpılır. Test kümesi model eğitiminde kullanılmaz.
Önceden saptanan iç çapraz doğrulama sorunu giderilmiştir: `τ` seçimi için
ham eğitim verisi kullanılır ve her CV katında hem özellik hem hedef
ölçekleyicisi yalnız o katın eğitim bölümüne fit edilir.

Beş katlı Extra Trees CV skoru `R² ≥ 0.5` olduğunda `(τ, μ) = (1, 0.05)`,
aksi halde `(10, ∞)` seçilir. Vicinal örnekler eğitim verisinden bir kez
üretilir (`K=10`); Ridge katsayıları ve amaçlar eğitim verileriyle hesaplanır.
Ridge `alpha=1e-6`, çaprazlama oranı `0.9` ve mutasyon oranı `0.1`'dir.
Varsayılanların tamamı [`vjm_pilot/config.py`](vjm_pilot/config.py)
dosyasındadır.

Bu uygulama **etiket tabanlı sabit-vicinal** varyanttır; Zhang tezinin tam
bir yeniden üretimi değildir. Tezdeki manifold sınırları bireyin tahminlerini
kullanırken burada eğitim etiketleri kullanılır. Tezde belirtilen 30 koşu
yerine bu pilotta beş tohum vardır. 100 denemede kabul edilmeyen vicinal
örnekler son aday olarak kabul edilir; sayıları `forced_acceptances` ile
kaydedilir.

## Kurulum ve çalıştırma

Örnek komutlar Windows PowerShell içindir. Son doğrulamada Python 3.10.11
kullanılmıştır. Bağımlılıklar `requirements.txt` içindedir; PMLB verilerinin
ilk indirilmesi için ağ bağlantısı gerekebilir.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Kısa deneme ve tam pilot için ayrı çıktı dizinleri kullanın:

```powershell
.\.venv\Scripts\python.exe -m vjm_pilot.run_pilot --datasets 547_no2 --seeds 0 --generations 10 --output results_smoke
.\.venv\Scripts\python.exe -m vjm_pilot.run_pilot --output results_new
.\.venv\Scripts\python.exe -m vjm_pilot.run_pilot --ridge-input results\pilot_original_gp.csv --datasets 547_no2 294_satellite_image 1028_SWD 574_house_16H --output results_ridge
```

`pilot.ipynb` etkileşimli çalıştırma sağlar. Notebook normalde `results_notebook`
dizinine yazar; `VJM_PILOT_OUTPUT` ile farklı bir dizin, `VJM_PILOT_SMOKE=1`
ile kısa deneme seçilebilir. Mevcut çıktının kazara üzerine yazılmasına izin
verilmez; farklı bir dizin seçin, CLI ile `--resume` kullanın veya bilinçli
olarak `--overwrite` geçirin.

Önceden standartlaştırılmış dizilerle `VJMGP.fit` doğrudan çağrıldığında,
CV izolasyonunu korumak için aynı satır sırasındaki ham eğitim dizilerini
`cv_X` ve `cv_y` olarak geçirin. Bu argümanlar verilmezse CV, `X` ve `y`
girdilerini ham veri kabul eder.

## Pilot sonuçları

Aşağıdaki değerler mevcut [`results/pilot_raw.csv`](results/pilot_raw.csv)
dosyasından üretilen [`pilot_table.md`](results/pilot_table.md) özetidir.
Değerler beş tohum için **ortalama ± örnek standart sapması**dır. Süreler
saniye cinsindedir; hızlanma, önbelleksiz VJM-GP'ye göre eşli `t_total`
azalışıdır.

### original_4

| Veri seti | StandardGP test R² | VJM-GP test R² | RidgeCV Test R² | VJM-GP süresi | Cache süresi | Hızlanma |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 547_no2 | 0.327 ± 0.050 | 0.426 ± 0.025 | 0.458 ± 0.024 | 26.26 ± 3.39 | 15.16 ± 1.45 | %41.93 ± 4.98 |
| 294_satellite_image | 0.729 ± 0.033 | 0.751 ± 0.021 | 0.690 ± 0.026 | 22.10 ± 0.40 | 13.65 ± 0.31 | %38.26 ± 1.39 |
| 1028_SWD | 0.207 ± 0.064 | 0.345 ± 0.028 | 0.354 ± 0.028 | 22.07 ± 3.45 | 18.12 ± 2.55 | %17.57 ± 5.26 |
| 574_house_16H | -0.129 ± 0.357 | 0.122 ± 0.060 | 0.154 ± 0.006 | 30.75 ± 4.46 | 19.11 ± 4.44 | %37.48 ± 13.52 |

`t_total` eğitimi ve test tahminini içerir, veri yüklemeyi içermez; RidgeCV
süresine eğitim tahmini de dahildir.
`t_eval_X`, `t_eval_Xvic` ve `t_ridge` bileşenlerdir; toplam süreyi
tüketmeleri beklenmez. Süreler donanıma ve çalışma koşullarına bağlıdır.

### nonlinear_4

| Veri seti | StandardGP test R² | VJM-GP test R² | RidgeCV test R² | Hızlanma |
| --- | ---: | ---: | ---: | ---: |
| 197_cpu_act | 0.886 ± 0.129 | 0.966 ± 0.006 | 0.796 ± 0.063 | %42.54 ± 8.88 |
| nikuradse_2 | 0.971 ± 0.004 | 0.967 ± 0.006 | -0.019 ± 0.019 | %44.01 ± 5.06 |
| 201_pol | 0.767 ± 0.040 | 0.802 ± 0.072 | 0.385 ± 0.074 | %52.91 ± 7.31 |
| first_principles_supernovae_zr | 0.984 ± 0.032 | 0.995 ± 0.004 | 0.477 ± 0.028 | %56.10 ± 5.63 |

Cache test R² her koşuda VJM-GP ile birebir aynıdır. Grup değerleri tüm eşli
veri seti/tohum koşularının ortalama ± örnek standart sapmasıdır.
Hızlanma oranı önbelleksiz/önbellekli süredir.

| Grup | n | RidgeCV R² | StandardGP R² | VJM-GP / Cache R² | τ dağılımı | Hızlanma oranı |
| --- | ---: | ---: | ---: | ---: | --- | ---: |
| original_4 | 20 | 0.414 ± 0.199 | 0.284 ± 0.357 | 0.411 ± 0.234 | 1:8, 10:12 | 1.56 ± 0.26 |
| nonlinear_4 | 20 | 0.410 ± 0.302 | 0.902 ± 0.109 | 0.932 ± 0.085 | 1:20 | 2.01 ± 0.35 |
| Birleştirilmiş | 40 | 0.412 ± 0.253 | 0.593 ± 0.408 | 0.672 ± 0.316 | 1:28, 10:12 | 1.78 ± 0.38 |

### VJM-GP − RidgeCV: eşli Wilcoxon

Pozitif fark VJM-GP kazanımıdır; tek yönlü alternatif fark > 0'dır.

| Veri seti / grup | Kazanım/kayıp/beraberlik | p (tek yönlü) | p (çift yönlü) |
| --- | ---: | ---: | ---: |
| 547_no2 | 0/5/0 | 1 | 0.0625 |
| 294_satellite_image | 5/0/0 | 0.03125 | 0.0625 |
| 1028_SWD | 2/3/0 | 0.6875 | 0.8125 |
| 574_house_16H | 1/4/0 | 0.90625 | 0.3125 |
| 197_cpu_act | 5/0/0 | 0.03125 | 0.0625 |
| nikuradse_2 | 5/0/0 | 0.03125 | 0.0625 |
| 201_pol | 5/0/0 | 0.03125 | 0.0625 |
| first_principles_supernovae_zr | 5/0/0 | 0.03125 | 0.0625 |
| original_4 | 8/12/0 | 0.662889 | 0.701181 |
| nonlinear_4 | 20/0/0 | 9.53674e-07 | 1.90735e-06 |
| Birleştirilmiş | 28/12/0 | 1.42158e-05 | 2.84317e-05 |

Diğer eşli karşılaştırmalar [pilot tablosunda](results/pilot_table.md) yer alır.
Tohumlar bağımsız veri setleri değildir; çoklu karşılaştırma düzeltmesi
yapılmamıştır. Keşifsel seçim ve Ridge farkına dayalı tarama, özellikle yeni
gruptaki karşılaştırmaların yorumunu sınırlar.
Süpernova seti tek bir olaya ait zamansal ölçümlerdir; rastgele bölme,
gelecekteki zamanlara veya farklı olaylara genellemeyi ölçmez.

## Doğrulama

Son çalıştırmada `pytest` kapsamındaki **23 test** geçti; tarihsel bağımsız
doğrulamadaki **6 kontrol** özgün GP CSV'siyle yapılmıştır. Komutlar:

```powershell
.\.venv\Scripts\python.exe -m pytest -q .\tests
.\.venv\Scripts\python.exe .\scripts\audit_linearity.py --report-only
.\.venv\Scripts\python.exe .\scripts\verify_original_regression.py --resume
.\.venv\Scripts\python.exe .\scripts\merge_pilot_results.py
.\.venv\Scripts\python.exe -u .\verify_pilot.py
```

Doğrulayıcı mevcut pilot CSV'sini değiştirmez; ancak
[`verification_report.md`](verification_report.md) dosyasını yeniden yazar.
Rapor, kullanılan CSV'nin SHA-256 değerini, komut çıktısını ve ayrıntılı
ölçümleri içerir. CSV'nin hangi kod sürümüyle üretildiği yalnız statik kod
incelemesiyle kanıtlanamaz.

| Kontrol | Son bulgu |
| --- | --- |
| Veri sızıntısı ve etiket permütasyonu | Beş CV katında ölçekleyici ortalamaları katın eğitim bölümünden hesaplandı. İki veri seti ve iki yöntemle dört negatif kontrolün test R² değeri 0.05'in altında kaldı. |
| Shadow cache ve tohum izolasyonu | 0 ve 1 tohumlarında toplam 12.111 cache hit yeniden hesaplandı; en büyük mutlak fark 0. Her iki koşu boş cache ile başladı ve sayaç eşitlikleri sağlandı. |
| Birebir eşdeğerlik | `547_no2` ve `1028_SWD` için cache'li ve cache'siz CV/test R², amaçlar, ağaçlar, sayaçlar ve tahminler eşleşti; tahmin farkı 0. |
| `τ=10`, `μ=∞` ve `O2` | `1028_SWD` başlangıç popülasyonunun %33.5'inde `O2 > 1e-12` idi. Amaç sıfırlanmıyor; incelenen koşuda ağırlıklı arşiv seçimi düşük `O2`'li bireyi seçti. `μ=∞` vicinal kabul sınırını kaldırır ve düşük `O2` tüm koşular için garanti değildir. |
| cProfile | `547_no2`, 30 nesillik cache'li koşuda kayda değer kalan maliyet lexicase seçimi ve NumPy azaltma işlemlerindeydi. Kümülatif süreler iç içedir ve toplanmamalıdır. |
| CSV ve Wilcoxon | 160 satırda eşli anahtarlar, 60 özgün GP kaydı ve 40 VJM/cache çifti doğrulandı; eşli ve havuzlanmış testler hesaplandı. |

Seçilen 20 özgün VJM-GP modelinin
[doğrusallık denetiminde](results/linearity_audit.md), τ=10 olan 12 koşunun
8'inde O2<1e-12 ve bu 8 modelde eğitim ve test doğrusal yaklaşım R²'si
en az 0.9999'dur. Ayrıca 20 StandardGP ve 20 önbellekli VJM-GP koşusu yeniden
üretilmiş, deterministik ölçümleri özgün CSV ile birebir eşleşmiştir.

Negatif kontroller yalnız incelenen veri setleri ve tohumlar için kanıt
sağlar; sızıntı yokluğunun genel matematiksel ispatı değildir.

## Proje yapısı

```text
vjm_pilot/
  __init__.py                Paket tanımı
  config.py                  Deney varsayılanları ve original_4/nonlinear_4 grupları
  data.py                    PMLB yükleme, bölme, eğitimden ölçekleme ve kırpma
  run_pilot.py               RidgeCV ve GP koşuları; tablolar ve Wilcoxon analizleri
  vjm_gp.py                  StandardGP, VJM-GP ve arşivden nihai model seçimi
  cache.py                   Ağaç değerlendirme önbelleği ve sayaçları
  objectives.py              Ridge-LOOCV, Jensen açığı ve çok amaçlı seçim
  primitives.py, tree.py     Ağaç operatörleri ve genetik işlemler
  vicinal.py                 İç CV ve vicinal örnek üretimi
scripts/
  audit_linearity.py         Seçilen modellerin dışa aktarımı ve doğrusallık analizi
  screen_nonlinear_datasets.py  İlk ön-tarama ve seçim kontrolü
  screen_extended_datasets.py   Kullanıcı onaylı keşifsel ek tarama
  merge_pilot_results.py     Sonuçları eşdeğerlik kontrolleriyle birleştirme
  verify_original_regression.py Özgün GP sonuçlarını yeniden üretme
docs/
  dataset_selection_protocol.md  İlk seçim kuralları ve aday havuzu
  dataset_selection_extension.md Keşifsel ek protokol ve kilitlenen seçim
tests/
  test_equivalence.py        GP, cache ve CV eşdeğerliği testleri
  test_dataset_screening.py  Tarama, kaynak filtresi ve seçim kilidi testleri
  test_linearity_audit.py    Yapısal doğrusallık testleri
  test_pilot_results.py      RidgeCV, sonuç kapsamı ve regresyon testleri
results/
  pilot_raw.csv              160 koşunun birleştirilmiş ham sonuçları
  pilot_summary.csv          Veri seti bazında özet
  pilot_table.md, pilot_table.tex  Sonuç ve karşılaştırma tabloları
  pilot_original_gp.csv      Önceki 60 GP koşusunun değişmez referansı
  original_gp_reproduced.csv Yeniden üretilen 40 StandardGP/cache koşusu
  linearity_audit.csv, linearity_audit.md  Sayısal/yapısal doğrusal analiz
  selected_models/           20 özgün VJM modelinin ağaç ve katsayı JSON dosyaları
  dataset_screening.csv      İlk ön-tarama sonuçları
  dataset_screening_metadata.json  İlk taramadaki kaynak meta verileri
  dataset_screening_extended.csv   Birleştirilmiş keşifsel tarama ve seçim
  dataset_screening_extended_sources.json  Ek tarama kaynak meta verileri
  nonlinear_runs/            Yeni dört veri setinin ayrı ham ve özet çıktıları
pilot.ipynb                  Etkileşimli deney arayüzü
verify_pilot.py              Bağımsız doğrulama ve rapor üretimi
verification_report.md       Doğrulama bulguları ve çalıştırılan komutlar
requirements.txt             Python bağımlılıkları
.gitattributes               Protokol ve referans dosyalarının baytlarını korur
.gitignore                   Yerel ortam, IDE ve geçici çıktı kuralları
```

Önceki committen bu yana RidgeCV deney akışına eklenmiş; veri setleri
`original_4` ve `nonlinear_4` olarak gruplandırılmıştır. Ortak yükleyici,
mevcut veri setlerinin yolunu değiştirmeden güncel PMLB setlerini destekler.
Yeni `docs/` ve `scripts/` dizinleri seçim protokollerini, doğrusallık
denetimini, taramayı ve regresyon kontrollerini; `results/` altındaki yeni
dosyalar ise bu işlemlerin sonuçlarını ve seçilen modelleri saklar.
`pilot.ipynb`, testler, rapor üreticileri ve sonuç tabloları yeni yapıya
uyarlanmıştır. `.gitattributes`, SHA-256 ile doğrulanan protokollerin ve
özgün CSV'nin satır sonlarını değiştirmeden saklanmasını sağlar. Yerel IDE
ayarları, Python önbellekleri ve sanal ortam depoya eklenmez.
