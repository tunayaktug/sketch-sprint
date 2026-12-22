# Sketch Sprint · Çizgi

**Sketch Sprint**, also called **Çizgi**, is a browser game and an experiment in recognizing partial sketches. Draw with a pen and eraser while the model updates its guesses. After the round, see what it predicted at **25%**, **50%**, **75%**, and **100%** of the same drawing.

[Play Sketch Sprint](https://cizgi.sosyaleski.com.tr/) · [Browse example drawings](https://cizgi.sosyaleski.com.tr/#ornekler) · [50-class test report](models/main-50/test-report.json)

| Project overview | Value |
| --- | --- |
| Recognizable objects | 50 categories |
| Gallery | 150 real Quick, Draw! sketches, three per category |
| Training | 3,499,999 drawings over 20 epochs, with epoch 17 selected |
| Validation and test | 125,000 validation and 125,000 test drawings |
| Accuracy on complete sketches | **89.33% Top-1**, **95.83% Top-3** |
| Interface and voice | Turkish interface, bilingual object names, and Turkish, English, or silent predictions |
| Standard round | 30 seconds, with mouse or touch input |

## Contents

- [Project objective](#project-objective)
- [Game and interface](#game-and-interface)
- [Local setup](#local-setup)
- [Dataset and category selection](#dataset-and-category-selection)
- [Drawing preprocessing](#drawing-preprocessing)
- [Model architecture and training](#model-architecture-and-training)
- [Test results](#test-results)
- [Application architecture and API](#application-architecture-and-api)
- [Reproducing the training run](#reproducing-the-training-run)
- [Live deployment](#live-deployment)
- [Repository layout](#repository-layout)
- [Sources and data license](#sources-and-data-license)

## Project objective

**How much of a sketch does the model need to recognize an object?** We measured accuracy at four fractions of the total pen-down path length to see how recognition improves as more of the drawing becomes visible.

We first trained a 20-category model and then expanded it to 50 categories. To measure the effect of the expansion, we compared both models on the same test drawings from the original 20 categories. The **Guess Early** game mode rewards correct guesses at earlier stages.

## Game and interface

Enter a player name, continue to drawing, and choose a mode. Drawing prompts show both the English and Turkish object names, for example `hedgehog (Kirpi)`. The drawing board has controls for the pen, eraser, clearing the board, and finishing the round. Press **K** for the pen or **S** for the eraser.

| Mode | Gameplay | Result |
| --- | --- | --- |
| **Single Round** | Draw one object in 30 seconds. | See the predictions for all four stages together. |
| **Three Drawings** | Draw three objects with 30 seconds per round. | Revisit each drawing from the game summary. |
| **Five Drawings** | Draw five objects with 30 seconds per round. | See how many objects the model recognized from the complete sketches. |
| **Guess Early** | Draw three objects with 30 seconds per round. | Earn 4, 3, 2, or 1 point if the first correct guess comes at 25%, 50%, 75%, or 100%, respectively. A missed guess earns 0 points. The maximum total is 12. |
| **Free Draw** | Draw any object without a prompt or timer. | See live guesses across all 50 categories and review the four stages when you finish. |
| **Streak** | Start with 30 seconds. A correct guess on the complete drawing unlocks the next round. | Each successful round shortens the timer by 3 seconds, down to 12 seconds. The first missed guess ends the streak. |

You can switch the prediction voice when choosing a mode or while drawing. The voice preview plays a short sample. The app prefers natural Turkish voices when the browser offers them. A new spoken guess waits for the current utterance to finish. Silent mode keeps bilingual guesses visible. The browser stores your player name and voice preference. [Browser speech synthesis documentation](https://developer.mozilla.org/en-US/docs/Web/API/SpeechSynthesis/getVoices)

A correct live guess triggers a brief celebration on the board. The results highlight the earliest stage at which the model guessed correctly. In the gallery, you can search in either language, enlarge sketches, or open a random example from your search results. [Bilingual category list](config/gallery_categories.json)

## Local setup

Use Python **3.11 or later** and run the commands from the project directory. The repository includes the trained 50-class model. Local predictions run on the CPU.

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

**macOS or Linux**

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python serve.py
```

[Open the local game](http://127.0.0.1:8765/) or [go directly to the gallery](http://127.0.0.1:8765/#ornekler). The server reports the loaded model through `/api/config`. Game prompts come from that model’s category list. The evaluation screen uses the corresponding test report.

## Dataset and category selection

The project uses Google’s **Quick, Draw!** dataset. Training uses the per-category `.npz` archives published for Sketch-RNN, which store sketches as ordered pen movements. We preserve the official training, validation, and test splits. The gallery also uses real sketches from the dataset. [Quick, Draw! archives](https://github.com/googlecreativelab/quickdraw-dataset#sketch-rnn-quickdraw-dataset)

| Split | Records per category in the archive | Initial 20-class run | Final 50-class run |
| --- | ---: | ---: | ---: |
| Training | 70,000 | 1,400,000 | 3,499,999 |
| Validation | 2,500 | 50,000 | 125,000 |
| Test | 2,500 | 50,000 | 125,000 |

We selected 3,500,000 training records for the 50-class run. One `tooth` record had zero pen-down length, leaving 3,499,999 drawings. The data loader verifies the file size and checksum before opening each source archive. [Data loading code](training/quickdraw_data.py) · [Archive source list](config/main_50_sources.json)

The expanded model retained all 20 original categories. We screened candidate categories in a four-epoch trial with 5,000 training and 500 validation sketches per category. We replaced three categories based on validation confusions before training on the full dataset.

| Removed after the trial | Added to the final list |
| --- | --- |
| `donut` | `tooth` |
| `chair` | `paper clip` |
| `hammer` | `hedgehog` |

[50-class trial notebook](notebooks/03_kaggle_50_sinif_deneme.ipynb) · [Final training configuration](config/main_50.json)

## Drawing preprocessing

Each sketch consists of strokes in chronological order. We recover points by summing the coordinate offsets in the `stroke-3` archive and separate the strokes at pen lifts.

1. Sum the Euclidean lengths of the segments drawn while the pen is down.
2. Multiply the total length by the requested fraction. For example, the 25% stage of a 400-unit sketch shows the first 100 units.
3. Interpolate the cutoff if it falls between two points.
4. Center the visible strokes, rasterize them into a single-channel `64 × 64` image while preserving the aspect ratio, and scale pixel values to `[0, 1]`.

We generate the partial sketches within each official split so that all versions of a drawing stay together. The game and training pipeline use the same clipping and rasterization code. [Preprocessing code](training/sketch_core.py)

![The same apple sketch at 25%, 50%, 75%, and 100% of its pen-down path length](docs/images/01-cizimin-asamalari.png)

*Four stages of an apple sketch. The percentages represent cumulative pen-down path length.*

## Model architecture and training

The model is a convolutional neural network called `small_cnn_v1`. It takes a grayscale sketch as input and scores each category. The app shows the three highest-scoring categories.

| Layer group | Operation | Output |
| --- | --- | --- |
| Input | Single-channel raster sketch | `1 × 64 × 64` |
| Convolution 1 | 32 `3 × 3` filters, ReLU, `2 × 2` max pooling | `32 × 32 × 32` |
| Convolution 2 | 64 `3 × 3` filters, ReLU, `2 × 2` max pooling | `64 × 16 × 16` |
| Convolution 3 | 128 `3 × 3` filters, ReLU, adaptive average pooling | `128 × 2 × 2` |
| Classifier | Flatten, a 128-unit linear layer, ReLU, and dropout during training | 128 features |
| Output | Linear layer followed by softmax at inference | 50 category scores |

### Expanding from 20 to 50 categories

We transferred the convolutional layers and the 20 existing output rows from the trained baseline, then added output rows for the 30 new categories. For training examples from the original categories, the 20-class model’s scores provided an additional learning target through knowledge distillation.

| Setting | Final training run |
| --- | --- |
| Optimizer | AdamW |
| Batch size | 128 |
| Feature-layer learning rate | `0.0002` |
| Classifier learning rate | `0.001` |
| Distillation weight and temperature | `0.25` and `2.0` |
| Maximum epochs | 20 |
| Early stopping | Stop after four consecutive epochs without an improved selection score. |
| Partial sketches | Sample one of the four stages for each drawing per epoch. |

Checkpoint selection uses the validation set. It first favors epochs that preserve Top-1 accuracy on the original 20 categories at all four stages. It then ranks epochs by mean Top-1 accuracy across the four stages on all 50 categories. The selected weights are evaluated on the test set after training. [Training loop](training/train_50.py) · [Checkpoint selection criterion](training/experiment_50.py)

Training paused at epoch 18 due to the Kaggle session limit and resumed from a checkpoint in Google Colab. The final run reached 20 epochs. Validation selected **epoch 17**, which achieved **68.26%** mean Top-1 accuracy across the four stages. The 20 epochs took approximately **10 hours and 15 minutes** according to the logs, excluding data preparation and the final test.

![Training loss and validation accuracy at the four drawing stages, with epoch 17 marked](docs/images/04-egitim-egrileri.png)

*Training loss and the four validation curves. The dashed line marks epoch 17, which was selected for testing.*

## Test results

**Top-1** means the correct category ranked first. **Top-3** means it appeared among the three highest-ranked predictions. Each row evaluates the same test drawings at the indicated fraction of their pen-down path length.

### All 50 categories

| Drawing observed | Test sketches | Top-1 | Top-3 |
| --- | ---: | ---: | ---: |
| 25% | 125,000 | 34.11% | 58.88% |
| 50% | 125,000 | 64.83% | 84.68% |
| 75% | 125,000 | 84.32% | 94.41% |
| 100% | 125,000 | **89.33%** | **95.83%** |

Top-1 accuracy rises by **55.22 percentage points** between the quarter-length and complete sketches. At the halfway stage, the correct category ranks among the top three in **84.68%** of sketches, showing how alternative guesses can help while a sketch is still in progress. [Final test report](models/main-50/test-report.json)

![Top-1 and Top-3 test accuracy of the 50-class model at all four drawing stages](docs/images/02-test-dogrulugu.png)

### Original 20 and added 30 categories

We evaluated both models on the **same 50,000 sketches** from the original categories. The baseline ranks 20 labels and the expanded model ranks 50. The last column reports the expanded model’s Top-1 accuracy on the 75,000 test sketches from the 30 added categories.

| Drawing observed | 20-class model · original 20 Top-1 | 50-class model · original 20 Top-1 | Change on original 20 | 50-class model · added 30 Top-1 |
| --- | ---: | ---: | ---: | ---: |
| 25% | 55.05% | 42.04% | −13.01 pp | 28.83% |
| 50% | 79.07% | 71.84% | −7.23 pp | 60.15% |
| 75% | 91.07% | 87.81% | −3.27 pp | 81.99% |
| 100% | 94.71% | 92.04% | −2.67 pp | 87.53% |

The largest drop for the original categories occurs at 25% of the drawing. On complete sketches, the gap narrows to 2.67 percentage points. The final report also includes the class order, Top-3 results, and a confusion matrix for each stage. [20-class baseline report](models/test-report.json) · [50-class final report](models/main-50/test-report.json)

![Top-1 accuracy of both models on the same original 20 categories and the changes in percentage points](docs/images/03-eski-20-karsilastirma.png)

### Common confusions on complete sketches

Each arrow points from the true category to the model’s top guess. The rate uses the 2,500 test sketches in the true category. The model predicted `tornado` for 168 `hamburger` sketches (6.72%) and `mushroom` for 151 `umbrella` sketches (6.04%).

![Most common category confusions and their error rates on complete sketches](docs/images/05-karisan-siniflar.png)

## Application architecture and API

```mermaid
flowchart LR
    A["Pen strokes captured in the browser"] --> B["Python prediction service"]
    B --> C["Clip, center, and rasterize to 64 × 64"]
    C --> D["50-class CNN"]
    D --> E["Top three predictions and scores"]
    E --> F["Bilingual labels and selected voice"]
    E --> G["Four-stage comparison after the round"]
```

The browser interface uses HTML, CSS, and JavaScript. The drawing board captures the strokes and sends the updated sketch to the prediction service as it changes. At the end of the round, the service evaluates all four stages in a single request. The browser handles speech synthesis. [Interface guide](web/README.md)

| Endpoint | Purpose |
| --- | --- |
| `GET /` | Player entry, mode selection, drawing board, and results |
| `GET /api/config` | Loaded model and playable category list |
| `GET /api/evaluation` | Test results shown on the evaluation screen |
| `POST /api/predict` | Category names and scores for the submitted strokes |

In a request to `/api/predict`, `lines` is an array of strokes, each containing `[x, y]` points. Set `stages` to `true` to request all four fractions. Live prediction evaluates the drawing as it currently appears.

```json
{
  "lines": [[[120, 240], [180, 190], [260, 240]], [[180, 190], [180, 150]]],
  "stages": true
}
```

## Reproducing the training run

| Notebook | Purpose |
| --- | --- |
| [01 · Colab timing benchmark](notebooks/01_colab_sure_olcumu.ipynb) | Measures GPU training speed in a short run. |
| [02 · 20-class training](notebooks/02_kaggle_egitim.ipynb) | Trains the baseline model and generates its test report. |
| [03 · 50-class trial](notebooks/03_kaggle_50_sinif_deneme.ipynb) | Evaluates the expanded category list on validation data with fewer examples per class. |
| [04 · Full 50-class training](notebooks/04_kaggle_50_sinif_ana_egitim.ipynb) | Starts from the 20-class model and produces the full 50-class model, test report, and figures. |

Upload the 50-class training notebook to Kaggle, enable **GPU** and **Internet**, and select **Save Version → Save & Run All**. The notebook downloads the data archives automatically and updates `checkpoint.pt` after each completed epoch. To resume when the session budget is reached, attach the checkpoint as an input and set `RESUME_CHECKPOINT` to its path. [Notebook guide](notebooks/README.md) · [Kaggle notebook documentation](https://www.kaggle.com/docs/notebooks)

The completed run provides `inference.zip`, `test-report.json`, the training report, and figures inside `cizgi-main-50.zip`. The figures in this README use the final run’s data with English labels. The figure-generation script saves charts as 300 DPI PNGs and PDFs. [Figure-generation code](training/report_figures.py)

## Live deployment

The game is available at **`cizgi.sosyaleski.com.tr`**. Cloudflare Tunnel forwards HTTPS requests to `http://127.0.0.1:8787` on the Windows server. A Windows scheduled task starts the application at boot. The deployed service runs the trained model on the CPU using NumPy. [Live game](https://cizgi.sosyaleski.com.tr/) · [Cloudflare published application routes](https://developers.cloudflare.com/tunnel/get-started/#publish-an-application)

For the Windows deployment, we exported the PyTorch weights to NumPy. Both implementations returned the same top-three predictions in the same order on all 600 inputs, comprising four stages of each of the gallery’s 150 sketches.

The deployed `/healthz` endpoint reports `status: ok` and `classes: 50` when the model is loaded. To check that the prediction service also responds, open the game and draw a sketch. [Live health check](https://cizgi.sosyaleski.com.tr/healthz)

## Repository layout

| Location | Contents |
| --- | --- |
| [`web/`](web/) | Drawing board, game rules, speech, and gallery |
| [`serve.py`](serve.py) | Local application and prediction endpoints |
| [`training/`](training/) | Data preparation, CNN, training, and figure generation |
| [`config/`](config/) | English and Turkish labels, data sources, and experiment settings |
| [`models/main-50/`](models/main-50/) | 50-class inference bundle and test report |
| [`models/`](models/) | 20-class baseline inference bundle and test results |
| [`notebooks/`](notebooks/) | Timing benchmark, category trial, and training notebooks |
| [`docs/images/`](docs/images/) | Final-run figures used in this README |

## Sources and data license

The training sketches and gallery examples come from Google’s **Quick, Draw!** dataset. The gallery scales and centers the sketches for display. The dataset is available under **CC BY 4.0**. [Dataset](https://github.com/googlecreativelab/quickdraw-dataset) · [CC BY 4.0 license](https://creativecommons.org/licenses/by/4.0/)

- For sample counts, GPU throughput, and runtime estimates from the initial T4 benchmark, see the [Colab timing results](notebooks/TIMING_SONUCLARI.md).
- For the initial data exploration and details of the 20-category experiment, see the [project notes](PROJE_INCELEMESI.md).
