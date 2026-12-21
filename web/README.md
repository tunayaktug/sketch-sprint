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

**Çizmeye geç** ile tekli, üçlü veya beşli oyun seçilir. Her tur 30 saniye
sürer. Tur sonucundaki **Sıradaki çizim** düğmesi bir sonraki görevi açar.
Çizim alanı pencereye sığar ve **Tam ekran** düğmesi varsa tarayıcı tam
ekranına geçilebilir. Çoklu oyun bittiğinde her çizim özetten tekrar incelenebilir.

[Çizim örnekleri](http://127.0.0.1:8765/#ornekler) sayfasında 20 oyun
kelimesinin İngilizce ve Türkçe adları ile her kelime için üç Quick, Draw!
örneği bulunur. Sunum sırasında örnekleri tıklayarak büyütebilirsiniz.
`web/category-examples.json` dosyası yerel pilot veriden
`python scripts/build_category_examples.py` ile oluşturulur.

Pilot modeli yeniden oluşturmak için, proje klasöründe
`python scripts/train_preview_model.py` çalıştırın. Bu model daha önce indirilen
2.000 örnekle arayüzü denemek için eğitildi.

Kaggle eğitimi tamamlandığında `inference.zip` ve `test-report.json` dosyalarını
`models/` içine koyun ve sunucuyu yeniden başlatın. Uygulama ana modeli yükler.
Deney sonuçları sayfası aynı test çizimlerinin ilk %25, %50, %75’i ve tamamı için
ilk tahmin ve ilk üç tahmin doğruluğunu gösterir. Tur sonu ekranı ise kullanıcının
o turda tahtada bıraktığı çizimin dört aşamasını ve tahminlerini gösterir.
