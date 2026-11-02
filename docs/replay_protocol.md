# Two-contact offline replay protocol

Frozen: 2026-11-02. Seed **42** for episode construction. This document is the protocol for `audit-replay` / `run-replay`. Do not retune thresholds or fusion after seeing test results.

Status of the test split: it was already inspected for the category experiment and the local demo. Replay numbers on that split are **exploratory offline analysis**, not a new untouched confirmatory test.

## Research question

Can requesting **one additional recorded contact** (budget two) improve the error / coverage / contact-cost tradeoff relative to (1) one contact, (2) always two contacts, (3) requesting the extra contact independently of uncertainty at a comparable budget?

This is replay of contacts already stored in RCT. It is not robot control, recovery from sensor failure, or newly collected reacquisition.

## Material / sample identity

RCT directories are `material_{id}` catalog identifiers from the Musterkiste mapping in official `material_categories.json`. Metadata supports **catalog material ID**, sensor ID, and contact position ID. It does **not** provide a unique physical-specimen UUID. Pairing on `material_id` simulates returning to the same recorded sample identifier. Do not claim proven instance-level specimen identity.

## Episode construction (validation and test independently)

Contacts = unique `(sequence_id)` rows in that split.

An episode is two contacts such that:

1. Same `material_id`.
2. Same `sensor_id`.
3. Different `position_id`.
4. Both sequences are in **this split only** (no borrowing train/val into test).
5. Different duplicate-connected `component_id`.
6. Each `sequence_id` and each `component_id` is used in **at most one** episode in the split.

Pairing is a **matching**, not the set of all possible pairs. Leftover contacts are unpaired, not silently completed from another split.

### Label-blind ordering

`pair_key(sequence_id) = sha256("{seed}|{sequence_id}")` with `seed=42`.

Process `(material_id, sensor_id)` groups in sorted order of `pair_key(material_id + "|" + sensor_id)`. Inside a group, walk contacts in `pair_key(sequence_id)` order. For each unused contact, take the first later unused neighbor with a different position, a different component, and a component not already used globally in this split. Stop when no further edge exists.

Labels, prediction correctness, and confidence **must not** enter this procedure.

## Frozen classifier and gate

Reuse `reports/category/model` and `reports/category/gates` without fitting.

- Image size and class order from `train_meta.json` / `model.joblib` (must match).
- Confidence threshold from `gate.json` (`0.360006186645478` in the recorded experiment). **Do not search a new threshold.**
- Quality checks from the frozen `QualityConfig` in `gate.json`.

Fail if those artifacts are missing, hashed differently from the demo freeze without an explicit note, or if class lists disagree.

## Sequence scores

Use the existing frame softmax → sequence mean vector (`predict_frames` + mean over readable frames). Cached frame/sequence outputs may be reused only when model hash, class order, and sequence identity match.

Fusion (exactly one, prespecified): arithmetic mean of the **valid** sequence probability vectors, aligned to the frozen class order. Argmax is the aggregate class. Max coordinate is the reported confidence. **This is not a calibrated probability.**

## Policies (same eligible episode cohort)

Contact 1 / contact 2 follow `pair_key` order inside the pair.

| ID | Name | Contact 2 | Evidence used | Terminal rule |
|---|---|---|---|---|
| A | One-contact ungated | never | contact 1 | always PREDICT |
| B | One-contact selective (frozen confidence) | never | contact 1 | PREDICT if conf ≥ τ else ABSTAIN |
| C | Always-two ungated | always | mean of both | always PREDICT |
| D | Confidence-triggered two-contact | if contact-1 conf < τ | mean of both if requested, else contact 1 | after the evidence set is fixed, PREDICT if conf ≥ τ else ABSTAIN |
| E | Quality+confidence-triggered two-contact | if contact-1 quality fails **or** conf < τ | mean of **valid** contacts only | PREDICT if some valid evidence and conf ≥ τ; else ABSTAIN. Never accept with zero valid contacts |
| F_D / F_E | Budget control | Bernoulli(p) from **validation** request rate of D or E | same fusion and terminal rule as D or E | same as matched adaptive policy |

Intermediate `REQUEST_CONTACT` is not a user-facing terminal state. Exhausting the budget yields **ABSTAIN**, not an endless REACQUIRE.

Quality-invalid contacts do not contribute probability mass to E / F_E. They still count toward contacts consumed if requested.

### Validation selection rule (for F only)

On the validation episode cohort, measure `p = n_request_second / n_episodes` for D and for E. Those two rates are frozen before looking at test adaptive metrics for F. Test F uses Bernoulli(p) with prespecified seeds **101, 202, 303**. Report the achieved test request rate; do not pretend it equals p.

Do not choose a seed after seeing test quality.

## Metrics

For each policy, denominators are the eligible episodes in that split (`N`).

- Accepted / rejected counts.
- Coverage = accepted / N.
- Selective risk = errors among accepted; **undefined** if accepted = 0.
- Correct-accepted / N and wrong-accepted / N.
- Mean contacts consumed (1 or 2 per episode).
- Fraction requesting contact 2.
- Accuracy and macro-F1 **only** for policies that classify every episode (A, C).
- Original full-test 362-sequence A/B/C table remains a **separate** baseline.

Adaptive transitions (D, E), counted on the same episodes:

- first wrong → final correct (recovery)
- first correct → final wrong (harm)
- final ABSTAIN
- confidently wrong first contact accepted without requesting contact 2

Do not hide confident errors behind a recovery example.

Paired comparisons use the same episodes. If intervals are shown, cluster resampling is by `material_id` (200 replicates, seed 42). Intervals are **descriptive** given material overlap and exploratory test reuse. They are not population inference.

Cost proxy = contact count. No invented money or cycle times.

Primary experiment = clean recorded contacts. Do not rerun the corruption suite here.

## Outputs

`reports/replay/` compact audit, protocol lock, policy summary, plots, limitations. Per-episode score dumps stay local/gitignored.

## Limitations (must travel with results)

- Same catalog materials appear in train/val/test.
- Eligible paired cohort is a subset of each split.
- Test replay is exploratory reuse.
- Two recorded positions are not a robot re-grasp.
- Averaged softmax is not calibrated confidence.
