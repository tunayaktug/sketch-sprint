# Quick, Draw! — İlk inceleme

İnceleme tarihi: 17 Aralık 2026.

## Yerel kopya

- Kaynak: https://github.com/googlecreativelab/quickdraw-dataset
- Konum: `quickdraw-dataset/`
- Dal: `master`
- Commit: `5fe6c0a910b3732bc3db7639d3c9e7c287617f2f`
- GitHub deposu 11 Mart 2025'te arşivlenmiş.

Klonlanan depo; veri erişim belgeleri, kategori listesi ve ayrıştırıcı örnekleri
içeriyor. Oyun arayüzü, model eğitimi, tahmin servisi, hazır model ağırlıkları ve
asıl veri dosyaları burada bulunmuyor. Veriler Google Cloud Storage'dan ayrıca
indiriliyor.

## Depodaki parçalar

| Dosya | İşlev |
| --- | --- |
| `quickdraw-dataset/README.md` | Veri şemaları, indirme adresleri ve ilgili projeler |
| `quickdraw-dataset/categories.txt` | 345 sınıfın adları |
| `quickdraw-dataset/examples/binary_file_parser.py` | Binary dosyaları çizim çizim okuyan Python örneği |
| `quickdraw-dataset/examples/nodejs/simplified-parser.js` | NDJSON okuma örneği |
| `quickdraw-dataset/examples/nodejs/binary-parser.js` | Binary okuma örneği |
| `quickdraw-dataset/examples/nodejs/ndjson.md` | Filtreleme ve altküme çıkarma örnekleri |

## Veri nasıl temsil ediliyor?

Kaynak veri yaklaşık 50 milyon çizim içeriyor. Ham NDJSON'da her satır bir
çizim; sınıf, kimlik, ülke, oluşturulma zamanı, oyunun tanıma sonucu ve kalem
hareketlerini içeriyor. Bir kalem hareketi, kalem kaldırılana kadarki noktalar
dizisi. Ham biçimde her harekette x, y ve zaman dizileri var.

| Biçim | Özellik | Projemizde olası kullanım |
| --- | --- | --- |
| Ham `.ndjson` | Koordinatlar ve nokta zamanları | Çizim sürecini incelemek |
| Sadeleştirilmiş `.ndjson` | Zaman bilgisi yok; koordinatlar 0–255 aralığında | Vektörleri göstermek ve işlemek |
| `.bin` | Sadeleştirilmiş verinin ikili gösterimi | Daha kompakt veri okuma |
| Bitmap `.npy` | 28×28 gri tonlu görüntüler | Görüntü tabanlı sınıflandırma |
| Sketch-RNN `.npz` | Sıralı kalem hareketleri ve hazır veri bölmeleri | Sıralı çizim sınıflandırma girdisi; ayrıca üretici modeller |

Sketch-RNN altkümesinde sınıf başına 70.000 eğitim, 2.500 doğrulama ve 2.500 test
örneği var. Örnekler `stroke-3` biçiminde `(Δx, Δy, kalem_kaldırma)` dizileri;
modelin veri yükleyicisi bunları bitiş durumunu da içeren `stroke-5` biçimine
çeviriyor.

## Netleşen ders projesi

Kullanıcı çizim alanında bir nesne çizecek; model çizim ilerledikçe nesneyi
tahmin edecek. Kapsam sınırlı sayıda kategori olacak. Rapor, çizimlerin %25,
%50, %75 ve %100'ü görülünce elde edilen doğrulukları karşılaştıracak.

Bu hedef bir sınıflandırma problemi. Sketch-RNN'in özgün sürümü çizim üreten
bir sıralı VAE; bizim hedefimiz için bir çizim sınıflandırıcısı gerekiyor.
Veri hazırlama, eğitim, değerlendirme, model kaydı ve arayüz kodunu yazacağız.

Önerilen başlangıç kapsamı (henüz uygulanmadı):

