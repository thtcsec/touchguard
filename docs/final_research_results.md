# TouchGuard final research sprint

The original finalist and competitive-sprint evidence remain frozen. This study uses their original catalog split and previously inspected 332-contact test cohort. Validation controlled the model, calibration and policy choices. The new test comparisons are exploratory. [Frozen research protocol](final_research_protocol.md) ·
[Machine-readable results](../reports/final-research/metrics.json)

## Catalog errors and representation geometry

The earlier report's **four complete failures belong to the CPU model**:
`0701710`, `0701890`, `0710200`, and `0710510`. Sparsh correctly recognized
some contacts in the Crafts catalog `0701710` and Paper/Cardboard catalog
`0710200`. The original frozen Sparsh probe had **five** complete failures.
Two overlap the CPU model's failures.

| Sparsh catalog | True class | Contacts | Most common wrong prediction | Mean cosine to nearest true / other catalog |
|---|---|---:|---|---:|
| `0701290` | Metal | 12 | Paper/Cardboard, 6 | .918 / .935 |
| `0701340` | Metal | 15 | Plastic/Rubber, 11 | .900 / .913 |
| `0701890` | Paper/Cardboard | 15 | Metal, 15 | .911 / .924 |
| `0710510` | Small Items | 12 | Paper/Cardboard, 8 | .888 / .939 |
| `0710580` | Textiles/Leather | 12 | Paper/Cardboard, 11 | .894 / .937 |

In all five cases the mean nearest other-class similarity exceeded the mean
nearest true-class similarity. The errors share a cross-class overlap pattern.
The only held-out Small Items catalog is especially difficult, and there is
only one training catalog of that class. Scarcity alone cannot explain the two
Metal failures, since that class has 12 training catalogs. Metal and
Paper/Cardboard can each appear in the other's nearest neighborhood.

Across the test cohort, mean cosine similarity is **.859 within catalog**,
**.803 across catalogs of the same class**, and **.804 across classes**.
The centered effective rank is 32.3 out of 384 on test and 44.2 on training.
The first component accounts for 15.8% of centered variance on test. This is
evidence of a compressed, overlapping representation with catalog cohesion.
Leave-own-catalog-out nearest prototype matches the correct class for 36.16%
of training contacts, 32.76% of validation contacts and 40.06% of test
contacts. Median nearest training catalog distance was .073 for validation
and .067 for test. Nearest-catalog similarity offers little evidence of a
global test distance shift, while recurring nearest-class errors support
local class overlap.

| Held-out class | Nearest training catalog has correct class |
|---|---:|
| Crafts | 1 / 15 |
| Metal | 33 / 60 |
| Paper/Cardboard | 56 / 125 |
| Plastic/Rubber | 31 / 81 |
| Small Items | 0 / 12 |
| Textiles/Leather | 5 / 27 |
| Wood/Bamboo/Cork | 7 / 12 |

The five failed catalogs all have a nominal 1.5 mm recorded span and contacts
at positions 1–4 or 1–5. The observed slices cannot identify a depth or
position cause. The audit uses RCT catalog IDs as proxies for specimens.
[Contact-level errors and nearest catalog IDs](../reports/final-research/catalog_errors.csv) ·
[Catalog overlap and risk curves](../reports/final-research/evidence.png)

## Model ranking and preprocessing

| Validation rank | Controlled probe | Accuracy | Macro-F1 |
|---:|---|---:|---:|
| 1 | Catalog-weighted linear SVM | 36.18% | .2679 |
| 2 | Incumbent catalog-weighted logistic regression | 37.04% | .2638 |
| 3 | Class-weighted logistic regression | 36.75% | .2618 |
| 4 | Weaker logistic regularization | 36.75% | .2613 |
| 5 | Unweighted logistic regression | 39.32% | .2584 |
| 6 | Stronger logistic regularization | 34.47% | .2569 |
| 7 | Seeded class-balanced oversampling | 35.90% | .2495 |
| 8 | Unit-length features instead of standardization | 22.51% | .2039 |

The SVM was the validation-ranked challenger. Its validation accuracy
difference versus the incumbent was **−0.85 pp**, with paired 95% interval
**−4.24 to +2.61 pp**. It failed the promotion rule. The incumbent was
retained before test scoring. On the frozen test, the SVM reached **41.57%**
accuracy and **.322** macro-F1, against the incumbent's **42.47%** and
**.356**. The paired accuracy difference was **−0.90 pp** (95% interval
**−4.22 to +2.40**). Unweighted logistic had a higher validation accuracy
point estimate and lower macro-F1. The validation study did not establish a
promotion case. A multilayer head and encoder fine-tuning were omitted from
the shortlist given 73 independent training catalogs and limited rare-class
coverage.

Re-embedding with the earliest same-shape contact image as background,
then fitting the same head, produced **35.33% validation accuracy** against
**37.04%** with archived rest images. Median cosine between matched embeddings
was **.829**, and argmax agreement was **44.73%**. The paired accuracy gap
was **−1.71 pp** (95% **−9.12 to +4.96**). The preprocessing change affects
features and predictions, with uncertain aggregate performance impact.
It was evaluated on validation only.

For the only incompatible archive rest case, `0701320__p1__s3`, the input
frames were 1080×1920 and the rest image 480×640. The adapter used frame 0
for each sampled frame. This sequence is in **training** and the 384
embedding coordinates matched exactly across two archive-background
extractions and the shallow-reference extraction. The fallback reads only
frame order and geometry, uses an earlier same-contact frame when available,
and does not use labels. The alternate cache contains 1,817 contacts and its
GPU extraction took about 173 seconds. [Fallback trace and repeat checks](../reports/final-research/verification.json)

