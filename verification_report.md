# Pilot doğrulama raporu

Kaynak ve mevcut CSV değiştirilmeden, bağımsız doğrulama betiği ile çalıştırılmıştır. Ayrıntılar ve hata izleri aşağıdaki gerçek terminal çıktısındadır. Bir negatif kontrolün tek tohumda geçmesi sızıntı yokluğunun matematiksel kanıtı değildir.

| Test | Sonuç |
| --- | --- |
| 1. Veri sızıntısı ve negatif kontrol | GEÇTİ |
| 2. Shadow cache ve tohum izolasyonu | GEÇTİ |
| 3. Birebir eşdeğerlik | GEÇTİ |
| 4. tau=10, mu=inf O2 davranışı | GEÇTİ |
| 5. cProfile | GEÇTİ |
| 6. CSV ve Wilcoxon | GEÇTİ |

## Terminal çıktısı

```text
Python=3.10.11, numpy=2.2.6, scipy=1.15.3, sklearn=1.7.2
CSV SHA256 başlangıç=184737dec28b66cc9f5fe2c31ed7568e6a3c69466aa2a77705dcc2d16e8b0d4c; BLAS threads=1

--- 1. Veri sızıntısı ve negatif kontrol ---
Statik izleme (mevcut modül yolu; notebook run_pilot.run kullanır):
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
  sürümüyle üretildiği yalnız bu statik incelemeyle doğrulanamaz.
İç CV scaler doğrulaması: eğitim kat boyutları=[80, 80, 80, 80, 80]; X/y scaler ortalamaları yalnız kat eğitiminden.

--- Negatif kontrol 547_no2 StandardGP ---
547_no2 StandardGP: test_r2=-0.50220743903993537; threshold=0.05

--- Negatif kontrol 547_no2 VJM-GP ---
547_no2 VJM-GP: test_r2=-0.19374860735622801; threshold=0.05

--- Negatif kontrol 294_satellite_image StandardGP ---
294_satellite_image StandardGP: test_r2=-0.68679500946234184; threshold=0.05

--- Negatif kontrol 294_satellite_image VJM-GP ---
294_satellite_image VJM-GP: test_r2=-0.52611750369800858; threshold=0.05
SONUÇ 1. Veri sızıntısı ve negatif kontrol: GEÇTİ

--- 2. Shadow cache ve tohum izolasyonu ---
seed=0: start_cache=0, hits=6383, misses=1532, total=7915, unique=1532
seed=1: start_cache=0, hits=5728, misses=1538, total=7266, unique=1538
Shadow: checked_hits=12111, max_abs_diff=0
SONUÇ 2. Shadow cache ve tohum izolasyonu: GEÇTİ

--- 3. Birebir eşdeğerlik ---

--- 547_no2 ---
547_no2 cv_r2: plain=0.52215973148155; cache=0.52215973148155; equal=True
547_no2 test_r2: plain=0.41296163105987926; cache=0.41296163105987926; equal=True
547_no2 o1: plain=0.39687418081276166; cache=0.39687418081276166; equal=True
547_no2 o2: plain=0.03796582770972198; cache=0.03796582770972198; equal=True
547_no2 total_tree_evals: plain=24419; cache=24419; equal=True
547_no2 trees: plain=('aq(neg(mul(c0x1.7d3abbbdb12e0p-5,sub(x6,sub(sub(sub(sub(min(c-0x1.e25559fe50b6cp-2,sub(x2,x3)),x0),x1),sub(x0,x1)),sub(aq(x0,sub(min(c-0x1.e25559fe50b6cp-2,sub(c0x1.c7da3e8b2d200p-8,x0)),x0)),x2))))),sub(c0x1.9e77c85620dc6p-1,x2))', 'sub(sub(x2,sub(mul(aq(x0,x0),sub(x0,c-0x1.bf387cb415e08p-2)),x1)),sub(x0,x2))', 'min(c-0x1.e25559fe50b6cp-2,sub(x2,x3))'); cache=('aq(neg(mul(c0x1.7d3abbbdb12e0p-5,sub(x6,sub(sub(sub(sub(min(c-0x1.e25559fe50b6cp-2,sub(x2,x3)),x0),x1),sub(x0,x1)),sub(aq(x0,sub(min(c-0x1.e25559fe50b6cp-2,sub(c0x1.c7da3e8b2d200p-8,x0)),x0)),x2))))),sub(c0x1.9e77c85620dc6p-1,x2))', 'sub(sub(x2,sub(mul(aq(x0,x0),sub(x0,c-0x1.bf387cb415e08p-2)),x1)),sub(x0,x2))', 'min(c-0x1.e25559fe50b6cp-2,sub(x2,x3))'); equal=True
547_no2 predictions max_abs_diff=0; array_equal=True

--- 1028_SWD ---
1028_SWD cv_r2: plain=-0.09516311994507262; cache=-0.09516311994507262; equal=True
1028_SWD test_r2: plain=0.3650824158793696; cache=0.3650824158793696; equal=True
1028_SWD o1: plain=0.6222429934259819; cache=0.6222429934259819; equal=True
1028_SWD o2: plain=2.604146174303201e-32; cache=2.604146174303201e-32; equal=True
1028_SWD total_tree_evals: plain=15606; cache=15606; equal=True
1028_SWD trees: plain=('add(aq(sub(sub(neg(x9),x2),x2),c-0x1.140c2b328cd6cp-2),sub(add(aq(sub(neg(x9),x4),c-0x1.140c2b328cd6cp-2),sub(sub(c-0x1.63ad00661248cp-1,x7),x4)),x8))', 'sub(neg(c0x1.b9fd263bb9630p-4),abs(c0x1.84b9bb6538ce0p-5))'); cache=('add(aq(sub(sub(neg(x9),x2),x2),c-0x1.140c2b328cd6cp-2),sub(add(aq(sub(neg(x9),x4),c-0x1.140c2b328cd6cp-2),sub(sub(c-0x1.63ad00661248cp-1,x7),x4)),x8))', 'sub(neg(c0x1.b9fd263bb9630p-4),abs(c0x1.84b9bb6538ce0p-5))'); equal=True
1028_SWD predictions max_abs_diff=0; array_equal=True
SONUÇ 3. Birebir eşdeğerlik: GEÇTİ

--- 4. tau=10, mu=inf O2 davranışı ---
cv_r2=-0.095163119945072622, tau=10, mu=inf, test_r2=0.33738755459058933
Nesil 0 başlangıç popülasyonu, diğerleri NSGA-II sonrası sağ kalanlar.
generation | proportion(O2>1e-12) | min | median | max
 0 | 0.335000 | 9.3056563908446026e-66 | 1.0895356211217973e-33 | 2315906.831219879
 1 | 0.080000 | 9.3056563908446026e-66 | 9.3056563908446026e-66 | 0.56790158476516372
 2 | 0.055000 | 9.3056563908446026e-66 | 9.3056563908446026e-66 | 0.12223093533785467
 3 | 0.020000 | 9.3056563908446026e-66 | 9.3056563908446026e-66 | 0.46442756072554836
 4 | 0.090000 | 9.3056563908446026e-66 | 9.3056563908446026e-66 | 0.56576892460998784
 5 | 0.050000 | 9.3056563908446026e-66 | 9.3056563908446026e-66 | 0.54137228176407814
 6 | 0.065000 | 9.3056563908446026e-66 | 9.3056563908446026e-66 | 0.60158785321368924
 7 | 0.065000 | 9.3056563908446026e-66 | 9.3056563908446026e-66 | 0.48379385385066809
 8 | 0.065000 | 9.3056563908446026e-66 | 9.3056563908446026e-66 | 0.48379385385066809
 9 | 0.075000 | 9.3056563908446026e-66 | 9.3056563908446026e-66 | 0.49277952517641543
10 | 0.060000 | 9.3056563908446026e-66 | 9.3056563908446026e-66 | 0.30323525113231431
11 | 0.065000 | 9.3056563908446026e-66 | 9.3056563908446026e-66 | 0.089738426806189472
12 | 0.050000 | 9.3056563908446026e-66 | 9.3056563908446026e-66 | 0.089738426806189472
13 | 0.095000 | 9.3056563908446026e-66 | 9.3056563908446026e-66 | 0.31567471741654679
14 | 0.090000 | 9.3056563908446026e-66 | 2.4681995943537668e-34 | 0.17691222381136185
15 | 0.130000 | 9.3056563908446026e-66 | 9.3826642528962073e-34 | 0.17691222381136185
16 | 0.150000 | 9.3056563908446026e-66 | 1.3334657452451124e-33 | 0.15393774944192368
17 | 0.170000 | 9.3056563908446026e-66 | 1.3015092260213981e-33 | 0.15393774944192368
18 | 0.175000 | 9.3056563908446026e-66 | 1.3015092260213981e-33 | 0.15393774944192365
19 | 0.170000 | 9.3056563908446026e-66 | 1.1198878256555094e-33 | 0.18615522957553438
20 | 0.235000 | 9.3056563908446026e-66 | 3.251451228611751e-33 | 0.18615522957553438
Başlangıçtaki max O2 bağımsız=2315906.831219879; kayıtlı=2315906.831219879; tau*O2=23159068.312198788
Arşiv seçimi: count=55, best O1=0.64782288186823778, O2=1.6509552965773482e-32, O1+tau*O2=0.64782288186823778; min-O1 O1=0.52329979954967465, O2=0.18615522957553438, O1+tau*O2=2.3848520953050185
Yorum: mu sonsuzken vicinal.py:67-72 kabul sınırını kaldırır; O2 doğrusal karışımdan karesel sapmadır, mu sınırı ihlali değildir. NSGA-II O2'yi ikinci amaç olarak kullanır; son seçim arşivde O1+tau*O2 en küçüğüdür (vjm_gp.py:91-100). Bu yumuşak amaç, bütün gelecekteki seçimler için O2<=1e-12 garantilemez.
SONUÇ 4. tau=10, mu=inf O2 davranışı: GEÇTİ

--- 5. cProfile ---
test_r2=0.3975515872729769; t_fit=5.435681; t_eval_X=0.341498; t_eval_Xvic=0.347117; t_ridge=0.411779; fit_remainder=4.335287
         7125922 function calls (6841444 primitive calls) in 5.414 seconds

   Ordered by: cumulative time
   List reduced from 593 to 10 due to restriction <10>

   ncalls  tottime  percall  cumtime  percall filename:lineno(function)
        1    0.027    0.027    5.436    5.436 vjm_gp.py:53(fit)
    12000    1.691    0.000    2.732    0.000 objectives.py:39(lexicase)
     6200    0.049    0.000    1.552    0.000 vjm_gp.py:27(_evaluate)
   780268    0.124    0.000    0.923    0.000 {method 'min' of 'numpy.ndarray' objects}
   826104    0.859    0.000    0.859    0.000 {method 'reduce' of 'numpy.ufunc' objects}
   780268    0.119    0.000    0.799    0.000 _methods.py:46(_amin)
     6200    0.006    0.000    0.791    0.000 vjm_gp.py:28(<listcomp>)
    13052    0.025    0.000    0.785    0.000 cache.py:18(evaluate)
        1    0.000    0.000    0.714    0.714 vjm_gp.py:118(_make_vicinal)
        1    0.005    0.005    0.714    0.714 vicinal.py:22(synthesize)



Ek: öz-süreye göre ilk 10 (çağrılan fonksiyonlar hariç):
         7125922 function calls (6841444 primitive calls) in 5.414 seconds

   Ordered by: internal time
   List reduced from 593 to 10 due to restriction <10>

   ncalls  tottime  percall  cumtime  percall filename:lineno(function)
    12000    1.691    0.000    2.732    0.000 objectives.py:39(lexicase)
   826104    0.859    0.000    0.859    0.000 {method 'reduce' of 'numpy.ufunc' objects}
    32253    0.148    0.000    0.355    0.000 _type_check_impl.py:373(nan_to_num)
     6200    0.137    0.000    0.404    0.000 objectives.py:16(ridge_loocv)
   780268    0.124    0.000    0.923    0.000 {method 'min' of 'numpy.ndarray' objects}
   780268    0.119    0.000    0.799    0.000 _methods.py:46(_amin)
     6200    0.107    0.000    0.161    0.000 _linalg.py:1639(svd)
      600    0.082    0.000    0.165    0.000 _classes.py:231(_fit)
     3600    0.079    0.000    0.153    0.000 _classes.py:506(predict)
       61    0.074    0.001    0.182    0.003 objectives.py:52(nondominated_fronts)



Not: cProfile etkinleştirme ve shadow olmayan ayrı koşu süreleri ölçümü etkiler; kümülatif süreler iç içedir ve toplanamaz. t_fit farkı duvar saati artık süresidir, fonksiyonların salt öz-süreleriyle özdeş değildir.
SONUÇ 5. cProfile: GEÇTİ

--- 6. CSV ve Wilcoxon ---
Yön: R2=VJM-GP-StandardGP; time=VJM-GP-VJM-GP+Cache. Pozitif fark kazanım; sıfır beraberlik. Tek yönlü H1: fark > 0.
Wilcoxon: scipy.varsayılan zero_method=wilcox, method=auto; bağımsızlık varsayımı ve çoklu karşılaştırma dikkate alınmalı.
dataset | comparison | n | wins/losses/ties | p(greater) | p(two-sided)
547_no2 | R2 | 5 | 5/0/0 | 0.03125 | 0.0625
547_no2 | time | 5 | 5/0/0 | 0.03125 | 0.0625
294_satellite_image | R2 | 5 | 4/1/0 | 0.09375 | 0.1875
294_satellite_image | time | 5 | 5/0/0 | 0.03125 | 0.0625
1028_SWD | R2 | 5 | 5/0/0 | 0.03125 | 0.0625
1028_SWD | time | 5 | 5/0/0 | 0.03125 | 0.0625
574_house_16H | R2 | 5 | 4/1/0 | 0.0625 | 0.125
574_house_16H | time | 5 | 5/0/0 | 0.03125 | 0.0625
POOLED | R2 | 20 | 18/2/0 | 1.33514404297e-05 | 2.67028808594e-05
POOLED | time | 20 | 20/0/0 | 9.53674316406e-07 | 1.90734863281e-06
Pooled n=20, dört farklı veri setindeki beş tohumun eşli farklarını birleştirir; bunlar bağımsız veri setleri değildir ve genel p-değeri veri seti düzeyinde genelleme kanıtı değildir.
SONUÇ 6. CSV ve Wilcoxon: GEÇTİ

CSV SHA256 bitiş=184737dec28b66cc9f5fe2c31ed7568e6a3c69466aa2a77705dcc2d16e8b0d4c; unchanged=True

ÖZET
1. Veri sızıntısı ve negatif kontrol: GEÇTİ
2. Shadow cache ve tohum izolasyonu: GEÇTİ
3. Birebir eşdeğerlik: GEÇTİ
4. tau=10, mu=inf O2 davranışı: GEÇTİ
5. cProfile: GEÇTİ
6. CSV ve Wilcoxon: GEÇTİ
```
