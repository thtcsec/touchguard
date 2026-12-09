# WP0 · Repository reconnaissance

**Status:** Complete for owner review. Defense branch `codex/touchguard-defense-prep` starts at the authorized base `c6fbf2b543b5ac65cbad77dee0a519f4536b9307`. Checkout: the isolated defense-prep worktree. WP0 and WP1 are documentation-only. Evidence and large local assets are read from their existing locations.

## Worktree inventory

| Local checkout | Branch | Observed before and after preparation |
|---|---|---|
| Original research checkout | `codex/touchguard-final-research` | `ac749ad9377954232ed07462523f38b7f619ffd2`. Existing unstaged `.gitignore` edit. SHA-256 `a09f8f5b3b63863ad10d21c6106351595883357336b306f5ca8e4af65a4e2988`. No other visible changes. |
| Isolated competitive-upgrade worktree | `codex/touchguard-competitive-upgrade` | `a74e185d8f4de8be3fc70320146788fc45a98ecd`. Clean. |
| Isolated mechanical-ablation worktree | `codex/touchguard-mechanical-ablation` | `c6fbf2b543b5ac65cbad77dee0a519f4536b9307`. Clean. |
| Defense checkout above | `codex/touchguard-defense-prep` | Clean on creation. HEAD remains at the base. The three WP0/WP1 Markdown deliverables are untracked. |

The other protected snapshots resolve to `b1d020b14c59373a0cbc8e9208b9a930da117596` (proposal and data audit) and `38a72c92da51fca122261ef4c50dcc2c44c0fc69` (mechanical execution). All five protected objects resolved before and after creation. The new branch and path were absent before creation. The local worktree is attached to the chat.

## Protected artifacts

These SHA-256 values matched the earlier read-only inventory and the fresh defense checkout. Paths in this table are relative to the defense root.

| Path | SHA-256 |
|---|---|
| `reports/finalist/split_duplicate_aware.csv` | `0a6d1e5a02b202cc15956458d30f52837e835530f38832b35a1dc315fc4de63c` |
| `reports/finalist/protocol_lock.json` | `a42b695216356427d923e4318993dfbb64bd6bc2465385e5992c6ad29768a833` |
| `reports/sprint-cpu/selection_lock.json` | `2de436feb094b3dfe3f109066813d64e39fe79f32517ee45d122df1c58de8966` |
| `reports/sprint-cpu/protocol_lock.json` | `64fdcd239b3d9c8b80b35cd691cf3f794c32135be74e0c767e884b45787df155` |
| `reports/final-research/metrics.json` | `179dda7c0e056109245f5a15b931f4dea84db12acfbe849dc348262922b6e24a` |
| `reports/competitive-upgrade/failure/metrics.json` | `0b87e21e17e0a4852ad32bc920be57171ff8605537fdde6ef77e57c4f210245e` |
| `reports/competitive-upgrade/history/utility.json` | `b0e6e125fccca8063384a361c1e5bfca68fee1701b81abc725b35331b9971498` |
| `reports/competitive-upgrade/external/metrics.json` | `01a7148f54b41af7097cd4756d097c2776dc667ad48646ff4d47450c5cf8bb43` |
| `reports/mechanical-ablation/protocol_lock.json` | `ebe229b075c3bca311b9e70f62078e2d508ac0ddbb5a02c8f9edd96623b4681d` |
| `reports/mechanical-ablation/metrics.json` | `23db68417eb0951c679d63ee4b873d69a047133121a6dfd44f3ba7eaa78a10bc` |
| `reports/mechanical-ablation/predictions.csv` | `208ea736d902981e9d91fa5f2c9c879ae31c1db4608ad4912db6e236ae1e18d7` |
| `reports/mechanical-ablation/defense-no-go.pptx` | `abcab374e50db49e600aa15443eb88b1c0a02df0cc648929a468e27ce98dd1cc` |

## Research and demo inventory

| Function | Modules under `src/touchguard/` | Research records and configuration |
|---|---|---|
| Archive provenance, official labels and grouping | `download.py`, `rct.py`, `sequence_io.py`, `splits.py`, `specimens.py`, `finalist_data.py` | `reports/category/`, `reports/finalist/`, `docs/data_audit.md` |
| Recognition, calibration and reliability | `contact_features.py`, `sprint.py`, `sprint_sparsh.py`, `finalist_metrics.py`, `final_research*.py`, `upgrade_failure.py` | `reports/sprint-cpu/`, `reports/sprint-sparsh/`, `reports/final-research/`, `reports/competitive-upgrade/failure/`, `configs/final_research.json` |
| Replay, real-data integration and external pilot | `replay.py`, `sprint_policy.py`, `final_research_decision.py`, `upgrade_history.py`, `upgrade_real.py`, `upgrade_external.py` | `reports/competitive-upgrade/{history,real,external}/` and the [competitive protocol](../competitive_upgrade_protocol.md) |
| Mechanical ablation | `mechanical_data.py`, `mechanical_ablation.py`, `mechanical_verify.py` | [Protocol and results](../../reports/mechanical-ablation/results.md), ledgers, predictions, test and repeat records |
| Demo and saved-output verifiers | `sprint_demo.py`, `sprint_demo.html`, `finalist_verify.py`, `sprint_verify.py`, `final_research_verify.py` | [CPU export](../../reports/sprint-cpu/demo.html), [saved final-research export](../../reports/final-research/demo.html), `reports/competitive-upgrade/demo_check.json`, [command inventory](../competitive_upgrade_reproduce.md) |

