# TouchGuard

[December 19 defense](docs/defense/Final-19Dec.md) · [PowerPoint](docs/defense/TouchGuard-Final-Defense.pptx) · [English notes](docs/defense/Final-Notes-EN.md) · [Q&A](docs/defense/Final-QA-EN.md)

**Offline tactile decision support: predict, abstain, or recommend reacquisition.**

TouchGuard is a research software package for vision-based tactile contacts from the public [RCT](https://faerber-lab.github.io/RCT/) dataset. It helps decide when a material-category prediction is usable, when to withhold it, and when another contact may be worth requesting—on **recorded** data, not on a live robot.

[简体中文](README.zh-CN.md)

## The problem

Vision-based tactile sensors can capture rich contact images, but a single contact is often ambiguous. In sample screening and similar settings, a wrong confident label can be worse than an explicit “not sure—try again.”

TouchGuard studies an auditable workflow:

| Decision | Meaning |
|---|---|
| **Predict** | Return a material-category prediction when quality and confidence checks pass. |
| **Abstain** | Withhold a label when the contact looks unusable or the model is below a frozen threshold. |
| **Reacquire** | Recommend another contact when the current evidence is insufficient (studied mainly through recorded contact pairs). |

## Why this is hard

- Contacts from different materials can look similar in embedding space.
- Catalog / specimen leakage can inflate accuracy if splits are careless.
- Abstention and reacquisition change coverage and cost; a higher accuracy number alone is not a reliability proof.
- Live demos, saved research predictions, and offline replay are easy to confuse unless labelled separately.

## How it works

```text
Recorded RCT contact frames
            │
            ├─► CPU path (demo default): frame_mean features + frozen gate
            ├─► Sparsh path (research): frozen encoder probe + saved evidence
            └─► Replay tools: recorded contact pairs / budgeted policy screen
            │
            ▼
     Predict / Abstain / Reacquire
            │
            ▼
   Local demo UI (127.0.0.1) + reports
```

| Layer | Role |
|---|---|
| `src/touchguard/` | CLI, inference, research runners, local demo server |
| `reports/` | Locked metrics, probabilities, and compact summaries |
| `docs/` | Protocols, results, and claim boundaries |
| `data/` (local) | RCT archive / extract and checkpoints (**not** in Git) |

Physical robotic deployment has **not** been evaluated. Industrial sample screening with human review is a **proposed application scenario** only.

## What the research showed

On a previously inspected **catalog-blocked** RCT holdout (**332 contacts**, **24** held-out catalogs):

| Result | Value |
|---|---|
| Frozen **Sparsh** logistic probe | **42.47%** accuracy (141/332), macro-F1 **0.3556** |
| Matched majority baseline | **37.65%** |
| Paired catalog-bootstrap 95% CI vs majority | **−8.616 to +18.438** pp (**spans zero**) |

**Interpretation:** this is a measured research result. It does **not** establish superiority over the matched majority.

Other locked outcomes (details in linked docs):

- Temperature scaling improved NLL/ECE but not maximum-probability error ranking.
- Geometry-assisted failure detection: **NO_GO**. Mechanical common-travel fusion: **NO_GO**.
- Retrospective Sparsh reacquisition replay: **7 rescued**, **5 harmed** (recorded pairs only).
- Utility-policy validation: **NO_CANDIDATE** at each budget cap (`NO_CANDIDATE` = no policy passed the screen—not “reacquisition can never help”).
- Live CPU demo defaults to **`frame_mean`**, not Sparsh. Saved Sparsh outputs must stay labelled as research evidence.

Primary evidence: [`docs/final_research_results.md`](docs/final_research_results.md) · [`reports/final-research/metrics.json`](reports/final-research/metrics.json) · [`docs/defense/approved_claims.md`](docs/defense/approved_claims.md)

## Demo and quick start

Requirements: Python 3.11+ recommended (3.11 used for recorded runs). Windows PowerShell examples:

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -U pip
.\.venv\Scripts\python -m pip install -r requirements.txt
$env:PYTHONPATH = "src"
.\.venv\Scripts\python -m pytest -q
.\.venv\Scripts\python -m touchguard serve-demo
```

Open http://127.0.0.1:8501/ (inspector) and http://127.0.0.1:8501/replay (offline replay).

The local UI binds to `127.0.0.1` and does not call cloud APIs. Full category inference needs an owner-local RCT extract and frozen CPU checkpoint (gitignored). Without those assets, software tests still run on synthetic fixtures.

**Evidence labels in the demo**

| Label | Meaning |
|---|---|
| LIVE CPU INFERENCE ON RECORDED DATA | Fresh CPU `frame_mean` prediction on recorded frames |
| SAVED SPARSH RESEARCH EVIDENCE | Previously saved Sparsh research predictions |
| OFFLINE RECORDED REPLAY | Historical outcomes from a named model ledger |

No verified UI screenshot is shipped in this repository; run the local demo to inspect the interface.

## Limitations and non-claims

- Not a deployed product, production-line system, or safety certification.
- Not an official institutional or industrial product release.
- Does not claim Sparsh beats majority on the locked holdout.
- Does not treat CPU demo numbers as Sparsh research numbers.
- Does not evaluate prospective physical reacquisition on a robot.
- Software tests check implementation behaviour; they are not scientific effectiveness results.
- Raw RCT frames (~9.23 GB archive) and model checkpoints are **not** redistributed in Git.

## Dig deeper

| Topic | Document |
|---|---|
| Final research narrative | [`docs/final_research_results.md`](docs/final_research_results.md) |
| Owner-reviewed claims | [`docs/defense/approved_claims.md`](docs/defense/approved_claims.md) |
| Competitive upgrade / geometry / VidTouch | [`docs/competitive_upgrade_report.md`](docs/competitive_upgrade_report.md) |
| Reproduction commands | [`docs/competitive_upgrade_reproduce.md`](docs/competitive_upgrade_reproduce.md) · [`docs/final_research_results.md`](docs/final_research_results.md#reproduction) |
| Demo data provenance | [`docs/defense/demo_data_provenance.md`](docs/defense/demo_data_provenance.md) |
| Data audit | [`docs/data_audit.md`](docs/data_audit.md) |
| Historical baselines (earlier splits / demos) | [`docs/category_feasibility_report.md`](docs/category_feasibility_report.md) · [`docs/feasibility_report.md`](docs/feasibility_report.md) |

## Data, attribution, licensing, and citation

**Data and upstream projects**

- RCT project: https://faerber-lab.github.io/RCT/
- RCT code: https://github.com/faerber-lab/RCT (**Apache-2.0**)
- RCT paper: https://arxiv.org/abs/2606.31694
- Dataset: Figshare `rct_dataset.zip` (id `65037834`), ~**9.23 GB**, MD5 `96ea9966d9e203fd8f1acbbf029985f6`, **CC BY 4.0**
- Sparsh encoder / weights: upstream **CC BY-NC 4.0** (local use; not shipped here)

TouchGuard does not redistribute RCT frames or Sparsh checkpoints.

**Software license**

This repository currently has **no** TouchGuard software license file. Upstream licenses apply only to their own artifacts. A license for TouchGuard-authored code is recommended before a public open-source release (see `docs/maintenance/wp12_public_readiness_audit.md`).

**Citation**

When citing RCT, follow the RCT authors’ preferred citation. When citing TouchGuard results, state the split protocol, model (CPU `frame_mean` vs Sparsh), sample size, and uncertainty interval—and do not mix historical baselines with the catalog-blocked Sparsh figures above.
