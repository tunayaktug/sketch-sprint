"""Prepare a small, attributed selection of the local Quick, Draw! corpus."""

import json
import sys
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "training")]

from build_kaggle_main_50 import configuration
from quickdraw_data import get_archives, verified
from sketch_core import stroke3_to_lines


PILOT = ROOT / "data/pilot/samples-100"
SAMPLES_PER_CATEGORY = 3


def pilot_examples(category):
    drawings = []
    records = PILOT / f"{category['slug']}.ndjson"
    with records.open(encoding="utf-8") as source:
        for line in source:
            record = json.loads(line)
            if record["word"] != category["name"] or not record["recognized"]:
                continue
            lines = [list(zip(x, y, strict=True)) for x, y in record["drawing"] if x]
            if any(a != b for line in lines for a, b in zip(line, line[1:])):
                drawings.append(lines)
            if len(drawings) == SAMPLES_PER_CATEGORY:
                break
    return drawings


def archive_examples(source, base_url):
    cache = ROOT / "data/main-50/npz"
    existing = ROOT / "data/experiment-50/npz" / f"{source['name']}.npz"
    archive = existing if verified(existing, source) else get_archives([source], base_url, cache)[0]

    drawings = []
    with np.load(archive, encoding="latin1", allow_pickle=True) as data:
        for drawing in data["train"]:
            lines = stroke3_to_lines(drawing)
            if not 1 <= len(lines) <= 12 or sum(map(len, lines)) < 12:
                continue
            points = np.concatenate(lines)
            origin = points.min(axis=0)
            size = (points.max(axis=0) - origin).max()
            if size > 0:
                drawings.append([np.rint((line - origin) * (255 / size)).astype(int).tolist() for line in lines])
            if len(drawings) == SAMPLES_PER_CATEGORY:
                break
    return drawings


def build():
    config, _, sources = configuration()
    catalog = config["categories"]
    original = json.loads((ROOT / "config/categories.json").read_text(encoding="utf-8"))["categories"]
    examples = {}
    for category, source in zip(catalog, sources, strict=True):
        if category["id"] < len(original):
            drawings = pilot_examples(category)
        else:
            drawings = archive_examples(source, config["training_source"]["base_url"])
        if len(drawings) != SAMPLES_PER_CATEGORY:
            raise ValueError(f"Not enough preview drawings for {category['name']}")
        examples[category["slug"]] = drawings

    (ROOT / "config/gallery_categories.json").write_text(
        json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
    )
    target = ROOT / "web/category-examples.json"
    # One line per category keeps the data compact while making updates reviewable.
    rows = (f"  {json.dumps(key)}: {json.dumps(drawings, separators=(',', ':'))}"
            for key, drawings in examples.items())
    target.write_text("{\n" + ",\n".join(rows) + "\n}\n", encoding="utf-8")
    print(f"{len(examples)} categories, {len(examples) * SAMPLES_PER_CATEGORY} drawings")


if __name__ == "__main__":
    build()
