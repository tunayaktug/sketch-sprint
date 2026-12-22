"""Fine-tune the expanded classifier on the official Quick, Draw! splits."""

import hashlib
import json
import time
from pathlib import Path

import torch
from torch.nn import functional as F

from experiment_50 import load_models, summarize_epoch, validation
from quickdraw_data import get_archives, prepare_split
from train_quickdraw import export_results, make_loader, save_checkpoint, write_json


def train_with_teacher(model, teacher, loader, optimizer, device, settings, old_count):
    model.train()
    loss_total = torch.zeros((), device=device)
    temperature = settings["distillation_temperature"]
    weight = settings["distillation_weight"]
    for images, labels in loader:
        old_indices = (labels < old_count).nonzero(as_tuple=True)[0].to(device)
        images = images.to(device, non_blocking=True)
        labels = labels.to(device, non_blocking=True)
        optimizer.zero_grad(set_to_none=True)
        scores = model(images)
        loss = F.cross_entropy(scores, labels)
        if old_indices.numel():
            with torch.no_grad():
                teacher_scores = teacher(images.index_select(0, old_indices))
                teacher_probabilities = (teacher_scores.float() / temperature).softmax(dim=1)
            old_scores = scores.index_select(0, old_indices).float() / temperature
            # Normalize over all classes so new guesses also compete on old drawings.
            old_log_probabilities = old_scores.log_softmax(dim=1)[:, :old_count]
            agreement = F.kl_div(old_log_probabilities, teacher_probabilities, reduction="batchmean")
            loss = loss + weight * temperature**2 * agreement
        loss.backward()
        optimizer.step()
        loss_total += loss.detach() * labels.numel()
    if not torch.isfinite(loss_total).item():
        raise RuntimeError("Training loss is not finite.")
    return (loss_total / len(loader.dataset)).item()


