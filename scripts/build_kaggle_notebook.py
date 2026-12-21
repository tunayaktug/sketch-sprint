"""Bundle the project training modules into a single uploadable notebook."""

import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
NOTEBOOKS = ROOT / "notebooks"
TARGET = NOTEBOOKS / "02_kaggle_egitim.ipynb"


def build():
    config = json.loads((ROOT / "config/categories.json").read_text(encoding="utf-8"))
    benchmark = json.loads((NOTEBOOKS / "01_colab_sure_olcumu.ipynb").read_text(encoding="utf-8"))
    benchmark_code = "\n".join("".join(cell["source"]) for cell in benchmark["cells"])
    match = re.search(r"SOURCES = json.loads\(r'''(.*?)'''\)", benchmark_code, re.S)
    if not match:
        raise ValueError("Official NPZ checksums missing from the benchmark notebook.")
    sources_by_name = {row["name"]: row for row in json.loads(match.group(1))}
    sources = [sources_by_name[category["name"]] for category in config["categories"]]
    modules = {
        filename: (ROOT / "training" / filename).read_text(encoding="utf-8")
        for filename in ("sketch_core.py", "quickdraw_data.py", "train_quickdraw.py")
    }
    cells = []

    def add(cell_type, source):
        cell = {"cell_type": cell_type, "id": f"kaggle-{len(cells) + 1:02d}", "metadata": {},
                "source": source.strip().splitlines(keepends=True)}
        if cell_type == "code":
            cell.update(execution_count=None, outputs=[])
        cells.append(cell)

    add("markdown", """# Quick, Draw! sınıflandırıcısını Kaggle’da eğitme

Kaggle’da bu notebook’u içe aktarın. Accelerator ayarından bir GPU seçin ve Internet’i açın.
**Save Version → Save & Run All** seçin. Notebook arşivleri indirir, kısa bir
kontrol turu çalıştırır ve başarıyla tamamlanırsa aynı oturumda ana eğitime
geçer. Ana eğitim 20 kategori ve sınıf başına 70.000 eğitim çizimi kullanır.

Notebook ana eğitimi 20 tura kadar yürütür ve her turda ilerlemeyi kaydeder.
Süre hedefi yüzünden erken biten bir sürümün `main/checkpoint.pt` dosyasını
sonraki oturuma girdi olarak bağlayıp `RESUME_CHECKPOINT` alanına yolunu yazın.
Devam koşusu doğrudan kayıtlı turdan başlar.

En iyi model dört aşamanın ortalama doğrulama başarısına göre seçilir. Eğitim
bitince aynı test çizimleri %25, %50, %75 ve %100 aşamalarında değerlendirilir.
`main/inference.zip` yerel arayüz için model ağırlıklarını, sınıfları ve çizim
ön işlemesini içerir.

[Quick, Draw! veri kümesi](https://github.com/googlecreativelab/quickdraw-dataset) ·
[Kaggle Notebook belgeleri](https://www.kaggle.com/docs/notebooks)""")

    add("code", """# İlk çalıştırma için bu ayarları olduğu gibi bırakın.
EPOCHS_PER_RUN = 20
SESSION_MINUTES = 540  # Bir sonraki tura başlamadan önce kontrol edilen süre hedefi.
RESUME_CHECKPOINT = ""  # Örnek: /kaggle/input/onceki-egitim/main/checkpoint.pt
NPZ_INPUT = ""  # İsteğe bağlı. Resmî .npz arşivlerini içeren yerel girdi klasörü.
BATCH_SIZE = 128  # Eğitim devam ederken aynı değeri kullanın.
""")
    add("markdown", """## Notebook’a eklenmiş proje kodu

Bu hücre model ve eğitim modüllerini Kaggle’ın geçici diskine yazar.
Kategori listesi ve kaynak dosyalarının kontrol değerleri notebook’un içinde bulunduğu
için ayrı bir proje klasörü yüklemeye gerek yoktur.""")
    add("code", f"""import json
import sys
from pathlib import Path
from tempfile import gettempdir

import torch

if not torch.cuda.is_available():
    raise RuntimeError("Kaggle Accelerator ayarından GPU seçip yeniden çalıştırın.")

device = torch.device("cuda:0")
torch.backends.cudnn.benchmark = True
print(f"GPU: {{torch.cuda.get_device_name(device)}} | PyTorch: {{torch.__version__}}")

CONFIG = json.loads({json.dumps(json.dumps(config, ensure_ascii=False), ensure_ascii=False)})
SOURCES = json.loads({json.dumps(json.dumps(sources))})
CODE = json.loads({json.dumps(json.dumps(modules, ensure_ascii=False), ensure_ascii=False)})
scratch = Path(gettempdir()) / "quickdraw-course"
code_dir = scratch / "code"
code_dir.mkdir(parents=True, exist_ok=True)
for filename, source in CODE.items():
    (code_dir / filename).write_text(source, encoding="utf-8")
sys.path.insert(0, str(code_dir))

from train_quickdraw import run_training""")
    add("markdown", """## Eğitim ve çıktılar

Tur sonunda dört doğrulama aşamasının ilk tahmin başarısı ekrana yazılır.
Ana eğitim tamamlandığında `accuracy.csv`, `accuracy.png`, `test-report.json`
ve yerel uygulama için `inference.zip` bulunur.""")
    add("code", """work = Path("/kaggle/working")
cache = scratch / "data"
options = {"npz_input": NPZ_INPUT or None, "batch_size": BATCH_SIZE}

if not RESUME_CHECKPOINT and not (work / "main" / "checkpoint.pt").is_file():
    print("Kısa veri ve GPU kontrolü başlıyor.", flush=True)
    preflight = run_training(CONFIG, SOURCES, work, cache, device, smoke=True, **options)
    if preflight["epoch"] != 1 or not preflight["finished_training"]:
        raise RuntimeError("Kısa kontrol tamamlanamadı.")
    print("Kısa kontrol tamamlandı. Ana eğitim başlıyor.", flush=True)

summary = run_training(
    CONFIG, SOURCES, work, cache, device,
    smoke=False,
    epochs_per_run=EPOCHS_PER_RUN,
    session_minutes=SESSION_MINUTES,
    resume_path=RESUME_CHECKPOINT or None,
    **options,
)
print(f"Tamamlanan tur: {summary['epoch']} | En iyi tur: {summary['best_epoch']}")
if summary["finished_training"]:
    from IPython.display import Image, display
    display(Image(filename=str(work / "main" / "accuracy.png")))
else:
    print("Ana eğitime devam etmek için Output bölümündeki main/checkpoint.pt dosyasını kullanın.")""")
    notebook = {
        "cells": cells,
        "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}},
        "nbformat": 4, "nbformat_minor": 5,
    }
    TARGET.write_text(json.dumps(notebook, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(TARGET)


if __name__ == "__main__":
    build()
