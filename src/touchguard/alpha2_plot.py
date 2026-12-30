"""Evidence figure for the frozen alpha.2 development comparison."""
import json
from pathlib import Path
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def draw(out):
    d = json.loads((out / "metrics.json").read_text())
    stress = pd.read_csv(out / "stress.csv").iloc[1:]
    ink, up, down = "#123a42", "#087365", "#b34922"
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(13.4, 4.8))
    fig.subplots_adjust(left=.1, right=.98, top=.70, bottom=.26, wspace=.63)
    fig.text(.025, .885, "When is a second touch worth its cost?", color=ink, fontsize=20, weight="bold")
    fig.text(.025, .805, "TouchGuard    /    Alpha 2    /    351 RCT validation contacts across 24 catalogs", fontsize=11)
    for ax in (a, b, c):
        ax.spines[:].set_visible(False)
        ax.axvline(0, lw=1, color="#8ca59e")
        ax.tick_params(length=0)
    def interval(ax, i, val, bounds):
        x = val * 100
        ax.plot(np.array(bounds)*100, [i, i], color=ink, lw=2)
        ax.scatter(x, i, s=58, color=up if val > 0 else down, zorder=3)
        ax.text(x, i-.18, f"{x:+.2f}", ha="center", fontsize=10)
    m = d["recognition"]["metric"]
    for i, key in enumerate(("accuracy", "macro_f1", "balanced_accuracy")):
        interval(a, i, m["delta"][key], m["delta_95"][key])
    a.set(yticks=[0, 1, 2], yticklabels=["Accuracy", "Macro F1", "Mean recall"],
          ylim=(2.5, -.55), xlim=(-10, 10), title="07    Learned distance", xlabel="Change vs. mean RBF (points)")
    for i, block in enumerate([d, *d["sensors"].values()]):
        result = block["cost"]["0.05"]
        interval(b, i, result["learned"]["net"], result["vs_stop_95"])
    b.set(yticks=range(4), yticklabels=["All sensors", "Hold out 1", "Hold out 2", "Hold out 3"],
          ylim=(3.45, -.6), xlim=(-10, 6), title="08–09    Selective repeat", xlabel="Net benefit vs. stopping (points)")
    gain = stress.net.to_numpy()*100
    c.barh(np.arange(len(gain)), gain, color=np.where(gain > 0, up, down))
    c.set(title="09    Alternative pairings", ylabel="Pairing seed", xlabel="Net benefit vs. stopping (points)",
          yticks=[0, 10, 20, 29], yticklabels=[200, 210, 220, 229], ylim=(30, -1))
    fig.text(.025, .084, "Intervals use 10,000 stratified catalog resamples. Repeat fee = 0.05 error units. Each sensor holdout uses 53 pairs.", fontsize=10)
    fig.text(.025, .04, "All pairings reuse validation data. The learned policy and the earlier margin rule selected the same 20 of 159 original pairs.", fontsize=10)
    for ext in ("png", "pdf"):
        fig.savefig(out / ("alpha2." + ext), dpi=130)
    plt.close(fig)


if __name__ == "__main__":
    draw(Path(sys.argv[1]))
