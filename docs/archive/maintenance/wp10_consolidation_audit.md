# WP10 · Consolidation audit

**Branch audited:** `codex/touchguard-defense-prep` @ `5d995cd` (+ uncommitted WP8–WP9.1)  
**Target:** `main` @ `35d7117`

## Classification of repository contents

### 1. Canonical source code

| Path | Notes |
|---|---|
| `src/touchguard/` | CLI, demo server, category/Sparsh pipelines, replay/budgeted tools |
| `tests/` | Synthetic unit/integration tests |
| `configs/default.yaml` | Default configuration |
| `pyproject.toml`, `requirements.txt` | Packaging / deps |

**Action:** Retain. No deletion.

### 2. Research datasets and provenance

| Path | Notes |
|---|---|
| `data/raw/`, `data/rct/`, `data/demo/` | Gitignored; owner-local RCT (~9.23 GB) and demo subset |
| `docs/data_provenance.md`, `docs/demo_data_provenance.md` | Provenance documentation |
| Manifests under `reports/` | Many large manifests gitignored; committed summaries retained |

**Action:** Do **not** add raw RCT zip or full extracted frames to Git. Preserve provenance docs.

### 3. Model checkpoints and generated model artifacts

| Path | Notes |
|---|---|
| `reports/category/model/*.joblib` | Gitignored; frozen CPU `frame_mean` model local |
| Sparsh encoder / probe weights | Owner-local; not redistributed in Git |

**Action:** Keep ignore rules. Document paths in README; do not force-commit binaries.

### 4. Experiment outputs and evaluation reports

| Path | Notes |
|---|---|
| `reports/final-research/` | Catalog-blocked Sparsh metrics, CSV, figures |
| `reports/category/`, `reports/replay/`, `reports/budgeted/` | Historical + current experiment summaries |
| `docs/final_research_results.md`, `docs/category_feasibility_report.md`, etc. | Narrative evidence |

**Action:** Retain. Historical sequence-split and early prototype reports stay as labelled baselines; do not delete for “cleanliness.”

### 5. Defense materials and presentation artifacts

| Path | Notes |
|---|---|
| `docs/defense/*.md` | Claims, Q&A, scripts, timing, integrity |
| `docs/defense/TouchGuard-Final-Defense.pptx` | Final Chinese deck (WP9.1 SHA verified earlier) |
| `docs/defense/*.wp8b-pre.pptx` | Pre-WP8B backup |

**Action:** Commit onto defense branch before merge. Keep backup PPTX for provenance.

### 6. Documentation

| Path | Notes |
|---|---|
| `README.md` | English; needs evidence alignment (WP10 §4) |
| `docs/**` | Protocols, audits, defense, maintenance |

**Action:** Update outdated English claims only where contradicted by approved final research evidence. Chinese README is WP11.

### 7. Temporary files, caches, logs

| Path | Notes |
|---|---|
| `_wp8b1_qa/` | Local PowerPoint QA scratch (thumbnails, scripts) |
| `.venv/`, `.cache/` | Already ignored |
| `__pycache__/`, `*.pyc` | Ignored |

**Action:** Do **not** commit `_wp8b1_qa/`. Leave untracked. No destructive cleanup of user work.

### 8. Superseded or duplicated files

| Item | Assessment |
|---|---|
| Early feasibility / sequence-split narratives in README & category docs | Historical; label, do not delete |
| Multiple defense draft Markdown versions | Keep latest; older WP* reports are audit trail |
| Pre-WP8B PPTX backup | Duplicate of prior deck state; keep as backup, not delete |

**Action:** No mass deletion. Relabel outdated claims in README.

### 9. Historical files required for reproducibility

- Frozen split/eval JSON under `reports/category/` and `reports/final-research/`
- Replay / budgeted compact summaries
- Protocol Markdown under `docs/`

**Action:** Preserve all.

## Proposed changes (WP10)

| Change | Path | Why safe | Reference check |
|---|---|---|---|
| Commit defense package | `docs/defense/*` (excl. `_wp8b1_qa`) | Completes PR #1 content; no history rewrite | Linked from defense index docs |
| Add maintenance reports | `docs/maintenance/wp10_*.md` | Audit trail only | New |
| Update English README | `README.md` | Align with approved Sparsh / caveat claims | Cross-check `docs/final_research_results.md`, `docs/defense/approved_claims.md` |
| Do **not** delete experiments | `reports/**`, historical docs | Provenance | — |
| Do **not** force-add datasets/models | `data/**`, `*.joblib` | Size/license/policy | `.gitignore` |
| Do **not** rewrite Git history | — | Authorship preserved | — |

## Destructive operations

**None proposed.** No deletions of research provenance, no force-push, no branch deletion after merge, no squash of the 32-commit history.

## Integration strategy recommendation

1. Defense branch `codex/touchguard-defense-prep` is the **canonical** integration branch (contains final research + defense prep ancestry).
2. `main` is a strict ancestor (`35d7117`); no unique `main` commits to reconcile.
3. Prefer a **merge commit** (non-destructive) into `main` via PR #1 after: commit WP8–WP9.1 materials, update README, push, undraft if required, confirm MERGEABLE/CLEAN.
4. Do **not** squash or rebase the project history solely to shrink the PR.
5. Leave defense branch intact after merge.
