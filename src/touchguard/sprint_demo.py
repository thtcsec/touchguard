"""Serve a judge-facing local demo and export a self-contained replay."""
import argparse
import base64
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
import json
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from zipfile import ZipFile

import joblib
import numpy as np
import pandas as pd
from PIL import Image

from .config import load_config
from .contact_features import image_descriptors, sequence_vectors
from .finalist_data import order_archive_frames
from .finalist_metrics import calibrated, normalized_probabilities, uncertainty
from .sequence_io import sha256_file
from .splits import read_table
from .sprint_features import rest_descriptor, rgb72, rest_member
from .sprint_policy import action


def probabilities(frame_features, rest, model, spec):
    representation = spec[1]
    if representation == "frame_mean":
        prob = model.predict_proba(frame_features).mean(axis=0, keepdims=True, dtype=np.float64)
    else:
        vector = rest if representation == "rest_texture" else sequence_vectors(frame_features, None)[representation]
        prob = model.predict_proba(vector[None, :])
    return normalized_probabilities(prob)[0]


def prediction_card(raw, lock, flagged, frame_count, budget):
    scaled = calibrated(raw[None, :], lock["temperature"])[0]
    index = int(raw.argmax())
    signals = uncertainty(raw[None, :])
    classes = lock["classes"]
    return {
        "category": classes[index], "raw_confidence": float(raw[index]),
        "calibrated_confidence": float(scaled[index]),
        "entropy": float(signals["entropy"][0]), "margin": 1 - float(signals["margin"][0]),
        "expected_categories": dict(zip(classes, scaled.tolist())),
        "frames": frame_count, "flagged": flagged,
        **action(raw, scaled, flagged, frame_count, lock["policy"], budget),
    }


def thumbnail(path):
    with Image.open(path) as source:
        image = source.convert("RGB")
        image.thumbnail((210, 155))
        region = BytesIO()
        image.save(region, format="JPEG", quality=75)
    return "data:image/jpeg;base64," + base64.b64encode(region.getvalue()).decode("ascii")


class DemoData:
    def __init__(self, experiment, root, manifest, archive, research=None):
        self.root, self.archive = root.resolve(), archive
        self.experiment = experiment
        self.lock = json.loads((experiment / "selection_lock.json").read_text(encoding="utf-8"))
        self.config = load_config(Path("configs/default.yaml"))
        self.digest = sha256_file(experiment / "selection_lock.json")
        self.rows = read_table(manifest)
        self.raw = pd.read_csv(experiment / "probabilities_test.csv").set_index("sequence_id")
        pairs = pd.read_csv(experiment / "pairs_test.csv").sort_values("episode_id")
        selected = pairs.groupby("transition", sort=True).head(1)
        terminal = pd.read_csv(experiment / "contact_decisions.csv").set_index("sequence_id")
        accept = pairs[pairs.contact1_sequence_id.map(terminal.decision) == "ACCEPT"]
        extra = accept.loc[~accept.episode_id.isin(selected.episode_id)].head(1)
        selected = pd.concat([selected.assign(example=selected.transition), extra.assign(example="accepted")])
        self.examples = {r.episode_id: r for r in selected.itertuples(index=False)}
        self.subjects = {r.contact1_sequence_id for r in self.examples.values()}
        self.model = None
        self.research = None
        if research:
            lock_path = research / "selection_lock.json"
            lock = json.loads(lock_path.read_text(encoding="utf-8"))
            model = lock["retained"]
            summary = json.loads((research / "metrics.json").read_text(encoding="utf-8"))
            predictions = pd.read_csv(research / "probabilities_test.csv").set_index("sequence_id")
            if not predictions.label.sort_index().equals(self.raw.label.sort_index()):
                raise ValueError("Research comparison uses a different held-out cohort")
            classes = summary["classes"]
            self.research = {
                "accuracy": summary["test"][model]["accuracy"], "model": f"Sparsh / {model}",
                "sha256": lock["models"][model]["sha256"], "selection_sha256": sha256_file(lock_path),
                "probabilities": predictions[[f"{model}__p_{label}" for label in classes]],
                "classes": classes, "temperature": lock["models"][model]["temperature"],
            }

    def frames(self, sid):
        rows = order_archive_frames(self.rows[self.rows.sequence_id == sid])
        paths = [(self.root / value).resolve() for value in rows.relative_image_path]
        if not paths or not all(path.is_relative_to(self.root) for path in paths):
            raise ValueError("Invalid tactile sequence")
        return rows, paths

    def preview(self, sid):
        rows, paths = self.frames(sid)
        indices = np.unique(np.rint(np.linspace(0, len(paths) - 1, 3)).astype(int))
        return [{"src": thumbnail(paths[i]), "height": float(rows.height.iloc[i])} for i in indices]

    def saved(self, sid):
        model = self.lock["selected"]
        return self.raw.loc[sid, [f"{model}__p_{c}" for c in self.lock["classes"]]].to_numpy(dtype=float)

    def replay(self):
        entries = []
        for row in self.examples.values():
            cards = {str(budget): prediction_card(self.saved(row.contact1_sequence_id), self.lock,
                                                   row.first_quality_failed_frames, row.n_frames_1, budget)
                     for budget in (0.25, 0.5, 0.75)}
            evidence = {
                "id": row.episode_id, "sequence_id": row.contact1_sequence_id,
                "transition": row.transition, "example": row.example,
                "sensor": row.sensor_id, "cards": cards, "preview": self.preview(row.contact1_sequence_id),
                "counterfactual": {"category": row.second_pred, "fused": row.fused_pred, "truth": row.label,
                                   "preview": self.preview(row.contact2_sequence_id)},
            }
            if self.research:
                meta = self.research
                raw = meta["probabilities"].loc[row.contact1_sequence_id].to_numpy(dtype=float)
                scaled = calibrated(raw[None, :], meta["temperature"])[0]
                evidence["research"] = {
                    "mode": "saved research prediction",
                    "category": meta["classes"][int(scaled.argmax())],
                    "calibrated_confidence": float(scaled.max()),
                    **{key: meta[key] for key in ("accuracy", "model", "sha256", "selection_sha256")},
                }
            entries.append(evidence)
        return {"examples": entries, "selection_sha256": self.digest,
                "model_sha256": self.lock["model_sha256"], "model": self.lock["selected"],
                "upgrade_evidence": getattr(self, "upgrade_evidence", None)}

    def live(self, sid, budget):
        if sid not in self.subjects:
            raise ValueError("Choose one of the displayed recorded sequence inputs")
        path = self.experiment / "model.joblib"
        if self.model is None:
            if sha256_file(path) != self.lock["model_sha256"]:
                raise ValueError("Live model differs from selection lock")
            self.model = joblib.load(path)
        rows, paths = self.frames(sid)
        frames = [image_descriptors(path, self.config.image_size, self.config.quality) for path in paths]
        rest_vector = None
        if self.model["spec"][1] == "rest_texture":
            with ZipFile(self.archive) as z:
                rest = rgb72(z.read(rest_member(rows.iloc[0])))
            indices = np.rint(np.linspace(0, len(paths) - 1, 5)).astype(int)
            rest_vector = rest_descriptor(np.stack([rgb72(paths[i].read_bytes()) for i in indices]), rest)
        raw = probabilities(np.stack([f[0] for f in frames]), rest_vector, self.model["model"], self.model["spec"])
        flags = [{"frame": path.name, "reason": frame[4]} for path, frame in zip(paths, frames) if frame[4]]
        return {
            "mode": "local inference from recorded input", "sequence_id": sid, "budget": budget,
            "preview": self.preview(sid),
            "card": prediction_card(raw, self.lock, len(flags), len(paths), budget),
            "quality_flags": flags, "file_sha256": {path.name: sha256_file(path) for path in paths},
            "model_sha256": self.lock["model_sha256"], "selection_sha256": self.digest,
        }


