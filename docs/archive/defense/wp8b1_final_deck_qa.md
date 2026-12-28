# WP8B.1 · Final deck QA

**Branch:** `codex/touchguard-defense-prep`  
**HEAD:** `5d995cd17d5b823e914590a33e6405d37d900b94` (unchanged)  
**Final candidate PPTX:** `docs/defense/TouchGuard-Final-Defense.pptx`  
**Backup only:** `docs/defense/TouchGuard-Final-Defense.wp8b-pre.pptx` (pre-WP8B revision; do not present)  
**Git actions:** none staged / committed / pushed / merged

## 1. ACCEPT case provenance and verification

| Field | Result |
|---|---|
| Sequence | `0700170__p3__s2` |
| In default demo subjects? | **Yes** (`example=accepted`) |
| Synthetic / fixture? | **No.** Manifest `layout=archive`; 16 real RCT frames under `materials/material_0700170/.../sensor_2/contact_frames/` |
| Saved ledger | `ACCEPT`, Plastic/Rubber, estimated_error `0.5026931498403344`, abstain_cost `0.6` |
| Fresh live path | `DemoData.live(sid, 0.50)` → mode `local inference from recorded input` |
| Live result | **ACCEPT**, Plastic/Rubber, estimated_error exact match (delta `0.0`), flagged `0/16` |
| Model identity | `frame_mean`; `model_sha256=d9c80ab6...6739`; selection `2de436fe...8966` |
| Classification | **Fresh CPU inference on recorded RCT frames**, agreeing with the saved CPU ledger |

Receipt/provenance artifact: `_wp8b1_qa/accept_0700170_p3_s2.json` (local QA scratch).

**Presentation decision:** Keep ABSTAIN (`0700000__p4__s1`) as the primary screenshot. Mention the verified ACCEPT case on P06 footer only: `0700170__p3__s2`.

## 2. Rendering QA (PowerPoint Export)

All 12 slides were exported via Microsoft PowerPoint COM to PNG (`_wp8b1_qa/slides/slide01.png` … `slide12.png`). Chinese fonts rendered (Microsoft YaHei observed). Speaker notes present and associated for all 12 slides.

### Issues found → fixes applied

| Slide | Issue | Fix |
|---|---|---|
| P02 | `研究支路（另一模型）` overflowed narrow label box | Shortened to `研究支路` |
| P05 | Long utility line (`…−3.64 pp`) bled into `NO_CANDIDATE` column (looked like double-print) | Split/shorten: `净效用 −3.64 pp · 点估计 +1.36` and cost/break-even line |
| P06 | Sequence IDs and `暂缓接受` truncated at 34 pt | Shorten labels; move ACCEPT ID to full-width footer; `决定：ABSTAIN` |
| P07 | `拟议路线（未完成）` cramped/overlapping in label column | Heading → `拟议路线` |
| P01 | Positioning sentence slightly over box width | Shortened to fit |

### Post-fix visual status by slide

| Slide | Status |
|---|---|
| P01 | OK — title intact; full RCT source frame; Chinese clear |
| P02 | OK — workflow readable; research branch distinct |
| P03 | OK — numbers/interval chart readable |
| P04 | OK |
| P05 | OK after overflow fix — `NO_CANDIDATE` clean; −3.64 and +1.36 visible |
| P06 | OK after truncation fixes — ABSTAIN full; ACCEPT ID on footer |
| P07 | OK — roadmap shows **软件**可行性（已完成） |
| A01–A05 | OK — tables readable; appendix fonts consistent |

No scientific numbers were changed. No research artifacts / model code / inference logic edited.

## 3. Speaker-note timing findings

Allocated windows still sum to **480 s (8:00)**.

Planning estimate at **200 Chinese chars/min** (not a spoken rehearsal):

| Slide | Alloc | Spoken chars (notes body) | Est. @200 cpm |
|---|---:|---:|---:|
| P01 | 45 s | 150 | 45.0 s |
| P02 | 50 s | 204 | 61.2 s |
| P03 | 85 s | 301 | 90.3 s |
| P04 | 70 s | 225 | 67.5 s |
| P05 | 75 s | 222 | 66.6 s |
| P06 | 110 s | 363 | 108.9 s |
| P07 | 45 s | 147 | 44.1 s |
| **Total** | **480** | | **≈483.6 s** |

Findings:
- P01/P07 notes were denser than their 45 s windows; trimmed in PPTX notes and `speaker_notes_zh.md`.
- P02/P03 remain slightly above alloc on paper; rely on tighter delivery / skip optional clauses.
- P06 is interaction-heavy; keep to the fixed click script; ACCEPT mention is optional.
- Risk of misunderstanding: 74.18% as overall error; 0/16 as fully reliable; Sparsh rescue/harm as live CPU — notes already counter these.

**No timed spoken rehearsal was performed.**

## 4. Backup / release hygiene

| File | Role |
|---|---|
| `docs/defense/TouchGuard-Final-Defense.pptx` | **Intended final candidate** |
| `docs/defense/TouchGuard-Final-Defense.wp8b-pre.pptx` | **Backup only** (pre-WP8B industrial revision) |

Do not open the `wp8b-pre` file as the defense deck. No duplicate “final” name exists beyond this pair.

## 5. Remaining venue risks (not claimed ready)

- Defense laptop + projector display of this PPTX: **pending**
- Live demo + offline fallback on venue machine: **pending**
- Actual 8-minute spoken rehearsal with stopwatch: **pending**
- Owner-local RCT/model paths must be available for live inference

## 6. Worktree status (expected)

Uncommitted / untracked defense docs and PPTX only. HEAD remains `5d995cd…`. Nothing staged.
