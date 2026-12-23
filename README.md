# VJM-GP Pilot Deneyi

Bu proje, çok ağaçlı genetik programlamada vicinal Jensen-gap minimizasyonunu
ve ağaç değerlendirme önbelleğini karşılaştıran bir pilot deneydir. Üç yöntem
aynı veri bölümleri ve tohumlarla değerlendirilir:

- **StandardGP:** Lexicase seçimi, nesilsel değiştirme ve elitizm.
- **VJM-GP:** Lexicase seçimi, NSGA-II ile hayatta kalma ve Pareto arşivi.
- **VJM-GP+Cache:** VJM-GP ile aynı algoritma; eğitim ve vicinal veri üzerindeki
  ağaç çıktıları koşu başına bir önbellekte saklanır.

## Yapılanlar ve deney protokolü

Pilot; `547_no2`, `294_satellite_image`, `1028_SWD` ve `574_house_16H` PMLB
veri setlerini, beş tohumu (`0–4`), 200 bireyi ve 100 nesli kullanır. Her
veri seti/tohum/yöntem birleşimi için bir koşu olmak üzere toplam **60 koşu**
vardır. Veriler tohuma göre eğitim ve test kümelerine ayrılır: yeterli örnek
varsa 100 eğitim örneği, aksi halde verinin yarısı kullanılır.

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
```

`pilot.ipynb` etkileşimli çalıştırma sağlar. Notebook normalde `results`
dizinine yazar; `VJM_PILOT_OUTPUT` ile farklı bir dizin, `VJM_PILOT_SMOKE=1`
ile kısa deneme seçilebilir. **Hem komut satırı hem notebook, seçilen çıktı
dizinindeki sonuç dosyalarını yeniden yazar.** Mevcut sonuçları korumak için
farklı bir dizin seçin.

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

| Veri seti | StandardGP test R² | VJM-GP test R² | VJM-GP süresi | Cache süresi | Hızlanma |
| --- | ---: | ---: | ---: | ---: | ---: |
| 547_no2 | 0.327 ± 0.050 | 0.426 ± 0.025 | 26.26 ± 3.39 | 15.16 ± 1.45 | %41.93 ± 4.98 |
| 294_satellite_image | 0.729 ± 0.033 | 0.751 ± 0.021 | 22.10 ± 0.40 | 13.65 ± 0.31 | %38.26 ± 1.39 |
| 1028_SWD | 0.207 ± 0.064 | 0.345 ± 0.028 | 22.07 ± 3.45 | 18.12 ± 2.55 | %17.57 ± 5.26 |
| 574_house_16H | -0.129 ± 0.357 | 0.122 ± 0.060 | 30.75 ± 4.46 | 19.11 ± 4.44 | %37.48 ± 13.52 |

`t_total` eğitimi ve test tahminini içerir, veri yüklemeyi içermez.
`t_eval_X`, `t_eval_Xvic` ve `t_ridge` bileşenlerdir; toplam süreyi
tüketmeleri beklenmez. Süreler donanıma ve çalışma koşullarına bağlıdır.

### Eşli Wilcoxon analizi

R² karşılaştırması **VJM-GP − StandardGP**, süre karşılaştırması
**VJM-GP − VJM-GP+Cache** farkını kullanır; pozitif fark ilgili yöntemin
kazanımıdır. Aşağıda eşli kazanma/kaybetme sayıları ve iki yönlü p-değerleri
gösterilir; tek yönlü değerler rapordadır.

| Veri seti | R² kazanma/kaybetme | R² p | Süre kazanma/kaybetme | Süre p |
| --- | ---: | ---: | ---: | ---: |
| 547_no2 | 5/0 | 0.0625 | 5/0 | 0.0625 |
| 294_satellite_image | 4/1 | 0.1875 | 5/0 | 0.0625 |
| 1028_SWD | 5/0 | 0.0625 | 5/0 | 0.0625 |
| 574_house_16H | 4/1 | 0.125 | 5/0 | 0.0625 |
| Havuzlanmış, n=20 | 18/2 | 0.00002670 | 20/0 | 0.000001907 |

Havuzlanmış test aynı dört veri setinin beşer tohumunu birleştirir; 20 değer
20 bağımsız veri seti değildir. Küçük örneklem, bağımsızlık varsayımı ve
çoklu karşılaştırmalar sonuçların genellenmesini sınırlar.

## Doğrulama

Son çalıştırmada `pytest` kapsamındaki **7 test** ve bağımsız doğrulamadaki
**6 kontrol** geçti. Komutlar:

```powershell
.\.venv\Scripts\python.exe -m pytest -q .\tests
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
| CSV ve Wilcoxon | 60 satırlık CSV'de eşli anahtarlar, cache sayaçları ve cache'li/cache'siz sonuçlar kontrol edildi; eşli ve havuzlanmış testler hesaplandı. |

Negatif kontroller yalnız incelenen veri setleri ve tohumlar için kanıt
sağlar; sızıntı yokluğunun genel matematiksel ispatı değildir.

## Dosyalar

- [`vjm_pilot/`](vjm_pilot/): veri hazırlama, GP, vicinal sentez, amaçlar,
  önbellek ve deney çalıştırıcısı.
- [`pilot.ipynb`](pilot.ipynb): etkileşimli deney ve sonuç görüntüleme.
- [`tests/test_equivalence.py`](tests/test_equivalence.py): birim ve
  eşdeğerlik testleri.
- [`verify_pilot.py`](verify_pilot.py) ve
  [`verification_report.md`](verification_report.md): bağımsız denetim ve
  çıktısı.
- [`results/`](results/): ham CSV, özet CSV ve Markdown/LaTeX tabloları.
