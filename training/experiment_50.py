"""Validation-only comparison between the current model and an expanded classifier."""

import argparse
import hashlib
import io
import json
import sys
import time
from pathlib import Path
from zipfile import ZipFile

import torch

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from quickdraw_data import get_archives, prepare_split
from sketch_core import IMAGE_SIZE, MODEL_NAME, PREPROCESSING_NAME, make_model
from train_quickdraw import make_loader, save_checkpoint, train_epoch, write_json


def load_models(bundle, existing, total):
    with ZipFile(io.BytesIO(bundle)) as archive:
        manifest = json.loads(archive.read("model.json"))
        expected_order = [(item["id"], item["name"]) for item in existing]
        bundle_order = [(item["id"], item["name"]) for item in manifest["categories"]]
        if (bundle_order != expected_order or manifest["model"] != MODEL_NAME or
                manifest["preprocessing"] != PREPROCESSING_NAME or manifest["image_size"] != IMAGE_SIZE):
            raise ValueError("The baseline bundle is incompatible with this experiment.")
        weights = torch.load(io.BytesIO(archive.read("model.pt")), map_location="cpu", weights_only=True)

    baseline = make_model(len(existing))
    baseline.load_state_dict(weights)
    expanded = make_model(total)
    expanded[:-1].load_state_dict(baseline[:-1].state_dict())
    # New classes start with fresh rows; every original class keeps its output row.
    with torch.no_grad():
        expanded[-1].weight[:len(existing)].copy_(baseline[-1].weight)
        expanded[-1].bias[:len(existing)].copy_(baseline[-1].bias)
    return baseline, expanded, manifest["trained_epoch"]


def group_scores(totals, first, three):
    samples = int(totals.sum())
    return {"drawings": samples, "top1": int(first.sum()) / samples, "top3": int(three.sum()) / samples}


@torch.inference_mode()
def validation(model, shards, fractions, names, old_count, batch_size, device):
    model.eval()
    count = len(names)
    stages = []
    for fraction in fractions:
        loader = make_loader(shards, (fraction,), batch_size, device)
        matrix = torch.zeros((count, count), dtype=torch.long, device=device)
        top_three = torch.zeros(count, dtype=torch.long, device=device)
        for images, targets in loader:
            images = images.to(device, non_blocking=True)
            targets = targets.to(device, non_blocking=True)
            best = model(images).topk(min(3, count), dim=1).indices
            in_top_three = best.eq(targets[:, None]).any(dim=1).long()
            top_three.scatter_add_(0, targets, in_top_three)
            indices = targets * count + best[:, 0]
            matrix += torch.bincount(indices, minlength=count * count).reshape(count, count)
        matrix, top_three = matrix.cpu(), top_three.cpu()
        totals, top_one = matrix.sum(dim=1), matrix.diag()
        old = slice(0, old_count)
        new = slice(old_count, count)
        scores = {
            "fraction": fraction,
            "all": group_scores(totals, top_one, top_three),
            "existing": group_scores(totals[old], top_one[old], top_three[old]),
        }
        if old_count < count:
            scores["added"] = group_scores(totals[new], top_one[new], top_three[new])
            scores["per_class_top1"] = {name: int(top_one[i]) / int(totals[i]) for i, name in enumerate(names)}
            scores["confusion_matrix"] = matrix.tolist()
        stages.append(scores)
    return stages


def summarize_epoch(stages, baseline):
    for stage, old in zip(stages, baseline, strict=True):
        if stage["existing"]["drawings"] != old["existing"]["drawings"]:
            raise ValueError("Baseline and expanded validation sizes differ.")
        stage["existing_top1_delta_pp"] = 100 * (stage["existing"]["top1"] - old["existing"]["top1"])
    preserves_existing = all(stage["existing_top1_delta_pp"] >= 0 for stage in stages)
    mean_top1 = sum(stage["all"]["top1"] for stage in stages) / len(stages)
    return preserves_existing, mean_top1


def frequent_confusions(stages, names, old_count, limit=8):
    output = []
    for stage in stages:
        pairs = []
        for actual, row in enumerate(stage["confusion_matrix"]):
            for guess, errors in enumerate(row):
                if errors and actual != guess and (actual >= old_count or guess >= old_count):
                    pairs.append({"actual": names[actual], "guess": names[guess], "count": errors})
        pairs.sort(key=lambda row: (-row["count"], row["actual"], row["guess"]))
        output.append({"fraction": stage["fraction"], "pairs": pairs[:limit]})
    return output


