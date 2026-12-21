"""Train one classifier on complete and partial drawings."""

import csv
import hashlib
import json
import random
import time
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import torch
from torch import nn
from torch.utils.data import DataLoader

import sketch_core
from quickdraw_data import QuickDrawSplit, get_archives, prepare_split
from sketch_core import IMAGE_SIZE, MODEL_NAME, PREPROCESSING_NAME, make_model


def write_json(path, value):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(value, indent=2, ensure_ascii=False), encoding="utf-8")
    temporary.replace(path)


def save_checkpoint(path, value):
    temporary = path.with_suffix(".tmp")
    torch.save(value, temporary)
    temporary.replace(path)


def make_loader(shards, fractions, batch_size, device, seed=None):
    rng = random.Random(seed) if seed is not None else None
    generator = torch.Generator().manual_seed(seed if seed is not None else 0)
    return DataLoader(
        QuickDrawSplit(shards, fractions, rng), batch_size=batch_size,
        shuffle=seed is not None, generator=generator, num_workers=0,
        pin_memory=device.type == "cuda",
    )


def train_epoch(model, loader, optimizer, device):
    model.train()
    loss_sum = torch.zeros((), device=device)
    criterion = nn.CrossEntropyLoss()
    for images, targets in loader:
        images = images.to(device, non_blocking=True)
        targets = targets.to(device, non_blocking=True)
        optimizer.zero_grad(set_to_none=True)
        loss = criterion(model(images), targets)
        loss.backward()
        optimizer.step()
        loss_sum += loss.detach() * targets.numel()
    average = (loss_sum / len(loader.dataset)).item()
    if not torch.isfinite(loss_sum).item():
        raise RuntimeError("Training loss is not finite.")
    return average


@torch.inference_mode()
def evaluate(model, shards, fractions, count, batch_size, device, with_confusion=False):
    model.eval()
    results = []
    for fraction in fractions:
        loader = make_loader(shards, (fraction,), batch_size, device)
        correct = torch.zeros(2, dtype=torch.long, device=device)
        confusion = torch.zeros((count, count), dtype=torch.long, device=device)
        for images, targets in loader:
            targets = targets.to(device, non_blocking=True)
            logits = model(images.to(device, non_blocking=True))
            best = logits.topk(min(3, count), dim=1).indices
            matches = best.eq(targets[:, None])
            correct += torch.stack((matches[:, 0].sum(), matches.any(dim=1).sum()))
            if with_confusion:
                pairs = targets * count + best[:, 0]
                confusion += torch.bincount(pairs, minlength=count**2).reshape(count, count)
        top1, top3 = correct.tolist()
        size = len(loader.dataset)
        row = {"fraction": fraction, "drawings": size, "top1": top1 / size, "top3": top3 / size}
        if with_confusion:
            row["confusion_matrix"] = confusion.tolist()
        results.append(row)
    return results


