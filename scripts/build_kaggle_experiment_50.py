"""Create the self-contained Kaggle notebook for the 50-category validation trial."""

import base64
import json
import textwrap
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "notebooks/03_kaggle_50_sinif_deneme.ipynb"


def read_json(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def build():
    config = read_json("config/categories.json")
    settings = read_json("config/experiment_50.json")
    sources = read_json("config/experiment_50_sources.json")
    names = [item["name"] for item in config["categories"] + settings["added_categories"]]
    if len(set(names)) != 50 or names != [item["name"] for item in sources]:
        raise ValueError("Expected matching sources for 50 distinct categories.")
    bundle = base64.b64encode((ROOT / "models/inference.zip").read_bytes()).decode("ascii")
    encoded = "\n".join(f"    {chunk!r}" for chunk in textwrap.wrap(bundle, 4096))
    modules = {
        name: (ROOT / "training" / name).read_text(encoding="utf-8")
        for name in ("sketch_core.py", "quickdraw_data.py", "train_quickdraw.py", "experiment_50.py")
    }

    cells = []

    def add(kind, source, metadata=None):
        cell = {
            "cell_type": kind, "id": f"trial-50-{len(cells) + 1:02d}",
            "source": source.strip().splitlines(keepends=True), "metadata": metadata or {},
        }
        if kind == "code":
            cell.update(execution_count=None, outputs=[])
        cells.append(cell)

    add("markdown", """# Çizgi · 50 sınıflı doğrulama denemesi

Kaggle’a bu dosyayı yükle, **GPU** seç, **Internet** ayarını aç ve
**Save Version → Save & Run All** seç. Mevcut 20 sınıflı model dosyanın içinde.
50 veri arşivi internetten indirilir. Başka bir dosya yüklemeye gerek yok.

İlk 20 sınıfın ağırlıkları korunarak 30 yeni model çıkışı eklenir.
Sınıf başına 5.000 eğitim ve 500 doğrulama örneğiyle dört tur çalışılır.
Eski 20 sınıfın aynı doğrulama çizimleri iki modelle karşılaştırılır.
Geniş model eski çizimler için de 50 sınıfın tamamından tahmin yapar.
Bu deneme resmî test kümesini kullanmaz.

**Output → experiment-50 → trial-report.json** dosyası karşılaştırmayı ve
hangi nesnelerin karıştığını içerir. `trial-model.pt` deneme ağırlıklarıdır.
Çalışan Çizgi uygulamasındaki model dosyasının yerine koyma.""")

    add("code", f"""import base64
import sys
from pathlib import Path
from tempfile import gettempdir

import torch

if not torch.cuda.is_available():
    raise RuntimeError("Kaggle Accelerator ayarından GPU seçip yeniden çalıştır.")

DEVICE = torch.device("cuda:0")
torch.backends.cudnn.benchmark = True
print(f"GPU: {{torch.cuda.get_device_name(DEVICE)}}")

CONFIG = {config!r}
SETTINGS = {settings!r}
SOURCES = {sources!r}
MODULES = {modules!r}
BASELINE_BUNDLE = base64.b64decode(
{encoded}
)

scratch = Path(gettempdir()) / "sketch-sprint-trial-50"
code_dir = scratch / "code"
code_dir.mkdir(parents=True, exist_ok=True)
for filename, source in MODULES.items():
    (code_dir / filename).write_text(source, encoding="utf-8")
sys.path.insert(0, str(code_dir))

from experiment_50 import run_experiment""", {"jupyter": {"source_hidden": True}})

    add("code", """from IPython.display import display
import pandas as pd

report = run_experiment(
    CONFIG, SETTINGS, SOURCES, BASELINE_BUNDLE,
    Path("/kaggle/working/experiment-50"), scratch / "data", DEVICE,
)

rows = []
for baseline, trial in zip(report["baseline"], report["selected_trial"], strict=True):
    rows.append({
        "Görülen çizim": f"%{100 * trial['fraction']:.0f}",
        "Eski model / eski 20 (% Top-1)": round(100 * baseline["existing"]["top1"], 2),
        "Yeni model / eski 20 (% Top-1)": round(100 * trial["existing"]["top1"], 2),
        "Eski 20 farkı (yüzde puan)": round(trial["existing_top1_delta_pp"], 2),
        "Yeni 30 (% Top-1)": round(100 * trial["added"]["top1"], 2),
        "Tüm 50 (% Top-1)": round(100 * trial["all"]["top1"], 2),
        "Tüm 50 (% Top-3)": round(100 * trial["all"]["top3"], 2),
    })
display(pd.DataFrame(rows))
print(f"Seçilen deneme turu: {report['best_trial_epoch']}")
if report["keeps_existing_top1_at_each_stage"]:
    print("Eski 20 sınıfın doğrulama Top-1 sonucu dört aşamada da korundu.")
else:
    print("Deneme, eski 20 sınıfın doğruluğunu dört aşamanın tamamında koruyamadı.")

confusions = []
for row in report["frequent_confusions_with_added_classes"]:
    for pair in row["pairs"][:5]:
        confusions.append({"Görülen çizim": f"%{100 * row['fraction']:.0f}",
                           "Gerçek sınıf": pair["actual"], "Tahmin": pair["guess"],
                           "Karışma sayısı": pair["count"]})
display(pd.DataFrame(confusions))
print("Rapor: /kaggle/working/experiment-50/trial-report.json")""")

    notebook = {
        "cells": cells,
        "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}},
        "nbformat": 4, "nbformat_minor": 5,
    }
    TARGET.write_text(json.dumps(notebook, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(TARGET)


if __name__ == "__main__":
    build()
