# WP11 · Completion report

## Source files inspected

- `README.md` (post–WP10 evidence alignment)
- `docs/final_research_results.md`, `reports/final-research/metrics.json` (via documented values)
- `docs/defense/approved_claims.md`
- `docs/defense/research_integrity_audit.md` (prior defense package)
- `docs/competitive_upgrade_report.md` / `docs/competitive_upgrade_reproduce.md` (license & reproduce boundaries)
- `docs/data_audit.md`, `.gitignore`, `requirements.txt`
- Demo launch path: `python -m touchguard serve-demo`

## Chinese README structure

Created `README.zh-CN.md` with sections: 项目简介；研究问题与目标；系统架构；数据集与数据来源；模型与实验设计；实验结果；可靠性与复采决策；软件演示；环境配置与运行方法；复现实验；当前能力与局限；后续研究计划；许可证与引用方式.

## Terminology

See `wp11_chinese_readme_audit.md`. Standard English identifiers (`frame_mean`, Sparsh, NO_CANDIDATE, metric acronyms) retained.

## Metric and caveat verification

All WP11 mandated boundaries included: 42.47% / 37.65% / interval spanning zero; calibration vs error-ranking; geometry & mechanical NO_GO; 7/5 replay; NO_CANDIDATE meaning; assumption-dependent utility notes; VidTouch underpowered; no physical deployment; CPU vs Sparsh demo labelling.

## Link and command validation

- Internal Markdown links point at existing repo-relative paths used by the English README.
- Commands match English README / final-research reproduction docs (PowerShell + `PYTHONPATH=src`).
- No local Windows absolute paths or credentials included.

## English–Chinese parity

Parity checklist: **Pass** (see `wp11_chinese_readme_audit.md`). Not a literal translation; metrics, scope, limits, demo behaviour, install, and licensing agree.

## Remaining limitations

- Full Sparsh reproduction still requires owner-local encoder/caches not shipped in Git.
- Venue hardware / projector checks remain outside README claims.
- Repository software license still undeclared (documented explicitly in both languages).
