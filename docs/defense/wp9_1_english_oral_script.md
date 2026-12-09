# WP9.1 · English oral defense script

**Use with:** Chinese slides in `TouchGuard-Final-Defense.pptx` (do not redesign).  
**Registered title (keep Chinese on slide):** TouchGuard：触觉材料识别与复采决策  
**Spoken language:** English  
**Budget:** 480 seconds  
**Status:** Script only. **No timed spoken rehearsal was performed in WP9.1.**

Sources: `wp9_mock_defense_script.md` · `wp8c_rehearsal_plan.md` · `speaker_notes_zh.md` · approved claims.

---

## Timing map

| Slide | Window | Seconds | Late cut |
|---|---|---:|---|
| P01 | 0:00–0:45 | 45 | Skip extra operator questions |
| P02 | 0:45–1:35 | 50 | Skip quality-vs-risk expansion |
| P03 | 1:35–3:00 | 85 | Keep 42.47% / +4.82 / interval / not CPU |
| P04 | 3:00–4:10 | 70 | Keep NLL·ECE / AUROC / both NO_GO |
| P05 | 4:10–5:25 | 75 | Keep 7·5 / −3.64 / interval / NO_CANDIDATE |
| P06 | 5:25–7:15 | 110 | Skip optional ACCEPT; keep ABSTAIN + Sparsh pair |
| P07 | 7:15–8:00 | 45 | Skip KPI list |
| **Total** | | **480** | |

---

## P01 · Opening · 0:00–0:45

Good afternoon. We are **Team 71**. Our project is **TouchGuard: tactile material recognition and reacquisition decision-making**.

The proposed application is **preliminary material-sample screening with human review**. That is a **proposed scenario**, not a completed industrial deployment.

On the right is a **recorded RCT tactile source frame**. We use recorded contacts so that prediction, abstention reasons, and reacquisition evaluation stay in one auditable workflow.

**Transition:** Next, how one recorded contact becomes a reviewable decision.

---

## P02 · System path · 0:45–1:35

The main path is: **recorded tactile input → CPU prediction and risk → Accept or Abstain → human-review record**.

The demo uses **recorded RCT frames**, not a live physical sensor. The default model runs **CPU `frame_mean`** locally. Severe image-quality screening and classification risk are shown separately: no severe flag does not mean the class is reliable.

The research branch is separate: a **frozen Sparsh** representation plus a logistic head for historical recognition, calibration, and second-contact replay. **Sparsh is not the CPU demo model.** Offline pages show saved predictions, not fresh live inference.

**Transition:** Recognition results first come from the Sparsh historical holdout.

---

## P03 · Recognition · 1:35–3:00

One contact sequence is one evaluation unit. We split by RCT **catalog ID** and keep audited duplicate links together. The historical test has **332 contacts** from **24 held-out catalogs**. Catalog IDs are grouping proxies, not proven independent physical specimens, and this holdout was inspected before.

On that set, frozen Sparsh plus logistic regression is correct on **141 of 332** contacts — **42.47%** accuracy, macro-F1 **0.3556**. Versus the matched majority baseline, the point gain is **+4.82 percentage points**. The catalog-clustered paired 95% interval is **−8.616 to +18.438** and **crosses zero**, so we **cannot claim superiority over majority**. These numbers describe **Sparsh**, not the CPU demo.

**If late:** Keep 42.47%, +4.82, interval crosses zero, and “not the CPU model.”

**Transition:** Better calibration is not the same as better error ranking.

---

## P04 · Calibration and ablations · 3:00–4:10

Temperature scaling is fit on validation only. On the same Sparsh historical holdout, **NLL** goes **1.734 → 1.494** and **ECE** **0.237 → 0.078**. Probability calibration improves.

But if we rank likely errors by maximum class probability, error-detection **AUROC** goes **0.624 → 0.601**. So calibration improved; **error ranking did not**.

Two development-set ablations returned **NO_GO**: geometry-assisted failure detection, and common-travel mechanical-response fusion for seven-class recognition. Those verdicts apply only to the locked comparisons.

**Transition:** A second contact can correct a mistake — or introduce one.

---

## P05 · Reacquisition · 4:10–5:25

In retrospective Sparsh replay of **147** recorded pairs: **7** rescues, **5** harms, **57** stayed correct, **78** stayed wrong.

