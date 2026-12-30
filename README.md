# TouchGuard

**When is a second touch worth its cost?** TouchGuard classifies materials from recorded tactile images and measures which mistakes a second contact fixes or creates.

[简体中文](README.zh-CN.md)

<p align="center">
  <img alt="Python 3.11" src="https://img.shields.io/badge/Python-3.11-3776AB?logo=python&amp;logoColor=white">
  <img alt="RCT recorded contacts" src="https://img.shields.io/badge/RCT-recorded_contacts-12695B">
  <img alt="ONNX Runtime CPU" src="https://img.shields.io/badge/ONNX_Runtime-CPU-51558a">
  <a href="https://github.com/thtcsec/touchguard/releases/tag/v2.1.0"><img alt="Studio 2.1.0" src="https://img.shields.io/badge/Studio-v2.1.0-16735c"></a>
</p>

## 🥉 Third Prize · 2026

**Fourth Tsinghua University–Goertek Innovation Proposal Competition**
第四届清华大学-歌尔创新提案大赛 · 三等奖

Team 71 entered **TouchGuard: 触觉材料识别与复采决策** (*Tactile material recognition and reacquisition decisions*).

<p align="center">
  <a href="https://www.mse.tsinghua.edu.cn/"><img src="docs/images/organizers/tsinghua-mse.png" height="72" align="middle" alt="School of Materials Science and Engineering, Tsinghua University"></a>
  &nbsp;&nbsp;&nbsp;&nbsp;
  <a href="https://www.goertek.com/en/"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/organizers/goertek-white.png"><img src="docs/images/organizers/goertek.png" height="30" align="middle" alt="Goertek"></picture></a>
</p>

<p align="center"><a href="https://github.com/thtcsec/touchguard/releases/tag/v1.0.0-competition">Award notice and frozen release</a> · <a href="docs/defense/TouchGuard-Final-Defense.pptx">PowerPoint</a> · <a href="docs/defense/Final-Notes-EN.md">Speaker notes</a> · <a href="docs/defense/Final-QA-EN.md">Q&amp;A</a></p>

## TouchGuard Studio v2.1.0

