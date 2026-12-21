# İlk Colab süre ölçümü

Kaynak: `../timing-report.json`. Koşu tarihi: 17 Aralık 2026, 15:56 UTC.

## Ölçülenler

- GPU: Tesla T4; görünür GPU belleği 14,56 GiB, RAM 12,67 GiB.
- Model: `small_cnn_v1`, 64×64 giriş, FP32, batch size 128, veri yükleyici işçisi 0.
- 20 ısınma adımından sonra 150 adımda 19.104 çizim işlendi.
- Ölçüm süresi: 10,411 saniye; eğitim hızı: 1.834,995 çizim/saniye.
- PyTorch'un raporladığı tepe ayrılmış tensor belleği: 385,97 MiB.
  Bu sayı toplam GPU bellek kullanımı veya GPU işlemci kullanım yüzdesi değildir.
- İndirme ve dosya kontrolü 5,32 saniye; arşiv açma ve küçük örnek seçimi 13,68 saniye.
- 20 kategorinin tamamında 70.000 eğitim / 2.500 doğrulama kaydı raporlandı.
  Kategori adları, kaynak boyutları ve MD5 değerleri yerel kaynak listesiyle eşleşiyor.
- Test dizileri yüklenmedi; doğruluk oranı hesaplanmadı.

150 adımda 19.200 yerine 19.104 çizim işlenmesi veri yükleyicinin tur sonundaki
küçük grubu da kullanmasıyla tutarlı. Hız hesabında gerçek çizim sayısı kullanıldı.

## Yeniden hesaplanan süreler

Her eğitim çizimi bir turda tek bir rastgele tamamlanma oranıyla kullanılıyor.
Her tur sonunda 50.000 doğrulama çizimi dört aşamada değerlendiriliyor.

| Eğitim çizimi | Eğitim/tur | Doğrulama/tur | Toplam/tur | 10 tur | 20 tur | 30 tur |
| --- | --- | --- | --- | --- | --- | --- |
| 200.000 | 1,82 dk | 1,62 dk | 3,44 dk | 34 dk | 1 sa 9 dk | 1 sa 43 dk |
| 1.400.000 | 12,72 dk | 1,62 dk | 14,34 dk | 2 sa 23 dk | 4 sa 47 dk | 7 sa 10 dk |

Formül: `tur süresi = eğitim çizimi / eğitim hızı + dört aşamanın doğrulama süresi`.
Rapordaki yuvarlatılmış saat değerleriyle yeniden hesaplanan sonuçlar tutarlı.

## Yorum ve sonraki deney

Bu donanım ve küçük modelle standart NPZ kümesinin tamamında eğitim yapmak
süre bakımından makul görünüyor. Ana eğitim için ilk plan en fazla 20 tur;
doğrulama başarısı ilerlemeyi bıraktığında erken durdurma ve en iyi modeli
saklama kullanılmalı. Kısa bir işlev kontrolünün ardından 1,4 milyon çizimlik
eğitime geçilebilir. Sınıflar veya model test sonuçlarına bakılarak seçilmemeli.

Süreler tam eğitimin ölçümü değil, yaklaşık 10 saniyelik kısa koşudan yapılan
ölçekleme. Tam veri dönüştürme, uzun dönem disk okuma, kayıt yazma, kesintiler
ve oturum yükü bu ölçümle doğrulanmadı. İlk tam tur bittiğinde süre ve bellek
yeniden ölçülmeli. Model veya veri hazırlama değişirse tahmin de güncellenmeli.

%75 doğrulama, tam çizimden daha yavaş ölçülmüş. Bu tek başına GPU sorunu
göstermiyor: kısmi çizimde çizgiler boyunca kesim hesabı yapılırken tam çizim
bu kesim döngüsünü atlıyor. Kesin işlem darboğazı için ayrıca profil gerekir.

Ana eğitim notebook'u `02_kaggle_egitim.ipynb` olarak hazırlandı. Tek çalıştırma
kısa kontrolü ve 20 tura kadar ana eğitimi içerir. Kaggle’da ilk tam tur,
atanan GPU ve gerçek veri hattı için yeni tahmini verecek.
Gerekli tur sayısı doğrulama eğrisiyle belirlenecek.
