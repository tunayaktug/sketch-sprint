"""Serve the drawing game and optional local PyTorch model."""

import argparse
import io
import json
import math
import mimetypes
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
WEB = ROOT / "web"
MODELS = ROOT / "models"
CONFIG = json.loads((ROOT / "config/categories.json").read_text(encoding="utf-8"))
LABELS = CONFIG["categories"]
FRACTIONS = CONFIG["evaluation_fractions"]
GALLERY_LABELS = json.loads((ROOT / "config/gallery_categories.json").read_text(encoding="utf-8"))
STATIC = {
    "/": "index.html",
    "/app.js": "app.js",
    "/board.js": "board.js",
    "/gallery.js": "gallery.js",
    "/style.css": "style.css",
    "/category-examples.json": "category-examples.json",
}


class Predictor:
    def __init__(self):
        self.model = None
        self.mode = "none"
        self.labels = LABELS
        expanded = MODELS / "main-50"
        self.model_dir = expanded if (expanded / "inference.zip").is_file() else MODELS
        bundle = self.model_dir / "inference.zip"
        pilot = MODELS / "pilot.pt"
        if not bundle.is_file() and not pilot.is_file():
            return

        import numpy as np
        import torch

        from training import sketch_core

        torch.set_num_threads(2)
        self.np, self.torch, self.core = np, torch, sketch_core
        if bundle.is_file():
            with ZipFile(bundle) as archive:
                manifest = json.loads(archive.read("model.json"))
                order = [(label["id"], label["name"]) for label in manifest["categories"]]
                matched_labels = next((labels for labels in (LABELS, GALLERY_LABELS)
                                       if order == [(label["id"], label["name"]) for label in labels]), None)
                if (manifest["model"] != sketch_core.MODEL_NAME or
                        manifest["preprocessing"] != sketch_core.PREPROCESSING_NAME or
                        manifest["image_size"] != sketch_core.IMAGE_SIZE or matched_labels is None):
                    raise ValueError("Model paketi bu uygulamanın veri ayarlarıyla uyuşmuyor.")
                weights = torch.load(io.BytesIO(archive.read("model.pt")),
                                     map_location="cpu", weights_only=True)
                self.labels = matched_labels
            self.mode = "trained"
        else:
            weights = torch.load(pilot, map_location="cpu", weights_only=True)
            self.mode = "pilot"
        self.model = sketch_core.make_model(len(self.labels))
        self.model.load_state_dict(weights)
        self.model.eval()

    def predict(self, drawing, fractions):
        lines = [self.np.asarray(stroke, dtype=float) for stroke in drawing]
        images = [
            self.core.image_tensor(self.core.render_lines(self.core.clip_lines(lines, fraction)))
            for fraction in fractions
        ]
        with self.torch.inference_mode():
            scores, ids = self.model(self.torch.stack(images)).softmax(dim=1).topk(3, dim=1)
        return [
            {"fraction": fraction, "predictions": [
                {"name": self.labels[index]["name"], "speech": self.labels[index]["speech_en"], "score": score}
                for score, index in zip(score_row, id_row)
            ]}
            for fraction, score_row, id_row in zip(fractions, scores.tolist(), ids.tolist())
        ]


def valid_drawing(lines):
    if not isinstance(lines, list) or len(lines) > 2048:
        return False
    count = 0
    for stroke in lines:
        if not isinstance(stroke, list) or not stroke:
            return False
        count += len(stroke)
        if count > 20000:
            return False
        for point in stroke:
            if not isinstance(point, list) or len(point) != 2 or any(
                type(value) not in (int, float) or not 0 <= value <= 1000 or not math.isfinite(value)
                for value in point
            ):
                return False
    return True


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        if args and isinstance(args[0], str) and "POST /api/predict" in args[0]:
            return
        super().log_message(format, *args)

    def reply(self, data, content_type, status=200):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        try:
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):
            pass  # A newer drawing can supersede a live prediction.

    def send_json(self, value, status=200):
        self.reply(json.dumps(value, ensure_ascii=False).encode(), "application/json; charset=utf-8", status)

    def do_GET(self):
        if self.path in STATIC:
            file = WEB / STATIC[self.path]
            mime = mimetypes.guess_type(file.name)[0] or "application/octet-stream"
            self.reply(file.read_bytes(), mime + "; charset=utf-8")
        elif self.path == "/api/config":
            self.send_json({"categories": self.server.predictor.labels, "gallery_categories": GALLERY_LABELS,
                            "model": self.server.predictor.mode})
        elif self.path == "/api/evaluation":
            report_path = self.server.predictor.model_dir / "test-report.json"
            report = json.loads(report_path.read_text(encoding="utf-8")) if report_path.is_file() else None
            names = [label["name"] for label in self.server.predictor.labels]
            self.send_json(report if report and report.get("classes_in_confusion_matrix_order") == names else None)
        else:
            self.send_error(404)

    def do_POST(self):
        if self.path != "/api/predict":
            self.send_error(404)
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 1024 * 1024:
                raise ValueError
            payload = json.loads(self.rfile.read(size))
            if not isinstance(payload, dict):
                raise ValueError
            lines = payload.get("lines")
            if not valid_drawing(lines):
                raise ValueError
        except (ValueError, RecursionError):
            self.send_json({"error": "Çizim okunamadı."}, 400)
            return
        predictor = self.server.predictor
        fractions = FRACTIONS if payload.get("stages") is True else [1]
        results = predictor.predict(lines, fractions) if lines and predictor.model is not None else []
        self.send_json({"model": predictor.mode, "stages": results})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    predictor = Predictor()
    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        server.predictor = predictor
        print(f"Çizgi · http://127.0.0.1:{args.port} · model={predictor.mode}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
