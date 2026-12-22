"""Create print-ready figures from the 50-class training and test reports."""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from matplotlib import pyplot as plt
from matplotlib.ticker import FuncFormatter, MaxNLocator


INK = "#24281f"
MUTED = "#626859"
GREEN = "#243d30"
TEAL = "#287a72"
CORAL = "#a63e30"
OCHRE = "#8a621e"
GRID = "#dcded1"


def percent(value, digits=0):
    return "%" + f"{value:.{digits}f}".replace(".", ",")


def drawing_count(value):
    return f"{value:,}".replace(",", ".")


def format_figure(figure, title, note):
    figure.suptitle(title, x=0.015, ha="left", color=INK, fontfamily="DejaVu Serif",
                    fontsize=19, fontweight="bold")
    figure.supxlabel(note, x=0.015, ha="left", color=MUTED, fontsize=9)


def style_axis(axis, grid="y"):
    axis.spines[["top", "right", "left"]].set_visible(False)
    axis.spines["bottom"].set_color(GRID)
    axis.tick_params(length=0, pad=6, colors=MUTED)
    axis.set_axisbelow(True)
    axis.grid(axis=grid, color=GRID, linewidth=0.8)


def stage_axis(axis, stages):
    axis.set_xticks(stages, [percent(stage) for stage in stages])
    axis.set_xlabel("Görülen çizgi uzunluğu")


def save_figure(figure, directory, stem):
    preview = directory / f"{stem}.png"
    figure.savefig(preview, dpi=300, facecolor="white")
    figure.savefig(preview.with_suffix(".pdf"), facecolor="white")
    plt.close(figure)
    return preview


def plot_drawing(example, fractions):
    from sketch_core import clip_lines

    strokes = [np.asarray(stroke, dtype=float) for stroke in example]
    x_min, y_min = np.concatenate(strokes).min(axis=0)
    x_max, y_max = np.concatenate(strokes).max(axis=0)
    pad = 0.1 * max(x_max - x_min, y_max - y_min)
    figure, axes = plt.subplots(1, len(fractions), figsize=(9.3, 3.25), layout="constrained")
    for axis, fraction in zip(axes, fractions, strict=True):
        axis.set_facecolor("#f7f5ed")
        for stroke in clip_lines(strokes, fraction):
            axis.plot(stroke[:, 0], stroke[:, 1], color=GREEN, linewidth=2.8, solid_capstyle="round")
        axis.set(xlim=(x_min - pad, x_max + pad), ylim=(y_max + pad, y_min - pad), aspect="equal")
        axis.spines[:].set_visible(False)
        axis.set(xticks=[], yticks=[], title=percent(100 * fraction))
    format_figure(figure, "Bir elma çiziminin dört aşaması",
                  "Kalem temas hâlindeyken biriken çizgi uzunluğu esas alınır. Kaynak Google Quick, Draw! (CC BY 4.0).")
    return figure


def plot_test_accuracy(comparison):
    stages = [100 * row["fraction"] for row in comparison]
    figure, axis = plt.subplots(figsize=(8.8, 4.2), layout="constrained")
    for metric, label, color, line, marker, offset in (
        ("top3", "İlk üç tahmin (Top-3)", TEAL, "--", "s", 9),
        ("top1", "İlk tahmin (Top-1)", GREEN, "-", "o", -15),
    ):
        values = [100 * row["expanded_on_all_50"][metric] for row in comparison]
        axis.plot(stages, values, label=label, color=color, linestyle=line, marker=marker, linewidth=2.4)
        for stage, value in zip(stages, values, strict=True):
            axis.annotate(percent(value, 1), (stage, value), xytext=(0, offset), textcoords="offset points",
                          color=color, fontsize=10, ha="center")
    stage_axis(axis, stages)
    style_axis(axis)
    axis.set(ylabel="Test doğruluğu", ylim=(-9, 109), xlim=(min(stages) - 7, max(stages) + 7),
             yticks=np.arange(0, 101, 20))
    axis.yaxis.set_major_formatter(FuncFormatter(lambda value, _: percent(value)))
    axis.legend(loc="upper left", frameon=False)
    count = drawing_count(comparison[0]["expanded_on_all_50"]["drawings"])
    format_figure(figure, "Çizim ilerledikçe tahmin doğruluğu", f"50 sınıf · Her aşamada {count} test çizimi")
    return figure


