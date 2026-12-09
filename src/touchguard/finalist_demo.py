"""Inspect a contact with the frozen finalist model, or export its recorded replay."""
import argparse
import html
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from .contact_features import image_descriptors, sequence_vectors
from .finalist_data import dump
from .finalist_metrics import calibrated, normalized_probabilities, uncertainty
from .finalist_policy import utility_lookup
from .rct import DEPTH_FILE_RE
from .sequence_io import load_sequence_folder, sha256_file


def inspect_contact(experiment, input_dir, sequence_id, remaining_contacts, budget):
    lock = json.loads((experiment / "selection_lock.json").read_text(encoding="utf-8"))
    model_path = experiment / "selected_model.joblib"
    if sha256_file(model_path) != lock["model_sha256"]:
        raise ValueError("Frozen model fingerprint differs from its selection lock")
    bundle = joblib.load(model_path)
    routing = lock["routing"]
    status = routing["utility_status"][str(budget)]
    contact = load_sequence_folder(input_dir, sequence_id=sequence_id, min_frames=1)
    report = {
        "mode": "single-contact inference from local frames", "sequence_id": contact.sequence_id,
        "input_frame_sha256": {item.filename: item.sha256 for item in contact.frames},
        "model_sha256": lock["model_sha256"], "selection_lock_sha256": sha256_file(experiment / "selection_lock.json"),
        "budget_scenario": budget, "remaining_contacts": remaining_contacts,
        "utility_policy_status": status, "strategy": bundle["strategy"],
    }
    if not contact.ok:
        return {**report, "decision": "ABSTAIN", "reason": contact.explanation,
                "input_quality": contact.reason_codes}

    frames = contact.frames
    if contact.ordering_rule == "depth_filename":
        frames = sorted(frames, key=lambda item: (-float(DEPTH_FILE_RE.match(item.filename)[1]), item.filename))
    extracted = [image_descriptors(item.path, bundle["image_size"], bundle["quality_config"]) for item in frames]
    values = np.stack([row[0] for row in extracted])
    issues = {item.filename: row[4] for item, row in zip(frames, extracted) if row[4]}
    strategy = bundle["strategy"]
    model = bundle["model"]
    if strategy == "frame_mean":
        prob = model.predict_proba(values).mean(axis=0, keepdims=True, dtype=np.float64)
    else:
        representation = sequence_vectors(values, None)[strategy]
        prob = model.predict_proba(representation[None, :])
    prob = normalized_probabilities(prob)
    scaled = calibrated(prob, lock["temperature"])
    index = int(prob[0].argmax())
    conf = float(prob.max())
    uncertainty_scores = uncertainty(prob)
    gain, eligible = utility_lookup(uncertainty_scores["confidence"], routing["utility"])
    threshold = lock["acceptance_threshold"]
    if len(issues) == len(frames):
        decision, reason = "ABSTAIN", "Every frame failed the extreme image-quality check."
    elif remaining_contacts and status == "SELECTED" and eligible[0]:
        decision, reason = "REACQUIRE", "The validation utility screen supports a second contact in this score range."
    elif conf >= threshold:
        decision, reason = "ACCEPT", "Confidence meets the validation coverage cutoff and routing did not request another contact."
    else:
        decision = "ABSTAIN"
        reason = "Confidence is below the validation coverage cutoff and no supported additional contact is available."
    return {**report, "decision": decision, "reason": reason,
            "predicted_category": lock["classes"][index], "frames": len(frames),
            "image_quality_flags": issues, "raw_confidence": conf,
            "temperature_scaled_confidence": float(scaled.max()), "margin": 1 - float(uncertainty_scores["margin"][0]),
            "entropy_nats": float(uncertainty_scores["entropy"][0]),
            "estimated_gain": float(gain[0]), "assumed_contact_cost": routing["utility"]["contact_cost"],
            "utility_screen_eligible": bool(eligible[0]), "validation_coverage_cutoff": threshold}


