# Budgeted routing experiment — 2026-11-03

Outcome: **NO_CANDIDATE**. No new test evaluation or random-control comparison was run. The historical negative replay remains in reports/replay unchanged.

Protocol: docs/budgeted_trigger_protocol.md. Hash recorded before validation: `874336e782e9ed02bf8086435673d18d58d1d99719714e9f9d1196506bdc0906`.

Frozen model/gate hashes matched the demo; class order matched. Exact historical episodes and first-contact order were reused (97 validation, 101 test assignments). Original replay had no persistent sequence-score cache. Validation vectors were reconstructed using the frozen model/preprocessing and checked against all required historical prediction/confidence/quality outputs, then cached with model/gate/class/split/episode/actual-input identities. No test score cache was opened after NO_CANDIDATE. Catalog material IDs do not prove physical specimen identity.

## Validation results (N=97)

Request is score<trigger or first quality failure. Final threshold is **0.360006186645478** throughout. Thresholds include all ties via nextafter; ceil targets need not meet an exact fractional contact cap. All three candidates used the same cohort and mean fusion; no additions or retuning followed selection.

| Target | Request trigger | Requests | Mean contacts | Accepted/rejected | Coverage | Risk | Correct/N | Wrong/N |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 25% | 0.45870097074657684 | 25/97 | 1.257732 | 86/11 | .886598 | .500000 | 43/97 | 43/97 |
| 50% | 0.5430169189348818 | 49/97 | 1.505155 | 81/16 | .835052 | .481481 | 42/97 | 39/97 |
| 75% | 0.6862352751195432 | 73/97 | 1.752577 | 79/18 | .814433 | .443038 | 44/97 | 35/97 |

The 25% candidate fails coverage≥.90; the 50% and 75% candidates fail both coverage and contacts≤1.50. Constraints were not relaxed. No chosen request trigger exists.

Same-schedule predictions without final confidence abstention (all 97 classify): accuracy/macro-F1 .484536/.431176, .494845/.442546, .536082/.466145 respectively. Thus abstention accounts for part of the lower wrong-accepted fractions; selective risk alone is insufficient to compare these policies.

| Validation reference | Coverage | Mean contacts | Wrong accepted/N | Ungated accuracy |
|---|---:|---:|---:|---:|
| One contact | .907216 | 1.000000 | .474227 | .474227 |
| Original adaptive | .917526 | 1.092784 | .474227 | .474227 |
| Always two | .814433 | 2.000000 | .371134 | .525773 |

Transitions (recovery / harm / final abstain / confidently wrong bypass): 25% = 3/2/11/39; 50% = 6/5/16/24; 75% = 9/5/18/11. Without final abstention recoveries/harms are 6/5, 11/9, 15/9. Additional evidence sometimes helps but can harm, and increasing requests reduces terminal coverage under the fixed final gate. No candidate meets the development contract. These are validation observations, not a test superiority claim or deployment guarantee.

Test comparison, test dominance, material-cluster test intervals, Bernoulli controls and exact-budget batch diagnostics: **NOT RUN / NOT COMPUTED**, because no candidate qualified. Seeds 1001–1020 remain prespecified but unused on test. No adaptive benefit or random-control superiority is established here.

## Execution and limits

Commands: `python -m touchguard.budgeted_replay`; full suite `python -m pytest -q`. Initial score reconstruction plus validation: 101.8517 s. Cached validation/report generation after adding reference summaries: 2.9889 s, same candidates and selection. Selection/config hashes saved before any new test-score load. Actual file/cache identities are in provenance.json; cache pixels and detailed scores stay gitignored.

Existing test findings motivated the work; all subsequent test results would still be exploratory. Materials overlap train/val/test; sparse classes, limited sample size and catalog identity remain. Softmax and averaged vectors are uncalibrated. Contact counts are cost proxies, not money or hardware cycle times. No robot or physical reacquisition validation.

Proposal wording: “The bounded validation experiment found no request trigger satisfying the prespecified coverage/contact constraints. TouchGuard records this failure alongside the historical replay and exposes its evidence.” Do not claim an optimized reacquisition policy.

This ends routing-threshold experimentation for this iteration. Next bounded engineering step: make saved decision reasons and input/provenance failures easier to review and export, with no further threshold or model search.
