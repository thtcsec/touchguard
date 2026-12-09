# TouchGuard

TouchGuard is an offline research and software feasibility package for tactile
**predict / abstain / reacquire** decisions on recorded vision-based tactile
contacts from the public RCT dataset. It is **not** a deployed industrial
product, and physical robotic deployment has **not** been evaluated.

## Current research status (catalog-blocked Sparsh study)

On the previously inspected RCT holdout of **332 contacts** from **24** held-out
catalogs, the frozen **Sparsh** logistic probe reached **42.47%** accuracy
(141/332) and macro-F1 **0.3556**. The matched majority baseline is **37.65%**.
The paired catalog-bootstrap 95% interval for the accuracy difference versus
majority is **−8.616 to +18.438** percentage points and **spans zero**, so this
does **not** establish superiority over majority.

Related locked outcomes (full caveats in the linked reports):

- Temperature scaling improved NLL and ECE but **did not** improve
  maximum-probability error detection.
- Geometry-assisted failure detection: **NO_GO**.
- Mechanical common-travel fusion: **NO_GO**.
- Retrospective Sparsh reacquisition replay: **7 rescued**, **5 harmed**
  (recorded pairs only; no prospective physical reacquisition).
- Historical utility-policy validation: **NO_CANDIDATE** at each
  prespecified request cap. `NO_CANDIDATE` means no policy passed the
  validation screen under the stated assumptions—not that reacquisition can
  never help.
- VidTouch remains a **descriptive, underpowered** external pilot.
- The live CPU demo defaults to **`frame_mean`**, not Sparsh. Saved Sparsh
  research predictions must be labelled separately and must **not** be
  presented as live CPU inference.

Primary evidence:

| Document | Role |
|---|---|
| [`docs/final_research_results.md`](docs/final_research_results.md) | Catalog-blocked Sparsh study narrative |
| [`reports/final-research/metrics.json`](reports/final-research/metrics.json) | Machine-readable locked metrics |
| [`docs/defense/approved_claims.md`](docs/defense/approved_claims.md) | Owner-reviewed claim wording and exclusions |
| [`docs/competitive_upgrade_report.md`](docs/competitive_upgrade_report.md) | Geometry / history / external pilot / deployment boundaries |
| [`docs/final_research_defense.md`](docs/final_research_defense.md) | Defense packaging of CPU vs Sparsh evidence |

Chinese overview: [`README.zh-CN.md`](README.zh-CN.md) (added in WP11).

## Earlier study layers (historical baselines)

The [competitive upgrade report](docs/competitive_upgrade_report.md) distinguishes
real-data scientific evaluation, opt-in real-data integration, software tests,
the external VidTouch pilot and physical deployment status. See the
[reproduction commands](docs/competitive_upgrade_reproduce.md) for the
immutable RCT and Sparsh inputs and optional local evidence panel.

The [competitive sprint](docs/sprint_results.md) adds a separate recognition
and policy study, [tactile encoder feasibility](docs/sprint_pretrained.md), and
a [local and offline defense demo](docs/sprint_defense.md). The verified
finalist package remains a frozen baseline layer beneath the Sparsh study.

## Finalist experiment (historical)

The finalist workflow evaluates held-out RCT catalog IDs, compares contact-frame
representations, assesses calibration, and replays cost-aware routing on recorded
contact pairs. The historical sequence-level workflow below remains available.
See [the frozen protocol](docs/finalist_protocol.md) and
[the experimental results](docs/finalist_results.md) and
[the defense package](docs/finalist_defense.md).

From the repository root in PowerShell, install the dependencies and set
`PYTHONPATH` as described below. Obtain the checksum-matched official RCT
archive. A fresh checkout needs to regenerate the ignored historical inputs
before running the finalist study. Skip the first two commands if these
verified inputs and replay caches already exist.

```powershell
.\.venv\Scripts\python -m touchguard run-category --zip data/raw/rct_dataset.zip --extract-dir data/rct --work reports/category
.\.venv\Scripts\python -m touchguard run-replay
.\.venv\Scripts\python -m touchguard.finalist_data
.\.venv\Scripts\python -m touchguard.finalist --out reports/finalist-reproduction
.\.venv\Scripts\python -m touchguard.finalist_verify --experiment reports/finalist-reproduction
.\.venv\Scripts\python -m touchguard.finalist_demo --experiment reports/finalist-reproduction replay --out reports/finalist-reproduction/replay.html
```

