"""Local V2 sandbox. Cross-fit only the decision layer on historical validation."""
import csv
import hashlib
import io
import json
import math
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path

LEDGER = Path("reports/final-research/pairs_incumbent_val.csv")
SHA = "45101bf5fba9f8d917ea64566cf42602ac8be1fd52f84c3c8fc9c6c7fbdafbe4"
POLICIES = ("accept", "fuse", "review", "two_actions", "three_actions")


@dataclass(frozen=True)
class Pair:
    episode: str
    catalog: str
    gap: float
    first_error: int
    fused_error: int


@dataclass(frozen=True)
class Estimate:
    first: float
    fused: float
    support: int
    catalogs: int


def load_pairs(path=LEDGER):
    raw = path.read_bytes().replace(b"\r\n", b"\n")
    rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8"))))
    if not rows or any(row["split"] != "val" for row in rows):
        raise ValueError("Only validation pairs are permitted")
    if hashlib.sha256(raw).hexdigest() != SHA:
        raise ValueError("Unexpected validation ledger fingerprint")
    return [
        Pair(r["episode_id"], r["material_id"], 1 - float(r["margin"]),
             int(r["first_pred"] != r["label"]), int(r["fused_pred"] != r["label"]))
        for r in rows
    ]


def gap_bin(gap):
    if not 0 <= gap <= 1:
        raise ValueError("Gap outside [0, 1]")
    return min(int(gap * 4), 3)


def fit(train):
    if not train:
        raise ValueError("No training catalogs")
    bins = defaultdict(list)
    for pair in train:
        bins[gap_bin(pair.gap)].append(pair)
    pooled = [sum(getattr(x, field) for x in train) / len(train)
              for field in ("first_error", "fused_error")]
    result = []
    for i in range(4):
        group = bins[i]
        catalogs = len({x.catalog for x in group})
        rates = pooled
        if catalogs >= 5:
            rates = [(sum(getattr(x, field) for x in group) + 20 * prior) / (len(group) + 20)
                     for field, prior in zip(("first_error", "fused_error"), pooled)]
        result.append(Estimate(*rates, len(group), catalogs))
    return result


def cross_fit(pairs):
    folds = {c: fit([p for p in pairs if p.catalog != c])
             for c in sorted({p.catalog for p in pairs})}
    return [(p, folds[p.catalog][gap_bin(p.gap)]) for p in pairs]


def decide(est, cost, review, allow_fusion):
    action = "accept" if est.first <= review else "review"
    if allow_fusion and est.fused + cost < min(est.first, review):
        return "fuse"
    return action


def evaluate(scored, cost, review, policy):
    if policy not in POLICIES or not scored:
        raise ValueError("Unknown policy or empty cohort")
    counts = Counter()
    for p, est in scored:
        action = (decide(est, cost, review, policy == "three_actions")
                  if policy.endswith("_actions") else policy)
        counts[action] += 1
        if action == "fuse":
            counts["rescue"] += int(p.first_error > p.fused_error)
            counts["harm"] += int(p.first_error < p.fused_error)
            counts["errors"] += p.fused_error
        elif action == "accept":
            counts["errors"] += p.first_error
    loss = (counts["errors"] + counts["review"] * review + counts["fuse"] * cost) / len(scored)
    return dict(loss=loss, **{k: counts[k] for k in ("accept", "review", "fuse", "rescue", "harm", "errors")})


def analyze(pairs, cost=0.05, review=0.60, *, include_refits=False):
    if not all(math.isfinite(v) and 0 <= v <= 1 for v in (cost, review)):
        raise ValueError("Both costs must be finite and between 0 and 1")
    catalogs = sorted({p.catalog for p in pairs})
    if len(catalogs) < 3:
        raise ValueError("At least three catalogs required")
    scored = cross_fit(pairs)
    results = {name: evaluate(scored, cost, review, name) for name in POLICIES}
    sensitivity, refits = {}, {}
    for c in catalogs:
        subset = cross_fit([p for p in pairs if p.catalog != c])
        two, three = [evaluate(subset, cost, review, k)["loss"] for k in POLICIES[-2:]]
        sensitivity[c] = two - three
        if include_refits:
            refits[c] = [[e.first, e.fused, p.first_error, p.fused_error] for p, e in subset]
    return {
        "scope": "Exploratory validation only. No physical or test-set evaluation.",
        "contact_cost": cost, "review_loss": review, "n": len(pairs), "catalogs": len(catalogs),
        "results": results, "gain": results["two_actions"]["loss"] - results["three_actions"]["loss"],
        "refit_gain_omitting_catalog": sensitivity,
        **({"refits": refits} if include_refits else {}),
        "ledger": [{**asdict(p), **asdict(est),
                    "action": decide(est, cost, review, True)} for p, est in scored],
    }


def run(args):
    report = analyze(load_pairs(), args.contact_cost, args.review_loss, include_refits=True)
    report["input_sha256_lf"] = SHA
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    data = json.dumps(report, allow_nan=False, separators=(',', ':'))
    template = Path(__file__).with_suffix(".html").read_text(encoding="utf-8")
    (out / "index.html").write_text(template.replace("@REPORT@", data.replace("<", "\\u003c")), encoding="utf-8")
    report.pop("refits")
    data = json.dumps(report, allow_nan=False, indent=2)
    (out / "report.json").write_text(data + "\n", encoding="utf-8")
    print(f"{out / 'index.html'} | exploratory validation, gain {100 * report['gain']:+.2f} pp")
    return 0


def slider_cost(value):
    cost = float(value)
    if not 0 <= cost <= 1 or cost != round(cost, 3):
        raise ValueError("Use a cost from 0 to 1 in increments of 0.001")
    return cost


def register(sub):
    parser = sub.add_parser("contact-value", help="Explore contact and review costs on frozen validation pairs")
    parser.add_argument("--contact-cost", type=slider_cost, default=0.05)
    parser.add_argument("--review-loss", type=slider_cost, default=0.60)
    parser.add_argument("--out", default="reports/v2-contact-value")
    parser.set_defaults(func=run)
