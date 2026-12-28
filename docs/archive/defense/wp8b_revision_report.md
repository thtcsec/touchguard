# WP8B · Industrial positioning revision & data provenance audit

**Branch:** `codex/touchguard-defense-prep`  
**HEAD at start of WP8B:** `5d995cd17d5b823e914590a33e6405d37d900b94`  
**Worktree:** `C:/Users/Acer/.codex/worktrees/touchguard-defense-prep/touchguard`  
**Git actions:** none (no stage / commit / push / merge)

## Deliverables

| Item | Path |
|---|---|
| Revised deck | `docs/defense/TouchGuard-Final-Defense.pptx` |
| Pre-WP8B backup | `docs/defense/TouchGuard-Final-Defense.wp8b-pre.pptx` |
| Demo provenance | `docs/defense/demo_data_provenance.md` |
| Updated Mandarin notes | `docs/defense/speaker_notes_zh.md` |
| This report | `docs/defense/wp8b_revision_report.md` |

## A. Current branch and HEAD

Confirm with `git status` / `git rev-parse` at the end of the work session. Expected working branch remains `codex/touchguard-defense-prep`. Edits are uncommitted.

## B. P01 image provenance

| Field | Result |
|---|---|
| Original or synthetic? | **Original RCT recorded frame** (transformed for display) |
| Exact source file | `D:/tu_projects/touchguard/data/rct/rct_dataset/materials/material_0700000/tactile_data/position_4/sensor_1/contact_frames/depth_106.2.png` |
| Sequence / frame | `0700000__p4__s1`, demo middle preview index 8 of 16 (height-ordered) |
| Manifest MD5 | `8dd21cf17833e35a1b0da2140821a3f9` |
| Prior PPTX asset | Tall center-crop of that frame (548×720); center-crop MSE ≈ 16 vs source |
| WP8B transformation | Full source frame, 2× LANCZOS upscale to 1280×960 PNG; placed as 4:3 panel (no abstract tall crop) |
| Decision | **Replace** abstract crop with verified full source frame from the same sequence |

## C. Demo data provenance

| Topic | Finding |
|---|---|
| Real recorded vs synthetic | Default demo uses **recorded RCT** images. Synthetic RCT appears in **pytest fixtures only**. |
| Fresh CPU vs saved replay | `/infer` = fresh CPU `frame_mean`. Saved replay / `--export` = saved CPU probabilities. |
| Exact sequence IDs | `0700000__p2__s1`, `0700000__p4__s1`, `0700000__p1__s2`, `0700720__p2__s3`, `0700170__p3__s2` |
| Physical sensor | **Not connected** |
| ACCEPT case | Genuine ledger + demo example `0700170__p3__s2` (ACCEPT, estimated error ≈ 0.503 < 0.6) |

Details: [demo_data_provenance.md](demo_data_provenance.md)

## D. Slides changed and rationale

| Slide | Change | Why |
|---|---|---|
| P01 | Keep registered title; add proposed application + positioning sentence; replace cover image with full verified RCT frame; update caption/notes | Industrial framing without retitling; remove abstract crop |
| P02 | Clarify recorded-input → CPU → Accept/Abstain → review; separate Sparsh research branch | Prevent CPU/Sparsh conflation and live-sensor implication |
| P03 | Subtitle/notes stress Sparsh ≠ CPU demo model | Evidence readability; numbers unchanged |
| P04 | Unchanged scientific content | No authorized metric edits |
| P05 | Add 1.36 pp / break-even ≈ 0.0136 sensitivity labels; keep −3.64 and [−7.67, +0.56] | Requested sensitivity, explicitly descriptive |
| P06 | Clarify 74.18% is one-contact risk; 0 / 16 ≠ fully reliable; note Sparsh saved replay; mention reproducible ACCEPT example without replacing ABSTAIN screenshot | Demo honesty + optional ACCEPT provenance |
| P07 | Add labelled proposed validation roadmap and application boundary | Industrial relevance without claiming deployment |
| A01–A05 | Unchanged | Appendix evidence preserved |
| Speaker notes / `speaker_notes_zh.md` | Aligned with above; still ~8 minutes | Delivery consistency |

## E. Scientific claims changed

**None.** No new experiments, threshold tuning, lock edits, or verdict changes. `NO_GO` / `NO_CANDIDATE` preserved. Existing numeric claims retained.

## F. Validation results

Executed locally after revision:

| Check | Result |
|---|---|
| PPTX opens via `python-pptx` | **PASS** (12 slides) |
| Speaker notes present on all slides | **PASS** |
| Registered title present | **PASS** (`触觉材料识别与复采决策`) |
| Key scientific numbers still in deck/notes | **PASS** after restoring `0 / 16` wording |
| P01 image equals 2× verified source frame | **PASS** (MSE 0.0 vs LANCZOS 2× source) |
| ACCEPT case in CPU ledger / demo selection | **PASS** (`0700170__p3__s2`) |
| Visual layout / overflow in PowerPoint GUI | **NOT EXECUTED** on this pass (no PowerPoint GUI render) |
| Spoken rehearsal timing with stopwatch | **NOT EXECUTED** (notes windows still sum to 8:00) |
| Live demo re-run / venue hardware | **NOT EXECUTED** (out of WP8B scope; prior WP3/WP5 local checks remain the software baseline) |

## G. Remaining risks and unresolved questions

1. **Venue playback** of the revised PPTX on the defense laptop/projector is still pending.
2. **PowerPoint GUI overflow** was not visually QA’d in Microsoft PowerPoint; only structural/text extraction checks ran.
3. **Exact filed-document provenance** of the competition registration package remains **UNVERIFIED** (pre-existing caveat).
4. Cover frame `0700000__p4__s1` is a genuine but visually smooth Plastic/Rubber contact; other sequences may look more textured, but substituting a different sequence was rejected to keep provenance tied to the verified demo case.
5. Defense worktree does not itself contain `data/rct` / `reports/category/manifest.csv`; those owner-local paths must remain available for live demo.
6. Optional ACCEPT example is documented and reproducible in the demo dropdown, but was **not** added as a second screenshot to avoid overcrowding P06.

## Slide → evidence index mapping

| Slide | Claim IDs | Primary evidence locators |
|---|---|---|
| P01 | TG-01 | `approved_claims.md` TG-01; `demo_data_provenance.md` P01 image; owner confirmation |
| P02 | TG-01, TG-13 | `sprint_demo.py` live/replay; `selection_lock.json`; provenance doc |
| P03 | TG-02, TG-04 | `final-research/metrics.json`; split audit; selection lock |
| P04 | TG-05, TG-07, TG-08 | reliability metrics; geometry `NO_GO`; mechanical `NO_GO` |
| P05 | TG-09, TG-10 | `history/utility.json`; routing `NO_CANDIDATE` |
| P06 | TG-13, TG-09 | WP3/WP5 demo verification; CPU decisions; Sparsh utility examples |
| P07 | TG-02, TG-04, TG-09, TG-10, TG-13 | same as above + deployment boundary |
| A01 | TG-03 | finalist metrics historical vs catalog-blocked |
| A02 | TG-06 | selective risk / coverage metrics |
| A03 | TG-07, TG-08 | ablation intervals |
| A04 | TG-11 | real-data integration counts |
| A05 | TG-12 | VidTouch descriptive pilot |
