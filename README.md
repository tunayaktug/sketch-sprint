# Sketch Sprint

Sketch Sprint is a browser drawing game and a deep learning experiment in
recognizing sketches before they are finished. The Turkish interface is called
**Çizgi**. Prompts and spoken guesses are in English.

Enter a player name and choose a single drawing or a three- or five-round
challenge. You have 30 seconds per drawing and can switch between a pen and an
eraser. The classifier updates its guesses as you draw. After each round, you
can find the first correct guess across the 25%, 50%, 75%, and 100% stages.

The app includes a searchable gallery with English and Turkish names for 50
categories and three human-drawn examples per category.

## Run locally

Use Python 3.11 or newer. Run these commands from the repository root:

```sh
python -m venv .venv
```

On Windows PowerShell:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe serve.py
```

On macOS or Linux:

```sh
./.venv/bin/python -m pip install -r requirements.txt
./.venv/bin/python serve.py
```

The included 50-category model runs on the CPU. The sound toggle uses the
browser's speech synthesis. [Open the game](http://127.0.0.1:8765/) or
[browse the drawing gallery](http://127.0.0.1:8765/#ornekler).

## Test results

We expanded a 20-category CNN to 50 categories and fine-tuned it on 3.5 million
Quick, Draw! sketches. We selected epoch 17 after training for 20 epochs. Each
stage uses the same 125,000 held-out drawings. Progress is measured by pen-down
path length.

| Drawing shown | Top-1 accuracy | Top-3 accuracy |
| --- | ---: | ---: |
| 25% | 34.11% | 58.88% |
| 50% | 64.83% | 84.68% |
| 75% | 84.32% | 94.41% |
| 100% | 89.33% | 95.83% |

Top-1 counts correct first guesses. Top-3 counts drawings with the correct
category among the first three guesses. The app shows these figures under
**Deney sonuçları** (Experiment results). The test report also compares both
models on the same drawings from the original 20 categories. [50-category test report](models/main-50/test-report.json)

## Reproduce training

Enable a GPU and internet access in Kaggle, then choose **Save Version → Save &
Run All**. The 50-category notebook uses the official splits and packages the
trained model, test report, checkpoints, and charts. The 20-category notebook
reproduces the baseline. [50-category training](notebooks/04_kaggle_50_sinif_ana_egitim.ipynb)
[20-category training](notebooks/02_kaggle_egitim.ipynb)

## Data attribution

The training data and gallery drawings come from Google's
[Quick, Draw! Dataset](https://github.com/googlecreativelab/quickdraw-dataset),
available under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
Gallery drawings were selected from the simplified corpus and Sketch-RNN
archives, then scaled and centered for display.