The historical budget-routing validation cache is optional for the finalist run.
Its independent recomputation uses the original frozen model, gates and cohort.
The included compact historical artifact records the original selection status.
The finalist runner requires a fresh output directory and saves split hashes,
validation selection, environment, metrics, probabilities and routing decisions.
No GPU is required for the CPU `frame_mean` path. Keep raw data, trained
binaries, and private submission files local. Sparsh research reproduction
needs the owner-local encoder stack documented in the competitive-upgrade
reproduce notes.

Given a contact-sequence of vision-based tactile frames, the software pipeline
either returns a class prediction or abstains and recommends reacquisition when
a conservative image-quality check fails or classifier confidence is below a
validation-frozen threshold.

There is **no robot**, no industrial partner deployment validation, and no
claim that TouchGuard is a production-line Goertek system. Industrial sample
screening with human review is a **proposed application scenario** only.

## Read these first

| Document | What it is |
|---|---|
| [`docs/final_research_results.md`](docs/final_research_results.md) | **Current** catalog-blocked Sparsh research results and caveats. |
| [`docs/defense/approved_claims.md`](docs/defense/approved_claims.md) | Owner-reviewed claims, demo evidence modes, exclusions. |
| [`docs/data_audit.md`](docs/data_audit.md) | What was actually inspected in RCT sources. |
| [`docs/feasibility_report.md`](docs/feasibility_report.md) | **Historical demo-only** experiment: contact-position classification on one public material. |
| [`docs/category_feasibility_report.md`](docs/category_feasibility_report.md) | Early material-category run (duplicate-connected splits; A/B/C measured). Treat as historical baseline relative to the catalog-blocked Sparsh study. |
| [`docs/proposal_outline_en.md`](docs/proposal_outline_en.md) | English proposal draft (not an official template; no advisor consent claimed). |
| [`docs/claims_evidence_matrix.md`](docs/claims_evidence_matrix.md) | What may and may not be claimed (earlier matrix; prefer approved_claims for defense wording). |
| [`docs/demo_plan.md`](docs/demo_plan.md) | 2–3 minute walkthrough of the local sequence demonstrator. |
| [`docs/replay_protocol.md`](docs/replay_protocol.md) | Frozen two-contact offline replay protocol. |
| [`docs/replay_report.md`](docs/replay_report.md) | Replay results: no demonstrated adaptive benefit at the existing threshold. |
| [`docs/demo_manifest.json`](docs/demo_manifest.json) | Hashes of the frozen category model, gate and eval artifacts. |
| [`docs/submission_checklist.md`](docs/submission_checklist.md) | Organizer guidance and pending form fields. |
| [`reports/tables.md`](reports/tables.md) | Demo A/B/C metrics on the held-out sequences. |
| [`reports/sensor_holdout/tables.md`](reports/sensor_holdout/tables.md) | Demo sensor-held-out table (corruptions not run on that protocol). |
| [`reports/category/archive_verify.json`](reports/category/archive_verify.json) | Category-stage checksum (matched). |

Demo-stage files live under `reports/` (not `reports/category/`). Category-stage files live only under `reports/category/` and `docs/category_feasibility_report.md`. Do not treat demo numbers as category results. Do not treat CPU `frame_mean` numbers as Sparsh research numbers.

## Boundaries and non-claims

- Catalog-blocked Sparsh accuracy is a **measured research result** with an
  interval that **does not** establish superiority over the matched majority.
- Early public-subset **contact-position** demo performance was chance-level or
  worse and does **not** establish category recognition or industrial reliability.
- The earlier sequence-overlapping category figure (~51.7%) is a **historical
  baseline** under a different split protocol; it is not interchangeable with
  the 332-contact catalog-blocked Sparsh or CPU figures.
- Abstention / quality gates are software feasibility tools; they are **not**
  proven industrial reliability methods.
- Passing tests check implementation behavior (splits, metrics, quality checks,
  CLI wiring). They are **not** scientific effectiveness results.
