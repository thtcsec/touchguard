"""Render held-out catalog overlap and selective-risk diagnostics."""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def plot(root, output):
    colors = {"blue": "#365879", "teal": "#087a70", "orange": "#a35034", "gray": "#9ba6b0"}
    rows = pd.read_csv(root / "catalog_errors.csv", dtype={"material_id": str})
    rows["true_minus_other"] = rows.true_class_similarity - rows.other_class_similarity
    catalogs = rows.groupby(["label", "material_id"], as_index=False).agg(
        margin=("true_minus_other", "mean"), accuracy=("correct", "mean"))
    classes = sorted(catalogs.label.unique())
    report = json.loads((root / "metrics.json").read_text(encoding="utf-8"))
    fig, (left, right) = plt.subplots(1, 2, figsize=(12, 4.6), layout="constrained")
    for i, label in enumerate(classes):
        members = catalogs[catalogs.label == label]
        offset = np.linspace(-.15, .15, len(members))
        if len(members) == 1:
            offset[:] = 0
        left.scatter(members.margin, i + offset,
                     color=[colors["orange"] if acc == 0 else colors["blue"] for acc in members.accuracy], s=38)
    left.axvline(0, color=colors["gray"], linewidth=1, linestyle=":")
    left.set_yticks(range(len(classes)), [name.replace("_", "/") for name in classes])
    left.invert_yaxis()
    left.set(title="Catalog overlap · orange marks zero accuracy",
             xlabel="Mean nearest true-class cosine minus nearest other-class cosine")
    ranks = report["reliability"]["incumbent"]["rankings"]
    for key, title, color in (("confidence_raw", "Raw max probability", "blue"),
                              ("confidence_scaled", "Scaled max probability", "orange"),
                              ("predicted_catalog_gap", "Predicted-class prototype gap", "teal")):
        values = np.asarray(ranks[key]["curve"])
        right.plot(values[:, 0], values[:, 1], label=title, color=colors[color], linewidth=2)
    right.set(xlim=(.20, 1), ylim=(.20, .70), title="Incumbent selective risk",
              xlabel="Fraction accepted", ylabel="Error among accepted")
    right.legend(frameon=False, fontsize=9)
    for ax in (left, right):
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="x", color="#e5ebef", linewidth=.7)
    fig.suptitle("TouchGuard · frozen Sparsh on held-out RCT catalogs", fontweight="bold")
    fig.savefig(output, dpi=170)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--experiment", type=Path, default=Path("reports/final-research"))
    parser.add_argument("--out", type=Path, default=Path("reports/final-research/evidence.png"))
    args = parser.parse_args()
    plot(args.experiment, args.out)
