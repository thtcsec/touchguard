# Two-contact offline replay report

Date: 2026-11-02. Protocol: `docs/replay_protocol.md`. Commands: `audit-replay`, `run-replay`.

This analysis **reuses** the category test split already used for evaluation and the local demo. It is exploratory offline replay of recorded RCT contacts. It is not a new untouched confirmatory test, robot reacquisition, or sensor-failure recovery.

Classifier and gate were **not** refit. Provenance matched the demo freeze (`model.joblib` SHA-256 `806b91238ed9f81c136df54f488606916494f8a74b50afda0bc1aa96d6af32b0`, gate threshold `0.360006186645478`). Test sequence scores were reused from `test_frames_clean.csv` after checking pred/confidence against `test_sequences_clean.csv`. Validation scores were recomputed with the frozen model (124.6 s scoring).

## Material identity

`material_id` is the RCT catalog directory identifier (Musterkiste / official `material_categories.json`). Metadata does **not** provide a unique physical-specimen UUID. Pairing same `material_id` + `sensor_id` at different positions simulates returning to the same recorded sample identifier.

## Eligible cohort and exclusions

Matching (seed 42), not all possible pairs. No train contacts used to complete test episodes. Sequence and component IDs are unique within a split’s episodes; val/test episode sets are disjoint.

| Split | Sequences | Episodes | Paired seqs | Unpaired | Singleton (material,sensor) | Leftover after matching |
|---|---:|---:|---:|---:|---:|---:|
| val | 363 | 97 | 194 | 169 | 146 | 23 |
| test | 362 | 101 | 202 | 160 | 143 | 17 |

Test episodes per class: Paper_Cardboard 32, Plastic_Rubber 26, Metal 25, Textiles_Leather 8, Wood_Bamboo_Cork 5, Crafts 3, Small_Items 2. Sensors 1/2/3: 36/32/33. Sparse classes: Crafts, Small_Items.

The original 362-sequence clean test (ungated accuracy **0.5166**, B/C coverage **0.887**, selective risk **0.4642**) remains a **separate** baseline. Episode contact-1 is a hash-ordered position, so cohort A/B numbers are not the same as that full-test table.

## Policy comparison (test, N = 101 episodes)

| Policy | Accepted | Coverage | Selective risk | Correct acc/N | Wrong acc/N | Mean contacts | Request 2 |
|---|---:|---:|---:|---:|---:|---:|---:|
| A one-contact ungated | 101 | 1.000 | 0.5545 | 0.4455 | 0.5545 | 1.000 | 0.000 |
| B one-contact selective | 89 | 0.8812 | 0.5618 | 0.3861 | 0.4950 | 1.000 | 0.000 |
| C always-two ungated | 101 | 1.000 | 0.4356 | 0.5644 | 0.4356 | 2.000 | 1.000 |
| D confidence-triggered | 94 | 0.9307 | 0.5638 | 0.4059 | 0.5248 | 1.119 | 0.1188 |
| E quality+confidence | 94 | 0.9307 | 0.5638 | 0.4059 | 0.5248 | 1.119 | 0.1188 |

Ungated episode accuracy: A 0.4455 (macro-F1 0.3848); C 0.5644 (macro-F1 0.4876).

Budget control F_D / F_E: validation request rate p = 0.0928. Test achieved request mean 0.0891 (min 0.0693, max 0.0990) over seeds 101, 202, 303. Mean coverage 0.8845, mean selective risk 0.5596. Target and achieved rates differ; they were not forced equal. Seed 303 of F_D recorded one first-wrong→final-correct transition by chance; adaptive D recorded zero. That is not evidence that D selects useful extra contacts.

E matched D on this clean cohort (no quality failures in the paired contacts).

Material-cluster descriptive intervals (200 replicates, seed 42) for D selective risk: mean 0.562, p025 0.449, p975 0.659. These are not population inference.

## Adaptive transitions (policy D, test)

- First wrong → final correct: **0**
- First correct → final wrong: **0**
- Final ABSTAIN: 7
- Confidently wrong first contact accepted without requesting contact 2: **50**

No improvement illustration exists. A confidently wrong accepted example and an unresolved two-contact abstention are in `reports/replay/illustrations.json`.

## Does adaptive reacquisition improve the tradeoff?

**No demonstrated benefit** of confidence-triggered (or quality+confidence-triggered) two-contact replay at the existing frozen threshold, relative to one-contact selective B or budget-matched random F_D.

Always-two C reduced episode error (0.5545 → 0.4356) at double contact cost, which shows that a second recorded position can carry complementary information. The adaptive policies almost never asked for that contact (12% request rate) because τ = 0.360 already accepted most first contacts, including 50 confidently wrong ones.

Measured bottleneck: **the coverage-frozen confidence gate does not flag the errors that a second contact could in principle address.**

## Proposal implication

Keep the auditable one-contact workflow. Do not claim that recommending reacquisition improves outcomes. If a next experiment is approved, one bounded step is: on **validation only**, freeze a higher request trigger (a second operating point) so that the second-contact rate is large enough to test whether C’s complementary-information effect can be harvested without always paying two contacts. Do not start a model search.

## Limitations

- Exploratory test reuse; material overlap across splits; catalog material ID ≠ specimen UUID.
- Eligible matching subset (101/362 sequences paired).
- Averaged softmax is not calibrated confidence.
- Clean recorded-contact replay only.
- Runtime 125.4 s locally; no fitting.
