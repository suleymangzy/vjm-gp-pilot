# Keşifsel ek havuz: yükleyici engeli

İlk taramada dört farklı aile sağlanmadığından, kullanıcı onayıyla eşikler ve
aile kuralı korunarak PMLB gerçek-dünya havuzunun genişletilmesi araştırıldı.
Bu ek araştırma keşifseldir; ilk protokolün ön-kayıtlı sonucu değildir.
Burada yalnız katalog ve kaynak meta verileri kontrol edildi; ek adayların
ET/Ridge veya GP skorları hesaplanmadı.

Kurulu `pmlb 1.0.1.post3` regresyon listesinde önceki 58'den başka 64 ad
bulunur. Bunların 62'si Friedman `fri_` sentetikleridir; geri kalan
[`banana`](https://raw.githubusercontent.com/EpistasisLab/pmlb/master/datasets/banana/metadata.yaml)
ve
[`titanic`](https://raw.githubusercontent.com/EpistasisLab/pmlb/master/datasets/titanic/metadata.yaml)
PMLB veri kümesi meta verisine göre sınıflandırmadır. Bunlar kullanıcı
tarafından istenen gerçek-dünya regresyon havuzuna girmemektedir.

Güncel PMLB GitHub
[özetinde](https://raw.githubusercontent.com/EpistasisLab/pmlb/master/pmlb/all_summary_stats.tsv)
kurulu regresyon listesinin dışında yeni adlar da vardır. Örneğin
[`auto_insurance_price`](https://raw.githubusercontent.com/EpistasisLab/pmlb/master/datasets/auto_insurance_price/metadata.yaml)
ve
[`nikuradse_1`](https://raw.githubusercontent.com/EpistasisLab/pmlb/master/datasets/nikuradse_1/metadata.yaml)
meta verileri gerçek-dünya regresyon kaynakları belirtir. Ancak mevcut
`pmlb.fetch_data` bu adları tanımadığından `ValueError: Dataset not found in
PMLB.` üretir. Dolayısıyla mevcut yükleyici koşulu korunarak ek bir uygun
aday taranamaz. Kullanıcı bu nedenle ortak yükleyicinin güncel resmî PMLB
veri setlerini destekleyecek şekilde genişletilmesini onayladı.

## Ek tarama öncesi kilitlenen keşifsel protokol

Kaynak, PMLB GitHub deposunun
[`7c1f4bdc00136dc2e55c87fa6b8ba6e8af6d1a68`](https://github.com/EpistasisLab/pmlb/tree/7c1f4bdc00136dc2e55c87fa6b8ba6e8af6d1a68)
sürümündeki `pmlb/all_summary_stats.tsv` regresyon adlarıdır. Kurulu eski
regresyon listesi, `_deprecated_` adları ve sentetik `feynman_` ve `strogatz_`
ailesinin tamamı çıkarılır. Feynman verileri sentetik fizik modelleridir;
Strogatz verileri simüle edilmiş dinamik sistemlerdir. Kalan 18 ad aşağıdadır.
Her adın aynı sürümdeki PMLB `metadata.yaml` dosyası ayrıca okunur; `task`
regression değilse veya açıklama/anahtar kelimelerde önceki protokolün
sentetik/yapay/simülasyon filtresi eşleşirse aday dışlanır. Kaynağı doğrulanamayan
veya yüklenemeyen aday için hata kaydedilir ve seçim kilitlenmez.

<!-- CANDIDATES START -->
```text
auto_insurance_losses
auto_insurance_price
first_principles_absorption
first_principles_bode
first_principles_hubble
first_principles_ideal_gas
first_principles_kepler
first_principles_leavitt
first_principles_newton
first_principles_planck
first_principles_rydberg
first_principles_schechter
first_principles_supernovae_zg
first_principles_supernovae_zr
first_principles_tully_fisher
nikuradse_1
nikuradse_2
solar_flare
```
<!-- CANDIDATES END -->

Önceki protokolün N=100, tarama tohumları, CV, ölçekleme, modeller, eşikler,
bağ sıralaması ve aile tekrarı kuralı değişmez. `auto_insurance_*` önceki
`auto_price` ailesi; `nikuradse_*` tek aile; `first_principles_supernovae_*`
tek ailedir. Diğer yeni adlar ayrı ailelerdir. Önceki ön-tarama adayları ve
yeni adaylar aynı ΔR²_NL sırasına birlikte konur ve ilk dört farklı uygun
aile seçilir. Kaynak meta verileri, kat skorları, iki protokolün karmaları ve
seçim gerekçeleri kaydedilir. Ek tarama keşifseldir: ilk taramanın sonucu
görüldükten sonra kararlaştırılmıştır.

## Seçim sonucu

Ek tarama öncesi protokol SHA-256: `8168d280dd4cd68ce8f18eb9386784ccfae1b0bae0e2f67960ac81dad76ebac6`.

| Sıra | Veri seti | Kaynak tarama | Aile | ET CV R² | Ridge CV R² | ΔR²_NL |
| ---: | --- | --- | --- | ---: | ---: | ---: |
| 1 | 197_cpu_act | original | cpu | 0.869271 | -0.234741 | 1.104012 |
| 2 | nikuradse_2 | extension | nikuradse | 0.945389 | -0.035434 | 0.980824 |
| 3 | 201_pol | original | 201_pol | 0.763804 | -0.041468 | 0.805272 |
| 4 | first_principles_supernovae_zr | extension | supernovae | 0.990221 | 0.353348 | 0.636873 |

Tüm adaylar ve dışlama nedenleri `results/dataset_screening_extended.csv` dosyasındadır.
