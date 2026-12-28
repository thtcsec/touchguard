# WP9.1 · Language and timing report

**Branch:** `codex/touchguard-defense-prep`  
**HEAD:** `5d995cd17d5b823e914590a33e6405d37d900b94`  
**PPTX:** Chinese slides unchanged (not modified in WP9.1)  
**Spoken rehearsal:** **NOT PERFORMED** — all durations below are paper estimates only.

Deliverables:

- `wp9_1_english_oral_script.md`
- `wp9_1_english_qa.md`
- this report

---

## 1. Terminology choices

| Prefer in English speech | Avoid / why |
|---|---|
| **reacquisition** (second recorded contact / policy to request another contact) | “resampling” alone — ambiguous with statistical resampling |
| **abstain / Accept** | Soft paraphrases that hide the policy action |
| **recorded RCT frames** / **recorded tactile input** | “live sensor,” “on-robot capture” for the demo path |
| **LIVE CPU INFERENCE ON RECORDED DATA** | “real-time factory sensing” |
| **saved Sparsh research evidence** | “the model we just ran” for rescue/harm |
| **OFFLINE RECORDED REPLAY** | “we just computed this offline” |
| **catalog ID** (grouping proxy) | “independent physical specimen” without caveat |
| **point estimate** / **interval crosses zero** | “significantly better than majority” |
| **NO_GO** / **NO_CANDIDATE** (keep as proper status labels) | “failed forever” / “material class NO_CANDIDATE” |
| **proposed application** / **proposed roadmap** | “deployed at Goertek,” “production-ready” |
| **estimated classification error for this contact** | “model error rate is 74%” |
| **assumption-dependent** (for 1.36 pp / 0.0136) | “industrial break-even threshold” |

Registered Chinese title on the slide stays **TouchGuard：触觉材料识别与复采决策**. Spoken English may gloss it once as “tactile material recognition and reacquisition decision-making,” then use **TouchGuard**.

Keep product/model tokens as in the UI: `frame_mean`, Sparsh, RCT, Plastic/Rubber, ABSTAIN.

---

## 2. Difficult phrases and pronunciation notes

| Phrase | Tip |
|---|---|
| reacquisition | ree-ak-wih-ZISH-un — stress “zi”; do not say “re-acquisition” too fast |
| abstention / abstain | ab-STEN-shun / ab-STAIN |
| tactile | TAK-tile (not “tack-teel”) |
| Sparsh | SPARSH (one syllable as team convention) |
| catalog-clustered | speak “catalog clustered” with a short pause |
| macro-F1 | “macro F-one” |
| AUROC | “A-U-ROC” or “area under the ROC” once, then AUROC |
| NLL / ECE | “N-L-L” / “E-C-E” |
| NO_GO / NO_CANDIDATE | say “NO GO” / “NO CANDIDATE” clearly; underscore is silent |
| −8.616 to +18.438 | “minus eight point six one six to plus eighteen point four three eight” |
| 0.0136 | “zero point zero one three six” |
| sequence IDs (`0700000__p4__s1`) | “zero-seven … p-four s-one” — or point and say “this sequence” after first mention |

Chinese slide text will remain visible; glance at numbers on slide rather than memorizing every digit when under time pressure — but **do** speak the critical caveats aloud (interval crosses zero; not overall error rate; Sparsh ≠ CPU).

---

## 3. Paper timing estimate

**Assumed pace:** **140 words/minute** careful technical English (slower than conversational; typical for dense research talks).  
**Not a stopwatch rehearsal.**

Approximate spoken-word counts from `wp9_1_english_oral_script.md` (prose + demo narration lines):

| Slide | Alloc (s) | Est. speech (s) @140 wpm | Words (approx.) | Notes |
|---|---:|---:|---:|---|
| P01 | 45 | ~32 | ~75 | Headroom for greeting / pointing at image |
| P02 | 50 | ~44 | ~103 | Near budget |
| P03 | 85 | ~56 | ~131 | Spare time to point at interval graphic |
| P04 | 70 | ~37 | ~87 | Spare time to point at NLL/ECE/AUROC |
| P05 | 75 | ~59 | ~137 | OK; drop break-even if late |
| P06 | 110 | ~93 speech | ~217 | Remainder for clicks / wait / UI confirm |
| P07 | 45 | ~39 | ~92 | OK |
| **Total** | **480** | **~361 speech** | **~842** | **~119 s** reserved for interaction / pointing |

Overall paper fit: speech alone ≈ **6:00**; with demo interaction and slide pointing, targets **8:00**. This is consistent with an interaction-heavy P06.

---

## 4. Sections that may need trimming (if a future rehearsal runs long)

Trim only after a **real** timed rehearsal shows overrun. Candidates:

| Section | Trim first |
|---|---|
| P05 | Skip break-even **0.0136**; keep 7/5, −3.64, interval, NO_CANDIDATE |
| P03 | Skip macro-F1 spoken expansion; keep 42.47%, +4.82, interval, “not CPU” |
| P06 | Skip optional ACCEPT mention; keep ABSTAIN path + Sparsh rescue/harm |
| P04 | Keep both NO_GO one-liners; skip mechanical feature detail |
| P02 | Skip severe-screen vs risk expansion |

If a future rehearsal runs **short** (likely on P03/P04):

- Point silently at the P03 interval bar while restating “crosses zero.”  
- On P04, explicitly contrast left (calibration) vs right (error ranking) panels.  
- Do **not** fill spare time with deployment claims.

---

## 5. Consistency with scientific constraints

Checked against approved evidence / Chinese script intent:

- 42.47% + majority comparison + interval spanning zero preserved.  
- Calibration vs error-detection split preserved.  
- NO_GO / NO_CANDIDATE interpretations preserved.  
- 7 rescue / 5 harm Sparsh attribution preserved.  
- 1.36 pp and 0.0136 labeled assumption-dependent.  
- CPU demo limited to recorded-input software inference.  
- Industrial application framed as proposed, not deployed.  
- Chinese PPTX and Chinese scripts not overwritten.

---

## 6. Repository note

WP9.1 adds documentation only. No PPTX, research artifact, metric, lock, or application-code edits. No stage/commit/push. No spoken rehearsal was fabricated.