[**Download Studio with models**](https://github.com/thtcsec/touchguard/releases/download/v2.1.0/TouchGuard-Studio-v2.1.0.zip) · [User guide & API](STUDIO.md) · [Tiếng Việt](QUICKSTART-VI.md) · [Evaluation](docs/studio-v21.md)

Inspect a DIGIT tactile press on your CPU. Compare 12 models, review the evidence behind **PREDICT**, **ABSTAIN** or **REACQUIRE**, and export a report for each contact.

![Studio showing a recorded contact and material scores](docs/studio.png)

## First-contact performance

The release runtime processed 362 recorded RCT contacts individually. Each contact is one press, usually with multiple frames. Accepted accuracy counts only predictions the system released. Coverage shows how often it did so.

| Model | Correct | Accuracy | Macro F1 | Accepted accuracy | Coverage |
|---|---:|---:|---:|---:|---:|
| v2.0 CPU | 187/362 | 51.66% | 47.25% | 53.58% | 88.67% |
| Sparsh · hard examples | 223/362 | 61.60% | 55.48% | 61.81% | 70.17% |
| CNN ensemble | 240/362 | 66.30% | 60.04% | 74.60% | 68.51% |
| Four-model ensemble | 242/362 | 66.85% | 55.96% | 77.42% | 68.51% |

**All 117 test material IDs appeared in training.** In a separate five-fold evaluation holding out whole IDs, the best of seven evaluated configurations scored 50.74% (922/1,817). That hybrid used different features. The fine-tuned CNNs have no unseen-ID score. [CPU results](reports/v2.1/cpu.json) · [Protocols and limitations](docs/studio-v21.md)

## How it works

1. **Inspect the press.** Studio checks quality across all uploaded frames. The new classifiers sample four frames to capture texture and deformation.
2. **Review the decision.** The selected model scores seven categories. A quality failure requests fresh evidence. A low score withholds the answer. Scores are uncalibrated.
3. **Compare a second press.** Rank contacts by expected benefit and cost. Keep results separate or combine them with optional limits on label changes. A repeat can introduce errors.

## Quick start

Extract the [Studio ZIP](https://github.com/thtcsec/touchguard/releases/download/v2.1.0/TouchGuard-Studio-v2.1.0.zip) into a new folder. On Windows with Python 3.11, run **Start-TouchGuard.cmd**. First launch installs dependencies. After setup, inference runs offline. The source-only download includes the original baseline.

Choose **CNN ensemble** for a single tactile frame. For **Sparsh** or **Four-model ensemble**, select different frames from one press. Ordinary photos are outside the intended use.

## Research and experiments

<details>
<summary>Alpha 1–7 · methods, evidence and reproduction</summary>

[Metric learning](reports/v2-alpha2-evidence) · [Spatial recontact](reports/v2-alpha3-evidence) · [Location replication](REPLAY.md) · [Fusion veto](REPLAY5.md) · [Transfer and ranking](REPLAY6.md) · [Batch policies](REVIEW7.md)

### v2.0.0-alpha.1 · Archived research preview

On 159 recorded pairs, a second touch corrected **10 errors** and introduced **7** with the mean-window RBF classifier. At an assumed fee of 0.05 per repeat, eight net corrections would cover the cost. The observed three yielded **−3.11 points** of net benefit (95% catalog bootstrap interval −8.33 to +1.79).

| RCT validation | Correct / 351 | Macro F1 | Fixes / harms on 159 pairs |
|---|---:|---:|---:|
| Mean of two windows | 142 | 28.06% | 10 / 7 |
| Mean and signed change | 146 | 23.38% | 9 / 11 |
| Deep window only | 145 | 29.43% | Not evaluated |

The temporal model got four more contacts right overall, yet missed every Crafts and Small Items contact. On the separate Touch-Ex test subset, it got 49 of 90 interactions right across eight objects. Always predicting Plastic/Rubber got 66 right. The original baseline stays in place. The RCT results reuse previously inspected validation catalogs.

![First-contact accuracy, paired repeat benefit and Touch-Ex performance](reports/v2-alpha1/unseen.png)

[Pre-release](https://github.com/thtcsec/touchguard/releases/tag/v2.0.0-alpha.1) · [Check the numbers](reports/v2-alpha1) · [Decision costs](docs/v2-contact-value.md) · [First contact](docs/v2-first-contact.md) · [New catalogs and transfer](docs/v2-unseen.md)

## How the study works

- **Recognition.** A frozen Sparsh encoder and logistic classifier predict one of seven RCT material categories. Training and evaluation use separate catalog IDs. Multiple contacts can come from the same catalog.
- **Review.** A local CPU model shows a prediction, quality flags and the reason for accepting or deferring a label. Its output is separate from the saved Sparsh experiment.
- **Repeat sensing.** Candidate policies use information available at the first contact. Offline replay measures the effect of adding a recorded second contact and charges for each request.

On the previously inspected holdout of 332 contacts from 24 catalog IDs, Sparsh classified 141 correctly (42.47%). The majority rule classified 125 correctly (37.65%). The paired 95% interval for the gain, clustered by catalog, spans −8.62 to +18.44 points. The data leave the accuracy advantage uncertain.

![Catalog separation and error among accepted predictions as coverage changes](reports/final-research/evidence.png)

Five catalogs had no correct Sparsh predictions. The right plot shows the error rate among accepted predictions as coverage increases. [Full analysis and limitations](docs/final_research_results.md)

### Reproduce the original analysis

Use Python 3.11. These PowerShell commands reproduce the validation comparison from the tracked probability tables without downloading the raw dataset.

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
$env:PYTHONPATH = "src"
.\.venv\Scripts\python -m touchguard.unseen_audit reports/v2-alpha1
.\.venv\Scripts\python -m touchguard.contact-value
.\.venv\Scripts\python -m touchguard.fusion_audit
.\.venv\Scripts\python -m pytest -q
```

Compare the output with [the saved validation result](docs/defense/fusion_validation.json). Some integration tests require local assets. For the local inspector, run `.\.venv\Scripts\python -m touchguard serve-demo` and open [the inspector](http://127.0.0.1:8501/) or [pair replay](http://127.0.0.1:8501/replay). Full inference needs an extracted RCT dataset and the matching CPU checkpoint.

</details>

## Competition snapshot · 147 holdout pairs

In one recorded pair, the model mistook plastic or rubber for paper. Combining both readings fixed the error. In another pair from the same material category, averaging the predictions introduced exactly that mistake.

| Outcome after averaging two predictions | Recorded pairs |
|---|---:|
| Wrong to correct | 7 |
| Correct to wrong | 5 |
| Stayed correct | 57 |
| Stayed wrong | 78 |
| **Total** | **147** |

**Two extra correct answers across 147 extra contacts.** If a mistake costs one unit and another contact costs 0.05, repeating every contact costs 7.35 units. It would take at least eight net corrections to earn that cost. The estimated net utility was −3.64 percentage points (95% interval −7.67 to +0.56). The cost was assumed. No policy cleared the separate validation screen at the tested budgets.

[Paired results](reports/competitive-upgrade/history/utility.json) · [Validation-only fusion check](docs/defense/Final-19Dec.md#validation-only-follow-up)

## Reproduce or inspect the competition version

| Goal | Where to start |
|---|---|
| Recover the exact competition tree | [v1.0.0-competition](https://github.com/thtcsec/touchguard/tree/v1.0.0-competition) at `b0de5be` |
| Inspect data grouping and assumptions | [Data audit](docs/data_audit.md) and [frozen study protocol](docs/final_research_protocol.md) |
| Reproduce the experiments | [Final study](docs/final_research_results.md#reproduction) and [additional comparisons](docs/competitive_upgrade_reproduce.md) |
| Review the submission | [Final defense](docs/defense/Final-19Dec.md) and [earlier working documents](docs/archive/README.md) |

The study uses historical recordings. It does not establish performance on a physical robot, independent specimens or a manufacturing line. Material screening with human review remains a proposed use case.

## Data and licensing

[RCT](https://github.com/faerber-lab/RCT) data is licensed under CC BY 4.0. The Studio bundle includes a converted [Sparsh](https://huggingface.co/facebook/sparsh-dino-small) encoder under **CC BY-NC 4.0**. See [model sources and terms](MODEL-NOTICES.md). No raw dataset is bundled. TouchGuard has no separate software license.
