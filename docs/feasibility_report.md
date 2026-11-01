# TouchGuard feasibility report

Date: 2026-11-01. Deadline context: 15 November 2026.

Working title: TouchGuard — Reliability-Gated Tactile Data for Physical AI.

This is a software feasibility study on public data. There is no robot, no industrial partner, and no deployment validation.

## Status overview

| Item | Status |
|---|---|
| Workspace / CLI / tests | **DONE** |
| RCT public-page + GitHub schema audit | **DONE** (`docs/data_audit.md`) |
| Figshare 9.23 GB `rct_dataset.zip` download | **NOT RUN** (explicit opt-in; > 2 GB) |
| Public GitHub demo material download | **DONE** (`data/demo/material_0701420`) |
| 7-class material **category** experiment | **BLOCKED** (no `material_categories.json`, one material) |
| Fallback contact-position experiment | **DONE** (real demo frames; sequence-disjoint) |
| Confidence vs quality-gate comparison | **DONE** on that fallback task |
| Sensor-held-out evaluation | **DONE** (clean test only; corruptions **NOT RUN** on this protocol) |
| Force as a model feature | **NOT RUN** (omitted; see below) |
| Unseen-material generalization | **NOT CLAIMED** (impossible with a sequence-only split on one material) |

## What actually runs

From `D:\tu_projects\touchguard` with `.venv` and `$env:PYTHONPATH="src"`:

- `python -m touchguard download-demo`
- `python -m touchguard inspect|manifest|split|train|calibrate|evaluate|report`
- `python -m pytest -q` (12 tests passed on 2026-11-01)

CPU-only. Features: 24×24 grayscale pixels + 16-bin histogram. Model: `StandardScaler` + `LogisticRegression`. No PyTorch.

RCT GitHub commit used for the demo tree: `8d2f2de96b08d7c1e4d754e327b974f3e41283b8` (2026-07-03).

Installed versions: Python 3.11.9; numpy 2.4.6; pillow 13.0.0; pandas 3.1.0; scikit-learn 1.9.1; matplotlib 3.11.2; pyyaml 6.0.3 (`reports/versions.json`).

## Tests and real experiments executed

**Tests (synthetic fixtures, labelled synthetic):** 12 passed, including no sequence overlap, corruption isolation, no test-time fitting, and undefined selective risk at zero acceptance.

**Real-data experiment:** public RCT demo material `0701420` (perforated grid panel). 18 contact sequences, 3 DIGIT sensors, 6 positions, 16 WebP contact frames per sequence (288 frames). Depth and `|fz|` attached from the project-page `DATA` object (readout of `force_data/position_P_sensor_S.txt`). Original PNGs and `.txt` force files were not in GitHub.

Force was **not** used as a predictive feature. Archive force-file syntax was never opened.

## Dataset / subset and split counts

Default category task: **BLOCKED**.

Fallback task: 6-way **contact-position** classification. This uses verified directory identifiers. It is **not** unseen-material generalization and is not RCT's primary protocol.

Sequence-disjoint split, seed 42, unit = `(material, position, sensor)`:

| Split | Frames | Sequences | Materials | Sensors | Sequences / position |
|---|---:|---:|---:|---:|---:|
| Train | 96 | 6 | 1 | 3 | 1 |
| Val | 96 | 6 | 1 | 3 | 1 |
| Test | 96 | 6 | 1 | 2 | 1 |

No sequence overlap. No cross-split MD5 duplicates. One training sequence per class is an acknowledged limit, not a hidden detail.

Sensor-held-out protocol (test = sensor 3; train/val = sensors 1–2 only):

| Split | Frames | Sequences | Sensors |
|---|---:|---:|---|
| Train | 96 | 6 | 1, 2 |
| Val | 96 | 6 | 1, 2 |
| Test | 96 | 6 | 3 |

Gates for that protocol were calibrated on val (sensors 1–2), never on the held-out sensor.

## Measured results

Primary unit: **contact sequence**. Chance accuracy for 6 classes is 1/6 ≈ 0.167.

### Sequence-disjoint (reports/eval/eval.json)

Validation: every sequence was misclassified, with max-class probability 0.56–0.98. Targeting ~90% clean val coverage with 6 sequences yields threshold 0.561 and **achieved coverage 1.00** (accept all). The model is overconfident and wrong; no confidence threshold on val had selective risk below 1.0 (`reports/gates/risk_coverage_val.png`).

Held-out test (6 sequences):