## Calibration and abstention

| Head | Raw → scaled NLL | Raw → scaled ECE | Raw → scaled max-probability error AUROC |
|---|---:|---:|---:|
| Logistic incumbent | 1.734 → 1.494 | .237 → .078 | .624 → .601 |
| Linear SVM, softmax of scores | 1.625 → 1.636 | .053 → .087 | .660 → .656 |

Validation scaling improved logistic probability calibration on this test.
Its confidence error ranking weakened. The SVM's scaling worsened test NLL
and ECE, even though its temperature was fitted to minimize validation NLL.
For the incumbent, raw margin and entropy reached .622 and .609 AUROC.
The predicted-class prototype gap reached .655 AUROC, while raw catalog
distance was .498. The gap is a descriptive diagnostic on this cohort, and
validation preferred raw maximum probability for the selected risk policy.

| Test result | Coverage | Selective risk | Error-plus-abstention cost |
|---|---:|---:|---:|
| Logistic validation-selected cutoff | 32.83% | 45.87% | .5536 |
| Logistic fixed calibrated-cost cutoff | 21.99% | 35.62% | .5464 |
| SVM validation-selected cutoff | 53.01% | 50.00% | .5470 |
| SVM fixed calibrated-cost cutoff | 19.28% | 29.69% | .5416 |

For the logistic validation-selected cutoff, 109 contacts were accepted.
The 95% interval for its gain versus always abstaining includes zero
(−2.31 to +11.64 points). At the fixed cost cutoff, the SVM's interval
versus always abstaining was +0.74 to +11.32 points on this draw. This is
a scenario-specific exploratory comparison. It does not establish superiority
over the incumbent or a safe operating point.

| True class | Accepted / total, logistic selected | Errors among accepted |
|---|---:|---:|
| Crafts | 0 / 15 | Undefined |
| Metal | 30 / 60 | 2 / 30 |
| Paper/Cardboard | 33 / 125 | 16 / 33 |
| Plastic/Rubber | 30 / 81 | 22 / 30 |
| Small Items | 3 / 12 | 3 / 3 |
| Textiles/Leather | 11 / 27 | 7 / 11 |
| Wood/Bamboo/Cork | 2 / 12 | 0 / 2 |

The reported risk-coverage curves and class-wise counts capture the
tradeoff between aggregate cost and uneven treatment across labels. The
abstention cost is an assumed decision loss.

## Recorded pairs and decision utility

Both heads tested 147 matched pairs. Features for routing were available
at the first contact. The validation screen kept `NO_CANDIDATE` for both
heads at the 25%, 50% and 75% caps.

| Always take another contact | Rescue | Harm | Neutral, stayed correct | Unresolved, stayed wrong | Net utility at 0.05 |
|---|---:|---:|---:|---:|---:|
| Logistic incumbent | 7 | 5 | 57 | 78 | −3.64 pp |
| Linear SVM | 10 | 7 | 55 | 75 | −2.96 pp |

For the incumbent the best-supported margin bin estimated +12.7 points of
gain per request before cost. Its one-sided validation lower bound was
only +2.3 points, below the 5-point contact cost. The two geometric axes
failed the same support threshold. On the test, high margin uncertainty
ranked rescues (.903 AUROC) and harms (.779 AUROC). These are sparse
retrospective outcomes, and predicting a potentially changeable decision
does not establish positive expected benefit. Incumbent catalog distance
and predicted-class gap each had rescue AUROC near .60, with gain
Spearman correlations −.028 and +.043. No geometry-based utility
improvement was established.

The best observed incumbent threshold utilities at the 25% and 50% caps
were +0.92 and +0.14 pp respectively. Both intervals include zero. At
75% the highest point utility among the request comparators was −2.18 pp.
The ledgers and metrics preserve every comparator and costs 0, .05, .10
and .20. The study uses recorded pairs and an assumed cost, and gives no
prospective evidence of physical reacquisition benefit.

## Reproduction

The two CPU study runs produced identical metrics apart from timing, and
matching hashes for probability and decision CSVs, fitted model heads,
and locks. They used the same caches. The audited fallback embedding
also matched across three GPU extractions. The final-research verifier
checked eight validation probes, two held-out probes and 108 reliability
and replay groups. [Verification](../reports/final-research/verification.json)

Use the compatible local environments in the
[sprint setup](sprint_defense.md) and keep all experiments in fresh folders.

```powershell
$env:PYTHONPATH = "src;data/rct/touchguard-sprint-torch;data/rct/sprint-sparsh-deps"
.\.venv\Scripts\python -m touchguard.sprint_sparsh --background shallow --out data/rct/sprint-sparsh/shallow-reproduction.joblib
$env:PYTHONPATH = "src"
.\.venv\Scripts\python -m touchguard.final_research --alternate data/rct/sprint-sparsh/shallow-reproduction.joblib --out reports/final-research-reproduction
.\.venv\Scripts\python -m touchguard.final_research_verify --experiment reports/final-research-reproduction
.\.venv\Scripts\python -m touchguard.final_research_plot --experiment reports/final-research-reproduction --out reports/final-research-reproduction/evidence.png
```

Source and split fingerprints, configurations, geometry diagnostics,
predictions, per-pair ledgers, quality evidence and model hashes are in
`reports/final-research`. Fitted binaries and feature caches remain local.
