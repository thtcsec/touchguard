# WP5 · Local defense release audit

**2026-12-08, Asia/Saigon.** The owner confirmed that the full defense deck has not been created and that this pass should finalize the local package only. Research remains closed. The defense branch is `codex/touchguard-defense-prep`, based on `c6fbf2b543b5ac65cbad77dee0a519f4536b9307`. No staging, commit, push or remote Git operation.

## Slide-to-evidence audit

**Available files checked. Full-deck gate BLOCKED pending deck creation.** Word-for-word final slide verification and physical presentation playback remain pending. The current two tracked PPTX files are standalone replacement slides. The audit inspected their visible text and relevant notes as OpenXML without editing either file.

| Available file | What was checked | Exact locator and interpretation |
|---|---|---|
| [Mechanical NO_GO slide](../../reports/mechanical-ablation/defense-no-go.pptx) | 11 visible numeric tokens including Team 71. Macro-F1 25.23%, 25.15%, 25.21%. M6−M2 −0.02 points and 95% interval −2.55 to +2.79 points. Prespecified +3.00-point gate; 1,351 contacts and 97 catalogs. Speaker notes checked for 0–1.4 mm relative travel and two Small Items catalogs. | TG-08. [Metrics](../../reports/mechanical-ablation/metrics.json), `methods.M2.macro_f1`, `methods.M5.macro_f1`, `methods.M6.{macro_f1,contacts,catalogs}`, `comparisons["M6-M2"].{delta,95_interval}`, `verdict`. [Protocol](../../reports/mechanical-ablation/protocol.md) establishes the thresholds and horizon. [Contact ledger](../../reports/mechanical-ablation/contacts.csv), `status=eligible` and `label=Small_Items`, count distinct `material_id`. These are development macro-F1 figures for three models on one matched cohort. |
| [Mechanical GO contingency slide](../../reports/mechanical-ablation/defense-go-contingency.pptx) | Three visible numeric tokens including Team 71, +3.00 points and paired 95% interval. Slide is explicitly conditional. | [Protocol](../../reports/mechanical-ablation/protocol.md), “Decision” rule. This is a threshold illustration. TG-08 reports **NO_GO** on the executed comparison. Proposed placement excludes the contingency from the main deck. |
| Team identifier shown on both | Team 71 | [Final defense claims](../final_research_defense.md), title. This is a team ID. |

For the future full deck, apply [WP1B placement](claim_review_decisions.md) and [WP4 locators](evidence_index.md). Keep the TG-04 42.47% historical Sparsh accuracy and its exact paired interval separate from TG-08's development macro-F1 and from live CPU demonstrations. Reserve TG-03, TG-06, TG-11 and TG-12 for appendix material. Do not infer verified final slide numbers from P01–P07.

## Demo recovery and local release files

**PASS on this Windows host.** The launch command was tested outside the repository's working directory, with its verified default read-only asset roots. The test opened a fresh CPU process on loopback, obtained genuine inference for `0700000__p4__s1` (Plastic/Rubber, ABSTAIN at 50%), checked the CPU checkpoint hash, terminated that server, and confirmed its endpoint was unreachable. The same local fallback file now in the release folder opened in a fresh offline Edge context. Entering CPU replay showed a neutral case for this input, and the separate Sparsh evidence panel showed its two named rescue/harm episodes and ledger fingerprint. The live control was hidden, thumbnails loaded, and zero external page requests were observed. The fallback browser flow took **155 ms** on this host in the final recovery check, from file navigation through these UI assertions. This is a local observation.

Local release folder, excluded from Git: `.cache/wp5-20261208/`

| File | Use |
|---|---|
| `START-HERE.txt` | Local startup and fallback instructions. |
| `Start-TouchGuard-Live.ps1` and `offline_launcher.py` | Local, loopback-only release launcher and socket guard. The launcher checks the incumbent before delegating to the existing CLI. On another Windows checkout specify `-OwnerRoot`, `-RepositoryRoot`, and optionally `-PythonPath`. |
| `TouchGuard-Offline-Replay.html` | Standalone fallback. It embeds thumbnails of recorded RCT frames and saved outputs. SHA-256 `8d3efe789ea5d83ee8ffe91cce7cfc44fce57d7fe65ffc99fb95f5658512bff0`, matching the WP3 export. |
| `TouchGuard-Rehearsal-Timer.html` | Offline timer for a human eight-minute presentation and a six-prompt four-minute Q&A. Records button-press timestamps only and can export the marks as JSON. |
| `release-manifest.json` | SHA-256 and byte counts for the five local release files. |

The live path uses the owner-local RCT frame manifest, extracted images, archive path, CPU model and CPU ledger. Saved Sparsh evidence reads the protected final-research locks, probabilities and utility ledger. The HTML fallback requires only an offline-capable browser and the file itself. No raw dataset or model was copied into the release folder. Keep the replay file local. [WP0 asset inventory](repository_reconnaissance.md) · [WP3 per-example check](demo_verification_wp3.md)

Use the existing CLI when recreating on another approved machine. Run from the defense checkout with its locally verified dependencies and a new export path.