The existing loopback demo uses `configs/default.yaml`, the CPU selection lock and binary, the RCT frame manifest and extracted images, and the CPU saved probabilities, decision and replay ledgers. The optional research panel uses the final-research selection lock, metrics and saved probabilities. The competitive evidence panel uses the saved utility ledger. The archive is required for archive provenance/reproduction and the optional rest-texture runtime path. The selected `frame_mean` path does not open the archive during inference. The local Python environment is available at the owner checkout's `.venv/Scripts/python.exe`. A portable environment has not been verified.

The earlier loader inspection opened the saved CPU and Sparsh ledgers, selected five recorded examples, and found all 161 referenced image paths. It did not request live CPU inference or play the browser fallback. At WP0, neither path had been exercised. Later runs verified fresh CPU inference with external networking blocked and server-stopped offline playback on the preparation Windows host. The [WP6 venue checks](wp6_hardware_validation.md) remain pending. [WP3](demo_verification_wp3.md#verification-runs) · [WP5](release_audit_wp5.md#demo-recovery-and-local-release-files) Preserve three distinct labels during later release preparation: **LIVE CPU INFERENCE ON RECORDED DATA**, **SAVED SPARSH RESEARCH EVIDENCE**, and **OFFLINE RECORDED REPLAY**.

## Owner-local assets

The paths below are relative to the original checkout that owns the verified local assets. The defense checkout reads them in place. They are not packaged by this work. The live CPU model matches `reports/sprint-cpu/selection_lock.json:model_sha256`. The two final-research heads match `reports/final-research/selection_lock.json:models.*.sha256`. The encoder checkpoint and cache match the Sparsh sprint protocol lock.

| Local asset | Observed fingerprint or role |
|---|---|
| `data/raw/rct_dataset.zip` | Figshare file 65037834, 9,905,561,734 bytes, local MD5 matched recorded published MD5 `96ea9966d9e203fd8f1acbbf029985f6`. |
| `data/rct/rct_dataset/` | Extracted observations. Official `material_categories.json` SHA-256 `1d525f3a01492e48507185ff7c6848e171eda39c7a6a0cab62b4150dfe445132`. Asset availability checked. Full extracted-tree integrity was not rerun. |
| `reports/category/manifest.csv` | SHA-256 `1fa929ecbba0a7bbe63a0cfacd866e3497d0f08f1a3dc5d3d9546acc5c33bf32`. |
| `reports/sprint-cpu/model.joblib` | CPU demo checkpoint SHA-256 `d9c80ab6a9b2bcb4436882802aecf1b3619a64a69017be2de7522edc06516739`. |
| `reports/finalist_verified_features.joblib` | Research reproduction cache SHA-256 `4cbdb32e454f6d3862322f4ef0a72f0259f593cf8693f57ee7cd299eb9610b56`. |
| `data/rct/sprint-sparsh/features.joblib` | Frozen embeddings SHA-256 `6cdd39476371cc3ad4d81af8b20bdcbca0781b5719a14dbded64b0248460cc14`. |
| `data/rct/sprint-sparsh/dino_vitsmall.safetensors` | Checkpoint SHA-256 `4126ba669f0fbe62b50893f46185d021f86d7a3dc671ac6397b2e9e3b9aeb8b8`. Required for re-embedding, absent from the saved-evidence runtime dependency chain. |
| `reports/final-research/incumbent.joblib` | Research head SHA-256 `310253b0968979bffe51d41880d3f99e459044ecb3306c7cfffa8769e880c37e`. |
| `reports/final-research/linear_svm.joblib` | Research challenger SHA-256 `44cd258ca22405f224c9bd5ff28dcb661cd088b84ca91b2bbbd7dd67abb5235d`. |

## Slides and release gates

The [mechanical NO_GO slide](../../reports/mechanical-ablation/defense-no-go.pptx) and [GO contingency slide](../../reports/mechanical-ablation/defense-go-contingency.pptx) are the two tracked PPTX files. The full deck has not been created. Preserve these provisional identifiers for later planning:

| Proposed ID | Time | Topic |
|---|---|---|
| P01 | 0:00–0:45 | 研究问题 |
| P02 | 0:45–1:35 | 系统架构 |
| P03 | 1:35–3:00 | 真实数据与泛化评估 |
| P04 | 3:00–4:10 | 预测可靠性与消融 |
| P05 | 4:10–5:25 | 复采决策 |
| P06 | 5:25–7:15 | 现场 CPU 推理与历史离线回放 |
| P07 | 7:15–8:00 | 结论与证据边界 |

WP1B owner review, WP4 indexing, WP4B preparation and WP5 local release checks are documented. Open gates are a full deck, final slide-by-slide verification, spoken timing, and venue playback on the actual laptop and projector. Existing documentation mixes historical experiment commands with verification instructions. Later release work should distinguish them without executing any research commands here.

`git worktree list --porcelain`, `git status --short --branch --untracked-files=all`, `git rev-parse`, `git ls-files`, `Get-FileHash` and read-only JSON inspection completed successfully. The branch/worktree creation exited 0. The earlier loader inventory exited 0. No model fitting, scientific evaluation, automated test run, live browser inference, fallback playback, staging or commit was performed in this package. The [WP1 audit](research_integrity_audit.md) and [candidate claims](approved_claims.md) are the next review inputs.

## Documentation validation

A read-only Python check resolved 38 distinct local link targets across the three deliverables, rehashed all 12 protected artifacts, and checked the recorded status names and cohort dimensions against the JSON and CSV records. The check exited 0 after correcting an initial helper error that selected the audit file instead of this reconnaissance file for digest extraction. That helper failure did not reflect an evidence discrepancy. The tracked and staged diffs were empty. The original checkout's .gitignore hash matched its pre-creation value, and the two prior research worktrees remained clean.
