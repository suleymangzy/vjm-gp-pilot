# VJM-GP doğrusallık denetimi

İncelenen koşu: 20; τ=10: 12; τ=10 ve O2<1e-12: 8; bunlardan eğitim ve testte R²≥0.9999: 8.

OLS, ham eğitim özelliklerinden kırpılmamış VJM-GP tahminlerine uydurulur; eğitim ve test R² değerlerinin ikisi de eşik üzerinde olmalıdır. CSV'deki r2_linear_approx bu iki R²'nin küçüğüdür; birleştirilmiş R² ayrı sütundadır. R² tanımsızsa model doğrusal olarak işaretlenmez. Kalıntılar orijinal hedef ölçeğindedir.

Ağaçlar standartlaştırılmış girişlerde, Ridge katsayıları ve kesişim standartlaştırılmış hedef ölçeğindedir. Yapısal sınıflama korunumlu bir sözdizimsel denetimdir; ara işlemlerdeki sayısal güvenlik kırpmaları küresel doğrusallığı engelleyebilir. Ayrıntılar CSV ve selected_models JSON dosyalarındadır.

| Veri seti | Seed | τ | O2 | Eğitim R² | Test R² | Maks. kalıntı | Etkin doğrusal |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 547_no2 | 0 | 1 | 0.07149 | 0.801721 | 0.753831 | 1.049 | False |
| 547_no2 | 1 | 10 | 3.742e-32 | 1 | 1 | 2.53131e-14 | True |
| 547_no2 | 2 | 10 | 4.637e-32 | 1 | 1 | 1.5099e-14 | True |
| 547_no2 | 3 | 1 | 0.0575 | 0.877641 | 0.843426 | 0.876419 | False |
| 547_no2 | 4 | 1 | 0.09316 | 0.811074 | 0.790067 | 1.44587 | False |
| 294_satellite_image | 0 | 1 | 0.04644 | 0.92087 | 0.871522 | 3.81615 | False |
| 294_satellite_image | 1 | 1 | 0.03134 | 0.949532 | 0.856123 | 5.11005 | False |
| 294_satellite_image | 2 | 1 | 0.05732 | 0.909387 | 0.643863 | 5.74552 | False |
| 294_satellite_image | 3 | 1 | 0.02716 | 0.967281 | 0.836252 | 3.7463 | False |
| 294_satellite_image | 4 | 1 | 0.03447 | 0.943067 | 0.845035 | 3.96731 | False |
| 1028_SWD | 0 | 10 | 2.604e-32 | 1 | 1 | 1.77636e-15 | True |
| 1028_SWD | 1 | 10 | 2.46e-32 | 1 | 1 | 1.77636e-15 | True |
| 1028_SWD | 2 | 10 | 5.023e-32 | 1 | 1 | 1.33227e-15 | True |
| 1028_SWD | 3 | 10 | 3.734e-32 | 1 | 1 | 5.32907e-15 | True |
| 1028_SWD | 4 | 10 | 0.0003221 | 0.999758 | 0.999644 | 0.0396781 | False |
| 574_house_16H | 0 | 10 | 0.0009377 | 0.998848 | 0.997909 | 55570.2 | False |
| 574_house_16H | 1 | 10 | 2.197e-32 | 1 | 1 | 0.000432289 | True |
| 574_house_16H | 2 | 10 | 3.242e-32 | 1 | 1 | 2.08803e-05 | True |
| 574_house_16H | 3 | 10 | 0.0004707 | 0.999583 | 0.999148 | 80922 | False |
| 574_house_16H | 4 | 10 | 0.006247 | 0.982422 | 0.977227 | 371424 | False |
