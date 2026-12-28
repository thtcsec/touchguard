# TouchGuard competitive sprint

The original [finalist results](finalist_results.md) and every file in
`reports/finalist` remain frozen. This sprint uses the same manifest and a
separate validation lock. The existing test has been inspected, so the
new model comparisons are exploratory even though selection happens on
validation. Code and artifacts live on `codex/touchguard-competitive-sprint`.

## Why recognition falls below the majority accuracy

**The largest evidence-backed risk is generalization across catalog items.**
There are 73 training catalogs and 24 test catalogs. Training contributes
one Small Items catalog and two Crafts catalogs. The held-out catalogs for
both classes have zero correct predictions. Paper/Cardboard has 125 of the
332 test contacts, so always predicting that class gives 37.65% accuracy.
The class-balanced classifier predicts minority categories and achieves
macro-F1 0.200 versus 0.078 for majority, while losing 14 net correct
predictions overall. The paired accuracy gap is −4.22 percentage points,
with a 95% catalog-cluster interval of −13.46 to +4.30. Class imbalance
and catalog sparsity help explain the result. These observations cannot
identify a single causal mechanism.

| Check | What the frozen predictions show | Interpretation |
|---|---|---|
| Catalog and specimen proxy | Four catalogs were completely missed, including two Paper/Cardboard and one each from Crafts and Small Items. | Between-item variation matters even within a heavily represented label. Catalog identity is the available specimen proxy. |
| Confusions | 40 Paper/Cardboard → Plastic/Rubber, 18 Paper/Cardboard → Metal, 15 Metal → Plastic/Rubber. | Coarse labels and visual tactile response can overlap. An independent labeling study would be needed to attribute errors to ambiguity. |
| Sensor | Accuracy 32.73%, 35.14%, 32.43% over 110, 111, 111 contacts for sensors 1–3. | No sensor has a dramatic marginal drop. This is a seen-sensor slice and cannot identify sensor-specific effects. |
| Contact position | Positions 1–4 each have 72 contacts with 31.94–34.72% accuracy. Position 5 has 41 at 36.59%. Position 6 has three, all wrong. | Little evidence of a consistent position effect at well-sampled locations. |
| Sequence depth | All 332 spans fall between 1.0 and 1.6 mm. Of 322 sixteen-frame contacts, 33.85% were correct. The ten seventeen-frame contacts were 20% correct. | The narrow range and small long-sequence sample prevent a depth-coverage explanation. |
| Confidence | 14 of 22 predictions with raw confidence above 90% were wrong. | Overconfidence is a practical routing problem. |
| Data quality | The frozen severe-image check flagged zero clean test contacts. The archive includes image/rest geometry discrepancies found by the pretrained adapter. | Severe corruption offers little explanatory evidence. Format and registration inconsistencies warrant an audit. |

The [contact-level diagnostic CSV](../reports/sprint-cpu/diagnostic_contacts.csv)
retains each catalog, category, sensor, position, frame count, span and
prediction. The frozen split gap is compatible with domain shift between
catalog items and weak representations. It is not an isolated estimate of
the effect of either factor.

## New recognition experiments

| Rank by validation macro-F1 | Model | Validation macro-F1 | Test accuracy | Test macro-F1 |
|---:|---|---:|---:|---:|
| 1 | Frame-mean control | .2470 | 33.43% | .2003 |
| 2 | Balanced temporal moments | .2459 | 39.76% | .2670 |
| 3 | Balanced rest texture | .2335 | 35.54% | .3141 |
| 4 | Catalog-balanced rest texture | .2290 | 36.14% | .3150 |
| 5 | Unweighted temporal moments | .2261 | 40.36% | .2409 |
| 6 | Regularized catalog-balanced temporal moments | .2244 | 34.64% | .2687 |
| 7 | Unweighted rest texture | .2034 | 41.57% | .3058 |
| 8 | Balanced rest texture with fixed RBF kernel map | .1468 | 28.31% | .2631 |

The locked CPU choice stays frame mean. The unweighted rest texture ablation's
paired gain over majority was +3.92 points with 95% interval −10.00 to
+19.54 points. Its high test rank does not justify promotion. Catalog weighting
and regularization were combined in one moments setting. The experiment
therefore cannot ascribe that comparison to either change alone. Rest texture
uses actual same-catalog/sensor rest images, depth progression, RGB
deformation and pooled local gradients. This is a physically motivated fixed
transformation. No synthetic augmentation or expanded hyperparameter search
was run.

The separately locked Sparsh linear probe was the strongest representation
candidate by both observed validation macro-F1 (.264) and held-out point
accuracy (**42.47%**). Its paired accuracy gain versus majority was
**+4.82 points**, with 95% cluster interval **−8.57 to +18.40**. The frozen
comparison supports prioritizing a fresh specimen evaluation. It leaves the
accuracy advantage unconfirmed. [Pretrained feasibility and probe](sprint_pretrained.md)

## Reacquisition and abstention

The replay contains 159 validation and 147 held-out pairs and keeps the same
0.05 cost per additional contact. The one-contact baseline is 34.69% accurate.
Unconditional second-contact fusion has 7 rescues, 6 harms, 45 correct
unchanged outcomes and 89 wrong unresolved outcomes, for 35.37% accuracy
and −4.32 utility points. Some unresolved outcomes change the predicted
label while remaining wrong. The decision ledger records those cases.

The three additional screens use confidence, margin and calibrated error as
context for expected error reduction. The best-supported confidence bin
estimated +6.35 points per second contact from 4 rescues and 0 harms over
53 validation pairs. Its lower bound was only +1.92 points, below the
5-point contact cost. Margin and calibrated-error bins also failed the
support requirement. Every cap freezes `NO_CANDIDATE`. Small-cap entropy,
margin and confidence comparator point estimates can be positive, but
their utility intervals span zero. A context policy's zero cost and zero
gain are the result of making zero requests.

The separate abstention scenario charges 0.60 error-equivalent units.
It accepts **17/332 (5.12%)** and makes 9 errors among those 17
(**52.94% selective risk**). Its mean loss is .5964, slightly below the .6000
loss of abstaining on every contact. The scenario illustrates how to turn
costs into a transparent decision and offers no evidence of reliable
selective deployment.

## Reproducibility

Two CPU executions used separate fitted outputs. Their selected model
binaries, decisions, predictions and metrics agree, apart from timing.
The original finalist verifier still passes. The sprint verifier checks
the original manifest fingerprints, per-row labels, classification metrics,
validation winner and both routing ledgers. The first sprint verification
attempt found a pandas dtype mismatch in the equality check. A value and
index comparison fixed the verifier while preserving the experiment
outputs. [Artifact verification](../reports/sprint-cpu/verification.json)

See [sprint protocol](sprint_protocol.md), [pretrained feasibility](sprint_pretrained.md),
[defense and local launch](sprint_defense.md), and
[competitive positioning](archive/planning/sprint_competitors.md). The
[defense figure](../reports/sprint-cpu/sprint_evidence.png) shows the paired
accuracy and utility intervals.