def render(payload, online):
    template = Path(__file__).with_name("sprint_demo.html").read_text(encoding="utf-8")
    safe_payload = json.dumps(payload, ensure_ascii=False, allow_nan=False).replace("<", "\\u003c")
    return template.replace("@EVIDENCE@", safe_payload).replace("@ONLINE@", "true" if online else "false").encode()


def handler(data):
    page = render(data.replay(), True)

    class LocalHandler(BaseHTTPRequestHandler):
        def reply(self, status, payload, content_type):
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(payload)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(payload)

        def do_GET(self):
            target = urlsplit(self.path)
            if target.path == "/":
                self.reply(200, page, "text/html; charset=utf-8")
                return
            if target.path != "/infer":
                self.send_error(404)
                return
            query = parse_qs(target.query)
            try:
                budget = float(query["cap"][0])
                if budget not in (0.25, 0.50, 0.75):
                    raise ValueError("Invalid contact cap")
                result = data.live(query["id"][0], budget)
            except (KeyError, ValueError, OSError) as exc:
                self.reply(422, json.dumps({"error": str(exc)}).encode(), "application/json")
                return
            self.reply(200, json.dumps(result, allow_nan=False).encode(), "application/json")

    return LocalHandler


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--experiment", type=Path, default=Path("reports/sprint-cpu"))
    parser.add_argument("--root", type=Path, default=Path("data/rct/rct_dataset"))
    parser.add_argument("--manifest", type=Path, default=Path("reports/category/manifest.csv"))
    parser.add_argument("--archive", type=Path, default=Path("data/raw/rct_dataset.zip"))
    parser.add_argument("--research", type=Path, help="Show saved evidence from a separate final research run")
    parser.add_argument("--upgrade-evidence", type=Path, help="Show audited historical utility and source observations")
    parser.add_argument("--port", type=int, default=8511)
    parser.add_argument("--export", type=Path)
    args = parser.parse_args()
    data = DemoData(args.experiment, args.root, args.manifest, args.archive, args.research)
    if args.upgrade_evidence:
        data.upgrade_evidence = json.loads(args.upgrade_evidence.read_text(encoding="utf-8"))
    if args.export:
        args.export.write_bytes(render(data.replay(), False))
        return
    with ThreadingHTTPServer(("127.0.0.1", args.port), handler(data)) as server:
        print(f"http://127.0.0.1:{args.port}", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    main()
