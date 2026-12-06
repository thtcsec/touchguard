# TouchGuard competitive upgrade · Team 71

## Executive verdict

**NO_GO for adding geometry to the operational reliability model.** Its
development-only incremental benefit did not meet any of the practical
effect-size criteria. The existing recognition head, CPU demo default and
reacquisition status remain frozen. The strongest upgrade is the quality of
the evidence: independent catalog-blocked failure scores, checksummed real
integration, an external fabric pilot and a bounded replay utility audit.

| Workstream | Verdict | Evidence |
|---|---|---|
| RCT integration | GO for reproducible local verification | 771 real images, 48 contacts, 24 catalogs, all RD checks passed |
| Confidence plus geometry | NO_GO | 1,485 development contacts from 97 catalogs, paired AUROC change −0.0047 |
| External method transfer | UNDERPOWERED | VidTouch ran and repeated, seven held-out fabrics |
| External seven-class model and reacquisition | BLOCKED | Unmapped weave labels, loaded frictional strokes, unverified pretraining non-overlap and unsupported future-contact utility |
| Operational reacquisition | NO_GO / historical NO_CANDIDATE | 147 recorded pairs, negative point utility at prespecified cost |
| Six-way contact position | NO_GO as a scientific claim | Raw-frame refit reproduced all six saved errors |
| Evidence demo | GO for offline and local software use | Verified live CPU endpoint and separate saved Sparsh panel |
| Physical deployment | BLOCKED | No prospective robotic trial, independently verified physical identities, or measured contact cost |

The [audit](competitive_upgrade_audit.md) records capabilities, data and
approved additive scope. The [prespecified protocol](competitive_upgrade_protocol.md)
records grouped design and stopping conditions. Code changes add research
and integration modules, regression tests, a pytest marker, and an optional
evidence panel in the existing demo. The original model and archived reports
remain in their original locations. TouchGuard has no declared software license.

## Verified inherited evidence

Recalculation from saved probabilities gave logistic Sparsh **42.47%**
accuracy and **.356** macro-F1 on the previously inspected holdout. Linear
SVM reached **41.57% / .322**. On validation the respective F1 values were
.264 and .268. The original promotion guard retained logistic. Four CPU
and five Sparsh catalogs had zero accuracy, with two shared. All five
Sparsh failures were on average closer to a catalog of another class;
two were Metal. Logistic ECE fell .237 → .078 after temperature scaling
while max-probability error AUROC fell .624 → .601. Selected-contact
risk was 45.87% at 32.83% coverage. [Independent baseline recalculation](../reports/competitive-upgrade/baseline_verification.json)

## Real-data integration

