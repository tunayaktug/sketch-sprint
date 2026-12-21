"""Prepare a small, attributed selection of the local Quick, Draw! corpus."""

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PILOT = ROOT / "data/pilot/samples-100"
SAMPLES_PER_CATEGORY = 3


def build():
    config = json.loads((ROOT / "config/categories.json").read_text(encoding="utf-8"))
    examples = {}
    for category in config["categories"]:
        name = category["name"]
        records = PILOT / f"{category['slug']}.ndjson"
        drawings = []
        with records.open(encoding="utf-8") as source:
            for line in source:
                record = json.loads(line)
                if record["word"] != name or not record["recognized"]:
                    continue
                lines = [list(zip(x, y, strict=True)) for x, y in record["drawing"] if x]
                if not any(a != b for line in lines for a, b in zip(line, line[1:])):
                    continue
                drawings.append(lines)
                if len(drawings) == SAMPLES_PER_CATEGORY:
                    break
        if len(drawings) != SAMPLES_PER_CATEGORY:
            raise ValueError(f"Not enough preview drawings for {name}")
        examples[category["slug"]] = drawings

    target = ROOT / "web/category-examples.json"
    # One line per category keeps the data compact while making updates reviewable.
    rows = (f"  {json.dumps(key)}: {json.dumps(drawings, separators=(',', ':'))}"
            for key, drawings in examples.items())
    target.write_text("{\n" + ",\n".join(rows) + "\n}\n", encoding="utf-8")
    print(f"{len(examples)} categories, {len(examples) * SAMPLES_PER_CATEGORY} drawings")


if __name__ == "__main__":
    build()
