"""Build the self-contained Kaggle notebook for full 50-category training."""

import base64
import json
import textwrap
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "notebooks/04_kaggle_50_sinif_ana_egitim.ipynb"


def read_json(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def configuration():
    config = read_json("config/categories.json")
    settings = read_json("config/main_50.json")
    trial_categories = read_json("config/experiment_50.json")["added_categories"]
    sources = read_json("config/main_50_sources.json")
    replacements = settings["replacements"]
    if len(config["categories"]) != 20 or not replacements.keys() <= {row["name"] for row in trial_categories}:
        raise ValueError("The baseline or replacement list does not match the trial configuration.")
    categories = list(config["categories"])
    for row in trial_categories:
        category = replacements.get(row["name"], row)
        name = category["name"]
        article = "an" if name[0] in "aeiou" else "a"
        speech = "I think those are grapes." if name == "grapes" else f"I think it is {article} {name}."
        categories.append({**category, "id": len(categories), "slug": name.replace(" ", "-"), "speech_en": speech})
    names = [row["name"] for row in categories]
    if len(set(names)) != 50 or names != [row["name"] for row in sources]:
        raise ValueError("Expected matching official sources for the 50 distinct categories.")
    return {**config, "status": "selected_for_full_training", "categories": categories}, settings, sources


def build():
    config, settings, sources = configuration()
    bundle = base64.b64encode((ROOT / "models/inference.zip").read_bytes()).decode("ascii")
    encoded = "\n".join(f"    {chunk!r}" for chunk in textwrap.wrap(bundle, 4096))
    drawing_example = read_json("web/category-examples.json")["apple"][1]
    modules = {
        name: (ROOT / "training" / name).read_text(encoding="utf-8")
        for name in ("sketch_core.py", "quickdraw_data.py", "train_quickdraw.py", "experiment_50.py",
                     "train_50.py", "report_figures.py")
    }
    cells = []

    def add(kind, source, metadata=None):
        cell = {
            "cell_type": kind, "id": f"main-50-{len(cells) + 1:02d}",
            "source": source.strip().splitlines(keepends=True), "metadata": metadata or {},
        }
        if kind == "code":
            cell.update(execution_count=None, outputs=[])
        cells.append(cell)

    add("markdown", """# Çizgi · 50 sınıflı ana eğitim

Kaggle’a bu dosyayı yükle, **GPU** seç ve **Internet** ayarını aç. Ardından
sağ üstten **Save Version → Save & Run All → Save** ile kayıtlı bir çalıştırma
başlat. **Versions** listesinde koşuyu gördüğünde sekmeyi kapatabilirsin.
Mevcut 20 sınıflı model dosyanın içinde. Veri otomatik indirilir.

Denemeden sonra `donut` yerine `tooth` (Diş), `chair` yerine `paper clip` (Ataş),
`hammer` yerine `hedgehog` (Kirpi) seçildi. Quick, Draw! arşivlerinin resmî
bölmeleri kullanılır. 50 sınıf için 3.500.000 eğitim, 125.000 doğrulama ve
125.000 test çizimi vardır.

Mevcut modelin ağırlıklarıyla başlanır ve eğitim sırasında modelin eski
sınıflardaki tahminleri de dikkate alınır. Tur seçimi doğrulama kümesinde yapılır.
Testte iki model eski 20 sınıfta aynı çizimlerle, yeni model 50 olası tahmin
üzerinden karşılaştırılır. Ölçümler çizginin %25, %50, %75 ve %100’ünde alınır.

Kayıtlı sürüm tamamlandığında **Output → cizgi-main-50.zip** dosyasını indir.
Model paketi, JSON raporları, kategori listesi ve üretilen grafikler ZIP’in
içindeki `main-50/` klasöründedir. Oturum süre sınırında durursa ZIP’teki
`checkpoint.pt` ile devam edebilirsin. Bu dosyayı sonraki oturuma girdi
olarak ekle ve aşağıdaki alana tam yolunu yaz.""")

    add("code", '''# İlk çalıştırmada boş bırak. Yalnızca başka bir oturumdan devam ederken doldur.
RESUME_CHECKPOINT = ""''')

    add("code", f"""import base64
import sys
from pathlib import Path
from tempfile import gettempdir

import torch

if not torch.cuda.is_available():
    raise RuntimeError("Kaggle Accelerator ayarından GPU seçip yeniden çalıştır.")

DEVICE = torch.device("cuda:0")
print(f"GPU: {{torch.cuda.get_device_name(DEVICE)}}")

CONFIG = {config!r}
SETTINGS = {settings!r}
SOURCES = {sources!r}
MODULES = {modules!r}
BASELINE_BUNDLE = base64.b64decode(
{encoded}
)

scratch = Path(gettempdir()) / "sketch-sprint-main-50"
code_dir = scratch / "code"
code_dir.mkdir(parents=True, exist_ok=True)
for filename, source in MODULES.items():
    (code_dir / filename).write_text(source, encoding="utf-8")
sys.path.insert(0, str(code_dir))

from train_50 import run_main_50""", {"jupyter": {"source_hidden": True}})

    add("code", """from IPython.display import display
import pandas as pd

output = Path("/kaggle/working/main-50")
summary, report = run_main_50(
    CONFIG, SETTINGS, SOURCES, BASELINE_BUNDLE, output, scratch / "data", DEVICE,
    resume_path=RESUME_CHECKPOINT or None,
)

print(f"Tamamlanan tur: {summary['epoch']} | Seçilen tur: {summary['best_epoch']}")
if report is None:
    print(f"Devam dosyası: {output / 'checkpoint.pt'}")
else:
    rows = []
    for row in report["comparison"]:
        rows.append({
            "Görülen çizim": f"%{100 * row['fraction']:.0f}",
            "Eski model / eski 20 (% Top-1)": round(100 * row["baseline_20"]["top1"], 2),
            "Yeni model / eski 20 (% Top-1)": round(100 * row["expanded_on_existing_20"]["top1"], 2),
            "Eski 20 farkı (yüzde puan)": round(row["existing_top1_delta_pp"], 2),
            "Yeni 30 (% Top-1)": round(100 * row["expanded_on_added_30"]["top1"], 2),
            "Tüm 50 (% Top-1)": round(100 * row["expanded_on_all_50"]["top1"], 2),
            "Tüm 50 (% Top-3)": round(100 * row["expanded_on_all_50"]["top3"], 2),
        })
    display(pd.DataFrame(rows))
    if report["keeps_existing_test_top1_at_each_stage"]:
        print("Eski 20 sınıfın test doğruluğu dört aşamada da korundu.")
    else:
        print("Eski 20 sınıfın test doğruluğu en az bir aşamada düştü.")
    print(f"Model, test raporu ve kategori listesi: {output}")""")

    add("markdown", """## Rapor görselleri

Elma çizimi, ölçümlerde kullanılan dört çizgi uzunluğunu gösterir. Test
grafikleri tüm 50 sınıftaki Top-1/Top-3 doğruluğunu, aynı 20 sınıfta iki
modelin farkını ve en sık karışan sınıfları gösterir. Eğitim eğrilerindeki
kesikli çizgi seçilen turu işaretler.""")

    add("code", f"""try:
    from IPython.display import Image, display
    from report_figures import write_report_figures

    example = {drawing_example!r}
    figures_dir = output / "figures"
    for path in write_report_figures(summary, report, figures_dir, example):
        display(Image(filename=str(path), width=880))
    print(f"300 DPI PNG ve PDF dosyaları: {{figures_dir}}")
except Exception as error:
    print(f"Grafik adımı tamamlanamadı. Son hücre mevcut dosyaları paketleyecek. {{error}}")""")

    add("markdown", """## Çıktıları indir

Son hücre üretilen dosyaları otomatik olarak tek ZIP’te toplar. Dosyayı
tamamlanan sürümün **Output** sekmesinden bilgisayarına indir.""")

    add("code", """import os
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from IPython.display import FileLink, display

working = Path("/kaggle/working")
results = working / "main-50"
files = sorted(path for path in results.rglob("*") if path.is_file())
if not files:
    raise FileNotFoundError(f"Paketlenecek eğitim çıktısı bulunamadı: {results}")

archive = working / "cizgi-main-50.zip"
temporary = archive.with_suffix(".tmp")
try:
    with ZipFile(temporary, "w", compression=ZIP_DEFLATED) as package:
        for path in files:
            package.write(path, path.relative_to(working).as_posix())
    temporary.replace(archive)
finally:
    temporary.unlink(missing_ok=True)

print(f"Kayıtlı sürümün Output sekmesinden indir: {archive.name}")
previous_directory = Path.cwd()
try:
    os.chdir(working)
    display(FileLink(archive.name))
finally:
    os.chdir(previous_directory)""")

    notebook = {
        "cells": cells,
        "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}},
        "nbformat": 4, "nbformat_minor": 5,
    }
    TARGET.write_text(json.dumps(notebook, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(TARGET)


if __name__ == "__main__":
    build()