def run_experiment(config, experiment, sources, bundle, work, cache, device, npz_input=None):
    existing = config["categories"]
    categories = existing + experiment["added_categories"]
    names = [item["name"] for item in categories]
    old_count = len(existing)
    if len(set(names)) != len(names) or names != [item["name"] for item in sources]:
        raise ValueError("Duplicate categories or archive sources out of order.")
    if [item["id"] for item in existing] != list(range(old_count)):
        raise ValueError("Original class IDs do not match their position.")

    plan = config["proposed_data_plan"]
    fractions = tuple(config["evaluation_fractions"])
    seed = plan["split_seed"]
    started = time.perf_counter()
    torch.manual_seed(seed)
    batch_size = experiment["batch_size"]
    train_limit = experiment["train_per_category"]
    valid_limit = experiment["validation_per_category"]
    epochs = experiment["epochs"]
    if not (1 <= train_limit <= plan["train_per_category"] and
            1 <= valid_limit <= plan["validation_per_category"] and epochs >= 1 and batch_size >= 1):
        raise ValueError("Invalid experiment limits.")
    baseline, expanded, baseline_epoch = load_models(bundle, existing, len(names))
    baseline.to(device)
    expanded.to(device)

    archives = get_archives(sources, config["training_source"]["base_url"], cache / "npz", npz_input)
    source_key = hashlib.sha256(json.dumps(sources, sort_keys=True).encode()).hexdigest()[:16]
    packed = cache / f"packed-{source_key}"
    train, train_counts = prepare_split(
        archives, sources, "train", plan["train_per_category"], train_limit, seed, packed,
    )
    valid, valid_counts = prepare_split(
        archives, sources, "valid", plan["validation_per_category"], valid_limit, seed, packed,
    )
    print(f"Prepared {sum(row['used'] for row in train_counts):,} train and "
          f"{sum(row['used'] for row in valid_counts):,} validation drawings.", flush=True)
    baseline_stages = validation(baseline, valid[:old_count], fractions, names[:old_count],
                                 old_count, batch_size, device)
    del baseline

    optimizer = torch.optim.AdamW([
        {"params": expanded[:-1].parameters(), "lr": experiment["feature_learning_rate"]},
        {"params": expanded[-1].parameters(), "lr": experiment["head_learning_rate"]},
    ])
    work.mkdir(parents=True, exist_ok=True)
    best_score = None
    history = []
    for epoch in range(1, epochs + 1):
        loader = make_loader(train, fractions, batch_size, device, seed=seed + epoch)
        loss = train_epoch(expanded, loader, optimizer, device)
        stages = validation(expanded, valid, fractions, names, old_count, batch_size, device)
        preserves_existing, mean_top1 = summarize_epoch(stages, baseline_stages)
        history.append({
            "epoch": epoch, "loss": loss, "keeps_existing_top1_at_each_stage": preserves_existing,
            "mean_expanded_top1": mean_top1,
            "stages": [{key: value for key, value in row.items()
                        if key not in {"confusion_matrix", "per_class_top1"}} for row in stages],
        })
        score = (preserves_existing, mean_top1)
        if best_score is None or score > best_score:
            best_score, best_epoch, best_stages = score, epoch, stages
            weights = {name: tensor.detach().cpu() for name, tensor in expanded.state_dict().items()}
            save_checkpoint(work / "trial-model.pt", weights)
        deltas = " / ".join(f"{stage['existing_top1_delta_pp']:+.2f}" for stage in stages)
        print(f"Epoch {epoch}/{epochs} | loss {loss:.3f} | mean 50-class top-1 {mean_top1:.2%} | "
              f"old-class change (pp): {deltas}", flush=True)

    report = {
        "purpose": "validation_only_category_screening",
        "baseline_epoch": baseline_epoch,
        "best_trial_epoch": best_epoch,
        "keeps_existing_top1_at_each_stage": best_score[0],
        "categories_in_order": names,
        "settings": experiment,
        "data": {"train": train_counts, "validation": valid_counts, "test_used": False, "seed": seed},
        "baseline": baseline_stages,
        "selected_trial": best_stages,
        "frequent_confusions_with_added_classes": frequent_confusions(best_stages, names, old_count),
        "history": history,
        "device": torch.cuda.get_device_name(device) if device.type == "cuda" else str(device),
        "elapsed_seconds": time.perf_counter() - started,
    }
    write_json(work / "trial-report.json", report)
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--train-per-category", type=int)
    parser.add_argument("--validation-per-category", type=int)
    parser.add_argument("--epochs", type=int)
    parser.add_argument("--output", type=Path, default=Path("data/experiment-50/local"))
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    def read(path):
        return json.loads((root / path).read_text(encoding="utf-8"))

    experiment = read("config/experiment_50.json")
    for key in ("train_per_category", "validation_per_category", "epochs"):
        if getattr(args, key) is not None:
            experiment[key] = getattr(args, key)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    if device.type == "cpu":
        torch.set_num_threads(min(4, torch.get_num_threads()))
    report = run_experiment(
        read("config/categories.json"), experiment, read("config/experiment_50_sources.json"),
        (root / "models/inference.zip").read_bytes(), args.output,
        root / "data/experiment-50", device,
    )
    print(f"Report saved to {args.output / 'trial-report.json'} (selected epoch: {report['best_trial_epoch']})")


if __name__ == "__main__":
    main()
