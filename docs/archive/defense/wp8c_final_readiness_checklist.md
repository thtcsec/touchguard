# WP8C · Final defense readiness checklist

**Defense date target:** 2026-12-19  
**Branch / HEAD inspected:** `codex/touchguard-defense-prep` @ `5d995cd17d5b823e914590a33e6405d37d900b94`  
**Final deck candidate:** `docs/defense/TouchGuard-Final-Defense.pptx`  
**PPTX SHA-256 (WP8C inspect):** `37c017e1ef3c59926257958778c9cabf1e36303c40fcf956e2b9dc305d075125`  
**WP8C inspection date:** 2026-12-09

Rule: a check is **PASS** only with dated evidence from the named machine. Earlier reports are provenance, not automatic pass-through.

Status vocabulary: **PASS** · **FAIL** · **PENDING** · **N/A**

---

## A. Verified on preparation machine

These records refer to the Windows preparation host used in WP3/WP5/WP8B.1. They do **not** certify the defense laptop or venue.

| ID | Check | Status | Provenance / date |
|---|---|---|---|
| A01 | Fresh CPU inference on recorded RCT examples (loopback) | **PASS** (prep host) | [WP3](demo_verification_wp3.md#verification-runs) 2026-12-08; [WP5](release_audit_wp5.md#demo-recovery-and-local-release-files) 2026-12-08 |
| A02 | Primary case `0700000__p4__s1` @ 50% → Plastic/Rubber, ABSTAIN, 0/16, ~74.18% | **PASS** (prep host) | WP3/WP5; receipt docs |
| A03 | ACCEPT case `0700170__p3__s2` fresh CPU on recorded frames | **PASS** (prep host) | WP8B.1 live `DemoData.live` 2026-12-09; `_wp8b1_qa/accept_0700170_p3_s2.json` |
| A04 | CPU replay vs Sparsh research attribution separable in UI | **PASS** (prep host) | WP3 Sparsh provenance; WP5 offline Sparsh panel |
| A05 | Operator Decision Receipt + JSON export (prep host) | **PASS** (prep host) | [operator_decision_receipt_implementation.md](operator_decision_receipt_implementation.md#executed-checks) |
| A06 | Stale-result clearing after failed inference (prep host) | **PASS** (prep host) | Receipt implementation executed checks; WP6 H05 prep-machine evidence |
| A07 | Server-stopped offline HTML fallback (prep host) | **PASS** (prep host) | WP3 standalone fallback; WP5 offline Edge check |
| A08 | External network isolation behavior of guarded launcher (prep host) | **PASS** (prep host) | WP3 network probe block; WP5 guarded launcher |
| A09 | Owner-local RCT extract, manifest, CPU checkpoint available to this host | **PASS** (prep host paths) | WP0 inventory; WP8B.1/WP8C path existence checks on `D:\tu_projects\touchguard\...` |
| A10 | Full 12-slide PPTX opens; Chinese notes present; WP8B.1 render QA | **PASS** (prep host) | WP8B.1 PowerPoint PNG export 2026-12-09; WP8C re-extract SHA above |
| A11 | Narrative claim boundaries on P01–P07 (title, proposed app, Sparsh≠CPU, caveats) | **PASS** (document audit) | WP8C Phase 2 audit of live PPTX text/notes 2026-12-09 |

Local release files observed present under defense worktree during WP8C:

- `.cache/wp5-20261208/Start-TouchGuard-Live.ps1`
- `.cache/wp5-20261208/TouchGuard-Offline-Replay.html`
- `.cache/operator-receipt/TouchGuard-Offline-Replay-Receipt.html`

---

## B. Still requires the actual defense laptop

| ID | Check | Status | Notes |
|---|---|---|---|
| B01 | Fresh CPU inference on defense laptop with owner assets / correct paths | **PENDING** | WP6 H01 |
| B02 | CPU vs Sparsh attribution on defense laptop UI | **PENDING** | WP6 H02–H03 |
| B03 | Receipt JSON export on defense laptop | **PENDING** | WP6 H04 |
| B04 | Failed-inference stale clearing on defense laptop | **PENDING** | WP6 H05 |
| B05 | Server-stopped offline HTML on defense laptop | **PENDING** | WP6 H06 |
| B06 | Guarded launcher self-check on defense laptop | **PENDING** | WP6 H07 |
| B07 | Chinese font glyphs render in PowerPoint + browser on that OS image | **PENDING** | Part of WP6 H08 |
| B08 | Backup copy of PPTX, both HTML fallbacks, and required local data on that laptop | **PENDING** | Copy + hash verify against prep artifacts |

---

## C. Still requires projector / display verification

| ID | Check | Status | Notes |
|---|---|---|---|
| C01 | PPTX readability at judge distance (P01 image, P03 interval, P05 numbers, P06 screenshot) | **PENDING** | WP6 H08 |
| C02 | Browser demo zoom without horizontal scroll; mode labels legible | **PENDING** | WP6 H08 |
| C03 | Minus signs / slashes / 74.18% / NO_CANDIDATE readable on projected colors | **PENDING** | Venue display |

Prep-host headless 1024×768 check exists in WP6 notes but is **not** a projector pass.

---

## D. Still requires venue / network verification

| ID | Check | Status | Notes |
|---|---|---|---|
| D01 | Venue Wi-Fi policy / offline rehearsal with loopback-only live path | **PENDING** | WP6 H07 |
| D02 | External browser requests remain blocked under venue conditions | **PENDING** | Do not disable loopback when testing live |
| D03 | Power, adapters, display mode, backup clicker/cables | **PENDING** | Operational, not in repo |

---

## E. Requires human rehearsal

| ID | Check | Status | Notes |
|---|---|---|---|
| E01 | Eight-minute stopwatch spoken rehearsal with final PPTX | **PENDING** | WP5 timed browser run ≠ spoken; WP8B.1 notes density estimate ≠ rehearsal |
| E02 | Three consecutive P06 walkthroughs (live and at least one fallback) | **PENDING** | WP6 H09 |
| E03 | Download-failure recovery wording practiced | **PENDING** | Recovery card |
| E04 | Q&A drill using `judge_questions.md` (4 minutes) | **PENDING** | Human |

Use [wp8c_rehearsal_plan.md](wp8c_rehearsal_plan.md) for must-say / optional lines.

---

## Backup pack (to assemble before venue)

| Item | Path / action | Status |
|---|---|---|
| Final PPTX | `docs/defense/TouchGuard-Final-Defense.pptx` | Present in worktree |
| Pre-WP8B backup PPTX | `docs/defense/TouchGuard-Final-Defense.wp8b-pre.pptx` | Present; **do not present** |
| Offline HTML A (receipt) | `.cache/operator-receipt/TouchGuard-Offline-Replay-Receipt.html` | Present on prep host |
| Offline HTML B (WP5) | `.cache/wp5-20261208/TouchGuard-Offline-Replay.html` | Present on prep host |
| Live launcher | `.cache/wp5-20261208/Start-TouchGuard-Live.ps1` | Present on prep host |
| Owner RCT + manifest + CPU model | Owner checkout paths | Present on prep host; **must be re-verified on defense laptop** |
| Recovery card print/PDF | `wp6_demo_recovery_card.md` | Doc present |

---

## Sign-off grid (fill on venue day)

| Block | Initials | Date | Result |
|---|---|---|---|
| A prep-host baseline reviewed | | | |
| B defense laptop | | | |
| C projector | | | |
| D venue/network | | | |
| E spoken rehearsal | | | |

**WP8C does not claim venue readiness.** Remaining B–E items stay **PENDING** until executed on the actual equipment with human timing.
