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

## Doğrulama durumu

Notebook JSON yapısı ve kaynak/config eşleşmeleri yerelde kontrol edildi.
Notebook içinde kalem kaldırma ve yüzde kesme için örnek kontroller bulunur.
Süre ölçümü hücreleri ilk kontrollerde yerelde çalıştırılmadı.
Kullanıcı Colab Tesla T4 koşusunu tamamlayıp `../timing-report.json` dosyasını
paylaştı. Hesaplar ve kaynak eşleşmeleri kontrol edildi; sonuçlar
`TIMING_SONUCLARI.md` içinde. Ana eğitimin test doğruluğu
`../models/test-report.json` dosyasında ve proje inceleme notlarında bulunur.

## Kaynaklar

- [Colab FAQ: kaynaklar ve oturumlar](https://research.google.com/colaboratory/faq.html)
- [PyTorch CUDA zamanlama](https://docs.pytorch.org/docs/stable/notes/cuda.html)
- [Quick, Draw! veri kümesi](https://github.com/googlecreativelab/quickdraw-dataset)
