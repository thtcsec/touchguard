# TouchGuard Studio 2.1.0 · release audit

## Downloadable CPU runtime

The [Studio ZIP](https://github.com/thtcsec/touchguard/releases/download/v2.1.0/TouchGuard-Studio-v2.1.0.zip) contains the full model pack. A Git checkout without the pack runs the original 24px baseline. See [model notices](../MODEL-NOTICES.md) and the [guide](../STUDIO.md).

The release test used a fresh Python 3.11 environment with ONNX Runtime and no PyTorch. It read all 5,790 original frames across 362 test contacts. Each new model receives the same four sampled frames as the offline experiment. The baseline processes the full contact. [CPU metrics](../reports/v2.1/cpu.json) include the changes from batched scoring. Different backends can change close decisions.

| Model | Correct | Macro F1 | Correct / accepted | Coverage |
|---|---:|---:|---:|---:|
| CPU baseline | 187/362 | 47.25% | 172/321 | 88.67% |
| Sparsh · hard examples | 223/362 | 55.48% | 157/254 | 70.17% |
| CNN ensemble | 240/362 | 60.04% | 185/248 | 68.51% |
| Four-model ensemble | 242/362 | 55.96% | 192/248 | 68.51% |

All 117 test material IDs were represented in training. The separate grouped experiment below evaluates new IDs for a subset of classifiers. Each task has seven known labels.

The four-model CPU ensemble got 55 more contacts right than the v2.0 CPU baseline (+15.19 percentage points). Among its 248 accepted predictions, 56 were wrong. The default remains the validation-selected hard-example classifier. Its labels matched the original GPU batch on 362/362 contacts, with one threshold decision differing. The four-model ensemble changed one label and three acceptance decisions. The plain Sparsh RBF head changed five labels. On all five, the PyTorch CPU reference agreed with ONNX CPU, with embedding cosine similarity above 0.99999. Small numerical changes can flip pairwise SVM votes. The software makes no claim of identical scores across devices.

The earlier paired policy and bootstrap results below use the original research runtime. They should not be attributed to the converted models.

## Original CUDA evaluation

| One-at-a-time CUDA scoring | Correct / 362 | Macro F1 | Correct / accepted |
|---|---:|---:|---:|
| Original CPU reference | 187 | 47.25% | 172 / 321 |
| Sparsh hard examples | 223 | 55.48% | 158 / 255 |
| Two CNNs | 241 | 60.16% | 185 / 248 |
| Four-model ensemble | 241 | 55.84% | 193 / 251 |

First contact uses multiple frames of a single press. The four-model average combines Sparsh RBF, texture/colour/deformation RBF, ResNet18 and EfficientNet-B0. It gained 54 correct results (+14.92 percentage points, paired 95% bootstrap interval +5.56 to +23.74 across 117 material IDs, 10,000 draws). This interval is descriptive for this previously inspected split. The ensemble accepted 69.34% and got 76.89% of those right. Neither the 70% overall nor 80% accepted target was met. The only configuration exceeding 60% macro F1 in the table also missed the coverage target.

Sparsh with hard-example weighting was selected on validation accuracy plus macro F1. It remains the local default. The four-model ensemble had the highest validation accuracy (253/363). Selection and the 30th percentile score thresholds were saved before this run's test scoring. Historical test results were already known. The selection rule was not independently preregistered. Scores are heuristic, including transformed SVM votes. No reliability guarantee follows from a threshold.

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

The raw-image rerun matched all four sampled pixel arrays per contact. Nine new configurations were recomputed on all 362 contacts. One EfficientNet label and one two-CNN label changed relative to batched inference. EfficientNet also changed one acceptance. The default and four-model ensemble matched all labels and gates. The CPU diagnostic checked all 11 choices on one contact. The two attention modes have batch metrics only. The browser workflow exercised model switching, single and multi-frame input, nearest location, guarded fusion, planning, responsive layout and registry. Separate checks verified HTML/JSON export. The clean checkout passed 169 tests and skipped eight that require local assets.

## Build and validate the CPU bundle

For conversion use the pinned Sparsh checkout and checkpoint, torch 2.5.1, torchvision 0.20.1 and onnx 1.17.0. The original build used the CUDA 12.1 torch distribution. Start with a new directory for CPU_PACK. Sparsh is exported with fixed input geometry and mean patch pooling. The two fine-tuned classifiers each take a batch of four frames. The release runtime checks the recorded bundle digest and file checksums before inference.

    python -m touchguard.pack21 PACK SOURCE CPU_PACK

In a separate Python 3.11 environment install requirements-release.txt. Set PYTHONPATH to src, TG_MODELS to CPU_PACK, TG_DEVICE to cpu and leave TG_SPARSH unset. Use the same original cache and raw RCT data as above.

    python -m touchguard.verify21 ROOT CACHE
    python tools/build_studio.py CPU_PACK TouchGuard-Studio-v2.1.0.zip

Verify the regenerated digest against the pinned release before packaging. Different training runs or exporters can produce different bytes. The build tool reads committed files from HEAD. It rejects a pack that does not match the runtime. New training runs require independent evaluation and a new digest.
