"""Download the official archives and cache one category/split at a time."""

import base64
import hashlib
import time
from bisect import bisect_right
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote

import numpy as np
import requests
from torch.utils.data import Dataset

from sketch_core import clip_lines, image_tensor, render_lines, stroke3_to_lines


def verified(path, source):
    if not path.is_file() or path.stat().st_size != source["bytes"]:
        return False
    with path.open("rb") as handle:
        digest = hashlib.file_digest(handle, "md5").digest()
    return base64.b64encode(digest).decode("ascii") == source["md5_base64"]


def get_archives(sources, base_url, cache, input_directory=None):
    def fetch(source):
        filename = source["name"] + ".npz"
        if input_directory is not None:
            path = Path(input_directory) / filename
            if verified(path, source):
                return path
            raise ValueError(f"Missing file or checksum mismatch: {path}")
        path = cache / filename
        if verified(path, source):
            return path
        temporary = path.with_suffix(".part")
        url = base_url + quote(filename, safe="")
        for attempt in range(3):
            try:
                with requests.get(url, stream=True, timeout=(15, 60)) as response:
                    response.raise_for_status()
                    with temporary.open("wb") as handle:
                        for chunk in response.iter_content(1024 * 1024):
                            handle.write(chunk)
                if not verified(temporary, source):
                    raise ValueError(f"Checksum mismatch: {filename}")
                temporary.replace(path)
                return path
            except (requests.RequestException, ValueError) as error:
                if attempt == 2:
                    raise RuntimeError(f"Cannot fetch {filename}. Enable Internet or set NPZ_INPUT.") from error
                time.sleep(attempt + 1)
            finally:
                temporary.unlink(missing_ok=True)

    cache.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=2) as pool:
        return list(pool.map(fetch, sources))


def pack_records(records, indices):
    drawings = []
    for index in indices:
        drawing = np.asarray(records[index])
        if drawing.ndim != 2 or drawing.shape[1] != 3:
            raise ValueError(f"Invalid stroke-3 record at index {index}")
        if len(drawing):
            drawings.append(drawing)
    if not drawings:
        raise ValueError("Split has no nonempty drawings.")
    lengths = np.array([len(drawing) for drawing in drawings], dtype=np.int64)
    ends = np.cumsum(lengths)
    starts = ends - lengths
    points = np.concatenate(drawings, dtype=np.float32)
    if not np.isfinite(points).all() or not np.isin(points[:, 2], [0, 1]).all():
        raise ValueError("Invalid coordinates or pen flags.")
    # Row i moves from i-1 to i. Only the flag at i-1 decides if ink is drawn.
    ink_moves = np.any(points[:, :2] != 0, axis=1)
    ink_moves[1:] &= points[:-1, 2] == 0
    ink_moves[starts] = False
    has_ink = np.logical_or.reduceat(ink_moves, starts)
    return points, np.column_stack((starts[has_ink], ends[has_ink]))


def prepare_split(archives, sources, split, expected, limit, seed, cache):
    cache.mkdir(parents=True, exist_ok=True)
    shards, counts = [], []
    for label, (archive, source) in enumerate(zip(archives, sources, strict=True)):
        folder = cache / f"{split}-{label}-{expected}-{limit}-{seed}"
        folder.mkdir(exist_ok=True)
        points_path, offsets_path = folder / "points.npy", folder / "offsets.npy"
        if not offsets_path.is_file() or not points_path.is_file():
            # Archives have already passed the pinned source checksum check.
            with np.load(archive, encoding="latin1", allow_pickle=True) as data:
                records = data[split]
                if len(records) != expected:
                    raise ValueError(f"{archive.name} {split}: expected {expected}, got {len(records)}")
                if limit < expected:
                    rng = np.random.default_rng(seed + label)
                    indices = np.sort(rng.choice(expected, size=limit, replace=False))
                else:
                    indices = range(expected)
                points, offsets = pack_records(records, indices)
                del records
            np.save(points_path, points, allow_pickle=False)
            temporary = folder / "offsets.tmp.npy"
            np.save(temporary, offsets, allow_pickle=False)
            temporary.replace(offsets_path)
            del points, offsets
        points = np.load(points_path, mmap_mode="r", allow_pickle=False)
        offsets = np.load(offsets_path, mmap_mode="r", allow_pickle=False)
        if not len(offsets):
            raise ValueError(f"{archive.name} {split}: no drawing with ink")
        shards.append((points, offsets))
        counts.append({"category": source["name"], "selected": limit, "used": len(offsets),
                       "zero_ink_excluded": limit - len(offsets)})
    return shards, counts


class QuickDrawSplit(Dataset):
    def __init__(self, shards, fractions, rng=None):
        self.shards = shards
        self.fractions = fractions
        self.rng = rng
        self.ends = np.cumsum([len(offsets) for _, offsets in shards]).tolist()

    def __len__(self):
        return self.ends[-1]

    def __getitem__(self, index):
        label = bisect_right(self.ends, index)
        local = index - (self.ends[label - 1] if label else 0)
        points, offsets = self.shards[label]
        start, end = offsets[local]
        fraction = self.fractions[0] if self.rng is None else self.rng.choice(self.fractions)
        lines = clip_lines(stroke3_to_lines(points[start:end]), fraction)
        return image_tensor(render_lines(lines)), label