1. 20 kategori ve her kategoriden dengeli bir örnek altkümesi seçmek.
2. Eğitim kaynağı olarak hazır Sketch-RNN `.npz` dosyalarını kullanmak.
   Hazır bitmapler çizim sırasını içermediğinden kısmi çizim deneyine yetmez.
3. Başlangıç modeli olarak kısmi vektörleri görüntüye çeviren küçük bir CNN
   kullanmak. Dersin RNN şartı varsa aynı girdileri bir LSTM/GRU ile sınıflandırmak.
4. Çizim alanı, temizleme/bitirme düğmeleri ve ilk üç tahmini sunan arayüz yapmak.
5. Aşama bazında sonuçları CSV, tablo ve grafik olarak dışa aktarmak.

## 20 kategori ve ilk veri adımı

Kullanıcının son kararıyla kapsam 20 kategoriye çıkarıldı. İlk aday listesi
`config/categories.json` dosyasında; sınıf kimlikleri, Türkçe adlar ve İngilizce
sesli tahmin cümleleri birlikte tutuluyor.

| Veri kümesindeki ad | Türkçe ad | Veri kümesindeki ad | Türkçe ad |
| --- | --- | --- | --- |
| airplane | Uçak | guitar | Gitar |
| apple | Elma | house | Ev |
| banana | Muz | ice cream | Dondurma |
| bicycle | Bisiklet | key | Anahtar |
| butterfly | Kelebek | lightning | Şimşek |
| car | Araba | mushroom | Mantar |
| clock | Saat | scissors | Makas |
| envelope | Zarf | star | Yıldız |
| eyeglasses | Gözlük | t-shirt | Tişört |
| fish | Balık | umbrella | Şemsiye |

Bu liste biçim çeşitliliğine dayanıyor; ölçülmüş bir "en başarılı 20 sınıf"
listesi değil. Araba/kamyon/otobüs veya kupa/fincan gibi yakın sınıfları birlikte
almamak başlangıç tercihi. İlk %25'te ortak çizgi ve daireler hâlâ belirsiz olabilir.
Sınıf seçimi doğrulama verisindeki karışıklıklarla gözden geçirilmeli; son test
kümesi üzerinden kategori veya eşik seçilmemeli.

Google Cloud Console'dan tek tek dosya indirip sohbete yüklemek gerekmiyor.
Açık dosyalara kimlik doğrulamasız HTTPS üzerinden erişilebiliyor. Örneğin:
`https://storage.googleapis.com/quickdraw_dataset/full/simplified/apple.ndjson`.
Paylaşılan `full/raw` klasöründe zamanlı ham veri var. Sıralı x/y verisiyle
yapılan ilk erişim ve görsel kontrol için `full/simplified` kullanıldı. Eğitim
kaynağı hazır Sketch-RNN `.npz` dosyaları olacak; pilot NDJSON kayıtları bu
eğitim veya test kümeleriyle birleştirilmeyecek. Sadeleştirme çizim geometrisini
yaklaşık korur; deneyde veri sürümü açıkça belirtilmeli.

`scripts/Get-QuickDrawPilot.ps1`, her kategorinin ilk 100 çizimini tüm dosyayı
indirmeden alıyor. Toplam 2.000 çizim doğrulandı; kayıtlar yaklaşık 0,86 MB.
Filtreleme uygulanmadı, `recognized=false` kayıtlar da korundu. Bu ilk kayıtlar
rastgele seçilmediğinden eğitim veya test başarısı ölçmek için kullanılmayacak.

- Veri: `data/pilot/samples-100/*.ndjson`
- Kaynak adresleri, kayıt sayıları ve SHA-256: `data/pilot/samples-100/manifest.json`
- Her sınıftan ilk 6 çizim: `data/pilot/samples-100/preview.html`
- Görsel örnek tablosu: `data/pilot/samples-100/contact-sheet.png`