```powershell
$owner = '<local directory holding the verified owner assets>'
$python = Join-Path $owner '.venv/Scripts/python.exe'
$env:PYTHONPATH = 'src'
$env:PYTHONDONTWRITEBYTECODE = '1'
$demo = @(
    '-m', 'touchguard.sprint_demo',
    '--experiment', (Join-Path $owner 'reports/sprint-cpu'),
    '--root', (Join-Path $owner 'data/rct/rct_dataset'),
    '--manifest', (Join-Path $owner 'reports/category/manifest.csv'),
    '--archive', (Join-Path $owner 'data/raw/rct_dataset.zip'),
    '--research', 'reports/final-research',
    '--upgrade-evidence', 'reports/competitive-upgrade/history/utility.json'
)
& $python @demo --port 18511
# In a separate command after stopping the server, use a new output filename.
& $python @demo --export 'TouchGuard-Offline-Replay-rebuilt.html'
```

Use the guarded launcher for the verified loopback-only route. For a demo outage, stop trying to get a result from the live page and open the fallback. State “OFFLINE RECORDED REPLAY — recorded inputs and saved predictions” before discussing results. There is no prerecorded-as-live substitution. [P06 demo plan](demo_timing.md)

## Q&A evidence drill

| Priority question | Defensible short answer | Reference |
|---|---|---|
| How were catalog leakage and duplicate leakage controlled? | Group by catalog. Keep audited duplicate components together. Disclose historical inspection of the holdout and the possibility of undetected aliases or transformed copies. | TG-02 |
| Do catalog IDs certify different physical specimens? | Catalog IDs are proxies. This archive does not independently verify physical specimen identity. | TG-02 |
| Does Sparsh generalize better than majority? | Its point estimate is higher on this historical cohort of 332 contacts from 24 catalogs. The paired interval of −8.616 to +18.438 points spans zero. | TG-04 |
| Is calibration equivalent to error ranking? | Temperature scaling lowered NLL and ECE. Maximum-probability error AUROC declined from 0.624 to 0.601. | TG-05 |
| What do the two NO_GO results establish? | The locked comparisons did not clear their declared requirements. Geometry assessed error ranking, mechanical fusion assessed macro-F1. Neither finding establishes a universal limitation of the modality. | TG-07, TG-08 |
| Is contact cost measured, and why NO_CANDIDATE? | 0.05 is an analysis assumption per extra contact. Sparsh recorded both rescues and harms, and the validation screen selected no policy at the stated caps. Physical reacquisition was not evaluated. | TG-09, TG-10, TG-13 |

[Thirty questions and evidence-backed answers](judge_questions.md) · [Source locators](evidence_index.md)

## Timed operational rehearsal

**PASS for the browser and demo sequence. Human spoken rehearsal remains pending.** The automated operator used seven provisional cue positions derived from the Chinese notes, advanced cues in real wall-clock time, and performed the actual P06 browser clicks. End-to-end elapsed time was **480.006 s**. The test used cue text and browser pages. No one spoke the script aloud, and no final slide deck was loaded.

| Recorded action | Wall-clock seconds from start |
|---|---:|
| Fresh CPU inference rendered | 325.338 |
| CPU provenance trace opened | 343.030 |
| Explicit saved replay mode restored | 362.015 |
| Sparsh rescue displayed | 377.042 |
| Sparsh harm displayed | 399.007 |
| Historical policy screen displayed | 421.011 |
| P07 provisional cue displayed | 435.016 |

The P06 live request returned HTTP 200, verified the CPU hash, and displayed its category and abstention decision. The click-to-display interval was **290 ms** in this run. The four-minute Q&A timer separately exercised six evidence-linked prompts for **240.00 s** and exported all six marks. This validates prompt pacing and the export. Oral answers, delivery pace and physical display handling remain to be rehearsed by the presenter.

## Release integrity and handoff

- **PASS** for the five release files against `release-manifest.json` and 12 protected research digests against the WP0 inventory. The launcher and fallback passed a fresh recovery check. The full deck is absent by owner confirmation.
- Windows / PowerShell / Node / Playwright commands for this pass: `node --check` on each scratch harness, followed by `node .cache/wp5-20261208/timed-rehearsal.cjs`, `node .cache/wp5-20261208/recovery-check.cjs`, and `node .cache/wp5-20261208/qa-clock-check.cjs` with the local Playwright package path in `TG_NODE_MODULES`. All three final executions exited 0. Saved receipts are `rehearsal.ndjson`, `recovery-result.json`, and `qa-clock-receipt.json`. Separate Python inspection of the PPTX packages and protected hashes exited 0. An intermediate PowerShell scratch edit rejected the chosen parameter order before a write. The resulting replacement launcher was applied through direct file writes and passed the final recovery test.
- The only defense documentation changes in this pass are this untracked audit and the untracked P06 plan's fallback path update. Release and verification files live in ignored scratch. The five protected snapshots stayed fixed, prior worktrees retained their state, and the original `.gitignore` hash stayed unchanged.
- **Remaining release gates:** create the full deck after local project finalization, audit it slide by slide against the evidence index, run a spoken 8-minute pass and spoken 4-minute Q&A, and retest on the actual defense laptop and display. Present TouchGuard as an auditable tactile recognition and reacquisition study with bounded evidence. Physical deployment remains **NOT EVALUATED**.
