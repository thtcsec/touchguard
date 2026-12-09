# WP10 · Integration report

**Status:** merge completed and verified on 2026-12-09.

## Starting state

| Item | Value |
|---|---|
| Starting defense HEAD (pre-WP10 package commit) | `5d995cd17d5b823e914590a33e6405d37d900b94` |
| Defense HEAD merged into `main` | `83be27326847ff50f819d23ae3c705204b52e450` |
| Starting `main` | `35d71173ec5408fecc4b3dcc0e797eb8e3f77ebf` |
| PR | [#1](https://github.com/thtcsec/touchguard/pull/1) (draft → ready → **MERGED**) |
| Strategy | Non-destructive **merge commit** into `main`; no squash; no rebase of project history; no force-push; defense branch retained |

## Branch topology

```
main (35d7117)
  └── codex/touchguard-defense-prep (32+ commits including WP8–WP11 package)
```

`main` was a strict ancestor; no unique main-side commits to reconcile.

## Commit preservation

Original authorship and intermediate research commits retained via merge commit. Defense PPTX, WP8B–WP9.1 docs, English README evidence alignment, Chinese README, and maintenance audits added as new commits on the defense branch before merge.

## Files added / modified (WP10–WP11 package)

**Added (representative):**

- `docs/defense/TouchGuard-Final-Defense.pptx` (+ WP8B backup)
- WP8B / WP8C / WP9 / WP9.1 defense Markdown package
- `docs/defense/demo_data_provenance.md`
- `docs/maintenance/wp10_repository_state.md`
- `docs/maintenance/wp10_consolidation_audit.md`
- `docs/maintenance/wp10_integration_report.md`
- `docs/maintenance/wp11_chinese_readme_audit.md`
- `docs/maintenance/wp11_completion_report.md`
- `README.zh-CN.md`

**Modified:**

- `README.md` (current Sparsh status; historical baselines labelled)
- Synced defense Markdown (`approved_claims`, timing, integrity, notes, …)

**Not staged:** `_wp8b1_qa/` (local PowerPoint QA scratch)

**Deleted:** none (no research provenance deletion)

## Tests executed

| Check | Result |
|---|---|
| `python -m pytest -q` (`PYTHONPATH=src`, project venv) | **86 passed, 8 skipped** (2026-12-09) |
| CI workflows | **None present**; recommended future minimal pytest workflow |
| PPTX redesign | Not re-run in WP10; prior WP9.1 integrity retained |
| Browser / demo live launch | Not re-executed in WP10 (prior WP3/WP5 local verification documented under `docs/defense/`) |

## Research provenance

Raw RCT archive, joblib models, Sparsh checkpoints remain gitignored and local. Committed reports under `reports/` and protocols under `docs/` preserved. Consolidation audit records no destructive cleanup.

## Outstanding repository debt

- No GitHub Actions CI yet
- TouchGuard software license still undeclared
- Large owner-local artifacts required for full Sparsh reproduction
- Venue hardware validation still pending per defense docs
- `_wp8b1_qa/` remains untracked local scratch

## Merge result

| Field | Value |
|---|---|
| Merge occurred | **yes** |
| Merged at (UTC) | `2026-12-09T15:38:03Z` |
| Merge commit (PR #1 into `main`) | `f8af394a0c37251a963bcbbbd891f8c0dfa97405` |
| Second parent (package tip) | `83be27326847ff50f819d23ae3c705204b52e450` |
| Follow-up docs merge (PR #2) | `25d89c5ded0956810ec78c6b5ee02da6c461b830` |
| Verified on `main` | `README.zh-CN.md`, `docs/defense/TouchGuard-Final-Defense.pptx`, maintenance audits present |
| Defense branch deleted | **no** (`origin/codex/touchguard-defense-prep` retained) |
| Force-push | **not used** |
| History rewrite | **not performed** |
