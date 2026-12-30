# TouchGuard Studio 2.1.0 RC1 — local audit

Local build only. The original launcher without a model pack still serves the 24px baseline. For this workstation use Start-TouchGuard-2.1.cmd in the local v21 report folder. The private launcher sets TG_MODELS, TG_SPARSH, TG_DEVICE and PYTHONPATH. A clean public checkout alone cannot reproduce the enhanced UI without the optional dependencies, compatible pack and encoder. Keep third-party weights, external feature archives and raw data local pending redistribution review.

## Results for one recorded DIGIT press

| One-at-a-time CUDA scoring | Correct / 362 | Macro F1 | Correct / accepted |
|---|---:|---:|---:|
| Original CPU reference | 187 | 47.25% | 172 / 321 |
| Sparsh hard examples | 223 | 55.48% | 158 / 255 |
| Two CNNs | 241 | 60.16% | 185 / 248 |
| Four-model ensemble | 241 | 55.84% | 193 / 251 |

First contact uses multiple frames of a single press. The four-model average combines Sparsh RBF, texture/colour/deformation RBF, ResNet18 and EfficientNet-B0. It gained 54 correct results (+14.92 percentage points, paired 95% bootstrap interval +5.56 to +23.74 across 117 material IDs, 10,000 draws). This interval is descriptive for this previously inspected split. The ensemble accepted 69.34% and got 76.89% of those right. Neither the 70% overall nor 80% accepted target was met. The only configuration exceeding 60% macro F1 in the table also missed the coverage target.

Sparsh with hard-example weighting was selected on validation accuracy plus macro F1. It remains the local default. The four-model ensemble had the highest validation accuracy (253/363). Report both. Selection and the 30th percentile score thresholds were saved before this run's test scoring. Historical test results were already known. The selection rule was not independently preregistered. Scores are heuristic, including transformed SVM votes. No reliability guarantee follows from a threshold.

All 117 test IDs occurred in training. There was no cross-split MD5 or sequence overlap in the manifest. Five-fold material-grouped evaluation refit the non-CNN heads from scratch, also checking component disjointness. Its best observed accuracy was 922/1,817 (50.74%, 28.09% macro F1) for a different three-head hybrid. The default scored 850/1,817 (46.78%). Only three Small Items IDs and four Crafts IDs exist. This is exploratory cross-validation on familiar data. The fine-tuned CNNs and four-model ensemble have no unseen-material score. No new sensor transfer or hardware claim.

## Integration boundaries

- Alpha 2 supplies the learned metric. Alpha 3–4 location selection is available from optional XY coordinates. It shows the nearest available position without claiming that position helps. The learned spatial comparison, supervised contrastive control and transfer experiments remain offline.
- Alpha 5 signed correction value and veto use new per-model heads. Validation contacts were paired cyclically within material ID and sensor across components. Alternating sorted eligible material IDs separate the policy fit from its calibration pilot. Alpha 6 ranking and Alpha 7 isotonic calibration, 300 pilot cluster resamples, group-aware cutoff and request limits run on these new scores. Pilot clusters use material ID, not GelSight product families. These policy partitions can overlap classifier training by ID. The earlier GelSight and TacQuad cross-sensor experiments remain offline. Never apply their calibration to raw DIGIT scores.
- The History tab ranks retained first contacts for the selected engine. Manual uploads ignore the planning budget. Guarded fusion restricts changes per session by initial candidate, with one each for Metal and Plastic/Rubber and zero for others. History deletion resets limits. The final pair answer can be withheld. Each standalone result stays intact. No hardware actuation.
- In 219 directed same-sensor test pairs (contacts can recur), unrestricted four-model score averaging fixed 15 and spoiled 8 top labels before thresholding. At fee 0.05 the conservative policy requested zero. The ranked guarded variant requested 32, withheld 26, made no corrections and caused no new errors among the remaining answers. Treat as a diagnostic. No policy was promoted based on this replay.

## Reproduction

Use a fresh empty CACHE for each run. ROOT is the RCT owner directory. SOURCE contains the pinned Sparsh source checkout and weights described in sprint_sparsh.py. Use Python 3.11, the existing research environment, PyTorch 2.5.1+cu121, torchvision 0.20.1+cu121, safetensors and the project's research dependencies. Set PYTHONPATH to src and the optional dependency directories. Run from the checkout.

    python -m touchguard.train21 ROOT CACHE
    python -m touchguard.vision21 CACHE SOURCE
    python -m touchguard.bench21 CACHE
    python -m touchguard.export21 CACHE PACK

Set TG_MODELS to PACK, TG_SPARSH to SOURCE and TG_DEVICE to cuda for the following steps.

    python -m touchguard.verify21 ROOT CACHE
    python -m touchguard.audit21 CACHE
    python studio.py --open

Experiments cover 24/64/128/224 grayscale block statistics, RGB, first-frame subtraction, deformation and texture, multiple RBF heads, two fine-tuned CNNs, last frame vs mean vs confidence-weighted attention, ensembles, class weighting and hard examples. Attention is a fixed weighting rule. The resolution study uses a common 224px intermediate image. Neural inputs sample four evenly spaced frames. The Sparsh adapter uses the first as background and two paired windows. Single-frame input requires a CNN, hand descriptors or the baseline. Sequence thresholds have no single-frame validation.

[Batch metrics](../reports/v2.1/metrics.json) · [One-at-a-time scores](../reports/v2.1/live.json) · [Paired checks](../reports/v2.1/paired.json)

The raw-image rerun matched all four sampled pixel arrays per contact. Nine new configurations were recomputed on all 362 contacts. One EfficientNet label and one two-CNN label changed relative to batched inference. EfficientNet also changed one acceptance. The default and four-model ensemble matched all labels and gates. The CPU diagnostic checked all 11 choices on one contact. The two attention modes have batch metrics only. The browser workflow exercised model switching, single and multi-frame input, nearest location, guarded fusion, planning, responsive layout and registry. Separate checks verified HTML/JSON export. The main suite passed 167 tests with eight fixture-dependent tests run separately (6 + 2 passed).
