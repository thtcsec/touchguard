# TouchGuard final defense

**触觉材料识别与复采决策 · Team 71**

Fourth Tsinghua University–Goertek Innovation Proposal Competition · December 19, 2026

Eight-minute presentation followed by four minutes of questions.

## Contribution

TouchGuard couples tactile material classification with an auditable decision about
whether another contact earns its cost. The study keeps RCT catalog IDs and
duplicate-connected contacts together, validates each decision rule on held-out
development catalogs, and measures both rescues and harms on matched recorded
contacts. The decision can remain unsupported when the evidence is weak.
RCT introduced the benchmark and studied contact-sequence, material and sensor
generalization. [RCT paper](https://arxiv.org/abs/2606.31694)

## Architecture

```mermaid
flowchart LR
    A["Verified RCT contact images and catalog labels"] --> B["Catalog and copy groups"]
    B --> T["Train · fit scaling and classifier"]
    B --> V["Validation · select representation, calibrate, freeze routing"]
    B --> E["Test · score once with frozen settings"]
    T --> V --> E
    I["Local contact sequence"] --> X["Depth-ordered tactile image features"]
    X --> P["Category probabilities, confidence, margin, entropy"]
    X --> Q["Frame-quality diagnostics"]
    P --> U["Expected gain from validation and cost per contact"]
    Q --> D["ACCEPT / REACQUIRE / ABSTAIN"]
    U --> D
    D --> L["Decision reason and input/model fingerprints"]
    E --> R["Offline paired replay · count rescues, harms and costs"]
```

## Results

### Three findings to put on slides

1. **Holding out catalog IDs changed the recognition result.** The same
   classifier scored 51.66% on the historical sequence split and 33.43% on
   332 held-out contacts from 24 catalogs. The 95% catalog-cluster interval was
   25.60–41.99%. The held-out majority baseline was 37.65% accurate. The
   classifier's macro-F1 was 0.200 versus 0.078 for majority.
2. **Calibration improved the probabilities.** Temperature scaling reduced
   NLL from 2.928 to 1.777 and ECE from 0.251 to 0.117, with the same
   predicted classes. Raw uncertainty scores had error AUROC 0.496–0.518.
3. **A second contact could rescue or harm.** Across 147 held-out recorded
   pairs, always-two produced seven rescues and six harms. Accuracy moved from
   34.69% to 35.37%. The validation utility screen returned `NO_CANDIDATE`
   at every contact cap tested.

### Three limitations to state

1. RCT catalog IDs proxy physical specimens. Crafts, Small Items and
   Wood/Bamboo/Cork each had one held-out catalog, leaving uncertainty
   about recurrence across physical specimens.
2. The chosen classifier performed below the test majority baseline in
   overall accuracy. The confidence operating point had 66.89% selective risk
   and the clean quality indicators were weak.
3. Replay uses existing contacts under a batch quota and a scenario cost.
   The study lacks prospective interventions, measured physical contact costs
   and evidence from unseen sensors.

### Claims matrix

| Claim | Evidence | Experiment | Limitation | Status |
|---|---|---|---|---|
| Historical classification and split overlap are reproducible | 187/362 correct, all 121 labeled catalog IDs span splits | Historical audit and refit | One refit prediction differs | Verified |
| The frozen catalog split has zero catalog and audited copy overlap | Split manifests, exact and near-copy edges | E1, seeds 42 and 31415 | Undetected transformations and specimen aliases remain possible | Verified |
| Selected model recognizes unseen RCT catalog samples with 33.43% accuracy on this draw | 111/332, clustered 95% interval 25.60–41.99% | E1 | Below majority accuracy, rare classes poorly measured | Supported with caveats |
| Temporal mean/std may help | +6.33 points on fixed test ablation | E2 | Selected by neither validation nor independent confirmation, multiple ablations | Preliminary |
| Temperature improved reported calibration metrics | Test NLL, Brier and ECE improved, argmax preserved | E3 | Error ranking remained near chance | Supported with caveats |
| The validation utility rule found no eligible threshold | Score-bin counts and lower bounds in selection lock | E4 | Applies to this policy, replay and cost scenario | Verified |
| Selective reacquisition reliably improves accuracy or net utility | Small-cap positive point estimates have intervals spanning zero | E4 | No supported gain in the frozen utility policy | Not demonstrated |
| Contact quality supports reliable rejection | Weak clean-test discrimination, zero extreme flags | E5 | No measured intervention or real-fault cohort | Not demonstrated |
| Cross-sensor or physical intervention generalization | Prospective experiment needed | E6 and follow-up | Requires independent specimen IDs and sensor/robot trials | Future work |

Full tables, per-class failures and artifact links are in the
[experimental results](finalist_results.md).

## Eight-minute presentation

| Time | What to show |
|---|---|
| 0:00–0:45 | One tactile press and the decision to spend one more contact. |
| 0:45–1:45 | RCT provenance, one catalog per split, and the old versus new evaluation question. |
| 1:45–3:05 | Same baseline on each split, uncertainty interval, and the depth ablations. |
| 3:05–4:05 | Reliability plot and one operating point. Explain what a raw confidence score represents. |
| 4:05–5:40 | Paired replay with one rescue and one harm. Show contact cost and the validation utility screen. |
| 5:40–6:40 | Demonstrate the saved replay and a real local contact inference. |
| 6:40–7:30 | Contact-budget comparison and limits of the evidence. |
| 7:30–8:00 | Contribution and the physical experiment needed to validate the decision rule. |

## Demonstration

1. Open the generated replay page offline. Highlight the held-out cohort size,
   one-contact baseline, always-two baseline, and utility-screen status.
2. Select a rescue example and a harm example. Read the first-contact confidence and
   estimated gain before revealing the recorded second contact. The dropdown examples
   are selected by transition for illustration.
3. Run the local inference command on one RCT contact. Show the input and model
   fingerprints, quality flags, raw and scaled confidence, and decision reason.
4. Keep a copy of the generated HTML and inference record beside the slides. The
   local inference command needs the extracted frames and serialized finalist model.

Open the [offline replay](../reports/finalist/replay.html) without starting a server.
After the setup in the README, repeat the live test from the repository root.

```powershell
.\.venv\Scripts\python -m touchguard.finalist_demo infer --input data/rct/rct_dataset --sequence-id 0701460__p2__s1 --out reports/live-defense-inference.json
```

This example is a held-out Metal contact for which the system predicted
Paper/Cardboard and returned `ACCEPT`. The recorded second contact rescues it
under unconditional fusion. The example exposes a false acceptance and the
limits of using confidence to decide when to request.

## Likely questions

**How do you know the split generalizes across different physical specimens?**

All recorded contacts sharing a catalog ID are held together. Exact file and decoded
copies and closely aligned near-copy trajectories generate additional group links.
RCT gives us catalog identifiers for its reference samples. The available metadata
cannot distinguish independent physical units with an identical catalog identity.

**Why show the historical sequence split at all?**

It reproduces the original result and shows an easier evaluation under a different
sampling rule. The same classifier, image representation and fitting pipeline give
a method-matched comparison. The two test cohorts differ, so the gap is descriptive.

**Why does accuracy fall below the majority baseline?**

The training objective weights classes equally and the test cohort is
imbalanced. Defaulting to Paper/Cardboard alone scores 37.65% accuracy.
The selected classifier gets several classes right and has higher macro-F1 and
balanced accuracy, while recall is zero for Crafts and Small Items on this draw.
The results support a generalization audit and leave recognition quality as an
open engineering problem.

**How did you choose thresholds without optimizing the test?**

The frozen manifest lists training, validation and final test contacts. The
classifier and scaler fit training rows. Model choice, temperature, acceptance cutoff
and routing parameters use validation only. The test separates all catalog IDs
from both. The selection lock fingerprints the frozen model before test predictions.

**Why choose temperature scaling for probability calibration?**

A single parameter has low fitting complexity. It rescales log probabilities and
preserves category ranking. NLL and Brier measure probability quality, and the
reliability diagram shows bin-level deviations. The same validation catalogs
support both selection and calibration because rare classes have few examples.

**Why can a low-confidence contact have low value for reacquisition?**

The value depends on wrong-to-correct rescues minus correct-to-wrong harms and
the cost of requesting another contact. A second view can repeat the first mistake
or introduce a stronger wrong signal. The new policy estimates gain using
first-contact scores and evaluates the recorded consequences after freezing.

**What does a contact cost of 0.05 mean?**

It is a scenario parameter in accuracy-equivalent units per additional press.
A policy needs more than five net corrected decisions per 100 additional
presses to be worthwhile under that assumption. The artifact also evaluates
costs of 0, 0.10 and 0.20 per contact.

**What would count as real-world evidence?**

A prospectively held-out set of documented physical specimens, balanced enough
to estimate rare-class behavior, and recorded intervention trials measuring new
contacts, actual acquisition costs, rescue and harm. Pairing existing RCT
positions keeps the replay checkable and cannot establish those intervention outcomes.

**Where is the novelty relative to the RCT paper?**

RCT provides the benchmark and generalization analyses. TouchGuard's contribution
is the reproducible recognition-to-decision workflow and a controlled rescue,
harm and cost comparison for recorded tactile contacts under a frozen budget.