- RCT ([He, Färber, Calandra 2026](https://arxiv.org/abs/2606.31694)) already
  studied contact-sequence leakage and sensor/material generalization.
  TouchGuard does **not** claim those findings as its own.
- Quality checks in gate C are ordinary input validation (unreadable /
  near-black / extremely blurred frames), not a novel tactile reliability method.
- Raw RCT frames and the 9.23 GB archive are **not** included in Git.
- Model checkpoints required for live inference remain **local** (gitignored).

## Data provenance

Public sources (use these; this repo does not ship the dataset):

- Project page: https://faerber-lab.github.io/RCT/
- Code: https://github.com/faerber-lab/RCT (Apache-2.0)
- Paper: https://arxiv.org/abs/2606.31694
- Dataset item listed by the authors: Figshare file `rct_dataset.zip` (id `65037834`), reported size **9.23 GB**, published MD5 `96ea9966d9e203fd8f1acbbf029985f6`, dataset license **CC BY 4.0**

RCT is prior work. Materials come from the Musterkiste sample set (Modulor GmbH), as stated by the RCT authors. TouchGuard does not redistribute that catalog or RCT frames.

This repository does not attach a software license. RCT's dataset license (CC BY 4.0) and RCT's code license (Apache-2.0) apply to **their** artifacts, not automatically to this prototype.

The public GitHub demo (`material_0701420`) is one material and has no `material_categories.json`. It supports parser tests and the demo contact-position task only.

## Implemented behavior

- Features: 24×24 grayscale pixels + 16-bin histogram. Paths, material IDs, and filename strings are not features.
- Model: `StandardScaler` + class-balanced `LogisticRegression`, fit on **train** only. No model search.
- Splits: whole contact sequences `(material, position, sensor)` stay in one split. The same material may appear in train/val/test; that is **not** unseen-material generalization.
- Primary metrics: **sequence-level** accuracy and macro-F1, plus coverage and selective risk.
- Gates, frozen on validation:
  - **A** — always predict (no gate).
  - **B** — confidence abstention. The ~90% clean-coverage target is a labelled coverage-based comparator, **not** a reliability guarantee.
  - **C** — conservative quality checks plus B.
- If validation is near chance or the model is confidently wrong, deployment readiness is marked **FAILED**. Hitting the coverage target does not convert that into a successful gate.
- If nothing is accepted, selective risk is **undefined**, not 0.
- Software corruptions (black / blur / darken) copy held-out test frames only. They are stress tests, not sensor-failure models.
- Category labels are taken only from official `material_categories.json`. Filenames are not class names.

## Demo result (already run)

Task: 6-way **contact-position** classification on public material `0701420` (18 sequences, 288 WebP frames). Category classification was blocked on that subset.

Held-out test (6 sequences): ungated accuracy 0, macro-F1 0, coverage 1.0 for A/B/C. Gate C did not beat B on clean data. Quality checks rejected black and strongly darkened copies; they did not reject the blur settings used.

See `docs/feasibility_report.md`.

## Category experiment (historical baseline)

The official zip is checksum-matched. Duplicate-connected sequence components (seed 42) are the split unit so exact-file MD5 copies stay together. The earlier sequence-only split that leaked across splits is archived in `reports/category/blocked_sequence_split/`.

Held-out 7-class results under that early protocol: ungated accuracy 0.517 / macro-F1 0.472 versus majority 0.340. Gate C matched B on clean data (no incremental benefit). This is **not** unseen-material generalization, does not establish reliability, and is **not** interchangeable with the later catalog-blocked Sparsh / CPU figures on the 332-contact holdout. See `docs/category_feasibility_report.md` and the current status section above.

## Setup (Windows PowerShell)

```powershell
cd <this-repo>
python -m venv .venv
.\.venv\Scripts\python -m pip install -U pip
.\.venv\Scripts\python -m pip install -r requirements.txt
$env:PYTHONPATH = "src"
```

Python 3.11 was used for the recorded runs.

## Tests

```powershell
$env:PYTHONPATH = "src"
.\.venv\Scripts\python -m pytest -q
```

Tests use tiny **synthetic** fixtures labelled as synthetic. They do not use RCT frames.

## CLI

Public demo (small GitHub subset, not the 9.23 GB zip):

```powershell
.\.venv\Scripts\python -m touchguard download-demo --out data/demo
.\.venv\Scripts\python -m touchguard inspect --root data/demo --out reports/inspect.json
.\.venv\Scripts\python -m touchguard run-all --root data/demo --work reports
.\.venv\Scripts\python -m touchguard versions
```

The recorded demo outputs already in `reports/` were produced this way. Regenerating them overwrites the demo-stage files; keep category outputs in `reports/category/`.

## Local sequence demonstrator

Uses the frozen category model under `reports/category/model/` (gitignored `model.joblib`) and the validation-frozen gate. Do not retrain. Do not rerun the corruption suite.

Single-sequence inference (PowerShell):

```powershell
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe -m touchguard infer-sequence --input data\rct\rct_dataset --sequence-id 0700050__p2__s2 --model reports\category\model --gates reports\category\gates --out reports\demo\0700050_p2_s2 --eval reports\category\eval\eval.json --categories data\rct\rct_dataset\material_categories.json
```

Three selected illustrations (not representative accuracy):

```powershell
$env:PYTHONPATH = "src"
# Clean accepted prediction
.\.venv\Scripts\python.exe -m touchguard infer-sequence --input data\rct\rct_dataset --sequence-id 0700050__p2__s2 --model reports\category\model --gates reports\category\gates --out reports\demo\0700050_p2_s2 --eval reports\category\eval\eval.json --categories data\rct\rct_dataset\material_categories.json
# Low-confidence reacquire
.\.venv\Scripts\python.exe -m touchguard infer-sequence --input data\rct\rct_dataset --sequence-id 0700010__p1__s2 --model reports\category\model --gates reports\category\gates --out reports\demo\0700010_p1_s2 --eval reports\category\eval\eval.json --categories data\rct\rct_dataset\material_categories.json
# Saved synthetic black copy (not a real sensor failure)
.\.venv\Scripts\python.exe -m touchguard infer-sequence --input reports\category\eval\corruption_files\black\severe --sequence-id 0700000__p2__s1 --model reports\category\model --gates reports\category\gates --out reports\demo\0700000_p2_s1_black --eval reports\category\eval\eval.json
```

Launch the local UI (binds to 127.0.0.1; stdlib HTTP, no cloud API):

```powershell
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe -m touchguard serve-demo
```

Open http://127.0.0.1:8501/ (one-contact inspector) and http://127.0.0.1:8501/replay (two-contact offline replay). Arbitrary folders stay CLI-only (`--input`). The UI only lists curated illustrations and other eligible held-out sequences under the configured local data root.

Two-contact replay (frozen model/gate, no refit):

```powershell
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe -m touchguard audit-replay --splits reports\category\splits --out reports\replay
.\.venv\Scripts\python.exe -m touchguard run-replay --splits reports\category\splits --root data\rct\rct_dataset --model reports\category\model --gates reports\category\gates --eval reports\category\eval --out reports\replay
```

See `docs/replay_protocol.md` and `docs/replay_report.md`. Replay on the existing test split is exploratory. Compact summaries live under `reports/replay/`; per-episode dumps are gitignored.

Print Figshare file metadata (does not download the zip):

```powershell
.\.venv\Scripts\python -m touchguard figshare-command --out data/raw/rct_dataset.zip
```

## How to run the category experiment after you have the archive

Raw data is not in this repository. Obtain `rct_dataset.zip` from the RCT Figshare item linked on https://faerber-lab.github.io/RCT/ (file id `65037834`). Place the complete file at `data/raw/rct_dataset.zip`.

1. Confirm the size is on the order of 9.23 GB.
2. Verify the published MD5 `96ea9966d9e203fd8f1acbbf029985f6`. If it does not match, stay BLOCKED.
3. Then:

```powershell
$env:PYTHONPATH = "src"
.\.venv\Scripts\python -m touchguard verify-archive --zip data/raw/rct_dataset.zip --out reports/category/archive_verify.json
.\.venv\Scripts\python -m touchguard inspect-zip --zip data/raw/rct_dataset.zip --out reports/category/zip_listing.json
.\.venv\Scripts\python -m touchguard run-category --zip data/raw/rct_dataset.zip --extract-dir data/rct --work reports/category --report docs/category_feasibility_report.md
```

Do not invent an alternate download URL. Non-browser clients have been WAF-blocked; a browser download from the official item page is the path that actually started in this workspace.

## Layout

```
src/touchguard/     CLI and library
tests/              synthetic unit tests
configs/default.yaml
docs/               audit, demo report, category report, proposal drafts, demo manifest
reports/            demo-stage summaries (tables, split audits, eval JSON, plots)
reports/category/   category-stage evidence (checksum, audit, eval); raw data not included
reports/demo/       small sequence-inference JSON/HTML (no RCT frames)
reports/replay/     two-contact replay compact summaries (episode dumps gitignored)
```

Budgeted request-trigger experiment (frozen classifier/gate):

```powershell
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe -m touchguard.budgeted_replay
```

See `docs/budgeted_trigger_protocol.md` and `docs/budgeted_trigger_report.md`. Outcome: NO_CANDIDATE on validation; new test comparison NOT RUN. The separate experimental view is `/budgeted`; `/replay` retains the historical negative replay.
