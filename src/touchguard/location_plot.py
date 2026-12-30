"""Figure from the spatial action ledger. Does not require the GPU cache."""
import json
from pathlib import Path
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .alpha2_audit import bootstrap_rows


def draw(path):
    table = pd.read_csv(path / "forward_actions.csv", dtype={"material_id": str})
    data = table[table.request].sort_values(["anchor", "distance", "candidate"])
    report = json.loads((path / "location.json").read_text())["forward"]
    anchors = pd.read_csv(path / "forward.csv", dtype={"material_id": str})
    w = bootstrap_rows(anchors)
    near = (anchors.request * (anchors.nearest - anchors.uniform)).to_numpy()
    ci = np.quantile(w @ near / w.sum(1), [.025, .975])
    print("Nearest minus uniform (post hoc)", near.mean(), ci)
    fig = plt.figure(figsize=(11, 6.7))
    left = fig.add_axes([.10, .18, .34, .60])
    right = fig.add_axes([.63, .35, .33, .4])
    ink, green, orange, gray = "#15343e", "#077869", "#b84724", "#dee7e6"
    fig.text(.04, .925, "When is a second touch worth its cost?", fontsize=20, weight="bold", color=ink)
    fig.text(.04, .867, "RCT validation   /   159 first contacts   /   20 requests   /   79 recorded alternatives", fontsize=12)
    fig.text(.045, .808, "A    Outcomes by distance rank", fontsize=12, weight="bold", color=ink)
    fig.text(.53, .808, "B    Net benefit vs. stopping", fontsize=12, weight="bold", color=ink)
    for i, (_, g) in enumerate(data.groupby("anchor"), 1):
        for j, row in enumerate(g.itertuples(), 1):
            col = {1: green, -1: orange, 0: gray}[row.change]
            left.add_patch(plt.Rectangle((j-.44, i-.39), .88, .78, facecolor=col,
                           edgecolor=ink if row.selected else "none", linewidth=1.65))
            if row.change:
                left.text(j, i, "+" if row.change == 1 else "−", color="white",
                          ha="center", va="center", fontsize=11, weight="bold")
    left.set(xlim=(.5, 6.5), ylim=(20.55, .45), xticks=range(1, 7), yticks=range(1, 21),
             ylabel="Requested contact", xlabel="Nearest available point first")
    for ax in (left, right):
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0, labelsize=9)
    right.axvline(0, color="#738886", lw=1)
    for i, key in enumerate(["nearest", "learned", "uniform", "original"]):
        if key == "original":
            v = (anchors.request * (anchors.original - .05)).to_numpy()
            bounds = np.quantile(w @ v / w.sum(1), [.025, .975])
            point = v.mean()
        else:
            bounds, point = report[key]["ci"], report[key]["net"]
        right.plot(np.array(bounds)*100, [i]*2, color=ink, lw=2)
        right.scatter(100*point, i, s=54, color=green, zorder=3)
        right.text(100*point, i-.18, f"{100*point:+.2f}", ha="center", fontsize=10)
    right.set(ylim=(3.6,-.6), xlim=(-1.8,6), yticks=range(4),
              yticklabels=["Nearest","Learned / farthest","Uniform","Original pair"],
              xlabel="Points per 100 first contacts")
    fig.text(.53, .178, "Only 9 of 20 requests had different correctness\noutcomes across available points. The learned rule\nselected the farthest location in all 20 cases.", fontsize=10, color=ink)
    fig.text(.04, .071, "+  Correction     −  New error     Gray  Unchanged     Outline  Learned choice     Blank  No candidate at this rank", fontsize=10)
    fig.text(.04, .031, "Fee 0.05 per repeat. Intervals resample 24 catalogs within class. Recorded XY coordinates proxy a known menu.", fontsize=9, color=ink)
    for ext in ("pdf", "png"):
        fig.savefig(path / ("location." + ext), dpi=135)
    plt.close(fig)


if __name__ == "__main__":
    draw(Path(sys.argv[1]))
