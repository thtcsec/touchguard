"""Rebuild the paper figure from the published aggregate tables."""
import json
from pathlib import Path

from matplotlib import pyplot as plt


def draw(base):
    fig, ax = plt.subplots(figsize=(8, 3.2))
    fig.subplots_adjust(left=.26, right=.96, bottom=.21, top=.80)
    ax.axvline(0, color="#597386", lw=1)
    for name, title, color, offset, symbol in [
            ("val", "Development", "#14766b", .125, "o"),
            ("test", "Historical test", "#ac4221", -.125, "D")]:
        values = json.loads((base / (name + ".json")).read_text())["points"]
        for j, key in enumerate(["location", "repeat", "net"]):
            point, low, high = values[key]
            ax.errorbar(point, 2-j+offset, xerr=[[point-low], [high-point]], fmt=symbol,
                        color=color, capsize=4, lw=2, label=title if j == 0 else None)
    ax.set_yticks([2, 1, 0], ["Nearest vs uniform", "Uniform vs stop", "Nearest vs stop"])
    ax.set_xlim(-4, 6)
    ax.set_ylim(-.45, 2.45)
    ax.set_xlabel("Change per 100 anchors   /   paired 95% catalog intervals")
    ax.grid(axis="x", alpha=.17)
    ax.legend(loc="lower center", bbox_to_anchor=(.5, 1.01), ncol=2, frameon=False)
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0, pad=6)
    fig.savefig(base / "contrasts.png", dpi=250)
    plt.close(fig)


if __name__ == "__main__":
    draw(Path("reports/v2-alpha4-evidence"))