def plot_baseline_comparison(comparison):
    stages = [100 * row["fraction"] for row in comparison]
    positions = np.arange(len(stages))
    figure, (accuracy, difference) = plt.subplots(1, 2, figsize=(10.3, 4.2), width_ratios=(1.15, 1),
                                                 layout="constrained")
    for key, offset, label, color in (
        ("baseline_20", -0.18, "20 sınıflı model", "#818977"),
        ("expanded_on_existing_20", 0.18, "50 sınıflı model", GREEN),
    ):
        values = [100 * row[key]["top1"] for row in comparison]
        bars = accuracy.bar(positions + offset, values, width=0.34, color=color, label=label)
        accuracy.bar_label(bars, labels=[percent(value, 1) for value in values], padding=3, fontsize=8)
    accuracy.set(ylabel="Top-1 test doğruluğu", ylim=(0, 110), yticks=np.arange(0, 101, 20))
    accuracy.yaxis.set_major_formatter(FuncFormatter(lambda value, _: percent(value)))
    accuracy.legend(loc="lower left", bbox_to_anchor=(0, 1), frameon=False, fontsize=9, ncols=2)

    changes = [row["existing_top1_delta_pp"] for row in comparison]
    colors = [GREEN if change >= 0 else CORAL for change in changes]
    difference.bar(positions, changes, width=0.52, color=colors)
    difference.axhline(0, color=MUTED, linewidth=1, zorder=1)
    span = max(1, max(abs(change) for change in changes)) * 1.24
    difference.set(ylim=(-span, span), ylabel="50 sınıflı modelin farkı (yüzde puan)")
    difference.yaxis.set_major_locator(MaxNLocator(nbins=5, symmetric=True))
    for position, change, color in zip(positions, changes, colors, strict=True):
        label = f"{change:+.2f}".replace(".", ",") if round(abs(change), 2) else "0,00"
        difference.annotate(label, (position, change), xytext=(0, 5 if change >= 0 else -13),
                            textcoords="offset points", ha="center", fontsize=10, color=color)
    for axis in (accuracy, difference):
        style_axis(axis)
        axis.set_xticks(positions, [percent(stage) for stage in stages])
        axis.set_xlabel("Görülen çizgi uzunluğu")
    count = drawing_count(comparison[0]["baseline_20"]["drawings"])
    format_figure(figure, "50 sınıfa geçişin eski sınıflara etkisi",
                  f"Aynı {count} test çizimi · Her model kendi sınıf listesinden tahmin yapar")
    return figure


def plot_training(summary):
    history = summary["history"]
    epochs = [row["epoch"] for row in history]
    best = summary["best_epoch"]
    figure, (accuracy, loss) = plt.subplots(1, 2, figsize=(10.3, 4.2), layout="constrained")
    stage_metrics = zip(*(row["stages"] for row in history), strict=True)
    for stages, color, marker in zip(stage_metrics, (OCHRE, CORAL, TEAL, GREEN), ("v", "D", "s", "o"), strict=True):
        values = [100 * row["all"]["top1"] for row in stages]
        accuracy.plot(epochs, values, color=color, marker=marker, linewidth=1.9, markersize=4.5,
                      label=percent(100 * stages[0]["fraction"]))
    accuracy.set(ylabel="Top-1 doğrulama doğruluğu", ylim=(0, 103), yticks=np.arange(0, 101, 20))
    accuracy.yaxis.set_major_formatter(FuncFormatter(lambda value, _: percent(value)))
    accuracy.legend(title="Görülen çizgi", loc="lower left", bbox_to_anchor=(0, 1), ncols=4,
                    frameon=False, fontsize=9)
    loss.plot(epochs, [row["loss"] for row in history], color=GREEN, marker="o", markersize=4.5, linewidth=1.9)
    loss.set_ylabel("Eğitim kaybı")
    for axis in (accuracy, loss):
        style_axis(axis)
        axis.axvline(best, color=MUTED, linestyle="--", linewidth=1.1, zorder=1)
        axis.xaxis.set_major_locator(MaxNLocator(integer=True, nbins=7))
        axis.set(xlabel="Eğitim turu", xlim=(epochs[0] - 0.4, epochs[-1] + 0.4))
    status = "Test için seçilen tur" if summary["finished_training"] else "Şu ana kadar seçilen tur"
    format_figure(figure, "Eğitim ve doğrulama eğrileri", f"Kesikli çizgi · {status} {best}")
    return figure


