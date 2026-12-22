# Çizgi

Projenin ana klasöründe aşağıdaki komutları çalıştırın ve
[yerel önizlemeyi](http://127.0.0.1:8765/) açın.

```powershell
python -m pip install -r requirements.txt
python serve.py
```

Kalem ve silgi için sırasıyla K ve S kısayolları var. Çizimler yerel tahmin
servisine gider. Görev ve tahmin adları İngilizce ve Türkçe gösterilir.

## Oyun modları

Oyuncu adını girdikten sonra **Çizmeye geç** ile bir mod seçebilirsin.

- **Tekli, 3’lü ve 5’li çizim** oyunlarında her çizim için 30 saniye var.
- **Erken Bil** üç çizim sürer. İlk doğru tahmin %25, %50, %75 veya %100’de
  gelirse sırasıyla 4, 3, 2 veya 1 puan alırsın. En yüksek toplam 12 puan.
- **Serbest Çizim** hedef ve süre olmadan canlı tahminleri izlemene olanak verir.
- **Seri** 30 saniyeyle başlar. Tam çizim doğru tahmin edilirse sıradaki
  göreve geçersin. Süre her doğruda 3 saniye azalır ve en az 12 saniye olur.
  İlk başarısız turda seri biter.

Sonuç ekranı çizimin dört aşamasındaki tahminleri gösterir ve ilk doğru
tahmini vurgular. Çoklu oyun bittiğinde her çizimi özetten tekrar açabilirsin.

## Tahmin sesi

Oyun seçme ekranında veya çizim sırasında **Türkçe**, **İngilizce** ve
**Sessiz** arasından seçim yapabilirsin. Oyun seçme ekranındaki **Sesi dinle**
düğmesi seçili sesin örneğini oynatır. Türkçe’de tarayıcının sunduğu doğal
sesler önceliklidir. Ses seçimi ve oyuncu adı tarayıcıda hatırlanır.

[Çizim örnekleri](http://127.0.0.1:8765/#ornekler) sayfasında 50 nesnenin
İngilizce ve Türkçe adları ile her nesne için üç Quick, Draw! örneği bulunur.
Örnekleri tıklayarak büyütebilir veya arama sonuçlarından rastgele bir çizim
açabilirsiniz. Yüklü modelin desteklemediği nesneler
**Galeride** etiketiyle gösterilir. `python scripts/build_category_examples.py`
galeriyi yerel pilot verisi ve doğrulanmış Sketch-RNN arşivlerinden oluşturur.

Pilot modeli yeniden oluşturmak için, proje klasöründe
`python scripts/train_preview_model.py` çalıştırın. Bu model daha önce indirilen
2.000 örnekle arayüzü denemek için eğitildi.

50 sınıflı eğitim tamamlandığında `cizgi-main-50-final.zip` içindeki
`main-50/inference.zip` ve `main-50/test-report.json` dosyalarını
`models/main-50/` klasörüne koyup sunucuyu yeniden başlatın. Uygulama önce
bu paketi arar ve modelin sınıf sırasını doğrular. 20 sınıflı başlangıç modeli
ve onun test raporu `models/` kökünde bulunur.
Deney sonuçları sayfası aynı test çizimlerinin ilk %25, %50, %75’i ve tamamı için
ilk tahmin ve ilk üç tahmin doğruluğunu gösterir. Tur sonu ekranı ise kullanıcının
o turda tahtada bıraktığı çizimin dört aşamasını ve tahminlerini gösterir.
