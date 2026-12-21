"""Model and drawing preprocessing shared with the local application."""

import numpy as np
import torch
from PIL import Image, ImageDraw
from torch import nn


IMAGE_SIZE = 64
MODEL_NAME = "small_cnn_v1"
PREPROCESSING_NAME = "stroke3_ink_prefix_centered_v1"


def stroke3_to_lines(drawing):
    points = np.cumsum(drawing[:, :2], axis=0, dtype=np.float64)
    ends = np.flatnonzero(drawing[:, 2] == 1) + 1
    return [line for line in np.split(points, ends) if len(line)]


def clip_lines(lines, fraction):
    if not 0 < fraction <= 1:
        raise ValueError("Drawing fraction must be in (0, 1].")
    if fraction == 1:
        return lines
    lengths = [np.linalg.norm(np.diff(line, axis=0), axis=1) for line in lines]
    remaining = fraction * sum(float(segments.sum()) for segments in lengths)
    prefix = []
    for line, segments in zip(lines, lengths):
        distances = np.cumsum(segments)
        if distances.size and distances[-1] >= remaining > 0:
            index = int(np.searchsorted(distances, remaining))
            distance_before = distances[index - 1] if index else 0.0
            position = (remaining - distance_before) / segments[index]
            end = line[index] + (line[index + 1] - line[index]) * position
            return prefix + [np.vstack((line[:index + 1], end))]
        prefix.append(line)
        if distances.size:
            remaining -= distances[-1]
    return prefix


def render_lines(lines):
    """Rasterize the visible polylines. Input coordinates may be in canvas pixels."""
    image = Image.new("L", (IMAGE_SIZE, IMAGE_SIZE), color=0)
    if not len(lines):
        return np.array(image)
    observed = np.concatenate(lines, axis=0)
    lower, upper = observed.min(axis=0), observed.max(axis=0)
    scale = (IMAGE_SIZE - 8) / max(float((upper - lower).max()), 1e-6)
    center = (lower + upper) / 2
    painter = ImageDraw.Draw(image)
    for line in lines:
        xy = (np.asarray(line) - center) * scale + (IMAGE_SIZE - 1) / 2
        coordinates = [tuple(point) for point in xy]
        if len(coordinates) == 1:
            x, y = coordinates[0]
            painter.ellipse((x - 1, y - 1, x + 1, y + 1), fill=255)
        else:
            painter.line(coordinates, fill=255, width=2)
    return np.array(image, dtype=np.uint8)


def image_tensor(image):
    return torch.from_numpy(image).unsqueeze(0).float().div_(255)


def make_model(category_count):
    return nn.Sequential(
        nn.Conv2d(1, 32, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2),
        nn.Conv2d(32, 64, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2),
        nn.Conv2d(64, 128, 3, padding=1), nn.ReLU(), nn.AdaptiveAvgPool2d((2, 2)),
        nn.Flatten(), nn.Linear(512, 128), nn.ReLU(), nn.Dropout(0.2),
        nn.Linear(128, category_count),
    )
