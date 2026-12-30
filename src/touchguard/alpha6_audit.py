"""Independent ranking check and exploratory pilot-resampling sensitivity."""
import json

import numpy as np
import pandas as pd
from matplotlib import pyplot as plt
from sklearn.isotonic import IsotonicRegression
from threadpoolctl import threadpool_limits

from .alpha6 import OUT, pair, rules


def bootstrap(d, rng, n):
    groups = d.groupby(["label", "material_id"]).indices
    rows = []
    for label in sorted(d.label.unique()):
        cells = np.array([groups[k] for k in sorted(groups) if k[0] == label])
        copies = rng.multinomial(len(cells), [1/len(cells)]*len(cells), size=n)
        ids = np.repeat(np.tile(np.arange(len(cells)), n), copies.ravel()).reshape(n, -1)
        rows.append(cells[ids].reshape(n, -1))
    return np.column_stack(rows)


def check(folder):
    r = json.loads((folder/"results.json").read_text())
    for role in r:
        d = pd.read_csv(folder/(role+"_pairs.csv"))
        idx = bootstrap(d, np.random.default_rng(42), 10000)
        k = 15*len(d)//100
        gains = []
        for name in ["value", "margin"]:
            # Sort actual expanded draws, independently of the multiplicity implementation.
            rank = d.sort_values([name, "anchor"], ascending=[False, True]).index.to_numpy().argsort()
            chosen = np.take_along_axis(idx, np.argsort(rank[idx], axis=1)[:, :k], axis=1)
            net = (d.change.to_numpy()[chosen].sum(1)-.05*k)*100/len(d)
            np.testing.assert_allclose(np.percentile(net, [2.5,97.5]),
                                       r[role]["budget"]["15"][name][1:], atol=1e-10)
            gains.append(net)
        np.testing.assert_allclose(np.percentile(gains[0]-gains[1], [2.5,97.5]),
                                   r[role]["budget"]["15"]["vs_margin"][1:], atol=1e-10)


def sensitivity(folder):
    g = pd.read_csv(folder/"gel.csv").sort_values("contact")
    p, _, _ = pair(g[g.role == "pilot"], list(g.columns[4:11]), rules()[:2])
    d = pd.read_csv(folder/"holdout_pairs.csv")
    rng = np.random.default_rng(60)
    n = 2000
    a, b = bootstrap(p, rng, n), bootstrap(d, rng, n)
    x, y, u, v = (t[k].to_numpy() for t in (p, d) for k in ("value","change"))
    records = []
    for i, j in zip(a, b):
        pred = IsotonicRegression(out_of_bounds="clip").fit(x[i], y[i]).predict(u[j])
        records.append([(pred > .05).sum(), 100*((pred > .05)*(v[j]-.05)).mean(),
                        np.mean((pred-v[j])**2-(u[j]-v[j])**2)])
    stats = pd.DataFrame(records, columns=["requests", "points", "mse_delta"])
    print(stats.quantile([.025,.5,.975]))
    stats.to_csv(folder/"pilot_draws.csv", index=False)
    d["rank_gain"] = d.take_value*(d.change-.05)
    d["price_gain"] = (d.calibrated > .05)*(d.change-.05)
    table = d.groupby("label").agg(anchors=("label", "size"), rank_gain=("rank_gain","mean"),
                                     price_gain=("price_gain","mean"), changes=("change","sum"))
    print(table)
    table.to_csv(folder/"class_check.csv")


def plot(folder):
    r = json.loads((folder/"results.json").read_text())
    b = r["holdout"]["budget"]
    fig, (left, right) = plt.subplots(1, 2, figsize=(10,3.8), gridspec_kw={"width_ratios":[1.2,1]})
    teal, rust = "#006D69", "#AC4925"
    for method, label, color, marker in [("value","Value",teal,"o"),("margin","Margin",rust,"s")]:
        left.plot(range(len(b)), [v[method][0] for v in b.values()], marker=marker, label=label, color=color)
    left.set_xticks(range(len(b)), [s+"%" for s in b])
    left.set_ylabel("Net points per 100")
    left.set_title("A    GelSight holdout by budget", loc="left")
    left.legend(frameon=False, ncol=2, loc="lower left", bbox_to_anchor=(0,-.34))
    left.axhline(0, lw=.8, color="#53667a")
    for i, (task, label) in enumerate([("gelsight","Mini first"), ("digit","DIGIT first"),
                                       ("seen","Prior set"), ("holdout","Holdout")]):
        m, l, h = r[task]["pricing"]["vs_raw"]
        right.errorbar(m,i,xerr=[[m-l],[h-m]],fmt="o",color=teal,capsize=4)
        right.text(m,i+.13,f"{m:+.2f}",ha="center",color=teal)
    right.set_yticks(range(4),["Mini first","DIGIT first","Prior set","Holdout"])
    right.set_xlim(-2,14)
    right.set_ylim(-.45,3.65)
    right.axvline(0, lw=.8, color="#53667a")
    right.set_title("B    Calibration gain vs raw", loc="left")
    right.set_xlabel("Points per 100 with 95% intervals")
    for ax in [left,right]:
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0, pad=6)
    fig.subplots_adjust(left=.08,right=.98,top=.85,bottom=.24,wspace=.43)
    fig.savefig(folder/"effects.png",dpi=220)
    plt.close(fig)


if __name__ == "__main__":
    with threadpool_limits(limits=2):
        check(OUT)
        sensitivity(OUT)
        plot(OUT)
