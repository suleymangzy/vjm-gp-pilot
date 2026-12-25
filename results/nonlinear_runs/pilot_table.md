| Grup | Veri Seti | τ | Standart GP Süre (sn) | VJM-GP Süre (sn) | VJM-GP+Önbellek Süre (sn) | Hızlanma (%) | Önbellek İsabet Oranı (%) | Standart GP R² | VJM-GP R² | VJM-GP+Cache R² | RidgeCV Test R² |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| nonlinear_4 | 197_cpu_act | 1.00 ± 0.00 | 17.82 ± 2.98 | 34.32 ± 6.42 | 19.27 ± 0.71 | 42.54 ± 8.88 | 80.58 ± 5.52 | 0.886 ± 0.129 | 0.966 ± 0.006 | 0.966 ± 0.006 | 0.796 ± 0.063 |
| nonlinear_4 | nikuradse_2 | 1.00 ± 0.00 | 20.26 ± 4.66 | 37.33 ± 4.89 | 20.76 ± 1.78 | 44.01 ± 5.06 | 80.49 ± 5.80 | 0.971 ± 0.004 | 0.967 ± 0.006 | 0.967 ± 0.006 | -0.019 ± 0.019 |
| nonlinear_4 | 201_pol | 1.00 ± 0.00 | 26.11 ± 2.68 | 38.96 ± 7.94 | 17.99 ± 2.51 | 52.91 ± 7.31 | 85.24 ± 2.09 | 0.767 ± 0.040 | 0.802 ± 0.072 | 0.802 ± 0.072 | 0.385 ± 0.074 |
| nonlinear_4 | first_principles_supernovae_zr | 1.00 ± 0.00 | 24.29 ± 2.03 | 58.23 ± 15.01 | 25.06 ± 4.78 | 56.10 ± 5.63 | 88.11 ± 4.05 | 0.984 ± 0.032 | 0.995 ± 0.004 | 0.995 ± 0.004 | 0.477 ± 0.028 |

### VJM-GP − RidgeCV: eşli Wilcoxon

Pozitif fark VJM-GP kazanımıdır; tek yönlü alternatif fark > 0.
Birleştirilmiş test veri seti/tohum çiftlerini havuzlar; tohumlar bağımsız veri setleri değildir. SciPy Wilcoxon varsayılanları kullanılır; çoklu karşılaştırma düzeltmesi yoktur.

| Veri seti | n | Kazanım/kayıp/beraberlik | p (tek yönlü) | p (çift yönlü) |
| --- | ---: | ---: | ---: | ---: |
| 197_cpu_act | 5 | 5/0/0 | 0.03125 | 0.0625 |
| nikuradse_2 | 5 | 5/0/0 | 0.03125 | 0.0625 |
| 201_pol | 5 | 5/0/0 | 0.03125 | 0.0625 |
| first_principles_supernovae_zr | 5 | 5/0/0 | 0.03125 | 0.0625 |
| nonlinear_4 | 20 | 20/0/0 | 9.53674e-07 | 1.90735e-06 |
| Birleştirilmiş | 20 | 20/0/0 | 9.53674e-07 | 1.90735e-06 |

### Grup özetleri

Değerler veri seti/tohum çiftleri üzerinden ortalama ± örnek standart sapmasıdır; havuzlanmış tohumlar bağımsız veri setleri değildir.
Hızlanma oranı eşli önbelleksiz/önbellekli süre oranıdır.

| Grup | Veri seti | n | RidgeCV test R² | StandardGP test R² | VJM-GP test R² | Cache test R² | τ dağılımı | Hızlanma oranı | Hızlanma (%) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: |
| nonlinear_4 | 4 | 20 | 0.410 ± 0.302 | 0.902 ± 0.109 | 0.932 ± 0.085 | 0.932 ± 0.085 | 1:20 | 2.01 ± 0.35 | 48.89 ± 8.64 |
| Birleştirilmiş | 4 | 20 | 0.410 ± 0.302 | 0.902 ± 0.109 | 0.932 ± 0.085 | 0.932 ± 0.085 | 1:20 | 2.01 ± 0.35 | 48.89 ± 8.64 |

### Gruplara göre eşli Wilcoxon

Pozitif süre farkı önbelleğin daha hızlı olduğunu gösterir; tek yönlü alternatif fark > 0.

| Karşılaştırma | n | Kazanım/kayıp/beraberlik | p (tek yönlü) | p (çift yönlü) |
| --- | ---: | ---: | ---: | ---: |
| nonlinear_4: VJM-GP − RidgeCV R² | 20 | 20/0/0 | 9.53674e-07 | 1.90735e-06 |
| nonlinear_4: VJM-GP − StandardGP R² | 20 | 9/11/0 | 0.194188 | 0.388376 |
| nonlinear_4: VJM-GP − Cache süre | 20 | 20/0/0 | 9.53674e-07 | 1.90735e-06 |
| Birleştirilmiş: VJM-GP − RidgeCV R² | 20 | 20/0/0 | 9.53674e-07 | 1.90735e-06 |
| Birleştirilmiş: VJM-GP − StandardGP R² | 20 | 9/11/0 | 0.194188 | 0.388376 |
| Birleştirilmiş: VJM-GP − Cache süre | 20 | 20/0/0 | 9.53674e-07 | 1.90735e-06 |