At assumed extra-contact cost **0.05**, always using the second contact gives net utility **−3.64 percentage points**, with 95% interval **[−7.67, +0.56]**. The descriptive point estimate of net correct-count gain is **2/147 ≈ 1.36 percentage points**; the point-estimate break-even cost is about **0.0136** normalized loss units. These are **assumption-dependent** figures from this historical sample — **not** a validated industrial threshold, and they do **not** validate a deployable reacquisition policy.

Validation policy screening at 25%, 50%, and 75% caps returned **NO_CANDIDATE**. That is a **policy-selection** outcome, not proof that reacquisition never helps.

**If late:** Keep 7 and 5, −3.64, the interval, and NO_CANDIDATE; skip break-even.

**Transition:** A software demo of one concrete decision.

---

## P06 · Demo · 5:25–7:15

**Preselect:** `0700000__p4__s1`, cap **50%**, Inspect folded.

| Time | Action | Expected UI | Say |
|---|---|---|---|
| 5:25–5:34 | **Run local inference** | Live · recorded tactile input · `frame_mean` | “These are **recorded RCT frames**. The local CPU `frame_mean` model is computing **now**.” |
| 5:34–5:46 | **Inspect decision** | Plastic/Rubber · **ABSTAIN** | “This is **LIVE CPU INFERENCE ON RECORDED DATA**. Top class is plastic/rubber, but the system **abstains**.” |
| 5:46–5:59 | Point to risk and 0/16 | ~**74.18%** (UI may show 74.2%) · cost **0.6** · **0 / 16** | “**74.18% is the estimated classification error for this one contact**, not the model’s overall error rate. **0 of 16** means no severe image-quality flags — **not** that the input is fully reliable or the class is correct.” |
| 5:59–6:15 | Human review → **Save review record** | Local JSON / Ctrl+J | “I mark human review and save the record.” |
| 6:15–6:25 | **Saved replay** | Offline / saved CPU replay | “Now saved replay. Next is separate **Sparsh research evidence**.” |
| 6:25–6:43 | Sparsh rescue | SAVED SPARSH · rescue IDs | “From the **Sparsh historical ledger**: first contact paper/cardboard; fusion becomes plastic/rubber.” |
| 6:43–7:01 | Sparsh harm | harm IDs | “Another pair was first correct, then fusion made it wrong. Both examples are **saved Sparsh research**, **not** the live CPU output.” |
| 7:01–7:15 | Return to deck | — | “Replay uses prior records. **NO_CANDIDATE** is the validation policy screen.” |

**Optional (only if ahead):** demo also contains reproducible ACCEPT case `0700170__p3__s2`; keep ABSTAIN as the main path.

### Recovery if live inference fails

| Case | Action | Say |
|---|---|---|
| No live result in **5 s** / error | Open offline receipt HTML (fallback A) | “Live computation is unavailable. This is **OFFLINE RECORDED REPLAY**: recorded inputs and **saved CPU predictions**.” |
| JSON download not confirmed | Stay on on-screen receipt | “The receipt is on screen; file save was not confirmed. I’ll continue from the displayed record.” |
| Fallback A fails | Open fallback B | Same offline wording; skip receipt export |
| Neither page within **15 s** | **Hard stop demo** | “We skip the software demo; the scientific evidence remains in the recorded results.” → go to P07 |

---

## P07 · Closing · 7:15–8:00

TouchGuard puts material prediction, abstention reasons, and contact cost into one reviewable workflow — more than “classify with Sparsh alone.”

Recognition still has clear headroom. Calibration gain does not imply better error detection. Reacquisition can rescue or harm. Physical robotic deployment has **not** been evaluated.

Proposed roadmap: software feasibility is done; controlled physical validation, an industrial screening pilot, and any deployment decision still need evidence. The proposed use case is sample screening and human review — **not** chemical composition analysis and not a replacement for established material testing.

Thank you. We welcome your questions.

---

## Must-say evidence boundaries (never soften)

- Proposed application ≠ completed Goertek deployment.  
- 42.47% is Sparsh; interval crosses zero → no claimed majority superiority.  
- Calibration ≠ error detection.  
- Rescue/harm are Sparsh ledger outcomes; CPU demo is separate.  
- NO_CANDIDATE = policy screen, not “reacquisition never helps.”  
- 74.18% = one-contact estimated risk; 0/16 ≠ correctness.  
- 1.36 pp and 0.0136 are assumption-dependent descriptive figures.
