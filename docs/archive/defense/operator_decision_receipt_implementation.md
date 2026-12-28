# Operator Decision Receipt

**Status:** Implemented and locally verified on Windows with Edge 158.0.4370.61. The presenter’s spoken rehearsal and final projector check remain pending. Branch `codex/touchguard-defense-prep` at `c6fbf2b543b5ac65cbad77dee0a519f4536b9307`.

## Architecture and files

- [sprint_demo.html](../../../src/touchguard/sprint_demo.html) adds **Inspect decision**, a compact result view, local human review annotation and JSON download. It uses the existing server template and standalone export. It also invalidates visible results and both export controls while a new CPU request is pending or after it fails. Saved replay restores the saved result explicitly.
- [operator_receipt_browser.cjs](../../../tests/operator_receipt_browser.cjs) exercises the actual loopback route, both offline files, source attribution, stale-result handling, partial data and browser downloads. Uses existing local Playwright. No runtime dependencies were added.
- The existing [sprint demo backend](../../../src/touchguard/sprint_demo.py), [policy](../../../src/touchguard/sprint_policy.py), configuration, data, checkpoint and selection locks provide the same inputs and outputs as before.

### Receipt data flow and source binding

| Operator view | Existing source | Receipt behavior |
|---|---|---|
| **LIVE CPU INFERENCE ON RECORDED DATA** | Completed `/infer` response for the active sequence and cap | Verify response mode, sequence, cap, CPU checkpoint hash, selection-lock hash and per-frame fingerprints before exposing the receipt. Copy the backend action, explanation and numeric values. |
| **OFFLINE RECORDED REPLAY · CPU saved predictions** | CPU card in the embedded replay payload for the active cap | Bind the saved CPU episode, checkpoint and selection lock. File hashes are unavailable on the saved card and remain null in the receipt. This is supported on the served page and new standalone export. |
| **SAVED SPARSH RESEARCH EVIDENCE** | Same recorded sequence, saved research prediction and research head and lock | Separate evidence-only receipt. The existing saved research payload exposes a category and calibrated top confidence. Its per-class distribution, contact action, costs and quality decision inputs are unavailable in that payload. Review export stays disabled here. Neither CPU fields nor the historical pair outcome are copied into it. |

