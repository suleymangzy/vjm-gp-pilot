| Grup | Veri Seti | τ | Standart GP Süre (sn) | VJM-GP Süre (sn) | VJM-GP+Önbellek Süre (sn) | Hızlanma (%) | Önbellek İsabet Oranı (%) | Standart GP R² | VJM-GP R² | VJM-GP+Cache R² | RidgeCV Test R² |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| original_4 | 547_no2 | 4.60 ± 4.93 | 18.69 ± 2.12 | 26.26 ± 3.39 | 15.16 ± 1.45 | 41.93 ± 4.98 | 83.83 ± 3.37 | 0.327 ± 0.050 | 0.426 ± 0.025 | 0.426 ± 0.025 | 0.458 ± 0.024 |
| original_4 | 294_satellite_image | 1.00 ± 0.00 | 15.87 ± 0.99 | 22.10 ± 0.40 | 13.65 ± 0.31 | 38.26 ± 1.39 | 87.41 ± 3.26 | 0.729 ± 0.033 | 0.751 ± 0.021 | 0.751 ± 0.021 | 0.690 ± 0.026 |
| original_4 | 1028_SWD | 10.00 ± 0.00 | 14.68 ± 1.67 | 22.07 ± 3.45 | 18.12 ± 2.55 | 17.57 ± 5.26 | 71.74 ± 8.30 | 0.207 ± 0.064 | 0.345 ± 0.028 | 0.345 ± 0.028 | 0.354 ± 0.028 |
| original_4 | 574_house_16H | 10.00 ± 0.00 | 14.05 ± 1.94 | 30.75 ± 4.46 | 19.11 ± 4.44 | 37.48 ± 13.52 | 66.26 ± 16.04 | -0.129 ± 0.357 | 0.122 ± 0.060 | 0.122 ± 0.060 | 0.154 ± 0.006 |
| nonlinear_4 | 197_cpu_act | 1.00 ± 0.00 | 17.82 ± 2.98 | 34.32 ± 6.42 | 19.27 ± 0.71 | 42.54 ± 8.88 | 80.58 ± 5.52 | 0.886 ± 0.129 | 0.966 ± 0.006 | 0.966 ± 0.006 | 0.796 ± 0.063 |
| nonlinear_4 | nikuradse_2 | 1.00 ± 0.00 | 20.26 ± 4.66 | 37.33 ± 4.89 | 20.76 ± 1.78 | 44.01 ± 5.06 | 80.49 ± 5.80 | 0.971 ± 0.004 | 0.967 ± 0.006 | 0.967 ± 0.006 | -0.019 ± 0.019 |
| nonlinear_4 | 201_pol | 1.00 ± 0.00 | 26.11 ± 2.68 | 38.96 ± 7.94 | 17.99 ± 2.51 | 52.91 ± 7.31 | 85.24 ± 2.09 | 0.767 ± 0.040 | 0.802 ± 0.072 | 0.802 ± 0.072 | 0.385 ± 0.074 |
| nonlinear_4 | first_principles_supernovae_zr | 1.00 ± 0.00 | 24.29 ± 2.03 | 58.23 ± 15.01 | 25.06 ± 4.78 | 56.10 ± 5.63 | 88.11 ± 4.05 | 0.984 ± 0.032 | 0.995 ± 0.004 | 0.995 ± 0.004 | 0.477 ± 0.028 |

### VJM-GP − RidgeCV: eşli Wilcoxon

Pozitif fark VJM-GP kazanımıdır; tek yönlü alternatif fark > 0.
Birleştirilmiş test veri seti/tohum çiftlerini havuzlar; tohumlar bağımsız veri setleri değildir. SciPy Wilcoxon varsayılanları kullanılır; çoklu karşılaştırma düzeltmesi yoktur.

