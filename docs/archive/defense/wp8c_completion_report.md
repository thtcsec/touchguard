# WP8C · Completion report

**Work package:** Final Defense Readiness & Rehearsal  
**Inspection date:** 2026-12-09  
**Defense target date:** 2026-12-19

## Branch and HEAD

| Field | Value |
|---|---|
| Branch | `codex/touchguard-defense-prep` |
| HEAD | `5d995cd17d5b823e914590a33e6405d37d900b94` |
| Changed by WP8C? | **No** (HEAD unchanged) |
| Staged / committed / pushed / merged / rebased? | **None** |

## Files inspected

- `docs/defense/TouchGuard-Final-Defense.pptx` (SHA-256 `37c017e1ef3c59926257958778c9cabf1e36303c40fcf956e2b9dc305d075125`, mtime 2026-12-09 21:41:21 — unchanged since WP8B.1)
- `docs/defense/TouchGuard-Final-Defense.wp8b-pre.pptx` (backup only)
- `docs/defense/speaker_notes_zh.md`
- `docs/defense/wp8b_revision_report.md`
- `docs/defense/wp8b1_final_deck_qa.md`
- `docs/defense/demo_data_provenance.md`
- `docs/defense/wp6_demo_recovery_card.md`
- `docs/defense/wp6_hardware_validation.md`
- `docs/defense/demo_timing.md` (pre-update text reviewed; then synced)
- `docs/defense/release_audit_wp5.md`
- `docs/defense/demo_verification_wp3.md` (via checklist provenance)
- `docs/defense/operator_decision_receipt_implementation.md` (via checklist provenance)
- `docs/defense/research_integrity_audit.md` (WP7 reconciliation section)
- `docs/defense/judge_questions.md` (referenced for Q&A readiness)
- Local presence of `.cache/wp5-20261208/*` and `.cache/operator-receipt/*`
- Owner-local asset path existence for RCT/manifest/model

## Working-tree changes from WP8C

| Path | Action |
|---|---|
| `docs/defense/wp8c_rehearsal_plan.md` | **Created** |
| `docs/defense/wp8c_final_readiness_checklist.md` | **Created** |
| `docs/defense/wp8c_completion_report.md` | **Created** (this file) |
| `docs/defense/demo_timing.md` | **Minimal sync** to current P06 notes + recovery card (receipt steps, Sparsh attribution, failure table) |

**Chinese slide deck:** not redesigned; no slide content edit in WP8C.  
**Research artifacts / metrics / locks / model weights / evaluation scripts:** **not modified.**

Pre-existing dirty/untracked defense files from WP8B/WP8B.1 remain in the worktree (PPTX, provenance docs, earlier defense Markdown edits). WP8C did not stage them.

## Narrative audit findings (P01–P07)

Audited against the **current** PPTX text and speaker notes.

| Requirement | Result |
|---|---|
| Registered title `触觉材料识别与复采决策` unchanged | **OK** (P01) |
| Application scenario explicitly proposed, not Goertek deployment | **OK** (`拟议应用` / notes) |
| CPU `frame_mean` vs Sparsh vs offline replay distinguished | **OK** (P02/P03/P06) |
| 42.47% retains matched-majority + interval caveat | **OK** (P03: +4.82; [−8.616, +18.438]; 跨零) |
| Calibration NLL/ECE ≠ max-prob error ranking | **OK** (P04) |
| Rescue/harm attributed to Sparsh research ledger | **OK** (P05/P06) |
| NO_CANDIDATE not framed as “reacquisition never helps” | **OK** on slides; careful spoken phrase listed in rehearsal plan |
| 74.18% not overall model error | **OK** (`非总体错误率`) |
| 0/16 not proof of correctness | **OK** (`≠完全可靠`) |
| 1.36 pp / 0.0136 assumption-dependent | **OK** (P05 notes) |
| Roadmap marked future work | **OK** (P07 `拟议路线`; only step 1 completed) |
| One message per slide / logical progression | **OK** |

No new scientific claims added. No unsupported industrial benefits added.

## Timing risks

| Item | Status |
|---|---|
| Allocated windows sum | 480 s |
| Spoken stopwatch rehearsal | **NOT PERFORMED** |
| Notes-density planning (WP8B.1 @200 cpm) | ≈483.6 s after trim — planning only |
| Highest operational risk | P06 interaction density; P02/P03 slightly above paper alloc if fully expanded |

Mitigation: use must-say / optional split in `wp8c_rehearsal_plan.md`.

## Demo readiness status

| Scope | Status |
|---|---|
| Prep-host software path (WP3/WP5/WP8B.1) | Documented **PASS** with dated provenance |
| ACCEPT case fresh CPU verification | **PASS** on prep host (WP8B.1) |
| Defense laptop | **PENDING** |
| Projector | **PENDING** |
| Venue network | **PENDING** |
| Human 8-minute spoken rehearsal | **PENDING** |

## Hardware / venue checks still pending

All WP6 H01–H09 remain **PENDING** on the actual defense laptop and projector. WP8C checklist sections B–E capture them without converting prep-host evidence into venue passes.

## Fixes made

1. **`demo_timing.md`** — synced outdated P06 runbook with current receipt steps, Sparsh attribution language, and recovery actions (documentation only).
2. **Created** rehearsal plan + readiness checklist + this report.

No PPTX redesign. No scientific number changes.

## Explicit confirmations

- No research datasets, checkpoints, experiment outputs, evaluation scripts, metrics, selection locks, or scientific claims were changed.
- Registered title unchanged.
- No implication that proposed industrial applications are deployed.
- No fabricated hardware, venue, or spoken-rehearsal validation.
- Nothing was staged, committed, pushed, merged, rebased, or cherry-picked.
- WP8C definition of done: readiness plan, rehearsal plan, and completion report exist; P01–P07 audited; unverified operational requirements marked **PENDING**.

## Deliverables

| Deliverable | Path |
|---|---|
| Rehearsal plan | `docs/defense/wp8c_rehearsal_plan.md` |
| Readiness checklist | `docs/defense/wp8c_final_readiness_checklist.md` |
| Completion report | `docs/defense/wp8c_completion_report.md` |
| Updated demo runbook | `docs/defense/demo_timing.md` |
