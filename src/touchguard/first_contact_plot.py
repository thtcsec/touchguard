"""Render paired validation differences and absolute class contributions."""
import json
from pathlib import Path
import sys

import matplotlib.pyplot as plt
import numpy as np


def plot(out):
    audit = json.loads((out / "audit.json").read_text())
    results = json.loads((out / "nonlinear.json").read_text())["results"]
    r = results["rbf"]
    fig, (left, right) = plt.subplots(1, 2, figsize=(11, 4.6))
    fig.subplots_adjust(left=.19, right=.96, bottom=.24, top=.75, wspace=.90)
    fig.text(.033, .90, "First-contact recognition   /   RBF versus logistic regression",
             fontsize=16, weight="bold", color="#153932")
    fig.text(.033, .835, "Frozen Sparsh embeddings    |    351 validation contacts    |    24 catalogs",
             fontsize=11)
    for ax in (left, right):
        ax.axvline(0, lw=1, color="#81938e")
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0, pad=6)
    for y, (key, bounds) in enumerate([
            ("macro_f1", r["delta_95"]["macro_f1"]),
            ("accuracy", r["delta_95"]["accuracy"]),
            ("accuracy", audit["unstratified_accuracy_delta_95"])]):
        a, b = np.array(bounds) * 100
        point = r["delta"][key] * 100
        left.plot([a, b], [y, y], color="#136b62", lw=2)
        left.scatter(point, y, color="#136b62", s=55)
        left.text(point, y-.21, f"{point:+.2f}", ha="center")
    left.set(yticks=range(3), yticklabels=["Macro F1","Accuracy","Accuracy*"],
             ylim=(2.5, -.65), xlim=(-2, 8), xlabel="Paired change (points), 95% intervals")
    changes = audit["net_correct_by_class"]
    for y, (label, v) in enumerate(sorted(changes.items(), key=lambda t: -t[1])):
        right.barh(y, v, color="#136b62" if v >= 0 else "#bb592a", height=.54)
        right.text(v+(.35 if v>=0 else -.35), y, f"{v:+d}" if v else "0",
                   ha="left" if v >= 0 else "right", va="center")
    right.set(yticks=range(7), yticklabels=[k.replace("_", " / ").replace("Small / Items", "Small Items") for k in sorted(
        changes, key=changes.get, reverse=True)], xlim=(-5, 13), xlabel="Net additional correct predictions")
    right.invert_yaxis()
    fig.text(.033, .065, "10,000 paired catalog resamples within class. *All catalogs sampled together. Historical validation only.", fontsize=10)
    for suffix in ("png", "pdf"):
        fig.savefig(out / ("first-contact." + suffix), dpi=170)
    plt.close(fig)


if __name__ == "__main__":
    plot(Path(sys.argv[1]))
