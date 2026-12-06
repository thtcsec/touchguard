"""Development-only risk–coverage evidence from OOF predictions."""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def plot(metrics, output):
    data = json.loads(metrics.read_text())
    fig, ax = plt.subplots(figsize=(8.2, 4.6), layout="constrained")
    for name, label, color in (("confidence_baseline", "Inner-selected confidence", "#456283"),
                               ("F5", "Confidence estimator", "#657268"),
                               ("F6", "Confidence + geometry", "#bd5236")):
        curve = np.asarray(data["methods"][name]["curve"])
        ax.plot(*curve.T, label=label, color=color, lw=2)
    ax.axvline(.5, color="#7a8590", ls=":", lw=1)
    ax.set(xlim=(.20,1), xlabel="Fraction of development contacts accepted",
           ylabel="Classification error among accepted",
           title="TouchGuard · catalog-blocked out-of-fold risk")
    ax.spines[["right", "top"]].set_visible(False)
    ax.legend(frameon=False, fontsize=9)
    fig.savefig(output, dpi=170)
    plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--metrics", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    plot(args.metrics, args.out)