The view uses one current CPU result and discards a superseded receipt on failure or selection changes. The existing request serial ensures late responses do not overwrite newer state. The human checkbox marks a review request only in the exported engineering record. It has no role in the model, policy, contact choice, or original trace. If required CPU provenance, decision or quality fields are unavailable, the page shows an explicit error and disables export. The standalone original WP5 file is untouched. [WP5 fallback baseline](release_audit_wp5.md#demo-recovery-and-local-release-files)

## Review export

**Save review record** downloads `touchguard-decision-receipt.v1.json` via the browser's local Blob download mechanism. Top-level fields are `schema_version`, `record_type` (`operator_review_record`), `receipt_id`, `evidence_mode`, `model`, `input`, `prediction`, `decision`, `quality_screen`, `inference_displayed_at`, `operator_review_requested` and UTC `exported_at`. The ID binds mode, fingerprint prefixes, input or episode, and cap. Live also includes displayed-time and request index. Replay IDs are deterministic. Model and lock hashes remain full length in the record.

The prediction stores category, raw and calibrated confidence, and calibrated class probabilities when available. Decision stores the original action and reason, estimated classification error, assumed abstention cost with its units, and historical policy status. The quality block preserves flag count and denominator. For live, the input block lists frame basenames and hashes. The export omits absolute paths, raw frames, reference labels and other models' data. This is an operator review record for engineering handoff.

## Executed checks

| Check | Result |
|---|---|
| Pre-edit baseline | Captured 15 live CPU responses and 15 saved cards, using all five existing display cases at 25%, 50% and 75%. This checked the existing demo path on a bounded set and did not recompute research outcomes. |
| Existing Python tests | **26 passed** in 2.15 s using `tests/test_sprint.py`, `tests/test_final_research.py`, `tests/test_replay.py` and `tests/test_budgeted_replay.py`. Exit 0. |
| Browser acceptance | Exit 0. **15/15 live responses** matched baseline JSON exactly and **15/15 saved cards** matched the receipt fields at every cap. **15/15 legacy trace exports** retained their contents. Confirmed the JSON receipt ID, timestamps, annotation reset, affirmative and unmarked downloads. |
| Correct decision and attribution | P06 `0700000__p4__s1`, 50% cap, reads **Plastic/Rubber**, **ABSTAIN**, **0 of 16 frames flagged**. The backend reason is “Estimated classification error exceeds the assumed abstention cost.” The existing values were `0.7418128979630307` estimated error and `0.6` assumed loss units. Sparsh displayed only saved research information. Both named Sparsh replay episodes remained neutral in the matching CPU rows. [Historical case locators](evidence_index.md#model-and-episode-trace-for-p06) |
| Failure, missing fields and race | Forced failures cleared the previous result and disabled export. Missing required CPU provenance or decision fields blocked export. Missing optional class distribution or utility bound displayed unavailable. A delayed request could replace neither a newer replay nor a newer genuine live result. A synthetic software-only all-frames-flagged response was displayed verbatim and is outside the research evidence. |
| Standalone fallback and recovery | The original server was stopped and its endpoint unreachable. In a new offline Edge process, the enhanced file opened with no live button, populated frames and downloadable saved CPU receipt. The original WP5 fallback also played a saved case. **0 external page requests and 0 page errors** in the final browser run. |
| Operator flow timing | Three automated selection-to-download runs on this host took **0.354 s live**, **0.404 s live**, and **0.170 s offline**. These are UI interaction measurements without narration. They do not establish presenter timing or physical system performance. A 1024×768 P06 capture was inspected and the browser check confirmed no horizontal overflow at that size. |
| Integrity | Five protected commits and the original owner `.gitignore` edit preserved. All **12 protected research artifact digests**, **5 WP5 release digests**, and **15 existing defense document digests** matched the pre-edit inventory. No scientific evaluation or model training was run. Nothing was staged, committed or pushed. |

The first browser harness run exited 1 because the test did not open the existing Experiment trace disclosure before clicking the legacy download button. The corrected browser test opened it first. Final browser run and Node syntax check exited 0.

### Reproduce the local checks

Run from this defense worktree. The local baseline capture and evidence receipts are in `.cache/operator-receipt/`. The baseline JSON contains the pre-edit saved payload and per-case loopback responses, with no publicly redistributed assets. The browser harness uses the existing WP5 loopback guard and the original owner-local RCT assets.

```powershell
$owner = '<local checkout with the verified owner assets>'
$env:TG_RCT_OWNER = $owner
$env:TG_NODE_MODULES = '<local directory containing the bundled playwright package>'
$env:PYTHONPATH = 'src'
$env:PYTHONDONTWRITEBYTECODE = '1'
& "$owner/.venv/Scripts/python.exe" -m pytest -p no:cacheprovider -q tests/test_sprint.py tests/test_final_research.py tests/test_replay.py tests/test_budgeted_replay.py
node --check tests/operator_receipt_browser.cjs
node tests/operator_receipt_browser.cjs
```

`acceptance.json` contains the browser check receipts. `p06-receipt.png` is the local viewing capture. `TouchGuard-Offline-Replay-Receipt.html` is the new standalone receipt export. Keep these local. Use [WP5](release_audit_wp5.md#demo-recovery-and-local-release-files) for ordinary startup. The existing launcher runs the template in this checkout, and the original frozen standalone export is still available as a separate fallback.

## 50-second defense runbook

| Time | Operator action and line |
|---|---|
| 0–9 s | Select recorded RCT case `0700000__p4__s1` at 50% and run local inference. Say, “The CPU model is running now on a recorded tactile contact.” |
| 9–23 s | Open **Inspect decision**. Point to **ABSTAIN** and Plastic/Rubber. Say, “A material was ranked first. The system withheld the decision because estimated error was above the assumed abstention cost.” |
| 23–36 s | Show **0 of 16** severe-screen flags, the error and cost separately, then historical **NO_CANDIDATE**. Say, “The severe image screen is separate from classification certainty. The historical policy screen selected no reacquisition candidate.” |
| 36–50 s | Check **Human review requested** and click **Save review record**. Say, “The saved record carries the decision and its source. This checkbox records a human handoff.” |

If live does not complete within five seconds, open the enhanced standalone HTML and state **OFFLINE RECORDED REPLAY · CPU saved predictions**. If the enhanced file is unavailable, use the original WP5 offline file and omit the receipt portion. The actual spoken 45–55-second target, defense-laptop confirmation and projector visibility remain open.

This receipt is verified engineering functionality on the tested paths. Scientific results, historical repeat evidence and limitations remain exactly as stated in the [reviewed claims](approved_claims.md) and [evidence index](evidence_index.md). Costs are assumptions. No classification improvement, prospective reacquisition effect, calibrated industrial cost or physical deployment was demonstrated by this implementation.
