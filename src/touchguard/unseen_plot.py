"""Visual summary of first-contact generalization and the cost of recontact."""
from pathlib import Path
import sys
import json
import matplotlib.pyplot as plt
import numpy as np


def plot(out):
    d = json.loads((out / "results.json").read_text())
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.5))
    fig.subplots_adjust(left=.09, right=.98, bottom=.25, top=.70, wspace=.63)
    green, gold, ink = "#087568", "#b05622", "#173c38"
    fig.text(.024, .89, "When is a second touch worth its cost?", weight="bold", color=ink, fontsize=19)
    fig.text(.024, .81, "TouchGuard   /   Frozen Sparsh   /   First-contact recognition and paired replay", fontsize=11)
    for ax in axes:
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0)
    a, b, c = axes
    keys = ["mean", "temporal", "deep", "mid"]
    labels = ["Mean", "Temporal", "Deep", "Mid"]
    y = np.arange(4)
    for shift, key, color in [(-.17, "accuracy", green), (.17, "macro_f1", gold)]:
        bars = a.barh(y+shift, [d["validation"][k][key]*100 for k in keys], .29, color=color)
        a.bar_label(bars, fmt="%.1f", padding=3, fontsize=9)
    a.set(yticks=y, yticklabels=labels, xlim=(0, 52), xticks=[], title="RCT   /   351 contacts")
    a.invert_yaxis()
    a.legend(["Accuracy", "Macro F1"], frameon=False, ncol=2, loc="upper center",
             bbox_to_anchor=(.50, -.01), fontsize=9)
    for i, key in enumerate(keys[:2]):
        row = d["replay"][key]["all"]
        b.plot(np.array(row["net_95"])*100, [i]*2, color=ink, lw=2)
        b.scatter(row["net"]*100, i, color=gold, s=52, zorder=3)
        b.text(row["net"]*100, i-.19, f'{row["net"]*100:+.2f}', ha="center")
    b.axvline(0, lw=.8, color="gray")
    b.set(yticks=[0, 1], yticklabels=labels[:2], ylim=(1.5, -.55), xlim=(-13, 3),
          title="RCT   /   159 pairs", xlabel="Net benefit (points)")
    test = d["external"]["test_combined"]
    keys = ["constant", "temporal", "mean", "logistic"]
    bars = c.barh(y, [test[k]["accuracy"]*100 for k in keys], .57, color=["#819691", green, green, green])
    c.bar_label(bars, fmt="%.1f", padding=3)
    c.set(yticks=y, yticklabels=["All plastic*", "Temporal", "Mean", "Logistic"],
          xlim=(0, 90), xticks=[], title="Touch-Ex   /   8 objects", xlabel="Accuracy (%) on 90 interactions")
    c.invert_yaxis()
    fig.text(.024, .065, "RCT validation only. Scores on a 0–100 scale. Paired catalog bootstrap 95% intervals at a 0.05 fee.   *Always predict Plastic/Rubber.", fontsize=9)
    for ext in ("pdf", "png"):
        fig.savefig(out / ("unseen." + ext), dpi=135)
    plt.close(fig)


if __name__ == "__main__":
    plot(Path(sys.argv[1]))