Yeniden çalıştırma (kalıcı sistem ayarı değiştirmez):

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\Get-QuickDrawPilot.ps1 -SamplesPerCategory 100
```

## Eğitim verisi ve kaynak kullanımı

Eğitim planı README'deki standart Sketch-RNN NPZ bölmelerini koruyacak:

| Bölme | Kategori başına | 20 kategori toplamı |
| --- | ---: | ---: |
| Eğitim (`train`) | 70.000 | 1.400.000 |
| Doğrulama (`valid`) | 2.500 | 50.000 |
| Test (`test`) | 2.500 | 50.000 |
| Toplam | 75.000 | 1.500.000 |

Bu sayılar README'nin tanımladığı kaynak bölmeleridir; veri yükleme sırasında
her dosyanın gerçek sayıları ve biçimi ayrıca doğrulanacak. NPZ içeriği yeniden
80/10/10 oranında karıştırılmayacak. İlk eğitim denemesi yalnızca `train`
içinden sabit tohumla seçilen sınıf başına 10.000 çizimle yapılabilir; sonrasında
aynı bölmeler korunarak 70.000'e çıkılabilir. Test son model için saklanacak.

20 kategorinin dosya boyutları Google Cloud Storage nesne listesinden sorgulandı:

| Dosya grubu | Dosya sayısı | Sıkıştırılmış toplam boyut |
| --- | ---: | ---: |
| Standart `.npz` | 20 | 194.928.341 bayt; yaklaşık 195 MB |
| `.full.npz` | 20 | 347.411.461 bayt; yaklaşık 347 MB |

Tam dosya adları, boyutlar, kaynak MD5 değerleri ve sorgu zamanı
`data/metadata/sketchrnn-file-sizes.json` içinde. Bunlar indirme boyutları;
RAM veya GPU belleği ihtiyacını ifade etmiyor. `.full.npz` grubunun bütün
kategorilerindeki kayıt sayıları henüz okunmadı. Yapı kontrolü için indirilen
`star.npz` başlıklarında 70.000 / 2.500 / 2.500; `star.full.npz` başlıklarında
119.153 / 2.500 / 2.500 kayıt görüldü. Her ikisinde `train.npy`, `valid.npy`,
`test.npy` ve nesne dizisi (`|O`) başlıkları var. ZIP/NPY başlıkları okundu;
pickle içeriği yüklenmedi. Rapor: `data/schema-check/archive-inspection.json`.
Standart ve full dosyalar
örtüşme kontrolü olmadan birleştirilmeyecek.

Yerel kaynak kontrolünde yaklaşık 7,7 GiB toplam fiziksel RAM
ve RTX 3050 Laptop GPU / 4 GiB ekran kartı belleği görüldü. Süre ölçümü Colab
üzerinde yapıldı. Ana eğitim için Kaggle GPU, çizim arayüzü ve canlı tahmin
için yerel bilgisayar kullanılacak. Bellek yönetimi atanan eğitim donanımına
göre ayarlanacak:

- Arşivler kategori kategori işlenip daha sonra diskten parça parça okunabilecek
  diziler ve indekslere dönüştürülecek. Sıkıştırılmış, nesne dizileri içeren
  NPZ'lerde `mmap_mode` kullanmak tek başına bu sorunu çözmez.
- Bütün çizimleri, dolgulu sıraları veya dört tamamlanma yüzdesini aynı anda
  RAM'e açmak yerine kısmi sürümler ihtiyaç oldukça oluşturulacak.
- Başlangıçta küçük bir model kullanılacak. Colab süre ölçümünde 128 çizimlik
  gruplar deneniyor; bellek ve süre ölçümüne göre ayarlanacak.
- Eğitimden sonra uygulama yalnızca model ağırlıklarını, sınıf adlarını ve
  ön işleme ayarlarını yükleyecek. Veri kümesi kullanıcı arayüzüne taşınmayacak.

Daha fazla eğitim çizimi, model mimarisi sabitken canlı tahmini doğrudan
yavaşlatmaz. Eğitim süresini artırır; sonuçtaki doğruluğu iyileştireceği ise
doğrulama sonuçlarıyla değerlendirilir. Standart 70.000 eğitim örneği/sınıf ile
başlamak uygun; `.full.npz` ancak öğrenme eğrileri ek verinin yararını gösterirse
değerlendirilebilir. Standart veriyle Kaggle ana eğitimi 18 tur sonunda
tamamlandı. Kullanıcının paylaştığı logdaki tur süreleri toplamı yaklaşık
177 dakika. Bu süre ilk veri hazırlığını ve son test koşusunu içermiyor.

NPZ biçimine uymak özgün Sketch-RNN üretici modelini eğitmeyi zorunlu kılmaz.
Sıralı `stroke-3` girdisinden 20 nesne sınıfı çıkaran bir sınıflandırıcı kurulacak.
Kalem kaldırma işareti doğru yorumlanmalı; bir satırdaki işaret sonraki noktaya
geçişte kalemin kalkacağını belirtir. Yol uzunluğuna bu geçişler dahil edilmemeli.
Canlı girdiler de aynı ölçekleme ve sadeleştirme hattından geçirilecek.

İlk süre ölçümü için `notebooks/01_colab_sure_olcumu.ipynb` hazırlandı.
Gerçek veriden küçük örneklerle
ön işleme, GPU eğitimi ve dört aşamalı doğrulama hızını ölçüp toplam eğitim
süresini hesaplıyor. Test dizilerini açmıyor; model doğruluğu raporu üretmiyor.
İndirme ve küçük örnek açma süreleri ayrı kaydediliyor. Kullanıcı notebook'u
Colab Tesla T4 üzerinde çalıştırıp `timing-report.json` dosyasını paylaştı.
1.835 çizim/saniye eğitim hızı ölçüldü. Aynı hızla 1,4 milyon çizim için,
dört aşamalı doğrulama dahil 20 tur yaklaşık 4 saat 47 dakika hesaplanıyor.
Bu, yaklaşık 10 saniyelik hız ölçümünden ölçeklendi; ilk tam turda yeniden
kontrol edilecek. Test dizileri açılmadı ve doğruluk hesaplanmadı.
Hesaplar ve 20 kaynağın kontrol değerleri doğrulandı. Ayrıntılar
`notebooks/TIMING_SONUCLARI.md`, kullanım ve sınırlar `notebooks/README.md` içinde.

`notebooks/02_kaggle_egitim.ipynb` kısa kontrolü ve ana eğitimi aynı
çalıştırmada yürütüyor. Her turda checkpoint yazılıyor. Tamamlanan bir Kaggle
sürümü sonraki oturuma girdi verilebiliyor. Ana eğitim üst sınırı 20 tur.
Her eğitim çizimi tur başına tek bir rastgele
tamamlanma oranıyla görülüyor. Tek model dört aşamada değerlendiriliyor.
Kaggle koşusunda 1.400.000 eğitim ve 50.000 doğrulama çizimi kullanıldı.
Dört aşamanın ortalama ilk tahmin doğruluğuna göre 14. tur seçildi. Dört
tur boyunca iyileşme olmayınca eğitim 18. turda durdu.

## Sesli tahmin davranışı

Kullanıcı çizdikçe tahmin değişebilir. Arayüzde ilk üç tahmin gösterilir;
ses yalnızca kararlı bir tahmin değişikliği olduğunda ve kısa bir bekleme
aralığıyla çalışır. Aynı sınıf art arda okutulmaz. Belirsizlikte "I'm not sure
yet", nesne tahmininde "I think it is an apple" gibi ifadeler kullanılabilir.
Eşikler doğrulama verisinde ayarlanır; düşük güvenli örnekler ana doğruluk
hesabından çıkarılarak başarı oranı yükseltilmez.

"I see a line" başlangıçta bir şekil yorumu olabilir; nesne listesine `line`
eklenmedi. Böyle bir yorum, 20 sınıflı modelin nesne tahmini gibi sunulmamalı.
Model her çizimi sonunda doğru bilecek diye bir garanti verilemez.

**Çizgi** arayüzü `web/` klasöründe, yerel tahmin servisi `serve.py` dosyasında.
Türkçe karşılama ekranından İngilizce görev kelimesine ve 30 saniyelik çizim
tahtasına geçilir. Tahta kalem, fare ve dokunmatik giriş kabul eder. Silgi
tuvalde kalan çizgileri günceller. Boş tuval tahmini ve sesi sıfırlar.
Yeni tahmin kısa bir süre kararlı kaldığında tarayıcı onu İngilizce okur.
Ses panoda açılıp kapatılabilir.

İlk 2.000 örnekle eğitilen pilot model, canlı tahmin akışını denemeye yarar.
`models/inference.zip` eklenip sunucu yeniden başlatıldığında uygulama ana modeli
yükler. `models/test-report.json` aynı test çizimlerinin dört aşamadaki
doğruluğunu Deney sonuçları ekranına taşır. Tur sonu ekranı kullanıcının tek
çizimine ait dört tahmini gösterir.

## %25, %50 ve %75 nasıl ölçülecek?

Önerilen ölçü, kalem kağıttayken çizilen toplam yol uzunluğu. Nokta sayısı
kaydetme sıklığına ve sadeleştirmeye; süre ise duraklamalara bağlı. Yol uzunluğu
bu etkenlere daha az duyarlı ve sadeleştirilmiş veriyle hesaplanabilir.

- Her kalem hareketinin içindeki ardışık noktaların Öklid uzaklıkları toplanır.
- Kalem kaldırılarak iki hareket arasında yapılan geçiş mesafesi eklenmez.
- Noktalar özgün sırayla gezilir. Toplam uzunluğun istenen yüzdesine ulaşılan
  yerde kesilir; gerekirse son çizgi parçasının üzerinde ara nokta hesaplanır.
- Sonuç, görüntünün rastgele bir bölgesini kesmek değil, çizim sürecinin ilk kısmıdır.
- Kullanılan veri sürümü raporda belirtilir; sadeleştirme uzunluğu bir miktar değiştirir.
- Toplam uzunluğu sıfır olan kayıtlar belirlenmiş bir kuralla dışarıda tutulur.

Canlı çizimde son uzunluk önceden bilinemez. Tahminler kullanıcı çizdikçe
güncellenir; yüzde bazlı karşılaştırma tamamlanmış test çizimlerini ve kullanıcı
kayıtlarını tekrar oynatarak yapılır.

## Deney ve raporlama kuralları

Önce çizimler eğitim/doğrulama/test kümelerine ayrılır, sonra kısmi sürümler
oluşturulur. Aynı çizimin farklı yüzdeleri farklı kümelere düşmemeli. Ön işleme
yalnızca o aşamada görülen noktaları kullanmalı; tam çizimin sonraki noktalarına
başvurmamalı. Eğitimde kısmi çizimler de kullanılabilir; yalnızca tam çizimle
eğitilen model ayrıca karşılaştırma deneyi olarak tutulabilir.

Her aşamada aynı test çizimleri kullanılarak `doğruluk = doğru tahmin / çizim
sayısı` hesaplanır. İlk üç tahminde doğru sınıfın bulunma oranı, sınıf başına
başarı ve tahmin gecikmesi ek çıktılar olabilir. Arayüzdeki bir tahminin model
skoru, test kümesindeki doğruluk oranı olarak sunulmamalı.

| Görülen çizim | Top-1 doğruluk | Top-3 doğruluk |
| --- | --- | --- |
| %25 | %55,05 | %81,82 |
| %50 | %79,07 | %94,39 |
| %75 | %91,07 | %97,97 |
| %100 | %94,71 | %98,43 |

Kaynak: `models/test-report.json`. Dört satırda da aynı 50.000 test çizimi
kullanıldı. Top-1, modelin ilk tahmininde doğru sınıfın bulunma oranı.
Top-3, doğru sınıfın ilk üç tahmin arasında bulunma oranı.

## Uygulamada dikkate alınacak bulgular

- `recognized`, eski oyunun tahmin sonucudur; etiket doğruluğu garantisi sayılmamalı.
- 64 bit `key_id` değerlerini özellikle JavaScript tarafında metin olarak korumak uygun.
- Node örnekleri çizimleri bellekte biriktiriyor. Büyük veri hattında dosyayı
  parça parça işlemek gerekir.
- Python örneği dosya sonunu `struct.error` ile yakalıyor; aynı hata eksik bir
  kayıtta da oluşabileceği için üretim okuyucusunda ayrım yapılmalı.
- Sadeleştirilmiş vektörler sol üste, bitmapler çizimin sınır kutusunun merkezine
  hizalanıyor. Kullanıcı girdisinin ön işlemesi seçilen eğitim biçimiyle eşleşmeli.
- Verinin lisansı CC BY 4.0; örnek kodların başlıkları Apache 2.0 belirtiyor.
  Kendi projemizde kaynak ve lisans atıfları tutulmalı.
- Magenta'daki özgün Sketch-RNN belgeleri TensorFlow 1.0/1.1 ve Python 2.7
  dönemini anlatıyor. Güncel ortam uyumluluğu ayrıca ele alınmalı.

## Bu aşamada doğrulananlar

Klonlama tamamlandı, uzak depo adresi ve commit kaydedildi; kaynak deponun
çalışma ağacı temiz, kategori sayısı 345. Belgeler ve üç ayrıştırıcı incelendi.
Yeni PowerShell betiğinin sözdizimi kontrol edildi; 20 kategoriden 2.000 gerçek
kayıt indirilerek sınıf adı, kimlik, koordinat ve kayıt sayıları doğrulandı.
Betik ikinci kez ağ kullanmadan mevcut dosyaları doğrulayarak tamamlandı.
Görsel örnek tablosu açılıp incelendi. Kaynaktaki `recognized` alanı
Google'ın oyunundaki sonucu gösterir.
20 standart ve 20 full NPZ'nin boyutları sorgulandı; yıldız kategorisinin iki
arşivi yapısal kontrol için yerelde indirildi. Standart 20 NPZ'nin tamamı
Kaggle'da eğitim sırasında kullanıldı. Hazır NPZ bölmeleri korundu.
Kaggle notebook’u ve paketlenen Python kodu doğrulandı. Proje içindeki geçici
Python ortamında küçük bir CPU koşusuyla resmî NPZ okuma, iki oturum arasında
eğitime devam, dört aşamalı test raporu ve model paketi kontrol edildi.
Kaggle çıktı paketindeki model ile test raporu aynı turu (14) ve aynı
20 sınıfı kullanıyor. Yerel tahmin servisi ana modeli yükledi. Dört test
aşamasındaki çizim sayıları ve Top-1 oranları karışıklık matrisleriyle
doğrulandı. Yerel örneklerle canlı tahmin ve dört aşama isteği denendi.

## Kaynaklar

- Quick, Draw! veri belgeleri: https://github.com/googlecreativelab/quickdraw-dataset
- Özgün Sketch-RNN kodu ve veri biçimi: https://github.com/magenta/magenta/tree/main/magenta/models/sketch_rnn
- NDJSON → NPZ dönüşüm örneği: https://github.com/hardmaru/quickdraw-ndjson-to-npz
- Çizim sınıflandırma referansı: https://github.com/tensorflow/docs/blob/master/site/en/r1/tutorials/sequences/recurrent_quickdraw.md
- Açık dosya indirme: https://docs.cloud.google.com/storage/docs/access-public-data
- Ses kuyruğunu iptal etme: https://developer.mozilla.org/en-US/docs/Web/API/SpeechSynthesis/cancel
- Kullanılabilir sesler: https://developer.mozilla.org/en-US/docs/Web/API/SpeechSynthesis/getVoices
- NumPy arşiv yükleme: https://numpy.org/doc/stable/reference/generated/numpy.load.html
