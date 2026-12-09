"""Bounded CPU timing of research geometry and confidence on cached embeddings."""
import argparse
import json
from pathlib import Path
from time import perf_counter

import joblib
import numpy as np
from threadpoolctl import threadpool_limits

from .final_research_models import geometry, predict_probe, train_probe, train_prototypes
from .finalist_data import dump
from .finalist_metrics import uncertainty
from .sequence_io import sha256_file
from .sprint import load_assignments
from .upgrade_failure import BASE


def run(cache, output):
    provenance = json.loads(Path("reports/sprint-sparsh/protocol_lock.json").read_text())
    if sha256_file(cache) != provenance["features"]["frozen_sha256"]:
        raise ValueError("Unverified embedding cache")
    all_vectors = joblib.load(cache)["vectors"]
    rows = load_assignments(Path("reports/finalist"))
    authorized = rows[rows.split.isin(["train", "val"])]
    vectors = {sid: all_vectors[sid] for sid in authorized.index}
    del all_vectors
    train = authorized[authorized.split == "train"]
    sample = authorized[authorized.split == "val"].iloc[:48]
    head = train_probe(train, vectors, BASE, 42)
    centers = train_prototypes(train, vectors)
    base, extra = [], []
    for i, sid in enumerate(sample.index):
        contact = sample.loc[[sid]]
        for _ in range(6):
            t0 = perf_counter()
            raw = predict_probe(head, contact, vectors)
            pred = head[1].classes_[raw.argmax(axis=1)]
            uncertainty(raw)
            t1 = perf_counter()
            geometry(contact, vectors, centers, pred)
            t2 = perf_counter()
            if i != 0:
                base.append(1000*(t1-t0))
                extra.append(1000*(t2-t1))
    dump(output, {"unit": "ms per cached contact, local CPU, one thread",
                  "n_timed": len(base), "confidence_path_p50_p95": np.quantile(base,[.5,.95]).tolist(),
                  "additional_geometry_p50_p95": np.quantile(extra,[.5,.95]).tolist(),
                  "excludes": ["image decode", "GPU encoder", "acquisition", "meta estimator inference"],
                  "embedding_sha256": sha256_file(cache)})


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--embeddings", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    with threadpool_limits(limits=1):
        run(args.embeddings, args.out)
