# Colab'da eğitim süresini ölçme

`01_colab_sure_olcumu.ipynb` dosyasını Colab'a yükleyin, çalışma zamanından GPU
seçin ve hücreleri sırayla çalıştırın. Veri veya kategori dosyalarını elle
yüklemeniz gerekmez; notebook 20 kategoriyi ve kaynak kontrol değerlerini içerir.

## Bu notebook ne yapar?

- Atanan GPU'yu, RAM'i ve Python/PyTorch/CUDA sürümlerini raporlar.
- 20 standart NPZ arşivini doğrudan Colab'ın yerel diskine indirir; kaynak
  boyutlarını ve MD5 değerlerini doğrular. Toplam yaklaşık 195 MB.
- Her arşivi ayrı açıp eğitimden 1.000, doğrulamadan 100 çizim seçer. Test
  dizilerini yüklemez. Resmî veri bölmeleri korunur.
- Kalem kaldırma geçişlerini dışarıda tutarak çizilen yol uzunluğuna göre
  %25, %50, %75 ve %100 örneklerini oluşturur. Yalnızca görülen kısmı ölçekler.
- Küçük, 64×64 girişli bir CNN ile FP32 eğitim hızını ölçer. İlk 20 adım
  ısınmadır; sonraki 150 adım süre hesabına girer. GPU zamanlamasında CUDA
  senkronizasyonu kullanılır. Görüntü oluşturma ve veri taşıma süreye dahildir.
- Dört aşamanın doğrulama hızını ayrıca ölçer. 200.000 ve 1.400.000 çizimlik
  eğitimler için 10/20/30 tur sürelerini tahmin eder.
- Donanım, sürümler, ayarlar, kaynak sayıları, hız ve bellek bilgilerini
  `timing-report.json` olarak indirilebilir biçimde saklar.

Bu kısa koşu nihai model veya doğruluk raporu üretmez. Eğitim örneklerinde
birkaç ağırlık güncellemesi yapılması, modelin eğitiminin tamamlandığı anlamına
gelmez. Asıl eğitim sıfırdan ve kaydedilmiş deney ayarlarıyla başlatılmalıdır.

## Tahmin nasıl yorumlanır?

Bir eğitim turunda her çizim rastgele seçilen tek bir tamamlanma oranıyla
kullanılır. Dört aşama için dört ayrı model eğitilmez. Doğrulamada ise 50.000
çizimin her biri dört aşamada değerlendirilir.

Tablodaki tahmin, ölçülen eğitim ve doğrulama hızını ölçekler. Tam veri
dönüştürme, indirme, model kaydetme, kesintiler ve uzun dönem disk/oturum
yükündeki değişimler ayrıca hesaba katılmalıdır. İlk gerçek turdan sonra süre
yeniden hesaplanmalıdır. Model, ön işleme, çözünürlük, batch size veya hassasiyet
değişirse ölçüm tekrarlanmalıdır. Tur sayısı ve başarı oranı hız ölçümünden
belirlenemez; bunlar öğrenme eğrileriyle değerlendirilecektir.

Örneğin doğrulama dahil bir tur 10 dakika ölçülürse 20 tur yaklaşık 3 saat
20 dakika eder. Bu bir hesap örneğidir; henüz ölçülmüş eğitim süremiz değildir.

## Kaggle’da ana eğitim

1. `02_kaggle_egitim.ipynb` dosyasını Kaggle’a içe aktarın. Bir GPU seçin ve
   açık Quick, Draw! arşivlerinin indirilebilmesi için **Internet** ayarını açın.
2. **Save Version → Save & Run All** seçin. Notebook kısa bir kontrol turu
   yapar ve başarılı olursa aynı çalıştırmada ana eğitime geçer.