| Veri seti | n | Kazanım/kayıp/beraberlik | p (tek yönlü) | p (çift yönlü) |
| --- | ---: | ---: | ---: | ---: |
| 547_no2 | 5 | 0/5/0 | 1 | 0.0625 |
| 294_satellite_image | 5 | 5/0/0 | 0.03125 | 0.0625 |
| 1028_SWD | 5 | 2/3/0 | 0.6875 | 0.8125 |
| 574_house_16H | 5 | 1/4/0 | 0.90625 | 0.3125 |
| 197_cpu_act | 5 | 5/0/0 | 0.03125 | 0.0625 |
| nikuradse_2 | 5 | 5/0/0 | 0.03125 | 0.0625 |
| 201_pol | 5 | 5/0/0 | 0.03125 | 0.0625 |
| first_principles_supernovae_zr | 5 | 5/0/0 | 0.03125 | 0.0625 |
| original_4 | 20 | 8/12/0 | 0.662889 | 0.701181 |
| nonlinear_4 | 20 | 20/0/0 | 9.53674e-07 | 1.90735e-06 |
| Birleştirilmiş | 40 | 28/12/0 | 1.42158e-05 | 2.84317e-05 |

### Grup özetleri

Değerler veri seti/tohum çiftleri üzerinden ortalama ± örnek standart sapmasıdır; havuzlanmış tohumlar bağımsız veri setleri değildir.
Hızlanma oranı eşli önbelleksiz/önbellekli süre oranıdır.

| Grup | Veri seti | n | RidgeCV test R² | StandardGP test R² | VJM-GP test R² | Cache test R² | τ dağılımı | Hızlanma oranı | Hızlanma (%) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: |
| original_4 | 4 | 20 | 0.414 ± 0.199 | 0.284 ± 0.357 | 0.411 ± 0.234 | 0.411 ± 0.234 | 1:8, 10:12 | 1.56 ± 0.26 | 33.81 ± 12.06 |
| nonlinear_4 | 4 | 20 | 0.410 ± 0.302 | 0.902 ± 0.109 | 0.932 ± 0.085 | 0.932 ± 0.085 | 1:20 | 2.01 ± 0.35 | 48.89 ± 8.64 |
| Birleştirilmiş | 8 | 40 | 0.412 ± 0.253 | 0.593 ± 0.408 | 0.672 ± 0.316 | 0.672 ± 0.316 | 1:28, 10:12 | 1.78 ± 0.38 | 41.35 ± 12.87 |

### Gruplara göre eşli Wilcoxon

Pozitif süre farkı önbelleğin daha hızlı olduğunu gösterir; tek yönlü alternatif fark > 0.

| Karşılaştırma | n | Kazanım/kayıp/beraberlik | p (tek yönlü) | p (çift yönlü) |
| --- | ---: | ---: | ---: | ---: |
| original_4: VJM-GP − RidgeCV R² | 20 | 8/12/0 | 0.662889 | 0.701181 |
| original_4: VJM-GP − StandardGP R² | 20 | 18/2/0 | 1.33514e-05 | 2.67029e-05 |
| original_4: VJM-GP − Cache süre | 20 | 20/0/0 | 9.53674e-07 | 1.90735e-06 |
| nonlinear_4: VJM-GP − RidgeCV R² | 20 | 20/0/0 | 9.53674e-07 | 1.90735e-06 |
| nonlinear_4: VJM-GP − StandardGP R² | 20 | 9/11/0 | 0.194188 | 0.388376 |
| nonlinear_4: VJM-GP − Cache süre | 20 | 20/0/0 | 9.53674e-07 | 1.90735e-06 |
| Birleştirilmiş: VJM-GP − RidgeCV R² | 40 | 28/12/0 | 1.42158e-05 | 2.84317e-05 |
| Birleştirilmiş: VJM-GP − StandardGP R² | 40 | 27/13/0 | 1.42158e-05 | 2.84317e-05 |
| Birleştirilmiş: VJM-GP − Cache süre | 40 | 40/0/0 | 9.09495e-13 | 1.81899e-12 |
