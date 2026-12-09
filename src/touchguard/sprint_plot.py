"""Render sprint accuracy and contact utility intervals for the defense."""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def plot(cpu, sparsh, output):
    left = json.loads((cpu / "metrics.json").read_text())
    right = json.loads((sparsh / "metrics.json").read_text())
    models = {
        "Frame mean · CPU choice": left["test"]["frame_mean"],
        "Temporal moments · balanced": left["test"]["moments_balanced"],
        "Rest texture · unweighted": left["test"]["rest_texture_unweighted"],
        "Sparsh · frozen linear probe": right["test"]["sparsh_linear"],
    }
    recognition = [(name, row["paired_vs_majority"]["difference"],
                    row["paired_vs_majority"]["cluster_95_interval"]) for name, row in models.items()]
    policies = left["routing"]["test"]["metrics"]
    routing = [
        (label, row["utility"]["0.05"], row["utility_95_interval"])
        for label, kind, budget in [("Always reacquire", "always_two", 1.0), ("Margin · 25% cap", "margin", .25),
                                   ("Entropy · 25% cap", "entropy", .25), ("Context screen · 25% cap", "context_utility", .25)]
        for row in policies if row["policy"] == kind and row["budget"] == budget
    ]
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.3), layout="constrained")
    for ax, series, title, xlabel in zip(
        axes, (recognition, routing), ("Held-out recognition", "Recorded second contacts"),
        ("Accuracy change vs majority (percentage points)", "Net utility vs one contact (percentage points)"),
    ):
        for i, (name, value, bounds) in enumerate(series):
            low, high = np.array(bounds) * 100
            color = "#226d67" if i == len(series) - 1 else "#405570"
            ax.hlines(i, low, high, color=color, linewidth=2)
            ax.scatter(value * 100, i, color=color, s=40, zorder=3)
        ax.axvline(0, color="#7e8791", linestyle=":", linewidth=1)
        ax.set_yticks(range(len(series)), [name for name, _, _ in series])
        ax.invert_yaxis()
        ax.set(title=title, xlabel=xlabel)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.tick_params(axis="y", length=0, pad=5)
        ax.grid(axis="x", color="#e6eaee", linewidth=.8)
    fig.suptitle("TouchGuard sprint · catalog-cluster 95% intervals", fontweight="bold")
    fig.savefig(output, dpi=170)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cpu", type=Path, default=Path("reports/sprint-cpu"))
    parser.add_argument("--sparsh", type=Path, default=Path("reports/sprint-sparsh"))
    parser.add_argument("--out", type=Path, default=Path("reports/sprint-cpu/sprint_evidence.png"))
    args = parser.parse_args()
    plot(args.cpu, args.sparsh, args.out)