def replay_page(experiment, output):
    lock = json.loads((experiment / "selection_lock.json").read_text(encoding="utf-8"))
    metrics = json.loads((experiment / "metrics.json").read_text(encoding="utf-8"))
    episodes = pd.read_csv(experiment / "episodes_test.csv")
    policy = pd.read_csv(experiment / "decisions_test.csv")
    budget = 0.5
    decisions = policy[(policy.policy == "utility") & (policy.budget == budget)].set_index("episode_id")
    episodes["requested"] = decisions.loc[episodes.episode_id].requested.to_numpy()
    expected, passed = utility_lookup(episodes.confidence.to_numpy(), lock["routing"]["utility"])
    episodes["expected_gain"] = expected
    episodes["support_passed"] = passed
    baseline = next(row for row in metrics["replay"]["test"]["policies"] if row["policy"] == "accept")
    two = next(row for row in metrics["replay"]["test"]["policies"] if row["policy"] == "always_two")
    # Choose deterministic illustrations by outcome. These are examples rather than aggregate estimates.
    examples = episodes.sort_values("episode_id").groupby("transition", sort=True).head(1)
    payload = json.dumps(examples.to_dict("records"), ensure_ascii=False).replace("<", "\\u003c")
    options = "".join(
        f'<option value="{i}">{html.escape(row.transition.title())} · {html.escape(row.contact1_sequence_id)}</option>'
        for i, row in enumerate(examples.itertuples())
    )
    status = lock["routing"]["utility_status"][str(budget)]
    cost = lock["routing"]["utility"]["contact_cost"]
    output.write_text(f"""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>TouchGuard | Recorded contact replay</title>
<style>
*{{box-sizing:border-box}}body{{font:16px/1.55 system-ui,sans-serif;color:#19283b;background:#f0f4f7;margin:0}}
main{{max-width:1040px;margin:auto;padding:clamp(16px,4vw,48px)}}h1{{font-size:clamp(34px,6vw,68px);letter-spacing:-.05em;line-height:1;margin:.25em 0}}
h2{{font-size:20px;margin:0 0 8px}}h3{{font-size:16px;margin:0}}p{{margin:8px 0 16px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(225px,1fr));gap:14px;margin:20px 0}}
article{{padding:20px;border:1px solid #d4dfe7;background:white;border-radius:12px}}strong{{font-size:24px}}
small{{display:block;color:#46586c}}select,button{{max-width:100%;padding:8px 12px;font:inherit;color:inherit}}
button{{border:1px solid #0b6f66;border-radius:6px;background:#0b6f66;color:#fff;cursor:pointer}}
label{{display:block;margin:12px 0 4px}}.secondary{{color:#43586a}}.tag{{font-weight:700;color:#0b6f66}}
</style><main>
<div class="tag">TEAM 71 · OFFLINE REPLAY</div>
<h1>TouchGuard</h1><p>触觉材料识别与复采决策</p>
<p>Saved model outputs from recorded paired RCT contacts on held-out catalog IDs. Each replay example was selected by transition type for illustration.</p>
<section class="grid" aria-label="Aggregate replay results">
<article><h3>One contact</h3><strong>{baseline["accuracy"]:.1%}</strong><small>Accuracy on {baseline["episodes"]} eligible pairs</small></article>
<article><h3>Always two contacts</h3><strong>{two["accuracy"]:.1%}</strong><small>{two["counts"]["rescue"]} rescues · {two["counts"]["harm"]} harms</small></article>
<article><h3>Utility policy · 50% cap</h3><strong>{html.escape(status)}</strong><small>Cost {cost:.2f} accuracy-equivalent units per contact</small></article>
</section>
<label for="episode">Recorded example</label><select id="episode">{options}</select>
<section class="grid" aria-label="First contact and routing">
<article><h2>First contact</h2><div id="initial"></div></article>
<article><h2>Image quality</h2><div id="quality"></div></article>
<article><h2>Reacquisition decision</h2><div id="route"></div></article>
</section>
<button id="show" type="button">Show recorded second contact</button>
<article id="second" hidden aria-live="polite"></article>
<p class="secondary">Episode-level utility estimates come from validation score bins. The second-contact illustration is available for counterfactual inspection even when no request was scheduled.</p>
</main>
<script type="application/json" id="evidence">{payload}</script>
<script>
const episodes=JSON.parse(document.getElementById("evidence").textContent);
const byId=id=>document.getElementById(id);
const fmt=(value,digits=2)=>Number(value).toFixed(digits);
function showFirst() {{
 const e=episodes[byId("episode").value];
 byId("initial").textContent=e.first_pred+" · raw confidence "+fmt(e.first_confidence*100,1)+"% · entropy "+fmt(e.entropy)+" nats";
 byId("quality").textContent=e.first_quality_failed_frames+" of "+e.n_frames_1+" frames flagged by the extreme image screen";
 const decision=e.requested ? "REACQUIRE" : e.first_confidence >= {lock["acceptance_threshold"]!r} ? "ACCEPT" : "ABSTAIN";
 const routing=e.requested ? "Validation screen and replay budget permit a request."
    : !e.support_passed ? "Validation support is below the routing criterion."
    : "No request allocated under the frozen policy and cap.";
 byId("route").textContent=decision+" · "+routing+" Estimated gain "+fmt(e.expected_gain*100,1)+" pp.";
 byId("second").hidden=true;
}}
byId("episode").addEventListener("change",showFirst);
byId("show").addEventListener("click",()=>{{
 const e=episodes[byId("episode").value];
 byId("second").textContent="Recorded contact two: "+e.second_pred+" · fused: "+e.fused_pred+" · reference: "+e.label+" · "+e.transition;
 byId("second").hidden=false;
}});
showFirst();
</script></html>
""", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--experiment", type=Path, default=Path("reports/finalist"))
    modes = parser.add_subparsers(dest="mode", required=True)
    infer = modes.add_parser("infer")
    infer.add_argument("--input", type=Path, required=True)
    infer.add_argument("--sequence-id")
    infer.add_argument("--remaining-contacts", type=int, choices=(0, 1), default=1)
    infer.add_argument("--budget", type=float, choices=(0.25, 0.50, 0.75), default=0.50)
    infer.add_argument("--out", type=Path, required=True)
    replay = modes.add_parser("replay")
    replay.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    if args.mode == "infer":
        decision = inspect_contact(args.experiment, args.input, args.sequence_id, args.remaining_contacts, args.budget)
        dump(args.out, decision)
        print(json.dumps(decision, indent=2))
    else:
        replay_page(args.experiment, args.out)
        print(args.out)


if __name__ == "__main__":
    main()