The actual Figshare file 65037834 matched published checksum
`96ea9966d9e203fd8f1acbbf029985f6`. The deterministic cohort contains
all seven material categories, all three DIGIT devices, 48 development
contacts from 24 distinct RCT catalog IDs, 24 different-position pairs,
and 771 decoded frames. No protected held-out contact entered this
integration run. No catalog was excluded while filling the quota. RCT
catalog identifiers proxy physical specimen identity. Calibrated inter-contact
time, measured acquisition cost, and physical specimen UUIDs are unavailable.
[RCT source](https://faerber-lab.github.io/RCT/)

| Checks | Status | Evidence |
|---|---|---|
| RD-01–03 | PASS | Official archive MD5; actual image identity, RGB shape and finite samples; sequence/label and numerical depth order |
| RD-04 | PASS | Incompatible rest shape exposed explicitly; actual fallback references frame 0 for `0701320__p1__s3` |
| RD-05 | PASS | Loaded only the SHA-matched local CPU head; finite, normalized category probabilities |
| RD-06 | PASS | Two independent pinned Sparsh extractions, 384 dimensions each, maximum absolute difference 0 |
| RD-07–08 | PASS | First action sealed before reading contact two; actual paired fusion, original labels and source hashes retained |
| RD-09 | PASS | Two CPU passes serialized identically; independent marked integration run reproduced the same ledger |
| RD-10 | PASS | Split, sequence, MD5 and known copy-group checks; fitting scope recorded on the original model and independently exercised in the new nested development study |

[Sealed manifest](../reports/competitive-upgrade/real/integration_manifest.json) ·
[CPU integration report](../reports/competitive-upgrade/real/real_data_report.json) ·
[GPU integration report](../reports/competitive-upgrade/real/sparsh_verification.json)

## Independent development failure intelligence

Grouped study covered **1,485 contacts from 97 independent catalog/copy
groups**, including two Small Items development groups. There were two valid
outer folds and no invalid outer folds. Singleton categories were retained as
inner training anchors where needed, without adding them to that inner
assessment. Every outer score used a recognizer and prototype references fitted
without the assessed catalog. All 332 protected holdout rows were excluded.
Failure prevalence was about 63%. Catalog-balanced recognition accuracy was
36.32%. The leading inner confidence baseline differed by outer fold.
[Fold memberships, leakage audit and reproduction](../reports/competitive-upgrade/failure/verification.json)

| Method | Error AUROC | Error AUPRC | AURC | Error at about 50% matched coverage |
|---|---:|---:|---:|---:|
| F0 maximum probability | .592 | .717 | .578 | 57.53% |
| F1 margin | .580 | .697 | .581 | 58.48% |
| F2 entropy | .599 | .721 | .575 | 57.62% |
| F3 centered normalized max logit | .568 | .708 | .590 | 59.19% |
| F4 geometry estimator | .533 | .666 | .599 | 63.58% |
| F5 confidence estimator | .500 | .651 | .643 | 64.60% |
| F6 confidence + geometry | .504 | .657 | .618 | 65.33% |
| Inner-selected confidence baseline | .509 | .666 | .640 | 64.33% |

The primary paired AUROC difference was **−.0047** (95% catalog-cluster
interval **−.0432 to +.0408**). AUPRC decreased .0092, and selective risk
at about 50% coverage increased **0.99 percentage points**. AUROC improved
in one of two outer folds. At validation-frozen operating thresholds, F6
accepted 65.86% with 63.80% risk versus 64.04% with 63.41% risk for the
inner-selected baseline. Neither rejected every contact from any of the
15 complete-failure catalogs. Matched coverage treats tied scores together;
the operational thresholds were frozen separately. Full results include
25/50/75% risk, binary NLL/Brier, class and sensor slices and catalog-balanced
operating metrics. The median additional geometry time was 0.42 ms per
cached contact on one CPU thread, excluding the encoder and meta-estimator.
[Metrics](../reports/competitive-upgrade/failure/metrics.json) ·
[Risk–coverage curves](../reports/competitive-upgrade/failure/risk_coverage.png)

The confidence and geometry methods are established techniques. F3 is an
explicit centered-logit adaptation. This study measures incremental value
for TouchGuard's decision context. [Normalized logits](https://proceedings.mlr.press/v244/cattelan24a.html) ·
[Calibration](https://proceedings.mlr.press/v70/guo17a.html) ·
[Trust score](https://proceedings.neurips.cc/paper/2018/hash/7180cffd6a8e829dacfc2a31b3f72ece-Abstract.html) ·
[Nearest-neighbor OOD](https://proceedings.mlr.press/v162/sun22d.html)

## External observed results

The [eligibility audit](competitive_upgrade_external.md) blocked SSVTP,
GelSight–HaTT and TacQuad within the bounded scope. VidTouch was used for
**Protocol B** only. Frozen mapping selected plain and jacquard weave labels
from official training metadata. The selected pilot included 16 training,
seven validation and seven held-out physically cataloged fabrics, one video
per Fabric ID, with no verified session identity. Thirty clips totaled
85,044,723 bytes. Two passes matched predictions exactly.

Held-out test accuracy was **3/7 (42.86%)**, matching the train-majority
comparator's accuracy. Macro-F1 was **.300**. Jacquard was 0/3 and plain
3/4. The descriptive fabric-stratified accuracy interval was 14.29–57.14%.
F5/F6 error AUROC was .333/.250 and the paired difference interval was
−.50 to .00. F5 accepted four fabrics with 50% risk; F6 accepted five
with 60% risk. This pilot used a loaded first sampled frame as a reference.
Pretraining non-overlap remains unverified. It does not support seven-class
external recognition, cross-sensor claims or external reacquisition.
[Protocol lock and mapping](../reports/competitive-upgrade/external/pilot_lock.json) ·
[Pilot metrics](../reports/competitive-upgrade/external/metrics.json) ·
[Fabric-bootstrap results](../reports/competitive-upgrade/external/verification.json)

## Recorded contact utility and position diagnosis

| First / fused outcome | Correct fused | Wrong fused |
|---|---:|---:|
| Correct first | 57 neutral | 5 harms |
| Wrong first | 7 rescues | 78 unresolved |

Across **147 historical pairs from 24 catalogs**, unconditional fusion
increased accuracy from 42.18% to 43.54%, a raw gain of **+1.36 points**.
The normalized break-even cost is **.01361 per contact**. At .05, utility
was **−3.64 points** (95% catalog interval **−7.67 to +0.56**). For
.00, .10 and .20 costs, utility was +1.36, −8.64 and −18.64 points.
The matched-random baseline uses the actual number of requests in each
ledger comparator. It records the analytical uniform-random expectation
and paired catalog intervals. The retrospective oracle only uses known
future correctness and has a **+4.52 point** upper bound at .05 for each
cap because all three budgets fit the seven rescues. It is a counterfactual
bound only. Deterministic rescue and harm examples include both source
sequences, initial predictions and confidence, geometric evidence and signed utility.
[Full utility audit and examples](../reports/competitive-upgrade/history/utility.json)

The six-way contact-position audit verified the 1–6 labels, six classes
in fitted order, one training contact per class, the sequence and exact
file checks, and the alignment of the historical evaluation cohort. A
fresh fit from official demo images reproduced all six saved predictions
and **zero accuracy / zero macro-F1**. Predictions concentrated in classes
2 and 6. The very small one-material benchmark has weak independent support
for position learning. No historical implementation defect was established.
[Position audit](../reports/competitive-upgrade/history/position.json)

## Defense claims matrix

| Claim for the defense | Evidence status |
|---|---|
| The system reproducibly checks, loads and scores recorded tactile inputs. | Verified in a 48-contact real RCT integration cohort; it concerns software. |
| The retained Sparsh research head scored 42.47% on an inspected held-out catalog cohort. | Verified as exploratory historical evidence, with catalog IDs as proxies. |
| Geometry adds reliable incremental failure detection. | Unsupported by the prespecified development evaluation. |
| A request policy reliably improves net utility. | Unsupported. The saved status is NO_CANDIDATE. |
| An external method-transfer pilot was executed and reproduced. | Verified for two weave labels; only seven test fabrics. |
| Physical reacquisition, industrial deployment, pretraining independence or robust external seven-class performance. | Unsupported. |

Lead with verified real-data inference. Compare a recorded rescue and harm and
show how the two outcomes affect utility. Cite the negative grouped evaluation
as a reason to keep the operational model simple. A prospective study needs
independently documented specimens and measured costs.

See [reproduction commands and execution notes](competitive_upgrade_reproduce.md).
