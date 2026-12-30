# TouchGuard

**When is a second touch worth its cost?** TouchGuard classifies materials from recorded tactile images and measures which mistakes a second contact fixes or creates.

[简体中文](README.zh-CN.md)

<p align="center">
  <img alt="Python 3.11" src="https://img.shields.io/badge/Python-3.11-3776AB?logo=python&amp;logoColor=white">
  <img alt="RCT recorded contacts" src="https://img.shields.io/badge/RCT-recorded_contacts-12695B">
  <a href="https://github.com/thtcsec/touchguard/releases/tag/v1.0.0-competition"><img alt="Competition snapshot v1.0.0" src="https://img.shields.io/badge/competition-v1.0.0-263E4A"></a>
</p>

## TouchGuard Studio v2.0.0

[Download Studio](https://github.com/thtcsec/touchguard/releases/download/v2.0.0/TouchGuard-Studio-v2.0.0.zip) · [Guide and local API](STUDIO.md) · [Tiếng Việt](QUICKSTART-VI.md)

Extract the ZIP and run **Start-TouchGuard.cmd** on Windows with Python 3.11. First launch installs NumPy and Pillow. Try a recorded example or load 1–48 DIGIT tactile images from one press. The dashboard shows the decision, quality checks and class scores. Link another press for comparison and export individual HTML or JSON reports.

![TouchGuard Studio showing a recorded decision and material scores](docs/studio.png)

On 362 recorded RCT test contacts the CPU model got **187 right**. It accepted 321 contacts, including **172 correct and 149 incorrect**. Scores are uncalibrated. Use the app for inspecting tactile experiments. Ordinary photos and unseen materials are outside the validated scope.

## v2.0.0-alpha.1 · Archived research preview

On 159 recorded pairs, a second touch corrected **10 errors** and introduced **7** with the mean-window RBF classifier. At an assumed fee of 0.05 per repeat, eight net corrections would cover the cost. The observed three yielded **−3.11 points** of net benefit (95% catalog bootstrap interval −8.33 to +1.79).

| RCT validation | Correct / 351 | Macro F1 | Fixes / harms on 159 pairs |
|---|---:|---:|---:|
| Mean of two windows | 142 | 28.06% | 10 / 7 |
| Mean and signed change | 146 | 23.38% | 9 / 11 |
| Deep window only | 145 | 29.43% | Not evaluated |

The temporal model got four more contacts right overall, yet missed every Crafts and Small Items contact. On the separate Touch-Ex test subset, it got 49 of 90 interactions right across eight objects. Always predicting Plastic/Rubber got 66 right. The original baseline stays in place. The RCT results reuse previously inspected validation catalogs.

![First-contact accuracy, paired repeat benefit and Touch-Ex performance](reports/v2-alpha1/unseen.png)

[Pre-release](https://github.com/thtcsec/touchguard/releases/tag/v2.0.0-alpha.1) · [Check the numbers](reports/v2-alpha1) · [Decision costs](docs/v2-contact-value.md) · [First contact](docs/v2-first-contact.md) · [New catalogs and transfer](docs/v2-unseen.md)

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

[Logos](docs/images/organizers/README.md) identify the institutions associated with the competition. TouchGuard is an independent team project.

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

## How the study works

- **Recognition.** A frozen Sparsh encoder and logistic classifier predict one of seven RCT material categories. Training and evaluation use separate catalog IDs. Multiple contacts can come from the same catalog.
- **Review.** A local CPU model shows a prediction, quality flags and the reason for accepting or deferring a label. Its output is separate from the saved Sparsh experiment.
- **Repeat sensing.** Candidate policies use information available at the first contact. Offline replay measures the effect of adding a recorded second contact and charges for each request.

On the previously inspected holdout of 332 contacts from 24 catalog IDs, Sparsh classified 141 correctly (42.47%). The majority rule classified 125 correctly (37.65%). The paired 95% interval for the gain, clustered by catalog, spans −8.62 to +18.44 points. The data leave the accuracy advantage uncertain.

![Catalog separation and error among accepted predictions as coverage changes](reports/final-research/evidence.png)

Five catalogs had no correct Sparsh predictions. The right plot shows the error rate among accepted predictions as coverage increases. [Full analysis and limitations](docs/final_research_results.md)

## Quick start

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

## Reproduce or inspect the competition version

| Goal | Where to start |
|---|---|
| Recover the exact competition tree | [v1.0.0-competition](https://github.com/thtcsec/touchguard/tree/v1.0.0-competition) at `b0de5be` |
| Inspect data grouping and assumptions | [Data audit](docs/data_audit.md) and [frozen study protocol](docs/final_research_protocol.md) |
| Reproduce the experiments | [Final study](docs/final_research_results.md#reproduction) and [additional comparisons](docs/competitive_upgrade_reproduce.md) |
| Review the submission | [Final defense](docs/defense/Final-19Dec.md) and [earlier working documents](docs/archive/README.md) |

The study uses historical recordings. It does not establish performance on a physical robot, independent specimens or a manufacturing line. Material screening with human review remains a proposed use case.

## Data and licensing

The [RCT project](https://faerber-lab.github.io/RCT/) provides the [paper](https://arxiv.org/abs/2606.31694), [code](https://github.com/faerber-lab/RCT) and dataset. The research record lists the RCT dataset under CC BY 4.0, the RCT code under Apache-2.0 and [Sparsh](https://github.com/facebookresearch/sparsh) under CC BY-NC 4.0. See the [encoder notes](docs/sprint_pretrained.md). Studio includes numeric parameters of TouchGuard's CPU classifier. Raw archives and third-party weights stay local. TouchGuard has no separate software license. Cite the split, model, sample size and uncertainty interval when reporting results.
