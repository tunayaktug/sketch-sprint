# Sketch Sprint · Çizgi

**Çizgi**, kullanıcı bir nesneyi çizerken ne çizdiğini tahmin eden bir tarayıcı oyunu ve kısmi çizim tanıma deneyidir. Oyuncu kalem ve silgiyle çizer, model tahminini çizim ilerledikçe günceller. Tur sonunda aynı çizimin ilk **%25**, **%50**, **%75** ve **%100** bölümlerinde hangi tahminlerin geldiği görülebilir.

[Çizgi’yi oyna](https://cizgi.sosyaleski.com.tr/) · [Çizim örnekleri](https://cizgi.sosyaleski.com.tr/#ornekler) · [50 sınıflı test raporu](models/main-50/test-report.json)

| Proje özeti | Değer |
| --- | --- |
| Tahmin edilebilen nesneler | 50 kategori |
| Galeri | Kategori başına 3, toplam 150 gerçek Quick, Draw! çizimi |
| Eğitim | 3.499.999 çizim, 20 tur, seçilen model 17. tur |
| Doğrulama ve test | 125.000 doğrulama ve 125.000 test çizimi |
| Tam çizimde başarı | **%89,33 Top-1**, **%95,83 Top-3** |
| Arayüz ve ses | Türkçe arayüz, iki dilli nesne adları, Türkçe / İngilizce / Sessiz tahmin |
| Standart tur | 30 saniye, fare veya dokunmatik çizim |

## İçindekiler

- [Projenin amacı](#projenin-amacı)
- [Oyun ve arayüz](#oyun-ve-arayüz)
- [Yerel kurulum](#yerel-kurulum)
- [Veri seti ve kategori seçimi](#veri-seti-ve-kategori-seçimi)
- [Çizimi modele hazırlama](#çizimi-modele-hazırlama)
- [Model mimarisi ve eğitim](#model-mimarisi-ve-eğitim)
- [Test sonuçları](#test-sonuçları)
- [Uygulama mimarisi ve API](#uygulama-mimarisi-ve-api)
- [Eğitimi yeniden çalıştırma](#eğitimi-yeniden-çalıştırma)
- [Canlı yayın](#canlı-yayın)
- [Depo düzeni](#depo-düzeni)
- [Kaynaklar ve veri lisansı](#kaynaklar-ve-veri-lisansı)

## Projenin amacı

**Model bir nesneyi tanımak için çizimin ne kadarını görmeli?** Erken tahminin başarısını ölçmek için çizgi uzunluğunun dört aşamasında doğruluğu ayrı ayrı hesapladık. Bu ölçümler modelin hangi aşamada daha tutarlı tahmin verdiğini gösteriyor.

İlk model 20 kategoriyle eğitildi ve daha sonra 50 kategoriye genişletildi. Genişletmenin etkisini ölçmek için iki model, ilk 20 kategoriye ait aynı test çizimleri üzerinde karşılaştırıldı. Oyundaki **Erken Bil** modu bu ölçümü oynanışa taşır.

## Oyun ve arayüz

Oyuncu adını girdikten sonra **Çizmeye geç** ile bir oyun seçilir. Nesneler iki dilde gösterilir. Örneğin `hedgehog (Kirpi)` hedefi ekranda iki adıyla görünür. Çizim tahtasında kalem, silgi, temizleme ve turu bitirme kontrolleri bulunur. Kalem ve silgi için **K** ve **S** kısayolları da kullanılabilir.

| Oyun | Akış | Sonuç |
| --- | --- | --- |
| **Tekli oyun** | 1 nesne ve 30 saniye | Dört aşamanın tahminleri bir arada gösterilir. |
| **3’lü çizim** | Her biri 30 saniyelik 3 görev | Oyun sonundaki özetten her çizim tekrar incelenebilir. |
| **5’li çizim** | Her biri 30 saniyelik 5 görev | Tam çizimlerde kaç hedefin doğru tahmin edildiği gösterilir. |
| **Erken Bil** | 30’ar saniyelik 3 görev | İlk doğru tahmin %25, %50, %75 veya %100’deyse sırasıyla 4, 3, 2 veya 1 puan. Doğru tahmin çıkmazsa 0 puan. En yüksek toplam 12. |
| **Serbest Çizim** | Hedefsiz ve süresiz çizim | Model 50 kategori içinden canlı tahmin yapar. Bitirince dört aşama görüntülenir. |
| **Seri** | 30 saniyeyle başlar. Tam çizim doğru bilinirse sıradaki görev açılır. | Her başarılı turdan sonra süre 3 saniye azalır ve en az 12 saniye olur. İlk başarısız tur seriyi bitirir. |

Tahmin sesi oyun seçerken veya çizim sırasında değiştirilebilir. **Sesi dinle** seçili sesin kısa bir örneğini çalar. Türkçe seçiminde tarayıcının sunduğu doğal sesler önceliklendirilir. Yeni tahmin, seslendirme devam ediyorsa önceki cümlenin bitmesini bekler. Sessiz modda iki dilli tahminler ekranda görünmeye devam eder. Oyuncu adı ve ses tercihi tarayıcıda saklanır. [Tarayıcı seslendirme belgeleri](https://developer.mozilla.org/en-US/docs/Web/API/SpeechSynthesis/getVoices)

Doğru canlı tahminde tahtada kısa bir kutlama görünür. Sonuç kartında ilk doğru aşama ayrıca vurgulanır. Galeride İngilizce veya Türkçe arama yapılabilir, çizimler büyütülebilir ve arama sonuçlarından rastgele örnek açılabilir. [İki dilli kategori listesi](config/gallery_categories.json)

## Yerel kurulum

Depoyu klonla ve komutları proje klasöründe çalıştır. Python **3.11 veya üzeri** kullan. Eğitilmiş 50 sınıflı model depoda bulunur. Yerel oyun tahminleri CPU’da çalışır.

```bash
git clone https://github.com/tunayaktug/sketch-sprint.git
cd sketch-sprint
```

**Windows PowerShell**

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe serve.py
```

**macOS veya Linux**

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python serve.py
```

[Oyunu yerelde aç](http://127.0.0.1:8765/) veya [doğrudan galeriye git](http://127.0.0.1:8765/#ornekler). Sunucu `/api/config` üzerinden yüklü modeli bildirir. Oyun görevleri bu modelin kategori listesinden gelir. **Deney sonuçları** ekranı aynı modelle eşleşen test raporunu kullanır.

## Veri seti ve kategori seçimi

Veri kaynağı Google’ın **Quick, Draw!** veri seti. Eğitimde Sketch-RNN için yayımlanan sınıf başına `.npz` arşivleri kullanılır. Arşivlerde çizimler kalem hareketleri olarak tutulur. Verinin eğitim, doğrulama ve test bölmeleri arşivdeki resmî ayrımla korunur. Galeride ise aynı veri setinden seçilen gerçek çizimler vardır. [Quick, Draw! arşivleri](https://github.com/googlecreativelab/quickdraw-dataset#sketch-rnn-quickdraw-dataset)

| Bölme | Kategori başına kayıt | 20 sınıflı ilk koşu | 50 sınıflı son koşu |
| --- | ---: | ---: | ---: |
| Eğitim | 70.000 | 1.400.000 | 3.499.999 |
| Doğrulama | 2.500 | 50.000 | 125.000 |
| Test | 2.500 | 50.000 | 125.000 |

50 sınıf için eğitim arşivlerinden 3.500.000 kayıt seçildi. Kalemin iz bırakmadığı bir `tooth` kaydı elendikten sonra 3.499.999 çizim kaldı. Kaynak dosyalarının boyutu ve sağlama toplamı arşivler açılmadan önce doğrulanır. [Veri yükleme kodu](training/quickdraw_data.py) · [Arşiv kaynak listesi](config/main_50_sources.json)

İlk 20 kategori genişletilmiş modelde tutuldu. Yeni kategoriler önce sınıf başına 5.000 eğitim ve 500 doğrulama örneği içeren dört turluk bir denemeyle incelendi. Doğrulamadaki karışıklıklara göre üç kategori değiştirildi, ardından tam veriyle ana eğitime geçildi.

| Deneme listesinden çıkan | Son listeye giren |
| --- | --- |
| `donut` | `tooth` · Diş |
| `chair` | `paper clip` · Ataş |
| `hammer` | `hedgehog` · Kirpi |

[50 sınıf deneme notebook’u](notebooks/03_kaggle_50_sinif_deneme.ipynb) · [Son eğitim ayarları](config/main_50.json)

## Çizimi modele hazırlama

Her çizim, kronolojik sırada tutulan kalem izlerinden oluşur. `stroke-3` arşivindeki koordinat farkları biriktirilerek noktalar elde edilir. Kalemin kaldırıldığı yerlerde iz ayrı bir çizgi olarak saklanır.

1. Kalemin yüzeye temas ettiği parçaların Öklid uzunlukları toplanır.
2. İstenen oran toplam uzunlukla çarpılır. Örneğin 400 birimlik çizimin `%25` aşaması ilk 100 birimi gösterir.
3. Kesme noktası iki nokta arasına denk gelirse ara nokta hesaplanır.
4. Görülebilen çizim ortalanır, en-boy oranı korunarak `64 × 64` tek kanallı görüntüye dönüştürülür ve piksel değerleri `[0, 1]` aralığına ölçeklenir.

Aşamalar her özgün çizim kendi veri bölmesine atandıktan sonra üretilir. Böylece bir çizimin kısmi ve tam görünümleri aynı veri bölmesinde kalır. Oyunun çizimlerinden ve eğitim arşivlerinden üretilen görüntüler aynı kesme ve rasterleştirme kodunu kullanır. [Ön işleme kodu](training/sketch_core.py)

![Kalem uzunluğuna göre aynı elma çiziminin yüzde 25, 50, 75 ve 100 görünümleri](docs/images/01-cizimin-asamalari.png)

*Bir elma çiziminin dört aşaması. Yüzdeler kalem temas hâlindeyken biriken çizgi uzunluğunu gösterir.*

## Model mimarisi ve eğitim

Model, `small_cnn_v1` adı verilen bir evrişimli sinir ağıdır. Girdi gri tonlu çizimdir. Çıkışta her kategori için bir skor üretilir ve en yüksek skorlu üç kategori gösterilir.

| Katman grubu | İşlem | Çıkış |
| --- | --- | --- |
| Girdi | Tek kanallı raster çizim | `1 × 64 × 64` |
| Evrişim 1 | 32 adet `3 × 3` filtre, ReLU, `2 × 2` max pooling | `32 × 32 × 32` |
| Evrişim 2 | 64 adet `3 × 3` filtre, ReLU, `2 × 2` max pooling | `64 × 16 × 16` |
| Evrişim 3 | 128 adet `3 × 3` filtre, ReLU, uyarlamalı ortalama havuzlama | `128 × 2 × 2` |
| Sınıflandırıcı | Düzleştirme, 128 birimli doğrusal katman, ReLU, eğitimde dropout | 128 özellik |
| Çıkış | Doğrusal katman ve tahmin anında softmax | 50 kategori skoru |

### 20 kategoriden 50 kategoriye geçiş

Önce 20 kategorili model eğitildi. Bu modelin evrişim katmanları ve mevcut 20 çıktı satırı genişletilmiş modele aktarıldı. Yeni 30 kategori için yeni çıktı satırları eklendi. Eğitim sırasında eski kategorilerden gelen örneklerde, 20 sınıflı modelin verdiği skorlar da yeni model için ek bir öğrenme hedefi olarak kullanıldı.

| Ayar | Son eğitim |
| --- | --- |
| Optimizasyon | AdamW |
| Grup boyutu | 128 |
| Özellik katmanları öğrenme oranı | `0,0002` |
| Sınıflandırıcı öğrenme oranı | `0,001` |
| Bilgi damıtma ağırlığı ve sıcaklığı | `0,25` ve `2,0` |
| En fazla eğitim turu | 20 |
| Erken durdurma | Seçim puanı 4 tur art arda iyileşmezse |
| Kısmi çizimler | Her çizim için her turda dört aşamadan rastgele biri |

Tur seçimi doğrulama verisiyle yapılır. Dört aşamanın hepsinde eski 20 kategorinin Top-1 doğruluğunu koruyan bir tur varsa öncelik o turlardadır. Aksi durumda tüm 50 kategorinin dört aşamadaki ortalama Top-1 sonucu kullanılır. Test bölmesi seçilen ağırlıklarla en sonda değerlendirilir. [Eğitim döngüsü](training/train_50.py) · [Tur seçim ölçütü](training/experiment_50.py)

Kaggle’da süre nedeniyle 18. turdan sonra alınan checkpoint ile Colab’da devam edildi. Eğitim 20 tura ulaştı ve doğrulama ölçütüyle **17. tur** seçildi. Bu turun dört aşamadaki ortalama doğrulama Top-1 sonucu **%68,26** oldu. 20 turun loglara kaydedilen süreleri toplamı yaklaşık **10 saat 15 dakika**. Veri hazırlığı ve son test bu toplamın dışındadır.

![Eğitim kaybı ve dört aşamada doğrulama doğruluğu grafiği, 17. tur işaretli](docs/images/04-egitim-egrileri.png)

*Eğitim kaybı ve dört ayrı doğrulama eğrisi. Kesikli çizgi, test için seçilen 17. turu gösterir.*

## Test sonuçları

**Top-1**, doğru kategorinin ilk tahmin olmasıdır. **Top-3**, doğru kategorinin ilk üç tahmin arasında yer almasıdır. Her satırda aynı test çizimleri ilgili uzunlukta kesilip ayrı değerlendirilir.

### Tüm 50 kategori

| Modelin gördüğü çizim | Test çizimi | Top-1 | Top-3 |
| --- | ---: | ---: | ---: |
| %25 | 125.000 | %34,11 | %58,88 |
| %50 | 125.000 | %64,83 | %84,68 |
| %75 | 125.000 | %84,32 | %94,41 |
| %100 | 125.000 | **%89,33** | **%95,83** |

%25’ten tam çizime geçildiğinde Top-1 başarısı **55,22 yüzde puan** artıyor. %50’de doğru kategori çizimlerin **%84,68**’inde ilk üçe giriyor. Bu iki ölçüm, çizimin erken aşamalarında birden fazla tahmini göstermenin neden yararlı olduğunu ortaya koyuyor. [Nihai test raporu](models/main-50/test-report.json)

![50 sınıflı modelin dört çizim aşamasındaki Top-1 ve Top-3 test doğruluğu](docs/images/02-test-dogrulugu.png)

### İlk 20 ve yeni 30 kategorinin karşılaştırması

İlk 20 kategori için iki model **aynı 50.000 çizim** ile ölçüldü. 20 sınıflı model 20 kategori arasından, genişletilmiş model 50 kategori arasından tahmin yapar. Sağdaki sütun, yalnızca eklenen 30 kategorinin 75.000 test çizimindeki sonucu gösterir.

| Görülen çizim | 20 sınıflı model · ilk 20 Top-1 | 50 sınıflı model · ilk 20 Top-1 | İlk 20 farkı | 50 sınıflı model · yeni 30 Top-1 |
| --- | ---: | ---: | ---: | ---: |
| %25 | %55,05 | %42,04 | −13,01 puan | %28,83 |
| %50 | %79,07 | %71,84 | −7,23 puan | %60,15 |
| %75 | %91,07 | %87,81 | −3,27 puan | %81,99 |
| %100 | %94,71 | %92,04 | −2,67 puan | %87,53 |

Kategori sayısı büyüdüğünde ilk 20 sınıftaki en belirgin düşüş %25 aşamasında görülüyor. Tam çizimde iki model arasındaki fark 2,67 yüzde puana iniyor. Son raporda sınıf sırası, Top-3 sonuçları ve her aşamaya ait karışıklık matrisi de var. [20 sınıflı ilk rapor](models/test-report.json) · [50 sınıflı son rapor](models/main-50/test-report.json)

![Aynı ilk 20 kategoride iki modelin Top-1 sonuçları ve yüzde puan farkları](docs/images/03-eski-20-karsilastirma.png)

### Tam çizimde sık karışan kategoriler

Karışıklık grafiğinde ok gerçek kategoriden modelin ilk tahminine doğru gider. Oran, ilgili gerçek sınıfın 2.500 test çizimi üzerinden hesaplanır. Örneğin `hamburger → tornado` eşleşmesi 168 çizimde, yani hamburger örneklerinin %6,72’sinde görülmüştür. `umbrella → mushroom` için değer 151 çizim ve %6,04’tür.

![Tam çizimlerde en sık karışan kategori çiftleri ve hata oranları](docs/images/05-karisan-siniflar.png)

## Uygulama mimarisi ve API

```mermaid
flowchart LR
    A["Tarayıcıda çizilen kalem izleri"] --> B["Python tahmin servisi"]
    B --> C["Çizimi kes, ortala ve 64 × 64 görüntüye çevir"]
    C --> D["50 sınıflı CNN"]
    D --> E["İlk üç tahmin ve skor"]
    E --> F["İki dilli metin ve seçilen ses"]
    E --> G["Tur sonunda dört aşama karşılaştırması"]
```

Tarayıcı tarafı HTML, CSS ve JavaScript ile çalışır. Çizim tahtası kalem izlerini toplar. Çizim değiştikçe tahmin servisine güncel izler gönderilir. Tur bitince aynı çizim dört aşamada tek istekle değerlendirilir. Seslendirme tarayıcıda yapılır. [Arayüz kılavuzu](web/README.md)

| Uç nokta | İşlev |
| --- | --- |
| `GET /` | Oyuncu girişi, mod seçimi, çizim tahtası ve sonuç ekranı |
| `GET /api/config` | Yüklü model ve oynanabilir kategori listesi |
| `GET /api/evaluation` | Uygulamadaki deney ekranına verilen test sonuçları |
| `POST /api/predict` | Gönderilen kalem izleri için kategori adları ve skorlar |

`/api/predict` isteğinde `lines` bir çizgideki `[x, y]` noktalarını içeren çizgi dizileridir. `stages: true` dört aşamayı ister. Canlı tahminde servis çizimin mevcut hâlini değerlendirir.

```json
{
  "lines": [[[120, 240], [180, 190], [260, 240]], [[180, 190], [180, 150]]],
  "stages": true
}
```

## Eğitimi yeniden çalıştırma

| Notebook | Görevi |
| --- | --- |
| [01 · Colab süre ölçümü](notebooks/01_colab_sure_olcumu.ipynb) | GPU eğitim hızını kısa bir koşuyla ölçer. |
| [02 · 20 sınıflı ana eğitim](notebooks/02_kaggle_egitim.ipynb) | Başlangıç modelini eğitir ve test raporunu üretir. |
| [03 · 50 sınıf denemesi](notebooks/03_kaggle_50_sinif_deneme.ipynb) | Daha küçük örneklerle kategori genişletmesini doğrulama verisinde inceler. |
| [04 · 50 sınıflı ana eğitim](notebooks/04_kaggle_50_sinif_ana_egitim.ipynb) | Mevcut 20 sınıflı modelden başlar ve tam 50 sınıflı modeli, test raporunu ve grafikleri üretir. |

50 sınıflı notebook’u Kaggle’a yükle, **GPU** ve **Internet** seçeneklerini aç ve **Save Version → Save & Run All** çalıştır. Veri arşivleri kod tarafından indirilir. Her tamamlanan turda `checkpoint.pt` güncellenir. Oturum bütçesine ulaşıldığında checkpoint ile bir sonraki koşuya geçilebilir. Bu durumda ilgili dosyayı girdi olarak ekleyip yolunu `RESUME_CHECKPOINT` alanına yaz. [Notebook kılavuzu](notebooks/README.md) · [Kaggle sürüm belgeleri](https://www.kaggle.com/docs/notebooks)

Tamamlanan koşuda `cizgi-main-50.zip` altında `inference.zip`, `test-report.json`, eğitim raporu ve grafikler bulunur. Bu README’de kullanılan grafikler tamamlanan eğitim paketindeki PNG dosyalarıdır. Üretim kodu aynı grafikleri 300 DPI PNG ve PDF olarak kaydeder. [Görsel üretim kodu](training/report_figures.py)

## Canlı yayın

Canlı adres **`cizgi.sosyaleski.com.tr`**. Cloudflare Tunnel, HTTPS isteklerini Windows sunucusundaki `http://127.0.0.1:8787` servisine yönlendirir. Uygulama açılışta Windows zamanlanmış göreviyle başlar. Windows yayın ortamında eğitilmiş ağırlıklar NumPy ile CPU üzerinde çalışır. [Canlı uygulama](https://cizgi.sosyaleski.com.tr/) · [Cloudflare yayın rotası belgeleri](https://developers.cloudflare.com/tunnel/get-started/#publish-an-application)

Windows yayını için PyTorch’ta eğitilen tensörler NumPy biçimine aktarıldı. Galerideki 150 çizimin her biri dört aşamada işlendi. Bu 600 girdide iki çalıştırma biçiminin ilk üç tahmin sırası eşleşti.

Yayın sürümündeki `/healthz`, model yüklendiğinde `status: ok` ve `classes: 50` bildirir. Oyun açıldıktan sonra bir çizim yaparak tahmin servisinin de yanıt verdiği doğrulanabilir. [Canlı sağlık kontrolü](https://cizgi.sosyaleski.com.tr/healthz)

## Depo düzeni

| Konum | İçerik |
| --- | --- |
| [`web/`](web/) | Çizim tahtası, oyun kuralları, ses ve galeri |
| [`serve.py`](serve.py) | Yerel uygulama ve tahmin uç noktaları |
| [`training/`](training/) | Veri hazırlama, CNN, eğitim ve grafik üretimi |
| [`config/`](config/) | İngilizce ve Türkçe etiketler, veri kaynakları, deney ayarları |
| [`models/main-50/`](models/main-50/) | 50 sınıflı tahmin paketi ve test raporu |
| [`models/`](models/) | Ayrıca eğitimin başlangıç noktası olan 20 sınıflı paket ve sonuçları |
| [`notebooks/`](notebooks/) | Süre ölçümü, deneme ve ana eğitim notebook’ları |
| [`docs/images/`](docs/images/) | Nihai koşudan README’ye eklenen grafikler |

## Kaynaklar ve veri lisansı

Eğitim çizimleri ve galerideki örnekler Google’ın **Quick, Draw!** veri setinden alınmıştır. Galerideki çizimler gösterim için ölçeklenip ortalanır. Veri kümesi **CC BY 4.0** lisansıyla yayımlanır. [Veri seti](https://github.com/googlecreativelab/quickdraw-dataset) · [CC BY 4.0 lisansı](https://creativecommons.org/licenses/by/4.0/)

- İlk T4 ölçümündeki örnek hacmi, GPU hızı ve süre tahminleri için [Colab süre ölçümü](notebooks/TIMING_SONUCLARI.md).
- Projenin ilk veri incelemesi ve 20 kategorili çalışmanın ayrıntıları için [proje inceleme notları](PROJE_INCELEMESI.md).