| Gate | Coverage | Selective risk | Ungated acc | Ungated macro-F1 | Accepted seqs |
|---|---:|---:|---:|---:|---:|
| A ungated | 1.00 | 1.00 | 0.00 | 0.00 | 6 |
| B confidence | 1.00 | 1.00 | 0.00 | 0.00 | 6 |
| C quality + confidence | 1.00 | 1.00 | 0.00 | 0.00 | 6 |

**C did not improve on B** on clean test data. Clean-data rejection rate: 0.

Software corruptions of the **same** test sequences (source files unchanged):

| Corruption | Gate C reject | Gate B reject | C accepted | C selective risk |
|---|---:|---:|---:|---|
| black / severe | 1.00 | 0.00 | 0 | undefined (not 0) |
| blur mild/medium/severe | 0.00 | 0.00 | 6 | 1.00 |
| darken mild | 0.00 | 0.00 | 6 | 1.00 |
| darken medium/severe | 1.00 | 0.00 | 0 | undefined |

Quality checks caught constant/black and strongly darkened copies. They did not catch Gaussian blur at the conservative thresholds (smooth DIGIT gel is treated as valid). Confidence-only abstention accepted the black copies.

### Sensor-held-out (reports/eval_sensor/eval.json)

Ungated / B / C: coverage 1.00, accuracy 0.167 (1/6), macro-F1 0.048, selective risk 0.833. Chance-level. Corruptions **NOT RUN** on this protocol.

## Interpretation (bounded)

The CLI, leakage controls, and metrics path work on real RCT demo frames.

They do **not** show that TouchGuard is an effective reliability method, that category recognition is solved, or that the gate helps when the classifier is confidently wrong. A one-material, one-sequence-per-class position task is too small for a proposal result. RCT already documented that frames in a press are near-duplicates and that sensor hold-out is hard; this run is consistent with that caution, not a replacement for it.

## Limitations and blockers

1. **BLOCKED:** 7-class category experiment until `rct_dataset.zip` is downloaded/unzipped and `material_categories.json` plus multiple materials are local.
2. Figshare item is a single 9.23 GB zip (`rct_dataset.zip`, file id 65037834). No official smaller shard was listed.
3. Demo frames are WebP conversions, not the released PNGs.
4. Force `.txt` schema in the zip was not inspected.
5. Conservative quality checks miss blur; confidence is not calibrated when the model is systematically wrong.
6. No robot, no real sensor-failure labels, no industrial claim.

## Exact commands to reproduce

```powershell
cd D:\tu_projects\touchguard
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
$env:PYTHONPATH = "src"
.\.venv\Scripts\python -m touchguard download-demo --out data/demo
.\.venv\Scripts\python -m pytest -q
.\.venv\Scripts\python -m touchguard run-all --root data/demo --work reports
.\.venv\Scripts\python -m touchguard split --manifest reports/manifest.csv --out-dir reports/splits_sensor --sensor-holdout 3
.\.venv\Scripts\python -m touchguard train --root data/demo --splits reports/splits_sensor --out reports/model_sensor
.\.venv\Scripts\python -m touchguard calibrate --root data/demo --splits reports/splits_sensor --model reports/model_sensor --out reports/gates_sensor
.\.venv\Scripts\python -m touchguard evaluate --root data/demo --splits reports/splits_sensor --model reports/model_sensor --gates reports/gates_sensor --out reports/eval_sensor --skip-corruptions --sensor-holdout-note "sensor 3 held out"
```

Full archive (9.23 GB, **not run here**):

```powershell
.\.venv\Scripts\python -m touchguard figshare-command
# then unzip and:
.\.venv\Scripts\python -m touchguard inspect --root <extracted_rct_root>
```

## Recommendation

**CONDITIONAL GO.**

GO is not justified yet: there is no valid category-level real-data result, and the only completed real-data task is chance-level or worse.

CONDITIONAL GO is justified because:

- RCT is accessible as a documented CC BY 4.0 resource with a real public subset.
- The predict / abstain / reacquire pipeline, sequence-disjoint splits, and honest metrics (including undefined risk at zero acceptance) actually run.
- The next experiment is well-specified: unzip Figshare, run **category** classification with sequence-disjoint splits on a small multi-material subset, keep the A/B/C gate comparison, and do not claim unseen-material generalization from that split.

If the 9.23 GB archive cannot be obtained well before 15 November 2026, treat the proposal track as **NO-GO** rather than substituting synthetic data or a different dataset.