def run_training(config, sources, work, cache, device, *, smoke,
                 epochs_per_run=4, session_minutes=90, resume_path=None,
                 npz_input=None, batch_size=128, max_epochs=20, patience=4):
    started = time.perf_counter()
    categories = config["categories"]
    if [source["name"] for source in sources] != [category["name"] for category in categories]:
        raise ValueError("Source and category order differ.")
    if [category["id"] for category in categories] != list(range(len(categories))):
        raise ValueError("Category IDs must follow their order in the configuration.")
    if epochs_per_run < 1 or session_minutes <= 0 or max_epochs < 1 or patience < 1:
        raise ValueError("Epoch limits, session budget, and patience must be positive.")
    plan = config["proposed_data_plan"]
    fractions = tuple(config["evaluation_fractions"])
    seed = plan["split_seed"]
    expected = {"train": plan["train_per_category"], "valid": plan["validation_per_category"],
                "test": plan["test_per_category"]}
    limits = {**expected}
    if smoke:
        limits.update(train=min(500, expected["train"]), valid=min(100, expected["valid"]))
        max_epochs = 1
    lr = 1e-3
    spec = {
        "version": 1, "smoke": smoke, "model": MODEL_NAME, "preprocessing": PREPROCESSING_NAME,
        "categories": categories, "sources": sources, "fractions": list(fractions),
        "expected_counts": expected, "limits": limits, "seed": seed, "batch_size": batch_size,
        "learning_rate": lr, "max_epochs": max_epochs, "patience": patience,
    }
    fingerprint = hashlib.sha256(json.dumps(spec, sort_keys=True).encode()).hexdigest()
    work = Path(work) / ("smoke" if smoke else "main")
    work.mkdir(parents=True, exist_ok=True)
    checkpoint = work / "checkpoint.pt"
    resume = Path(resume_path) if resume_path else checkpoint
    state = None
    if resume_path or resume.is_file():
        state = torch.load(resume, map_location="cpu", weights_only=True)
        if state["fingerprint"] != fingerprint:
            raise ValueError("Checkpoint belongs to a different configuration or run mode.")
        if resume != checkpoint and checkpoint.is_file():
            local = torch.load(checkpoint, map_location="cpu", weights_only=True)
            if local["fingerprint"] != fingerprint:
                raise ValueError("Existing output belongs to a different configuration.")
            if local["epoch"] >= state["epoch"]:
                state = local
        # Re-save imported state so a finished checkpoint also becomes an output.
        if resume != checkpoint:
            save_checkpoint(checkpoint, state)

    cache = Path(cache)
    archives = get_archives(sources, config["training_source"]["base_url"], cache / "npz", npz_input)

    def prepare(split):
        return prepare_split(archives, sources, split, expected[split], limits[split],
                             seed, cache / f"packed-{fingerprint[:16]}")

    torch.manual_seed(seed)
    model = make_model(len(categories)).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=lr)
    history, best_weights, best_score, best_epoch = [], None, -1.0, 0
    epoch, stale = 0, 0
    split_counts = {}
    if state is not None:
        model.load_state_dict(state["model"])
        optimizer.load_state_dict(state["optimizer"])
        torch.set_rng_state(state["torch_rng"])
        if device.type == "cuda" and state["cuda_rng"] is not None:
            torch.cuda.set_rng_state(state["cuda_rng"], device=device)
        history, best_weights = state["history"], state["best_weights"]
        best_score, best_epoch = state["best_score"], state["best_epoch"]
        epoch, stale = state["epoch"], state["stale"]
        split_counts = state["split_counts"]
        print(f"Resuming after epoch {epoch}.", flush=True)
        del state

    finished = epoch >= max_epochs or stale >= patience
    if not finished:
        train, split_counts["train"] = prepare("train")
        valid, split_counts["valid"] = prepare("valid")
        print(f"Prepared {sum(len(o) for _, o in train):,} train and "
              f"{sum(len(o) for _, o in valid):,} validation drawings.", flush=True)
        starting_epoch = epoch
        run_until = min(max_epochs, starting_epoch + epochs_per_run)
        while epoch < run_until and stale < patience:
            elapsed = time.perf_counter() - started
            if epoch > starting_epoch and elapsed + 1.25 * history[-1]["seconds"] > session_minutes * 60:
                print("Stopping at the session time budget before starting another epoch.", flush=True)
                break
            epoch += 1
            epoch_start = time.perf_counter()
            loader = make_loader(train, fractions, batch_size, device, seed=seed + epoch)
            loss = train_epoch(model, loader, optimizer, device)
            validation = evaluate(model, valid, fractions, len(categories), batch_size, device)
            score = sum(row["top1"] for row in validation) / len(validation)
            if score > best_score:
                best_score, best_epoch, stale = score, epoch, 0
                best_weights = {name: value.detach().cpu().clone() for name, value in model.state_dict().items()}
            else:
                stale += 1
            seconds = time.perf_counter() - epoch_start
            history.append({"epoch": epoch, "loss": loss, "mean_validation_top1": score,
                            "validation": validation, "seconds": seconds})
            save_checkpoint(checkpoint, {
                "fingerprint": fingerprint, "epoch": epoch, "model": model.state_dict(),
                "optimizer": optimizer.state_dict(), "torch_rng": torch.get_rng_state(),
                "cuda_rng": torch.cuda.get_rng_state(device) if device.type == "cuda" else None,
                "history": history, "best_weights": best_weights, "best_score": best_score,
                "best_epoch": best_epoch, "stale": stale, "split_counts": split_counts,
            })
            stages = " / ".join(f"{row['top1']:.1%}" for row in validation)
            print(f"Epoch {epoch}/{max_epochs} | {seconds / 60:.2f} min | "
                  f"loss {loss:.3f} | validation top-1 {stages}", flush=True)

    finished = epoch >= max_epochs or stale >= patience
    summary = {"experiment": spec, "epoch": epoch, "finished_training": finished,
               "device": torch.cuda.get_device_name(device) if device.type == "cuda" else str(device),
               "torch_version": str(torch.__version__), "best_epoch": best_epoch,
               "best_mean_validation_top1": best_score, "split_counts": split_counts, "history": history}
    write_json(work / "training-report.json", summary)
    if smoke:
        print(f"Smoke outputs: {work}", flush=True)
    elif not finished:
        print(f"Session outputs: {work}. Continue with checkpoint.pt in the next session.", flush=True)
    else:
        model.load_state_dict(best_weights)
        test, split_counts["test"] = prepare("test")
        results = evaluate(model, test, fractions, len(categories), batch_size, device, with_confusion=True)
        export_results(work, results, categories, best_weights, best_epoch, config, split_counts["test"])
        write_json(work / "training-report.json", summary)
    return summary


