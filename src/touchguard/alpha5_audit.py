"""Post hoc diagnostics, independent primary interval and presentation figure."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib import pyplot as plt

BASE = Path("reports/v2-alpha5-evidence")


def diagnostic(folder, task):
    d = pd.read_csv(folder / (task+"_pairs.csv"))
    r = json.loads((folder / "results.json").read_text())[task]
    d["legacy_net"] = d.legacy * (d.change-.05)
    d["gate_net"] = d.request * (d.change-.05)
    d["delta"] = d.gate_net - d.legacy_net
    d["rank_net"] = (d.value.rank(method="first", ascending=False) <= d.legacy.sum()) * (d.change-.05)
    d["forced_net"] = d.change - .05
    d["correct"] = (d["first"] == d.label).astype(int)
    # Each external object has exactly two anchors, so object sums have fixed denominator.
    objects = d.groupby(["label", "material_id"]).delta.sum()
    assert len(objects)*2 == len(d) and d.groupby("material_id").size().eq(2).all()
    rng = np.random.default_rng(42)
    total = np.zeros(10000)
    multiplicities = np.zeros((10000, len(d)), dtype=np.int16)
    for _, v in objects.groupby(level=0):
        counts = rng.multinomial(len(v), [1/len(v)]*len(v), size=10000)
        for col, (_, obj) in enumerate(v.index):
            multiplicities[:, d.material_id == obj] = counts[:, col, None]
        total += (counts * v.to_numpy()).sum(1)
    np.testing.assert_allclose([100*d.delta.mean(), *np.percentile(100*total/len(d), [2.5, 97.5])],
                               r["vs_legacy"], atol=1e-10)
    # Post hoc matched-budget reranking within each bootstrap draw.
    order = np.argsort(-d.value.to_numpy(), kind="stable")
    copies = multiplicities[:, order]
    k = multiplicities[:, d.legacy].sum(1)
    taken = np.minimum(copies.cumsum(1), k[:, None])
    chosen = np.diff(taken, prepend=0, axis=1)
    np.testing.assert_array_equal(chosen.sum(1), k)
    rank_delta = (chosen @ (d.change.to_numpy()[order]-.05) - multiplicities @ d.legacy_net.to_numpy())
    rank_ci = np.percentile(100*rank_delta/len(d), [2.5, 97.5])
    print(task, "rank vs gap", rank_ci)
    (folder / (task+"_rank.json")).write_text(json.dumps(dict(
        requests=int(d.legacy.sum()), rank_vs_gap=[100*(d.rank_net-d.legacy_net).mean(), *rank_ci],
        label_counts=d.label.value_counts().to_dict()), indent=2)+"\n")
    metrics = ["correct", "legacy_net", "gate_net", "rank_net", "forced_net", "delta"]
    clipped = set(pd.read_csv(folder/"clipping.csv").material_id)
    result = {"pooled": d[metrics].mean(), "balanced": d.groupby("label")[metrics].mean().mean(),
              "no_clipped_objects": d[~d.material_id.isin(clipped)][metrics].mean(),
              "no_erasers": d[~d.material_id.str.contains("eraser")][metrics].mean()}
    table = 100*pd.DataFrame(result).T
    table.to_csv(folder / (task+"_sensitivity.csv"))
    return table


def plot(folder):
    r = json.loads((folder / "results.json").read_text())
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.35), sharex=True, sharey=True)
    labels = ["Always repeat", "Gap gate", "Value gate", "Value + veto"]
    for ax, task, title in zip(axes, ["direct", "refit"], ["Frozen RCT classifier", "GelSight classifier"]):
        for j, key in enumerate(["always", "legacy", "request", "request_veto"]):
            m, l, h = r[task][key]["net"]
            color = "#146e70" if j < 2 else "#ac4221"
            ax.errorbar(m, j, xerr=[[m-l], [h-m]], fmt="o", capsize=3, color=color, lw=2)
            ax.text(m, j+.18, f"{m:+.2f}", color=color, ha="center", va="bottom", fontsize=10)
        ax.axvline(0, color="#677b85", lw=.9, zorder=-1)
        ax.set_title(title, fontsize=12, color="#14374c", pad=12)
        ax.set_ylim(-.45, 3.7)
        ax.set_xticks([-20, -10, 0, 10])
        ax.set_xlim(-21, 15)
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0)
        ax.set_yticks(range(4), labels)
    fig.supxlabel("Net change per 100 anchors vs stopping   /   95% object bootstrap intervals", fontsize=10)
    fig.subplots_adjust(left=.18, bottom=.18, top=.84, right=.99)
    fig.savefig(folder/"effects.png", dpi=220)
    plt.close(fig)


if __name__ == "__main__":
    for task in ("direct", "refit"):
        print(diagnostic(BASE, task).to_string())
    plot(BASE)
