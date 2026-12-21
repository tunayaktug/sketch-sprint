"""Train the interface preview from the small local NDJSON pilot."""

import json
import sys
from pathlib import Path

import numpy as np
import torch
from torch import nn

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from training.sketch_core import clip_lines, make_model, render_lines


def main():
    config = json.loads((ROOT / "config/categories.json").read_text(encoding="utf-8"))
    categories = config["categories"]
    fractions = config["evaluation_fractions"]
    samples = ROOT / "data/pilot/samples-100"
    inputs, labels = [], []
    for category in categories:
        path = samples / f"{category['slug']}.ndjson"
        for record in path.read_text(encoding="utf-8").splitlines():
            drawing = [
                np.column_stack(stroke) for stroke in json.loads(record)["drawing"] if len(stroke[0])
            ]
            if not drawing:
                continue
            inputs.append([render_lines(clip_lines(drawing, fraction)) for fraction in fractions])
            labels.append(category["id"])
    images = torch.from_numpy(np.asarray(inputs))
    targets = torch.tensor(labels, dtype=torch.long)
    del inputs

    torch.manual_seed(42)
    torch.set_num_threads(3)
    model = make_model(len(categories))
    optimizer = torch.optim.AdamW(model.parameters(), lr=0.002)
    loss_fn = nn.CrossEntropyLoss()
    for epoch in range(12):
        order = torch.randperm(len(targets))
        loss_sum = 0.0
        for indices in order.split(64):
            stages = torch.randint(len(fractions), (len(indices),))
            batch = images[indices, stages].unsqueeze(1).float() / 255
            optimizer.zero_grad(set_to_none=True)
            loss = loss_fn(model(batch), targets[indices])
            loss.backward()
            optimizer.step()
            loss_sum += loss.item() * len(indices)
        print(f"Preview epoch {epoch + 1}/12: loss {loss_sum / len(targets):.3f}", flush=True)

    output = ROOT / "models/pilot.pt"
    output.parent.mkdir(exist_ok=True)
    torch.save(model.state_dict(), output.with_suffix(".tmp"))
    output.with_suffix(".tmp").replace(output)
    print(output, flush=True)


if __name__ == "__main__":
    main()
