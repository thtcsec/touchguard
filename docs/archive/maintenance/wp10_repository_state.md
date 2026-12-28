# WP10 · Repository state (pre-integration)

**Inspection date:** 2026-12-09  
**Remote:** `https://github.com/thtcsec/touchguard.git`  
**Working tree:** `C:/Users/Acer/.codex/worktrees/touchguard-defense-prep/touchguard`

## Branch and HEAD

| Item | Value |
|---|---|
| Current branch | `codex/touchguard-defense-prep` |
| Local HEAD | `5d995cd17d5b823e914590a33e6405d37d900b94` |
| Remote tracking | `origin/codex/touchguard-defense-prep` (same OID at inspection) |
| `main` / `origin/main` | `35d71173ec5408fecc4b3dcc0e797eb8e3f77ebf` |
| Merge-base with `main` | `35d71173ec5408fecc4b3dcc0e797eb8e3f77ebf` |
| Commits ahead of `main` | **32** |
| Diff vs `main` | **295 files**, +450053 / −254 (includes large report artifacts) |

## PR #1

| Field | Value |
|---|---|
| URL | https://github.com/thtcsec/touchguard/pull/1 |
| Title | TouchGuard: Operator Decision Receipt and Final Defense Preparation |
| State | **OPEN** |
| Draft | **true** |
| Base | `main` |
| Head | `codex/touchguard-defense-prep` |
| Mergeable | **MERGEABLE** |
| Merge state | **CLEAN** |
| CI checks | **none reported** |
| Review decision | empty |

## Tags / releases

- Local tags: none listed
- GitHub releases: none listed at inspection

## CI

- No `.github/workflows/*` present in this checkout
- Recommendation (future): minimal pytest workflow on push/PR; not invented in WP10 solely to decorate the PR

## Working-tree delta since HEAD `5d995cd`

### Modified (tracked)

- `docs/defense/approved_claims.md`
- `docs/defense/claim_review_decisions.md`
- `docs/defense/demo_timing.md`
- `docs/defense/evidence_index.md`
- `docs/defense/repository_reconnaissance.md`
- `docs/defense/research_integrity_audit.md`
- `docs/defense/speaker_notes_zh.md`

### Untracked (must not be discarded)

Defense package additions from WP8B–WP9.1, including:

- `docs/defense/TouchGuard-Final-Defense.pptx`
- `docs/defense/TouchGuard-Final-Defense.wp8b-pre.pptx` (backup)
- Provenance / readiness / mock-defense Markdown under `docs/defense/`
- Local QA scratch `_wp8b1_qa/` (**do not commit**; keep local)

## Local branches of note

| Branch | Tip (observed) | Role |
|---|---|---|
| `main` | `35d7117` | Feasibility prototype baseline |
| `codex/touchguard-defense-prep` | `5d995cd` | Canonical defense + research integration candidate |
| `codex/touchguard-final-research` | `ac749ad` | Ancestor of defense prep (worktree elsewhere) |
| `codex/touchguard-mechanical-ablation` | `c6fbf2b` | Mechanical NO_GO lock preservation |
| `codex/touchguard-competitive-upgrade` | `a74e185` | Competitive upgrade results |

## `.gitignore` highlights

Ignores: `.venv/`, `.cache/`, `data/raw|demo|rct/`, `*.zip`, model binaries (`*.joblib`, `*.pt`, …), large report extracts/manifests, demo frame copies.

Raw RCT archive and checkpoints are intentionally **local-only**.

## Integration implication

PR #1 currently points at `5d995cd` and **does not yet include** the uncommitted WP8B–WP9.1 defense documentation/PPTX. Those materials must be committed on the defense branch and pushed before a complete merge into `main`, without discarding working-tree work.
