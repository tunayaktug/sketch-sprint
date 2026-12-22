# Sketch Sprint

Sketch Sprint is a browser drawing game and a deep learning experiment in
recognizing sketches before they are finished. The Turkish interface is called
**Çizgi**. Drawing prompts and predictions show English and Turkish names.

## Game modes

- **Classic** offers one, three, or five rounds with 30 seconds per drawing.
- **Erken Bil (Early Guess)** gives you three drawings and up to 12 points.
  Each round awards 4, 3, 2, or 1 point when the first correct guess is at
  25%, 50%, 75%, or 100% of the drawing, respectively. A miss scores zero.
- **Serbest Çizim (Free Draw)** gives you a blank canvas and live predictions
  without a prompt or timer.
- **Seri (Streak)** starts at 30 seconds. Each correct guess on a finished
  drawing unlocks another round and cuts the timer by 3 seconds, down to 12.
  The first miss ends the streak.

Choose Turkish, English, or silent predictions before or during a round.
Use **Sesi dinle** in the game picker to preview the voice. Turkish narration
prioritizes natural voices when the browser makes them available. The selected
language is saved in the browser.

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

The included 50-category model runs on the CPU. [Open the game](http://127.0.0.1:8765/) or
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