def run_main_50(config, settings, sources, bundle, work, cache, device, *,
                resume_path=None, npz_input=None):
    started = time.perf_counter()
    categories = config["categories"]
    old_count = 20
    names = [category["name"] for category in categories]
    if (len(set(names)) != 50 or names != [source["name"] for source in sources] or
            [category["id"] for category in categories] != list(range(50))):
        raise ValueError("Expected 50 unique categories with matching IDs and archive order.")

    plan = config["proposed_data_plan"]
    seed = plan["split_seed"]
    fractions = tuple(config["evaluation_fractions"])
    sizes = {"train": plan["train_per_category"], "valid": plan["validation_per_category"],
             "test": plan["test_per_category"]}
    max_epochs, patience, batch_size = (settings[key] for key in ("max_epochs", "patience", "batch_size"))
    budget = 60 * settings["session_minutes"]
    if min(max_epochs, patience, batch_size, budget, settings["distillation_temperature"]) <= 0:
        raise ValueError("Epoch limits, batch size, temperature, and time budget must be positive.")
    spec = {
        "version": 1, "config": config, "sources": sources,
        "baseline_sha256": hashlib.sha256(bundle).hexdigest(),
        "settings": {key: value for key, value in settings.items() if key != "session_minutes"},
    }
    fingerprint = hashlib.sha256(json.dumps(spec, sort_keys=True).encode()).hexdigest()
    work.mkdir(parents=True, exist_ok=True)
    checkpoint = work / "checkpoint.pt"
    resume = Path(resume_path) if resume_path else checkpoint
    state = None
    for path in dict.fromkeys((resume, checkpoint)):
        if path == checkpoint and not path.is_file() and not (resume_path and resume == checkpoint):
            continue
        candidate = torch.load(path, map_location="cpu", weights_only=True)
        if candidate["fingerprint"] != fingerprint:
            raise ValueError(f"Checkpoint settings or baseline differ: {path}")
        if state is None or candidate["epoch"] >= state["epoch"]:
            state = candidate

    torch.manual_seed(seed)
    teacher, model, baseline_epoch = load_models(bundle, categories[:old_count], len(names))
    teacher.to(device).eval()
    model.to(device)
    optimizer = torch.optim.AdamW([
        {"params": model[:-1].parameters(), "lr": settings["feature_learning_rate"]},
        {"params": model[-1].parameters(), "lr": settings["head_learning_rate"]},
    ])
    epoch, stale, best_epoch = 0, 0, 0
    best_score, best_weights, baseline_validation = None, None, None
    history, counts = [], {}
    if state is not None:
        model.load_state_dict(state["model"])
        optimizer.load_state_dict(state["optimizer"])
        torch.set_rng_state(state["torch_rng"])
        if device.type == "cuda" and state["cuda_rng"] is not None:
            torch.cuda.set_rng_state(state["cuda_rng"], device=device)
        epoch, stale, best_epoch = state["epoch"], state["stale"], state["best_epoch"]
        best_score, best_weights = state["best_score"], state["best_weights"]
        baseline_validation = state["baseline_validation"]
        history, counts = state["history"], state["counts"]
        if resume != checkpoint:
            save_checkpoint(checkpoint, state)
        del state, candidate
        print(f"Resuming after epoch {epoch}.", flush=True)

    archives = get_archives(sources, config["training_source"]["base_url"], cache / "npz", npz_input)
    source_key = hashlib.sha256(json.dumps(sources, sort_keys=True).encode()).hexdigest()[:16]

    def prepare(split):
        shards, counts[split] = prepare_split(
            archives, sources, split, sizes[split], sizes[split], seed, cache / f"packed-{source_key}",
        )
        return shards

    if epoch < max_epochs and stale < patience:
        train = prepare("train")
        valid = prepare("valid")
        print(f"Prepared {sum(row['used'] for row in counts['train']):,} train and "
              f"{sum(row['used'] for row in counts['valid']):,} validation drawings.", flush=True)
        if baseline_validation is None:
            baseline_validation = validation(teacher, valid[:old_count], fractions, names[:old_count],
                                             old_count, batch_size, device)
        starting_epoch = epoch
        while epoch < max_epochs and stale < patience:
            # Keep some session time available for the held-out evaluation and export.
            if epoch > starting_epoch and time.perf_counter() - started + 1.25 * history[-1]["seconds"] + 900 > budget:
                print("Session budget reached. The next run can continue from checkpoint.pt.", flush=True)
                break
            epoch += 1
            epoch_started = time.perf_counter()
            loader = make_loader(train, fractions, batch_size, device, seed=seed + epoch)
            loss = train_with_teacher(model, teacher, loader, optimizer, device, settings, old_count)
            stages = validation(model, valid, fractions, names, old_count, batch_size, device)
            score = summarize_epoch(stages, baseline_validation)
            if best_score is None or score > best_score:
                best_score, best_epoch, stale = score, epoch, 0
                best_weights = {name: value.detach().cpu().clone() for name, value in model.state_dict().items()}
            else:
                stale += 1
            seconds = time.perf_counter() - epoch_started
            history.append({
                "epoch": epoch, "seconds": seconds, "loss": loss,
                "keeps_existing_top1_at_each_stage": score[0], "mean_expanded_top1": score[1],
                "stages": [{key: value for key, value in row.items()
                            if key not in {"confusion_matrix", "per_class_top1"}} for row in stages],
            })
            save_checkpoint(checkpoint, {
                "fingerprint": fingerprint, "epoch": epoch, "stale": stale, "best_epoch": best_epoch,
                "best_score": best_score, "best_weights": best_weights, "baseline_validation": baseline_validation,
                "history": history, "counts": counts, "model": model.state_dict(),
                "optimizer": optimizer.state_dict(), "torch_rng": torch.get_rng_state(),
                "cuda_rng": torch.cuda.get_rng_state(device) if device.type == "cuda" else None,
            })
            top_one = " / ".join(f"{row['all']['top1']:.1%}" for row in stages)
            deltas = " / ".join(f"{row['existing_top1_delta_pp']:+.2f}" for row in stages)
            print(f"Epoch {epoch}/{max_epochs} | {seconds / 60:.2f} min | loss {loss:.3f} | "
                  f"validation top-1 {top_one} | old-class change (pp): {deltas}", flush=True)
        del train, valid, loader

    finished = epoch >= max_epochs or stale >= patience
    summary = {
        "finished_training": finished, "epoch": epoch, "best_epoch": best_epoch,
        "baseline_epoch": baseline_epoch, "baseline_validation": baseline_validation,
        "keeps_existing_validation_top1_at_each_stage": best_score[0],
        "best_mean_validation_top1": best_score[1], "split_counts": counts, "history": history,
        "settings": settings, "specification_sha256": fingerprint, "categories_in_order": names,
    }
    write_json(work / "training-report.json", summary)
    if not finished:
        return summary, None

    model.load_state_dict(best_weights)
    test = prepare("test")
    baseline_test = validation(teacher, test[:old_count], fractions, names[:old_count], old_count, batch_size, device)
    stages = validation(model, test, fractions, names, old_count, batch_size, device)
    keeps_old_top1, _ = summarize_epoch(stages, baseline_test)
    comparison = []
    for row, old in zip(stages, baseline_test, strict=True):
        comparison.append({
            "fraction": row["fraction"], "baseline_20": old["existing"],
            "expanded_on_existing_20": row["existing"], "expanded_on_added_30": row["added"],
            "expanded_on_all_50": row["all"], "existing_top1_delta_pp": row["existing_top1_delta_pp"],
            "per_class_top1": row["per_class_top1"],
        })
    results = [{"fraction": row["fraction"], **row["all"], "confusion_matrix": row["confusion_matrix"]}
               for row in stages]
    export_results(work, results, categories, best_weights, best_epoch, config, counts["test"])
    report = json.loads((work / "test-report.json").read_text(encoding="utf-8"))
    report.update(baseline_epoch=baseline_epoch, keeps_existing_test_top1_at_each_stage=keeps_old_top1,
                  comparison=comparison)
    write_json(work / "test-report.json", report)
    write_json(work / "categories.json", config)
    write_json(work / "training-report.json", summary)
    return summary, report