def plot_confusions(report):
    result = max(report["results"], key=lambda row: row["fraction"])
    names = report["classes_in_confusion_matrix_order"]
    matrix = np.asarray(result["confusion_matrix"])
    totals = matrix.sum(axis=1)
    wrong = matrix.copy()
    np.fill_diagonal(wrong, 0)
    errors = [(100 * wrong[actual, guess] / totals[actual], int(wrong[actual, guess]), actual, guess)
              for actual, guess in zip(*np.nonzero(wrong), strict=True)]
    top = sorted(errors, key=lambda item: (-item[0], -item[1], item[2], item[3]))[:8]
    figure, axis = plt.subplots(figsize=(9.2, 4.15), layout="constrained")
    if top:
        bars = axis.barh(range(len(top)), [item[0] for item in top], color=CORAL, height=0.64)
        axis.set_yticks(range(len(top)), [f"{names[actual]} → {names[guess]}" for _, _, actual, guess in top])
        axis.invert_yaxis()
        style_axis(axis, grid="x")
        max_rate = top[0][0]
        upper = min(100, max_rate * 1.42)
        axis.set(xlim=(0, upper), xlabel="Gerçek sınıf içindeki yanlış tahmin oranı")
        axis.xaxis.set_major_locator(MaxNLocator(nbins=5))
        digits = 0 if max_rate >= 5 else 1 if max_rate >= 0.5 else 2
        axis.xaxis.set_major_formatter(FuncFormatter(lambda value, _: percent(value, digits)))
        for bar, (rate, count, _, _) in zip(bars, top, strict=True):
            inside = rate > upper * 0.75
            axis.annotate(f"{percent(rate, 2)} · {drawing_count(count)} çizim",
                          (rate, bar.get_y() + bar.get_height() / 2),
                          xytext=(-6 if inside else 6, 0), textcoords="offset points", va="center",
                          ha="right" if inside else "left", fontsize=9, color="white" if inside else INK)
    else:
        axis.set_axis_off()
        axis.text(0.5, 0.5, "Bu aşamada yanlış ilk tahmin bulunmadı.", ha="center", va="center", color=INK)
    stage = percent(100 * result["fraction"])
    format_figure(figure, f"Çizimin {stage}’ünde en sık karışan sınıflar",
                  "Solda gerçek sınıf, sağda modelin ilk tahmini · Oran her gerçek sınıf için ayrı hesaplanır")
    return figure


def write_report_figures(summary, report, directory, example):
    directory.mkdir(parents=True, exist_ok=True)
    fractions = [row["fraction"] for row in summary["history"][0]["stages"]]
    with plt.rc_context({"font.family": "DejaVu Sans", "text.color": INK, "axes.labelcolor": INK,
                         "pdf.fonttype": 42}):
        paths = [save_figure(plot_drawing(example, fractions), directory, "01-cizimin-asamalari")]
        if report is not None:
            paths.append(save_figure(plot_test_accuracy(report["comparison"]), directory, "02-test-dogrulugu"))
            paths.append(save_figure(plot_baseline_comparison(report["comparison"]), directory, "03-eski-20-karsilastirma"))
        paths.append(save_figure(plot_training(summary), directory, "04-egitim-egrileri"))
        if report is not None:
            paths.append(save_figure(plot_confusions(report), directory, "05-karisan-siniflar"))
    return paths


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report_dir", type=Path, help="Directory containing the main-50 JSON reports")
    directory = parser.parse_args().report_dir
    summary = json.loads((directory / "training-report.json").read_text(encoding="utf-8"))
    test_path = directory / "test-report.json"
    report = json.loads(test_path.read_text(encoding="utf-8")) if test_path.is_file() else None
    gallery = Path(__file__).resolve().parents[1] / "web/category-examples.json"
    example = json.loads(gallery.read_text(encoding="utf-8"))["apple"][1]
    for path in write_report_figures(summary, report, directory / "figures", example):
        print(path)


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    main()
