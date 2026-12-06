# Mechanical Response–Aware Tactile Recognition

**NO_GO.** Adding new mechanical-response descriptors to frozen Sparsh changed seven-category macro-F1 from **0.25227 to 0.25208** on the matched catalog-disjoint development cohort. The paired difference was **−0.00020** (95% catalog-cluster interval **−0.02551 to +0.02788**, 2,000 valid draws). It missed the predeclared +0.03 threshold. The common-travel feature engineering also produced little difference versus adding the historical force block, **+0.00057** (95% interval **−0.01091 to +0.01201**).

Technical alignment is **OWNER_CONFIRMED**. The owner authorized the bounded local study and confirmed the technical scope on proposal pages 4–7. Exact signed or filed document provenance is **UNVERIFIED**. See the [original proposal and repository audit](alignment_and_data_audit.md) and [owner decision](owner_confirmation.md).

## Data and observation horizon

Of 1,485 development contacts, 1,352 uniquely aligned to force logs, with 21,621 aligned frame records. The fixed 0–1.4 mm relative travel rule kept **1,351 contacts (90.98%), 21,615 frames, and all 97 catalogs**. It kept the 1.4 mm contact and excluded the 0.5 mm contact. The other 133 exclusions were 73 repeated image heights, 53 ambiguous height matches, five absent logs and two contacts with insufficient heights. Sensor 1 accounts for 128 exclusions (53 ambiguous, 73 repeated and two insufficient heights). Sensors 2 and 3 contributed two and four exclusions respectively. [Contact and exclusion ledger](contacts.csv) · [Grouped exclusion counts by category, catalog, sensor and position](exclusion_counts.csv) · [Frame-level provenance](force_image_frames.csv).

Sparsh uses two windows within the same complete contact and the force channels are available during that press. The legacy block uses the full press. The new block uses the fixed common subinterval. It adds four response values, early and late slopes, overall slope, response-curve integral and RMS deviation from a line. The archived signal is the magnitude of the third Raw Force component in logged units. Travel is the relative change in robot Z in millimeters. The sample retains nonmonotonic force measurements. The archive does not establish physical force units, contact-zero calibration or intrinsic material properties. [Locked protocol and definitions](protocol.md) · [Feature values](features.csv) · [RCT paper](https://arxiv.org/html/2606.31694v1) · [GelSight review](https://doi.org/10.3390/s17122762) · [Geometry-dependent indentation](https://doi.org/10.1557/s43578-021-00206-5).

## Matched cohort results

| Method | Accuracy | Macro-F1 | Class-balanced accuracy | Catalog-equal accuracy | Complete-catalog failures |
|---|---:|---:|---:|---:|---:|
| M0 Training majority | 33.31% | 0.0714 | 14.29% | 37.11% | 61 |
| M1 Acquisition metadata | 22.50% | 0.1384 | 17.98% | 21.53% | 66 |
| M2 Frozen Sparsh | 37.68% | 0.2523 | 25.92% | 38.13% | 16 |
| M3 Historical force only | 10.59% | 0.0862 | 12.62% | 10.71% | 38 |
| M4 Common-travel response only | 9.92% | 0.0816 | 11.71% | 10.02% | 42 |
| M5 Sparsh + historical force | 37.01% | 0.2515 | 25.52% | 37.26% | 18 |
| M6 Sparsh + common-travel response | 36.71% | 0.2521 | 25.76% | 37.09% | 17 |
| D0 Travel span and frame count | 3.18% | 0.0170 | 16.78% | 3.09% | 94 |

M6 lowered catalog-equal accuracy by 1.03 percentage points. Its macro-F1 delta was +0.63 points on outer fold 0 and −1.01 points on outer fold 1. With fixed historical M2 C=0.05, those baseline fold scores were 0.2236 and 0.2720. The primary M2 selected C=0.5 on both folds. The study fit 154 logistic heads across inner selection, outer assessment, the fixed M2 reference and the joint sensor diagnostic. Outputs contain 10,808 primary OOF records (eight methods over the same 1,351 contacts) and 2,702 joint holdout records. Two folds inspect all seven classes. In inner validation, Small Items is anchored once per outer fit because it has only two development catalogs. Crafts is anchored in fold 0 and lacks support in one inner assessment in fold 1. M2, M5 and M6 each have zero recall over the 28 Small Items contacts. Rare-class evidence remains weak even though stratified bootstrap retains all categories. [Fold manifests](folds.json) · [Predictions](predictions.csv) · [Full metrics and confusion matrices](metrics.json).

The shortcut and depth-only controls scored below M6. This does not remove confounding from the signal, missingness or acquisition. Sensor 1 lost 25.81% of its original contacts (128/496). The M6−M2 macro-F1 deltas by sensor were −0.52, −1.33 and +1.95 points for sensors 1, 2 and 3. The prespecified joint catalog-and-sensor diagnostic scored every sensor/fold cell at fixed C=0.05 with the evaluation sensor and evaluation catalogs excluded from fitting. M6 trailed M2 on both folds for each of sensors 1 and 2. Sensor 3 gave small positive deltas of +0.04 and +0.88 points. The mixed pattern supplies no evidence of consistent sensor robustness. [Joint holdout predictions](joint_sensor_predictions.csv) · [Sensor and position coverage](exclusion_counts.csv).

## Secondary reliability

| Method | NLL | Multiclass Brier | ECE | Error AUROC | Error AUPRC | Risk at 50% coverage |
|---|---:|---:|---:|---:|---:|---:|
| M2 | 3.013 | 0.968 | 0.390 | 0.568 | 0.689 | 58.77% |
| M5 | 3.132 | 0.985 | 0.398 | 0.563 | 0.681 | 58.70% |
| M6 | 2.818 | 0.946 | 0.336 | 0.542 | 0.674 | 61.36% |

M6 reduced probabilistic loss and ECE in these uncalibrated OOF predictions, alongside lower error-ranking AUROC and higher selective risk. The package includes bin support and risk–coverage curves for confidence, margin and entropy. The paired interval conditions on fixed OOF outputs and does not account for protocol reuse or newly collected specimens. Optional reacquisition and external validation were not triggered.

## Defense claims matrix

| Claim | Evidence | Status | Limitation |
|---|---|---|---|
| Recorded force and image evidence can be aligned within one press | 21,621 unique frame joins and a byte-verified image sample | Verified | 90.98% contact eligibility after the travel rule. Sensor 1 was disproportionately excluded. |
| Fusion materially improves seven-class recognition | M6−M2 −0.02 macro-F1 pts, interval −2.55 to +2.79 pts | Not demonstrated | Reused development catalogs and sparse rare classes. |
| New descriptors outperform the historical force block | M6−M5 +0.06 macro-F1 pts, interval −1.09 to +1.20 pts | Not demonstrated | Comparison is conditional on the locked model family and scaling. |
| Fusion consistently improves error detection across sensors | Error AUROC and exact-50% risk deteriorated. Sensor deltas were mixed. | Not demonstrated | Three archived sensors and selective missingness. |
| Mechanical measurements establish intrinsic hardness or improve reacquisition | Empirical sensor–contact descriptors. No new two-contact study ran. | Unsupported | Archived logged units and relative robot travel. Historical NO_CANDIDATE remains the project result. |

Use the NO_GO replacement slide for the defense. The GO slide is a contingency that describes the threshold for future follow-up. The project contribution here is a controlled, reproducible assessment of same-contact data fusion. RCT already evaluated force–travel summaries for binary hard/soft prediction. [RCT original study](https://arxiv.org/html/2606.31694v1).
