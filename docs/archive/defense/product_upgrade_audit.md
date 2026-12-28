# TouchGuard finalist product upgrade discovery

**Decision:** Recommend one bounded upgrade, an **operator decision receipt**, for a separately authorized implementation pass. Discovery only. The verified CPU demonstration and its standalone replay remain the defense baseline. Estimates and scores below are engineering judgments.

## Actual product path

```text
Selected recorded RCT sequence
  -> manifest membership and archive frame order
  -> image descriptors + severe-frame quality flags
  -> frozen CPU frame_mean prediction
  -> locked temperature scaling and uncertainty fields
  -> locked accept/abstain decision and validation-policy context
  -> operator display and downloadable trace
```

| Stage | What exists | Boundary |
|---|---|---|
| Input and frame evidence | [sprint_demo.py](../../../src/touchguard/sprint_demo.py), `DemoData.__init__`, `frames`, `preview`. The CLI loads the local archive-frame manifest and chooses five fixed cases from saved pair and decision ledgers. It restricts live requests to displayed first contacts, orders image paths by archive height, checks that they resolve below the dataset root, and embeds up to three thumbnails per contact. [finalist_data.py](../../../src/touchguard/finalist_data.py), `order_archive_frames`. | No camera or robot capture, streaming sensor adapter, or open upload on this path. Archive sensor ID is metadata, with no physical sensor identity verification. Robot height describes the archived pose, with no calibrated indentation or hardness measurement. |
| Live CPU prediction | [sprint_demo.py](../../../src/touchguard/sprint_demo.py), `DemoData.live`, `probabilities`, `handler`. A loopback `/infer` call loads the frozen checkpoint after checking its SHA-256, computes frame probabilities and averages them for `frame_mean`. [contact_features.py](../../../src/touchguard/contact_features.py), `image_descriptors`, builds grayscale/resized pixel and histogram features and severe quality flags. [Default config](../../../configs/default.yaml) specifies the image size and quality thresholds. | Live software computes a new result on previously recorded RCT data. Archived force, new geometry and mechanical models do not feed this CPU inference. Model-file integrity is checked on initial load. Per-frame SHA-256 is reported in the live trace. The demo does not compare each input image against manifest MD5 on each request. WP3 checked its bounded example inputs separately. |
| Confidence and decision | [sprint_demo.py](../../../src/touchguard/sprint_demo.py), `prediction_card`, applies the locked temperature and supplies the raw/calibrated confidence, class probabilities, margin, entropy and quality counts. [sprint_policy.py](../../../src/touchguard/sprint_policy.py), `action`, abstains if all frames are flagged or estimated classification error exceeds the assumed abstention cost. A reacquisition result additionally needs a selected policy and eligibility. The [CPU selection lock](../../../reports/sprint-cpu/selection_lock.json), `policy.selected_by_budget`, has null values for all three caps. | `ACCEPT` and `ABSTAIN` are existing outputs. `NO_CANDIDATE` is policy-screen context. The existing archived inputs lack a verified physical decision outcome. A low-skew or flag-free image screen is not proof of trustworthy classification. |
| Operator and offline paths | [sprint_demo.html](../../../src/touchguard/sprint_demo.html), `display`, `replay`, `run`, and the Save trace and Reveal second press handlers. The served page starts in saved mode. CPU replay uses `pairs_test.csv` and `probabilities_test.csv`; it shows the already recorded second contact and saved fusion/reference. Sparsh reads its saved final-research table and selection lock. Its rescue/harm evidence comes from the separate utility ledger. [sprint_demo.py](../../../src/touchguard/sprint_demo.py), `DemoData.replay`, `render`, `main`, exports a self-contained HTML with live controls hidden. | CPU inference, CPU replay and saved Sparsh evidence are separate sources. The two named Sparsh cases are neutral in the CPU ledger. The UI illustrates effects of an additional contact through recorded outcomes. It sends no physical commands. [WP3](demo_verification_wp3.md) and [WP5](release_audit_wp5.md#demo-recovery-and-local-release-files) document prior execution of both live and fallback on the current host. This discovery pass inspected those receipts and the saved HTML without starting a server. |
| Related capabilities outside the defense path | [sequence_io.py](../../../src/touchguard/sequence_io.py), `load_sequence_folder`, and [infer.py](../../../src/touchguard/infer.py), `infer_sequence`, implement a separate older folder-based inference path with validation and provenance fields. The folder loader can report unresolved expected frame count, completeness, force and sensor identity. [demo_server.py](../../../src/touchguard/demo_server.py), `make_handler`, serves a different older UI. | These checks and gates do not flow through the sprint demo. Porting the alternate input path into the December demonstration would create a new inference surface with different assumptions. |

## Product gap evaluation

| Direction | Finding and disposition |
|---|---|
| Explainability | `display` exposes confidence, flag count and a reason, but spreads them across panels and a collapsed JSON trace. A category explanation can identify the model output and evidence. It cannot credit individual frames or establish a physical cause. Solve the decision-level gap in the recommended receipt. |
| Risk-aware workflow | On P06 the operator must distinguish a visible predicted class from an abstention, and `display` appends the historical candidate status to the per-contact reason. Separate the system action, what drove it and the scope of the policy result. A human review annotation can complete the handoff without adding a model state. |
| Visual evidence | Three ordered thumbnails already work in live and fallback. The current UI omits source frame ordinal and detailed context from those thumbnails. A full slider is optional and lower priority than preserving a quick demo. |
| Reacquisition | The existing reveal interaction opens a historical CPU second press. The Sparsh utility section is a separate saved source. Preserve these modes. An “execute reacquisition” interaction would be misleading, and an extra simulated control is unnecessary. |
| Operational robustness | WP5 has a local launcher and an already verified standalone fallback. The core app checks path containment and checkpoint identity. A missing/undecodable preview input can also prevent startup because `handler` pre-renders `data.replay()`. The browser `run` catch updates status and can leave an earlier result displayed. Selected improvement binds the receipt to a completed result. Broader asset preflight is ranked separately. |
| Deployment architecture | Open-loop local processing can be drawn with a future sensor adapter and robot controller outside the implemented boundary. Neither exists on this path. Keep this as an architecture concept, with no new integration work for the final. |

## Ranked opportunities

1–5 per dimension. Higher is better on the first five columns. For break risk, **1 is lowest risk**, so rank score uses `impact + differentiation + feasibility + demo reliability + defensibility + (6 - break risk)`. Scores reflect the existing Windows setup and the December 19 deadline.

| Rank | Concrete upgrade | Judge impact | Technical differentiation | Feasibility | Demo reliability | Scientific defensibility | Break risk | Score |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | Operator decision receipt | 5 | 4 | 5 | 5 | 5 | 2 | **28/30** |
| 2 | Manifest-bound demo preflight with a clear fallback handoff | 4 | 3 | 4 | 5 | 5 | 3 | **24/30** |
| 3 | Recorded three-frame evidence inspector | 4 | 3 | 4 | 4 | 4 | 3 | **22/30** |

### 1. Operator decision receipt — recommended

**Problem and specific gap.** A judge can see a material guess and `ABSTAIN`, but must piece together frame flags, estimated error, assumed cost and model identity. There is no first-class operator handoff. The existing `sprint_demo.html` `display` renders the category and action separately, appends candidate status to the reason and hides full provenance in Experiment trace. Save trace exports generic result JSON. `prediction_card` and `action` already supply the required facts.

**Workflow.** Run the existing CPU inference. Open **Inspect decision** to view one receipt anchored to the completed contact and cap. It presents the action and observed category, current quality screening, existing probability/error/cost, and historical policy status in distinct fields. It shows model and source fingerprints and lets the user save the active receipt. The operator can optionally mark **Human review requested** in that local receipt. The engineering annotation has no effect on the model output, action, policy, or acquisition. It resets when the result changes. The same tab works on a newly exported standalone offline copy with clear saved-mode provenance.

**Likely files and effort.** `src/touchguard/sprint_demo.html` and `tests/test_sprint.py`. Add a browser fixture or verification script in isolated scratch only if existing test tooling cannot cover UI transitions. Current card and replay payloads are sufficient. Keep Python handlers, config and locks outside the MVP. **6–8 working hours**, including offline browser verification and rehearsal.

**Tests.** Capture a baseline from the established five recorded cases, then check category, decision, scores, reason, flag count and provenance parity. Exercise the quality-abstain branch using a synthetic fixture labeled software-only. Check stale result handling after failed or superseded requests and cap or sequence changes. Verify downloadable receipt values, human annotation reset and distinct labels in server and offline export. Recheck the frozen fallback hash.

**Demo, 45–55 seconds.** Open `0700000__p4__s1` at 50%, run CPU, open the receipt, show `Plastic_Rubber / ABSTAIN` and `0 of 16 flagged`. Show that the existing estimated classification error exceeds assumed abstention cost and policy screening found no candidate. Mark the receipt for human review, then save it. If live is unavailable, use the enhanced offline export and identify it as saved CPU replay. The baseline fallback remains ready if the enhancement itself fails. The existing WP5 export confirms the case fields and the CPU `neutral` transition by inspection. [WP5](release_audit_wp5.md#demo-recovery-and-local-release-files) · [Episode binding](evidence_index.md#model-and-episode-trace-for-p06)

**Claim after passing tests.** “TouchGuard can show and export the recorded-input decision, its governing reasons, and model/source identifiers in one operator receipt, with an optional human review annotation.” This is new engineering functionality. Receipt usability, prediction reliability improvements, frame-level causality, certified safety, beneficial reacquisition and physical integration remain unvalidated.

### 2. Manifest-bound demo preflight and fallback handoff

**Problem and gap.** An operator may reach a broken page before learning which asset is missing. `DemoData.frames` checks root containment, `DemoData.live` checks lazily loaded checkpoint identity, and `handler` and `main --export` pre-render preview images before serving. The local WP5 launcher already checks required path existence and checkpoint identity. Fine-grained asset completeness, manifest-consistent sensor IDs and frame integrity across every selected preview are not exposed as one preflight result.

**Workflow.** Run a read-only “verify demo inputs” command before starting the server. Show metadata match, count and checksum results for the bounded examples, with a local fallback file check. A failed check lists the first actionable cause and the verified saved path. Archived sensor metadata checks indicate manifest consistency only.

**Likely files and effort.** Optional CLI or dedicated helper under `src/touchguard/sprint_demo.py` and `tests/test_sprint.py`. Consider reusing safe path validation and checksums from `sequence_io.py` without importing its separate gate. **8–12 working hours**. Keep preflight opt-in to avoid delaying startup.

**Tests and demo.** Test five complete saved examples plus missing, renamed, corrupted and wrong-metadata manifest cases using disposable fixtures. Check corrupted checkpoint rejection and startup after a clean pass. Open the already prepared fallback from a failed preflight. Demonstrate a passing scan and one deliberately missing fixture in under a minute. Never damage the actual dataset for the demonstration.

**Claim boundary.** “The bounded local demo can detect specified input inconsistencies and direct the operator to its recorded fallback.” Unvalidated: general sensor fault detection, device identity, live-workcell readiness, tolerance of new acquisition protocols. Defer since the current launcher and fallback already reduce most defense-day risk.

### 3. Recorded three-frame evidence inspector

**Problem and gap.** The three images in `DemoData.preview` and browser `photos` show robot height and an image, with limited ordinal and flag context. A judge cannot inspect which recorded observations are displayed relative to the full press. Live `quality_flags` contains per-frame reasons. Saved CPU replay generally carries only aggregate flag counts.

**Workflow.** Allow clicks or keyboard steps through the existing three displayed frames, with original ordered frame ordinal, recorded robot height and any available exact quality flag. Keep a persistent note that the prediction used the full sequence. For saved evidence label missing per-frame flags “unavailable”; show no causal saliency or per-frame confidence.

**Likely files and effort.** `src/touchguard/sprint_demo.py` to add preview ordinal and provenance fields, `src/touchguard/sprint_demo.html`, and `tests/test_sprint.py`. **7–10 working hours**, with new export and browser checks.

**Tests and demo.** Check order, out-of-range controls, duplicated preview indices for short valid fixtures, per-mode missing fields, keyboard operation and input decoding. Select a recorded contact and step through its three ordered observations offline. Verify the model action and input frame count stay fixed. Use actual archived geometry text and no simulated tactile heatmap.

**Claim boundary.** “The demo exposes selected source frames from a recorded press with their observed position metadata.” Unvalidated: calibrated force or indentation, frame importance, sensor quality outside existing checks, and any recognition gain. Defer because the current thumbnails already show the observation at a glance and the change touches both server and export.

## Implementation guard and stop rule

Proceed only after owner authorization, with the receipt as the sole functional addition. Baseline copy remains launchable. Add the view and export as a small client-side change first. Use source-bound values from the displayed record, avoid new decision logic, then run the [acceptance checks](product_upgrade_acceptance_criteria.md). A future enhanced export must go to a new local file. Keep the existing [WP5 recovery path](release_audit_wp5.md#demo-recovery-and-local-release-files) and [P06 script](demo_timing.md) available.

Main risks are false provenance on mode switch, a stale receipt after a failed request, an operator review marker mistaken for a model action, and the larger rehearsed demo becoming hard to deliver under 60 seconds. If parity, offline behavior or the timing gate fails within the estimate, retain the verified baseline and drop the upgrade from the defense. Cosmetic redesign, a new training run, a threshold change, physical reacquisition and a fabricated integration all add risk and are outside the recommendation.

Research and release wording remain governed by the [reviewed claims](approved_claims.md), [placement decisions](claim_review_decisions.md) and [verified evidence index](evidence_index.md). Discovery found no need for new scientific experiments.