3. **Output → main/** altında `inference.zip` ve `test-report.json` dosyalarını
   alın. Öngörülen oturum süresi sonraki tura yetmezse sürüm bir kontrol
   noktasıyla tamamlanır. Bu durumda `main/checkpoint.pt` dosyasını yeni
   oturuma girdi olarak ekleyip tam yolunu `RESUME_CHECKPOINT` alanına yazın.
   Batch size ve diğer eğitim ayarlarını aynı tutun.

Kayıt her tamamlanan turda yazılır. Oturum beklenmedik biçimde kapanırsa
önceki tamamlanmış sürümün çıktısını kullanın. Kaggle GPU kotanızı hesap
ayarlarından görebilirsiniz. [Kaggle Notebook belgeleri](https://www.kaggle.com/docs/notebooks)

En fazla 20 tur çalışır. Dört tur boyunca ortalama doğrulama top-1
başarısı iyileşmezse durur. En iyi tur seçildikten sonra test verisi açılır.
Son oturumun Output bölümündeki `main/` klasöründe:

- `training-report.json` tur sürelerini ve doğrulama sonuçlarını içerir.
- `accuracy.csv`, `accuracy.png` ve `test-report.json` dört tamamlanma
  aşamasının test sonuçlarını ve sınıf karışıklıklarını verir.
- `inference.zip` yerel arayüz için ağırlıkları, sınıfları, seslendirme
  metinlerini ve ortak çizim ön işlemesini içerir.

Notebook, `training/` altındaki modüllerden `python scripts/build_kaggle_notebook.py`
ile yeniden oluşturulabilir. Yerelde küçük bir CPU denemesinde resmi NPZ okuma,
kalem kaldırma ve kısmi çizim, checkpoint ile devam, test raporu ve model paketi
doğrulandı. Kaggle ana eğitimi 18 turda tamamlandı ve 14. turdaki model seçildi.
Model ve test raporu `models/` klasörüne alındı.

## 50 sınıf denemesi

`03_kaggle_50_sinif_deneme.ipynb` dosyasını Kaggle’a yükleyin. GPU ve
Internet’i açıp **Save Version → Save & Run All** seçin. Notebook mevcut
20 sınıflı modeli içerir. Sınıf başına 5.000 eğitim ve 500 doğrulama çizimiyle
dört tur deneme yapar. Ana uygulamanın modeli ve 20 sınıflık test raporu
bu çalıştırmadan etkilenmez.

**Output → experiment-50 → trial-report.json** içinde eski modelin ve 50
sınıflı modelin eski 20 sınıfta aynı doğrulama örnekleriyle hesaplanan
Top-1/Top-3 sonuçları, yeni 30 ve tüm 50 sınıfın sonuçları ile sık karışan
sınıflar yer alır. Hesaplar çizimin %25, %50, %75 ve %100’ü için ayrıdır.
Eski 20 sınıfın Top-1 sonucunu dört aşamada koruyan bir tur varsa bunların
arasından genel doğruluğu en yüksek olan seçilir. Bu koşulu sağlayan tur
yoksa genel doğruluğu en yüksek tur raporlanır ve durum belirtilir.
Resmî test bölmesi aday seçimi için kullanılmaz.

Notebook'u yeniden oluşturmak için
`python scripts/build_kaggle_experiment_50.py` çalıştırın.

## 50 sınıflı ana eğitim

`04_kaggle_50_sinif_ana_egitim.ipynb` dosyasını Kaggle’a yükleyin. **GPU** ve
**Internet** ayarlarını açıp **Save Version → Save & Run All → Save** seçin.
**Versions** listesinde koşu göründüğünde tarayıcıyı kapatabilirsiniz. Notebook
gömülü 20 sınıflı modeli kullanır, veri arşivlerini indirir ve ana eğitime
doğrudan başlar. Sınıf başına 70.000 eğitim, 2.500 doğrulama ve 2.500 test
çizimi kullanılır. Deneme listesindeki `donut`, `chair` ve `hammer` yerine
sırasıyla `tooth`, `paper clip` ve `hedgehog` kullanılır.

Eski modelin tahminleri, eski sınıf örneklerinde yeni modele eğitim hedefi
olarak da verilir. Doğrulamada eski 20 sınıfın Top-1 doğruluğunu dört aşamada
koruyan turlar önceliklidir. Bu koşulu sağlayan bir tur çıkmazsa tüm 50 sınıf
için ortalama Top-1’i en yüksek tur seçilir. Resmî test bölmesi tur seçiminden
sonra değerlendirilir.

Tamamlanan sürümde **Output → cizgi-main-50.zip** dosyasını indirin. ZIP,
`main-50/` klasöründeki model paketini, JSON raporlarını, kategori listesini,
grafikleri ve son `checkpoint.pt` dosyasını içerir. Test raporu çizginin %25,
%50, %75 ve %100’ünde eski 20 sınıfı iki modelle aynı çizimlerde karşılaştırır
ve yeni 30 ile tüm 50 sınıfın Top-1 ve Top-3 sonuçlarını verir. Eğitim oturum
bütçesine ulaşırsa ZIP içindeki `checkpoint.pt` dosyasını yeni oturuma girdi
olarak ekleyip tam yolunu `RESUME_CHECKPOINT` alanına yazın. Notebook’u yeniden
oluşturmak için `python scripts/build_kaggle_main_50.py` çalıştırın.

**Output → main-50 → figures** altında çizimin dört aşaması, Top-1/Top-3
test doğruluğu, eski 20 sınıfın karşılaştırması, eğitim eğrileri ve en sık
karışan sınıflar 300 DPI PNG ve PDF olarak bulunur. Oturum bir kontrol
noktasında durursa örnek çizim ve o ana kadarki eğitim eğrileri üretilir.
Mevcut ana eğitim raporlarından grafikleri yeniden oluşturmak için
`python training/report_figures.py <rapor-klasörü>` çalıştırın. Bu klasöre
`training-report.json` ile `test-report.json` dosyalarını koyun.

## Doğrulama durumu

Notebook JSON yapısı ve kaynak/config eşleşmeleri yerelde kontrol edildi.
Notebook içinde kalem kaldırma ve yüzde kesme için örnek kontroller bulunur.
Süre ölçümü hücreleri ilk kontrollerde yerelde çalıştırılmadı.
Colab Tesla T4 süre ölçümleri `TIMING_SONUCLARI.md` içinde. 20 sınıflı modelin
test sonuçları `../models/test-report.json` dosyasındadır. 50 sınıflı eğitim
20 turda tamamlandı ve 17. tur seçildi. Dört aşamadaki test sonuçları
`../models/main-50/test-report.json` dosyasındadır.

## Kaynaklar

- [Colab FAQ: kaynaklar ve oturumlar](https://research.google.com/colaboratory/faq.html)
- [PyTorch CUDA zamanlama](https://docs.pytorch.org/docs/stable/notes/cuda.html)
- [Quick, Draw! veri kümesi](https://github.com/googlecreativelab/quickdraw-dataset)
