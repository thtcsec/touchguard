# TouchGuard experimental results

Experiment `tg-rct-finalist-v1` uses the frozen protocol and configurations in
this branch. The primary dataset is RCT Figshare file 65037834. The 9,905,561,734
byte archive independently matched published MD5
`96ea9966d9e203fd8f1acbbf029985f6`. Preparation verified the bytes of all 29,039
labeled tactile frames. The historical curated manifest already excluded the 240
frames from the unmapped catalog directory `070020`. The project uses
catalog IDs as the specimen proxy. [RCT dataset and benchmark](https://faerber-lab.github.io/RCT/)

The [results](../reports/finalist/metrics.json), [split inventory and copy audit](../reports/finalist/split_audit.json),
[protocol lock](../reports/finalist/protocol_lock.json) and [selection lock](../reports/finalist/selection_lock.json)
retain the machine-readable evidence.

## E1 · Held-out catalogs

| Protocol | Sequences in test | Accuracy | Macro-F1 | Balanced accuracy |
|---|---:|---:|---:|---:|
| Historical frozen predictions | 362 | 51.66% | 0.4725 | 53.79% |
| Historical refit, same model and cohort | 362 | 51.66% | 0.4724 | 53.79% |
| Catalog-disjoint, duplicate-aware | 332 | 33.43% | 0.2003 | 21.42% |
| Catalog-disjoint sensitivity seed 31415 | 354 | 33.33% | 0.2219 | 23.31% |
| Training-majority comparator, primary catalogs | 332 | 37.65% | 0.0782 | 14.29% |

The historical model refit agreed with 361 of 362 saved predictions. The
accuracy happened to match. The original majority accuracy was 33.98%. Historical
gates B and C made identical decisions at 88.67% coverage and 46.42% selective
risk. All 121 labeled catalog IDs appeared in more than one historical split.

The duplicate-aware test accuracy interval is **25.60–41.99%**. The resampling
unit is the catalog or its duplicate-connected group and the procedure preserves
class strata. The interval describes the observed catalog composition. Crafts,
Small Items and Wood/Bamboo/Cork each have one test catalog, so this interval
does not capture within-category specimen variability for those classes.

| Category | Train catalogs / sequences | Validation catalogs / sequences | Test catalogs / sequences | Test precision | Test recall |
|---|---:|---:|---:|---:|---:|
| Crafts | 2 / 36 | 1 / 12 | 1 / 15 | 0.000 | 0.000 |
| Metal | 12 / 262 | 4 / 54 | 4 / 60 | 0.222 | 0.167 |
| Paper/Cardboard | 27 / 362 | 9 / 126 | 9 / 125 | 0.423 | 0.376 |
| Plastic/Rubber | 20 / 285 | 6 / 105 | 6 / 81 | 0.418 | 0.568 |
| Small Items | 1 / 15 | 1 / 15 | 1 / 12 | 0.000 | 0.000 |
| Textiles/Leather | 6 / 96 | 2 / 24 | 2 / 27 | 0.286 | 0.222 |
| Wood/Bamboo/Cork | 5 / 78 | 1 / 15 | 1 / 12 | 0.054 | 0.167 |
| Total | **73 / 1,134** | **24 / 351** | **24 / 332** | | |

The copy audit found eight exact sequence links and three near-copy links,
all within individual catalogs. There are zero audited copy components crossing
the frozen splits, and catalog-only and duplicate-aware assignments are
identical. The 18.22 percentage point drop compares different test cohorts
under the same modeling pipeline. It measures the operational difference
between protocols and cannot isolate the effect of overlap from cohort composition.

Crafts catalog `0701710` and Small Items catalog `0710510` had zero correct
sequences. Forty Paper/Cardboard contacts were confused with Plastic/Rubber, and
ten of twelve Small Items contacts were assigned to Paper/Cardboard. The
results JSON includes the full confusion matrix, per-catalog accuracy, macro-F1
and balanced accuracy intervals. The selected model's catalog-equal accuracy was
33.83%.

## E2 · Depth and force

Validation macro-F1 selected the original frame-mean pipeline. The other
strategies are frozen ablations. Test results did not change the selected model.

| Image representation | Validation macro-F1 | Test accuracy | Test macro-F1 |
|---|---:|---:|---:|
| Frame classifier, mean probabilities | 0.2470 | 33.43% | 0.2003 |
| Deepest frame | 0.2369 | 35.84% | 0.2649 |
| Five deepest frames, feature mean | 0.2285 | 35.24% | 0.2343 |
| Five evenly spaced frames, feature mean | 0.2439 | 35.24% | 0.2454 |
| Temporal feature mean and standard deviation | 0.2459 | 39.76% | 0.2670 |
| End-to-start and mean absolute adjacent differences | 0.2181 | 33.43% | 0.2190 |

Mean/std exceeded the matched baseline by 6.33 percentage points on this test
draw (paired catalog-cluster interval 1.22–11.62 points). This is one of several
fixed comparisons. It merits an independent specimen draw before any
model promotion. Signed endpoint and absolute adjacent differences alone did not
raise test accuracy.

Of 1,817 labeled contacts, 1,659 had unique raw force matches at every image
height. Exclusions were 83 repeated image heights, 68 ambiguous log heights, and
7 contacts with too few heights. On 307 matched test contacts, force-depth alone
achieved 15.31% accuracy versus 38.44% for deepest-image features trained and
tested on the same matched cohort. This tests the chosen summary features and
alignment subset. It does not estimate whether image-plus-force fusion helps.

## E3 and E5 · Calibration, error ranking and image quality

| Test metric | Raw | Temperature scaled |
|---|---:|---:|
| Negative log-likelihood | 2.928 | 1.777 |
| Multiclass summed Brier | 0.890 | 0.802 |
| Expected calibration error, 10 equal-width bins | 0.251 | 0.117 |
| Top-1 accuracy | 33.43% | 33.43% |

Temperature was approximately 4.97. The frozen confidence cutoff accepted
302 of 332 test contacts (90.96% coverage) with **66.89% selective risk**.
Ungated risk was 66.57%. Lower ECE and NLL did not translate to reliable
error rejection. The raw uncertainty baselines ranked errors as follows.

| Score | AUROC | AUPRC | AURC | Risk at 50% | Risk at 75% | Risk at ≥90% |
|---|---:|---:|---:|---:|---:|---:|
| Maximum probability | 0.509 | 0.674 | 0.663 | 66.27% | 65.86% | 67.22% |
| Top-two margin | 0.518 | 0.683 | 0.661 | 66.27% | 65.86% | 65.89% |
| Predictive entropy | 0.496 | 0.655 | 0.668 | 66.27% | 67.07% | 67.89% |

Clean error prevalence was 66.57%. The validation-trained quality-only score
had AUROC 0.545 and AURC 0.626. Combining confidence and quality gave AUROC
0.533 and AURC 0.627. The extreme image screen flagged zero clean test
contacts. Some continuous image statistics ranked errors slightly better on
this split, with weak discrimination overall. These results offer no evidence
of validated real sensor-failure detection. [Reliability and risk curves](../reports/finalist/reliability_and_risk.png)

## E4 · Recorded paired contacts and cost

Historical replay was independently recomputed from its frozen per-episode
rows. Accuracy was 45/101 for one contact and 57/101 for always two, with
13 rescues and one harm. The historical validation experiment remained
`NO_CANDIDATE`. There were 97 episodes, including two Small Items. None had a
first-contact quality failure. The 25%, 50% and 75% trigger schedules obtained
88.66%, 83.51% and 81.44% accepted coverage against a 90% floor. The latter two
also exceeded 1.50 mean contacts. The frozen terminal cutoff and ceil-based
request schedules explain why those candidates were unavailable.

The new replay matched 159 validation and 147 held-out test episodes. It used
294 of the 332 test contacts. The pairs span the same catalog and sensor at
different positions. Contact ordering is deterministic and label- and
score-blind. The test cohort is imbalanced, with 54 Paper/Cardboard episodes
and six episodes each for Crafts, Small Items and Wood/Bamboo/Cork.

| Held-out policy | N | One-contact accuracy | After routing | Mean contacts | Rescue / harm / neutral / unresolved |
|---|---:|---:|---:|---:|---:|
| Always accept | 147 | 34.69% | 34.69% | 1.000 | Zero requests |
| Always reacquire | 147 | 34.69% | 35.37% | 2.000 | 7 / 6 / 45 / 89 |
| Validation utility screen | 147 | 34.69% | 34.69% | 1.000 | Zero requests at every cap |

Rescue means wrong→correct after fusion, harm correct→wrong, neutral
correct→correct, and unresolved wrong→wrong. At full request coverage
the rates were 4.76%, 4.08%, 30.61% and 60.54%, respectively.
The paired net accuracy change was +0.68 points (cluster 95% interval
−3.40 to +4.86). At 0.05 cost it was −4.32 utility points (cluster 95% interval
−8.40 to −0.14). The first contact and each fusion policy classify all episodes
in this controlled routing comparison. The dashboard separately shows the
operating abstention decision.

| Policy | 25% cap · requests / utility pp | 50% cap · requests / utility pp | 75% cap · requests / utility pp |
|---|---:|---:|---:|
| Confidence | 22 / +0.61 | 68 / −0.27 | 110 / −3.74 |
| Margin | 36 / +0.82 | 68 / −1.63 | 110 / −3.06 |
| Entropy | 27 / +1.12 | 63 / −0.78 | 110 / −2.38 |
| Quality only | 36 / −1.90 | 73 / −3.84 | 102 / −5.51 |
| Confidence + quality | 36 / −3.27 | 73 / −2.48 | 105 / −2.89 |
| Utility | 0 / 0.00 | 0 / 0.00 | 0 / 0.00 |
| Seeded random | 36 / −1.90 | 73 / −4.52 | 110 / −4.42 |

Utility is the change in top-1 correctness minus 0.05 times the additional
contact count, averaged across eligible episodes. The confidence, margin and
entropy comparators have positive point estimates at the smallest cap, each
with a cluster interval spanning zero. Random fills the cap and achieved
request counts differ from several threshold policies. Differences from random
are descriptive and do not establish matched-cost superiority.

The middle-confidence validation bin had four rescues and zero harms in 53
episodes, from 22 independent catalogs. Its shrunk estimate was +6.35 points
per request. Its lower bound was only +1.85 points, below the 5-point cost.
The high-confidence bin had six rescues and nine harms. Every validation bin
failed the utility screen, so all three caps reported `NO_CANDIDATE`. The
historic and new negative results arose under different decision contracts.
The decision CSVs and metrics include costs 0, 0.05, 0.10 and 0.20 and the
number of unresolved cases whose prediction still changed.

## Execution and limits

All experiments ran on CPU. The verified feature pass took approximately
268 seconds and stored a 29.7 MB descriptor cache. The final runs took
65.43 and 65.54 seconds. The two runs share only the
verified deterministic feature cache and use separate fitted model outputs.
The source fingerprints, dependency versions, model configuration, prediction
artifacts and grouped intervals are retained alongside the results. Both runs
passed 61 artifact checks and produced identical saved predictions, model
binary, selection lock and metrics apart from timing. The test suite passed
76 tests. The local inference record matches the batch prediction for the same
contact. [Reproduction checks](../reports/finalist/verification.json)

The first run exposed up to 1.42e−7 row-sum drift in exported float32
probabilities and failed the artifact verifier. That run is retained locally
under `data/rct/finalist_float32_draft`. The final reruns use normalized float64
probabilities and the same frozen data, model and selection protocol. No
threshold or model search followed inspection of the test results.
Cross-sensor holdout, pretrained embeddings, conformal coverage, and
physical intervention trials were outside the completed study.
