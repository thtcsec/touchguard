# WP11 · Chinese–English README parity audit

**Artifacts:** `README.md` (English, WP10-updated) · `README.zh-CN.md` (Simplified Chinese)

## Section-by-section checklist

| Topic | EN location | ZH location | Agreement |
|---|---|---|---|
| Project scope: offline predict/abstain/reacquire; not deployed product | Current status + boundaries | §1–2, §11 | Pass |
| Sparsh 42.47% / 141/332 / macro-F1 0.3556 | Current research status | §1 table, §6.1 | Pass |
| Majority 37.65% | Current research status | §1, §6.1 | Pass |
| Paired 95% interval −8.616 to +18.438 pp; no superiority | Current research status | §1, §6.1 | Pass |
| Temperature scaling: NLL/ECE improve; error AUROC does not | Current research status + approved claims | §6.1 | Pass |
| Geometry NO_GO; mechanical NO_GO | Current research status | §1, §6.2 | Pass |
| Replay 7 rescued / 5 harmed; retrospective only | Current research status | §1, §6.2, §7 | Pass |
| NO_CANDIDATE = validation screen, not “never helps” | Current research status | §1, §6.2, §7 | Pass |
| Assumption-dependent utility / break-even caveats | Boundaries + ZH §6.2 | §6.2 | Pass |
| VidTouch descriptive / underpowered | Current research status | §4, §11 | Pass |
| Physical deployment not evaluated | Multiple | §1, §11 | Pass |
| CPU demo = `frame_mean`; Sparsh saved evidence separate | Current status + demo section | §3, §8 | Pass |
| Historical baselines labelled (sequence-split / early category / position demo) | Earlier layers + category historical | §5, §6.3 | Pass |
| Setup / pytest / serve-demo commands | Setup, Tests, Local sequence demonstrator | §8–9 | Pass |
| Dataset path expectations; MD5; no raw data in Git | Data provenance + How to run | §4, §9–10 | Pass |
| Licensing: no TG license; RCT CC BY 4.0 / Apache-2.0; Sparsh CC BY-NC | Data provenance | §13 | Pass |
| Industrial screening = proposed scenario only | Boundaries | Intro, §11 | Pass |
| Cross-link EN ↔ ZH | Link to README.zh-CN.md | Link to README.md | Pass |

## Terminology decisions

| English | Chinese / retained term |
|---|---|
| catalog-blocked | 目录阻断（catalog-blocked） |
| reacquire / reacquisition | 复采 |
| abstain / abstention | 弃权 |
| frame_mean | 保留英文标识符 |
| Sparsh / RCT / VidTouch | 保留英文专名 |
| NO_GO / NO_CANDIDATE | 保留英文状态码并解释 |
| macro-F1 / NLL / ECE / AUROC | 保留英文缩写 |
| operator decision receipt | 保留英文或语境翻译为操作员决策回执 |

## Non-literal differences (acceptable)

- ZH uses a numbered 13-section academic structure; EN keeps historical layered narrative.
- ZH compresses CLI examples; EN retains fuller PowerShell sequences.
- Both agree on all locked metrics and non-claims.
