# Çizgi

Projenin ana klasöründe aşağıdaki komutu çalıştırın ve
[yerel önizlemeyi](http://127.0.0.1:8765/) açın.

```powershell
.\.venv\verification\python.exe serve.py
```

Başka bir bilgisayarda Python ortamına `torch`, `numpy` ve `pillow` ekleyip
`python serve.py` çalıştırabilirsiniz. Kalem ve silgi için sırasıyla K ve S
kısayolları var. Çizimler yerel tahmin servisine gider. Seslendirmeyi tarayıcı
yapar ve İngilizce ses varsa onu kullanır.

Bir oyuncu adı girip **Çizmeye geç** ile tekli, üçlü veya beşli oyun seçin.
Ad tarayıcıda saklanır ve çizim ekranında görünür. Her tur 30 saniye sürer.
Modelin ilk tahmini doğru olduğunda tahtada kısa bir kutlama görünür.
Tur sonucundaki **Sıradaki çizim** düğmesi bir sonraki görevi açar.
Çizim alanı pencereye sığar ve **Tam ekran** düğmesi varsa tarayıcı tam
ekranına geçilebilir. Sonuçta modelin dört ölçüm arasındaki ilk doğru tahmini
vurgulanır. Çoklu oyun bittiğinde her çizim özetten tekrar incelenebilir.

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
