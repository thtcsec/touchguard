# When is a second touch worth its cost?

TouchGuard classifies materials from recorded tactile images and measures which mistakes a second contact fixes or creates.

## Experiment 04 | Local design before observing temporal results

Target new catalogs of known categories, not open-set recognition. Use experiments 02 and 03 splits, checks and fixed RBF head. Extract separate mid and deep Sparsh paired-frame embeddings per contact using the frozen pipeline. Verify their arithmetic mean against the previous cache. Primary representation is the concatenation of mean and signed deep-minus-mid change. Controls use mid or deep alone. Contrast to mean RBF and report logistic reference. No parameter search. Repeat the five training folds, evaluate historical validation once and report paired catalog bootstrap differences. Require improved pooled training macro F1 and positive stratified lower limits for validation accuracy and macro F1 versus mean RBF. Keep all failures.

On the fixed 159 validation pairs, compare first prediction and equal mean of two RBF decision score vectors per pair, fee 0.05, no gate tuning. Report fixes, harms and paired catalog uncertainty. Scores are not calibrated probabilities. Report gain by low/high similarity to training catalogs using cosine of mean embedding to closest training catalog prototype. Fix boundary at median nearest-other-catalog similarity in train, exclude own catalog. No use of contact two for routing. This is a diagnostic, not a policy claim. No test evaluation.

## Experiment 05 | Touch-Ex cross-dataset stress test

Protocol recorded after checking metadata, before external prediction. Use frozen RCT-only mean RBF (primary), temporal RBF and logistic as diagnostics. All seven outputs remain available. No fine-tuning, thresholding, prompt or remapping after scoring. Report the two native test splits separately and combined, validation separately. One decision per interaction. Map metal to Metal, plastic, pet plastic, tpu and rubber to Plastic_Rubber, cotton to Textiles_Leather. Exclude ceramic, nylon bristles and the paper-wrapped tin can body. Keep the official no-contact baseline. Take frames at zero-based positions 60 and 119 paired with positions 55 and 114. These are ordinal proxies under sliding or rotation, not press depths. Report object-equal accuracy, contact accuracy, support, predictions outside mapped classes and always-plastic reference. Never pool these scores with RCT. No paired repeat claim here.

