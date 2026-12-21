# Sketch Sprint

Sketch Sprint is a browser drawing game and a deep learning experiment in
recognizing sketches before they are finished. The Turkish interface is called
**Çizgi**. Prompts and spoken guesses are in English.

Choose a single drawing or a three- or five-round challenge. You have 30 seconds
per drawing and can switch between a pen and an eraser. The classifier updates
its guesses as you draw. After each round, you can compare guesses made from the
first 25%, 50%, and 75% of your drawing and from the complete sketch.

The app includes a searchable gallery with English and Turkish names for all
20 categories and three human-drawn examples per category.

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

Open [the game](http://127.0.0.1:8765/) or go directly to the
[drawing gallery](http://127.0.0.1:8765/#ornekler). The included model runs on
the CPU. The sound toggle uses the browser's speech synthesis.

## Test results

We trained one CNN on 1.4 million Quick, Draw! sketches in 20 categories.
The model selected at epoch 14 had the best average validation accuracy across
the four drawing stages. For the final evaluation, we used the same 50,000 held-out
test drawings at each stage. Progress is measured by pen-down path length.

| Drawing shown | Top-1 accuracy | Top-3 accuracy |
| --- | ---: | ---: |
| 25% | 55.05% | 81.82% |
| 50% | 79.07% | 94.39% |
| 75% | 91.07% | 97.97% |
| 100% | 94.71% | 98.43% |

Top-1 counts correct first guesses. Top-3 counts drawings with the correct
category among the first three guesses. The app shows these results under
**Deney sonuçları** (Experiment results).

## Reproduce training

Upload [the Kaggle notebook](notebooks/02_kaggle_egitim.ipynb), enable a GPU and
internet access, and choose **Save Version → Save & Run All**. The notebook
checks the data, trains on the official training split, selects a model using
validation accuracy, and evaluates it on the test split. The `main/` output
contains `inference.zip` and `test-report.json`, which the app reads from
`models/`.

## Data attribution

The training data and gallery drawings come from Google's
[Quick, Draw! Dataset](https://github.com/googlecreativelab/quickdraw-dataset),
available under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
Gallery drawings were selected from the simplified corpus and scaled and
centered for display.
