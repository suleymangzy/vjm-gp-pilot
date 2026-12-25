# Doğrusal olmayan veri seti seçim protokolü

## Ön-tarama öncesinde kilitlenen kurallar

Bu bölüm ön-tarama sonuçları üretilmeden kilitlenmiştir. Bu, kamuya açık ve
zaman damgalı bir ön-kayıt değil, depo içi yerel bir kayıttır. Seçimde
StandardGP, VJM-GP ve VJM-GP+Cache sonuçları kullanılmaz.

**Kaynak ve aday havuzu:** Zhang ve arkadaşları, *Enhancing Generalization in
Evolutionary Feature Construction for Symbolic Regression through Vicinal
Jensen Gap Minimization*, [arXiv:2602.01510](https://arxiv.org/html/2602.01510),
Ek Tablo XIII'ün yalnızca veri seti kimlikleri. Makalede 58 veri seti gerçek
dünya PMLB setleri olarak tanımlanır ve Friedman sentetikleri dışlanır.
Tablodaki 58 kimlik kurulu PMLB regresyon adlarıyla eşleştirilmiştir. Makale
58 seti gerçek dünya olarak tanımlasa da OpenML,
[`564_fried`](https://www.openml.org/api/v1/json/data/564) setini Friedman
sentetiği, [`215_2dplanes`](https://www.openml.org/api/v1/json/data/215) ve
[`1191_BNG_pbc`](https://www.openml.org/api/v1/json/data/1191) setlerini
yapay olarak tanımlar; [`229_pwLinear`](https://www.openml.org/api/v1/json/data/229)
sentetik etiketi taşır. Kullanıcı kararıyla bilinen tüm yapay/sentetik
setler çıkarılacaktır. Mevcut dört pilot seti ve Friedman sentetiği
listeden çıkarılmıştır; aşağıdaki liste, kaynak doğrulaması öncesindeki
potansiyel havuzdur.

<!-- CANDIDATES START -->
```text
1027_ESL
1029_LEV
1030_ERA
1089_USCrime
1096_FacultySalaries
1191_BNG_pbc
1193_BNG_lowbwt
1196_BNG_pharynx
1199_BNG_echoMonths
1201_BNG_breastTumor
1203_BNG_pwLinear
1595_poker
192_vineyard
195_auto_price
197_cpu_act
201_pol
207_autoPrice
210_cloud
215_2dplanes
218_house_8L
225_puma8NH
227_cpu_small
228_elusage
229_pwLinear
230_machine_cpu
344_mv
4544_GeographicalOriginalofMusic
485_analcatdata_vehicle
503_wind
505_tecator
519_vinnie
522_pm10
523_analcatdata_neavote
527_analcatdata_election2000
529_pollen
537_houses
542_pollution
556_analcatdata_apnea2
557_analcatdata_apnea1
560_bodyfat
561_cpu
562_cpu_small
573_cpu_act
659_sleuth_ex1714
663_rabe_266
665_sleuth_case2002
666_rmftsa_ladata
678_visualizing_environmental
687_sleuth_ex1605
690_visualizing_galaxy
695_chatfield_4
706_sleuth_case1202
712_chscase_geyser1
```
<!-- CANDIDATES END -->

**Kaynak doğrulaması:** Tüm potansiyel adaylar için OpenML veri kümesi API'sinin
`tag` ve `description` alanları taranır. `synthetic`, `artificial` veya
`simulated` etiketi; adında `BNG_` bulunması; ya da açıklamada bağımsız kelime
olarak `synthetic`, `synthetically`, `artificial`, `artificially`, `simulated`
veya `simulation` bulunması dışlama nedenidir. Büyük/küçük harf dikkate
alınmaz. Bu ihtiyatlı kural bağlamdan bağımsızdır ve gerçek veri setlerini de
dışlayabilir. API veya
meta veri hatası bilinmeyen kaynak olarak kaydedilir ve aday seçilmez.
Kaynak doğrulaması yalnız meta verilere dayanır; kontrol edilen açıklama ve
etiketler kaydedilir. Bu otomatik kontrol, bilinmeyen ya da yanlış belgelenmiş
sentetik setlerin olmadığını garanti etmez.

İlk tarama tamamlanmadan, `225_puma8NH` açıklamasındaki "synthetically
generated" ifadesinin önceki dar metin filtresince kaçırıldığı fark edildi.
Kullanıcının bilinen sentetikleri dışlama kararına uymak için bu bölüm
düzeltildi ve tarama baştan başlatıldı; ilk koşunun sayısal skorları seçimde
kullanılmadı. Düzeltme, bağımsız ve zaman damgalı bir ön-kayıt anlamına gelmez.

**Örnekleme ve skor:** Her aday `pmlb.fetch_data` ile pilot yükleyicisindeki
gibi yüklenir; sonlu olmayan değerler reddedilir. En az 200 satır ve en fazla
50 özellik gerekir. Her tarama tohumu `100,101,102,103,104` için pilotun
`train_test_split(train_size=100, random_state=seed)` bölmesinin yalnız 100
eğitim örneği kullanılır. Her 100 örnekte iki model aynı
`KFold(n_splits=5, shuffle=True, random_state=seed)` katlarıyla değerlendirilir.
Her katın eğitim kısmında özellik ve hedef için ayrı `StandardScaler` fit
edilir; tahminler hedefin özgün ölçeğine döndürülür ve kırpılmaz. Modeller:
`ExtraTreesRegressor(n_estimators=100, random_state=seed, n_jobs=1)` ve
`RidgeCV(alphas=np.logspace(-3,4,30))`. Her modelin 25 kat skorunun aritmetik
ortalaması alınır; `ΔR²_NL = mean(ET R²) - mean(Ridge R²)`.

**Eşikler:** `mean(ET R²) >= 0.55`, `ΔR²_NL >= 0.10`, `n >= 200`, `d <= 50`
ve mevcut yükleyici ile başarılı, sonlu veri ve CV. Yükleme veya CV hataları
tabloya açık hata olarak kaydedilir; başarısız aday seçilmez.

**Aileler ve sıralama:** Bağımsızlığı korumak için `BNG`, `analcatdata`,
`sleuth`, `visualizing` öneklerinin her biri tek aile; `cpu`, `cpu_act`,
`cpu_small`, `machine_cpu` bir aile; `house_8L` ve `houses` bir aile;
`auto_price` ve `autoPrice` bir aile; `pwLinear` ve `BNG_pwLinear` BNG
ailesidir. Diğer adların her biri ayrı ailedir. Koşulları sağlayanlar azalan
ΔR²_NL, eşitlikte artan tam PMLB adına göre sıralanır. Bu sırada daha önce
seçilen bir aile tekrarlanmadan ilk dört aday alınır. Dörtten az aile varsa
seçim başarısız sayılır; eşikler değiştirilmez.