def export_results(work, results, categories, weights, best_epoch, config, test_counts):
    from matplotlib import pyplot as plt

    class_names = [category["name"] for category in categories]
    write_json(work / "test-report.json", {
        "best_epoch": best_epoch, "classes_in_confusion_matrix_order": class_names,
        "test_counts": test_counts, "results": results,
    })
    with (work / "accuracy.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["drawing_percent", "drawings", "top1_percent", "top3_percent"])
        for row in results:
            writer.writerow([round(100 * row["fraction"]), row["drawings"],
                             round(100 * row["top1"], 4), round(100 * row["top3"], 4)])
    x = [round(row["fraction"] * 100) for row in results]
    figure, axis = plt.subplots(figsize=(7, 4), layout="constrained")
    for metric, label in (("top1", "İlk tahmin"), ("top3", "İlk üç tahmin")):
        axis.plot(x, [row[metric] * 100 for row in results], marker="o", label=label)
    axis.set(xlabel="Görülen çizim (%)", ylabel="Test doğruluğu (%)", xticks=x, ylim=(0, 100))
    axis.grid(axis="y", alpha=0.25)
    axis.legend()
    figure.savefig(work / "accuracy.png", dpi=160)
    plt.close(figure)

    save_checkpoint(work / "model.pt", weights)
    manifest = {
        "model": MODEL_NAME, "preprocessing": PREPROCESSING_NAME, "image_size": IMAGE_SIZE,
        "categories": categories, "data_source": config["source_repository"],
        "data_license": config["data_license"], "trained_epoch": best_epoch,
    }
    write_json(work / "model.json", manifest)
    temporary = work / "inference.tmp.zip"
    with ZipFile(temporary, "w", compression=ZIP_DEFLATED) as archive:
        archive.write(sketch_core.__file__, "sketch_core.py")
        for name in ("model.pt", "model.json"):
            archive.write(work / name, name)
    temporary.replace(work / "inference.zip")
    print(f"Final test results and inference.zip saved in {work}.", flush=True)