Source [Touch-Ex by Gemma McLean, supervised by Daniel Hao](https://huggingface.co/datasets/gemixin/touch-ex/tree/889c8ada115dacb0d5019151ab257ecd757171fb), University of Leicester, CC BY 4.0. Local transformations include temporal sampling, baseline subtraction, embedding and coarse taxonomy mapping. Only evaluation files used. This is a limited object-level transfer pilot. Physical identities across repositories and complete foundation-model pretraining membership cannot be verified.

## Full reproduction

First run [experiment 03](v2-first-contact.md#reproduction). Set `TG_RCT_OWNER` to that same data workspace. Use the local Python 3.11 project and pinned GPU dependencies, original archive, frozen cache and experiment 03 ledger. Run from the V2 checkout. Parquet support requires PyArrow 19.0.1 installed in the local output dependency folder. The Touch-Ex downloader checks each file against the pinned hashes. Keep new outputs separate from the [published ledgers](../reports/v2-alpha1).

```powershell
$owner = $env:TG_RCT_OWNER
$py = "$owner/.venv/Scripts/python.exe"
$out = "$owner/reports/v2-unseen"
$env:PYTHONPATH = "src;$owner/data/rct/touchguard-sprint-torch;$owner/data/rct/sprint-sparsh-deps;$out/deps"
& $py -m touchguard.contact_windows $owner "$out/windows.npz"
& $py -m touchguard.touch_ex $owner $out
& $py -m touchguard.unseen $owner $out
& $py -m touchguard.unseen_audit $out
& $py -m touchguard.unseen_plot $out
```

### Dataset screening

- [Touch-Ex](https://huggingface.co/datasets/gemixin/touch-ex) provides a DIGIT no-contact reference and region material labels. Only its non-training splits are used. Its split names refer to the native training objects. They do not denote familiarity for a model trained only on RCT.
- [Touch and Go](https://touch-and-go.github.io/) and ObjectFolder-Real are listed by the [Sparsh authors](https://github.com/facebookresearch/sparsh#pretraining-datasets) as encoder pretraining sources. They cannot establish complete encoder-level independence.
- The earlier local Touch3D review found unresolved reference provenance and contact phase. [VidTouch](https://huggingface.co/datasets/AQUILA-espresso/VidTouch) offers a fabric-only diagnostic. Its weave task cannot stand in for seven-category material recognition.

All RCT and Touch-Ex representations here use frozen two-frame windows. The temporal arm preserves their order via a signed difference. No encoder fine-tuning is involved. Position in a sequence reflects archive ordering or the order of retained frames, without a calibrated time or force alignment between datasets.

## Findings and decision

The averaged embeddings reproduced the frozen cache exactly on 1,485 RCT train and validation contacts. The first run differed by up to 0.00002235 on the last training contact. Matching the original final singleton GPU batch resolved it without changing tolerances. Reference RBF and logistic validation decisions matched experiment 03. The frozen RCT test split was excluded from inference.

| Representation | Train CV macro F1 (6 classes) | Validation correct / 351 | Validation macro F1 (7 classes) |
|---|---:|---:|---:|
| RBF mean | 32.26 | 142 | 28.06 |
| RBF mean + signed change | 29.92 | 146 | 23.38 |
| RBF mid | 30.48 | 140 | 24.56 |
| RBF deep | 31.90 | 145 | 29.43 |
| Logistic mean | - | 130 | 26.38 |

Five training folds covered 1,119 contacts. The sole Small Items training catalog remained in fit. On 24 validation catalogs, the primary temporal arm gained 1.14 accuracy points (paired 95% interval -3.06 to +5.46) and lost 4.68 macro F1 points (-7.64 to -1.93). It missed all Crafts and Small Items contacts. Deep alone gained 1.37 macro F1 points (-0.47 to +3.15) as an exploratory control. No promotion. All intervals use 10,000 paired within-class catalog resamples, conditional on the fitted models. A class with one catalog cannot express variation between catalogs.

### Does a repeat help?

Each row uses a different first-contact classifier, scored on the same 159 pairs. One error costs 1 and a repeat costs 0.05. The net benefit is (fixes minus harms) divided by pairs, less the fee. Averaging RBF decision scores is a heuristic. Their magnitudes are not probabilities.

| Arm | First correct | Fixes | Harms | Net points | 95% interval |
|---|---:|---:|---:|---:|---:|
| Mean | 61 | 10 | 7 | -3.11 | -8.33 to +1.79 |
| Temporal | 68 | 9 | 11 | -6.26 | -11.92 to -0.15 |

Mean RBF was correct on 36/78 first contacts near training prototypes and 25/81 farther away (training cutoff 0.92683). Repeating in the farther group fixed five and broke three decisions, a net -2.53 points after cost. Near and far groups can share catalogs. Neither is a new independent sample. The cutoff is a diagnostic only.

### Transfer under changes in contact motion

The inventory contained 162 interactions. Exclusions were 18 ceramic, 12 nylon and six paper-covered tin-body interactions. The 126 retained four-frame samples had distinct decoded tuple hashes. This check does not rule out the same physical item appearing in other repositories. Native test objects contributed 90 interactions across eight objects. Plastic/Rubber accounted for 66/90. The Metal and Textiles/Leather test classes each came from only one object.

| Split | Eligible | Mean RBF | Temporal RBF | Logistic | Always Plastic/Rubber |
|---|---:|---:|---:|---:|---:|
| Validation matched | 36 | 22 | 19 | 16 | 18 |
| Test matched | 48 | 10 | 25 | 4 | 36 |
| Test related | 42 | 14 | 24 | 11 | 30 |
| Combined test | 90 | 24 | 49 | 15 | 66 |
| Combined test, equal-object accuracy | 8 objects | 22.22% | 54.86% | 14.24% | 75.00% |

Mean RBF predicted Metal 70 times on the test interactions. Temporal RBF predicted only Metal and Plastic/Rubber, missing all 12 tea towel interactions. The apparent gain versus mean RBF reversed on native validation. Repeated frames or interactions do not increase the independent object count. Category mix, sensor setup and motion change together, preventing causal attribution. The constant control outperformed every model on combined test accuracy. Treat this as a failure analysis. These external splits are now inspected.

### Next independent experiment

Freeze mean and deep representations before collecting new objects. Balance physical specimens across classes, repeat the same press at independent positions and vary sensor and motion in a crossed design. Record unloaded references per session. Use first-contact macro F1 and net repeat benefit at an independently measured fee, with uncertainty clustered by specimen. This is needed before claiming reliable transfer or selective repeat savings.
