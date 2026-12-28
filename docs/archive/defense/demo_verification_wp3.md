# WP3 · Demo verification

**PASS on the current Windows host, 2026-12-08.** Fresh-process CPU inference, CPU offline replay, standalone fallback, and saved Sparsh evidence passed the scoped local checks below. WP3 exercised existing software against saved inputs. The user confirmed that WP4's documentation is consistent with the WP1B material they read. The 50-link and 12-hash WP4 checks were run by the assistant and have not been independently rerun by the owner.

## Verification runs

| Check | Result |
|---|---|
| Required inputs and model | Exit 0. 14 required nonempty files present, including the CPU checkpoint, both selection locks, RCT manifest and local archive, and both ledger paths. Manifest SHA matched the protected mechanical lock. Recomputed MD5 for all 161 referenced frames from 10 recorded contacts. CPU checkpoint matched the selection lock and the owner-local lock matched its tracked copy. |
| Fresh-process live inference | Five of five, exit 0 in the final run. Started a new Python process with a loopback-only socket audit hook. Blocked separate probes for external DNS and external TCP before starting the CLI. A fresh headless Edge 158.0.4370.61 process blocked non-loopback page requests. Network adapters were left enabled. Zero external page requests were attempted. Five genuine `/infer` responses matched the saved CPU class and decision and agreed in raw confidence within 1e-7 at the 50% cap. |
| CPU replay | Five of five. In the live server UI, loaded each saved case, checked model and selection hashes, and revealed and verified the second contact, fusion, reference and transition against the CPU ledger. |
| Forced inference failure | One of one. Aborted `/infer` in the browser, observed “Local inference unavailable”, and verified the saved replay mode was still labeled and usable. |
| Standalone fallback | Export exit 0. Stopped the server and confirmed loopback was unreachable. Opened the standalone `file:` export in a new browser process with an offline context. Five of five CPU replay cases passed again, and saved Sparsh evidence rendered. Live inference control was hidden and all displayed frames loaded. Zero external page requests and no fallback video. |
| Sparsh provenance | Two of two episodes matched the verified Sparsh ledger and both displayed with the Sparsh section heading, source IDs and source ledger fingerprint. The same two episode IDs were neutral in the CPU file. The saved Sparsh comparison displayed the retained model name and supplied the head and selection hashes in the trace. |

The local inference label describes live **software** on recorded inputs. CPU identity is resolved through its checkpoint and selection hashes in the trace, with `frame_mean` named in the lock. The script names the CPU model aloud. The saved evidence and offline replay labels must stay visible. **NO_CANDIDATE** describes historical policy screening. The operational UI stays unchanged.

The live response observations after opening the page were 283, 263, 262, 253, and 249 ms in run order. These are local observed browser-to-display durations for verified cases. They do not measure throughputs or physical acquisition time.

## Model and ledger trace

| Evidence | Identifier |
|---|---|
| CPU `frame_mean` binary SHA-256 | `d9c80ab6a9b2bcb4436882802aecf1b3619a64a69017be2de7522edc06516739` |
| CPU selection lock SHA-256 | `2de436feb094b3dfe3f109066813d64e39fe79f32517ee45d122df1c58de8966` |
| Sparsh / incumbent head SHA-256 | `310253b0968979bffe51d41880d3f99e459044ecb3306c7cfffa8769e880c37e` |
| Sparsh selection lock SHA-256 | `5e02b565ef9977398ceb56260e03c4f578c8ac7e495f5571a4ad9a79de47f426` |
| Sparsh historical pair ledger SHA-256 | `92d24866ea5ea481a49267cb80600209ce28db703d76cc1da781be8f20f6b01b` |
| Local standalone replay export SHA-256 | `8d3efe789ea5d83ee8ffe91cce7cfc44fce57d7fe65ffc99fb95f5658512bff0` |

- Sparsh rescue `test__0700000__s1__0700000__p4__s1__0700000__p1__s1`. Paper/Cardboard → Plastic/Rubber. CPU transition at the same ID is neutral.
- Sparsh harm `test__0700330__s3__0700330__p3__s3__0700330__p4__s3`. Plastic/Rubber → Paper/Cardboard. CPU transition at the same ID is neutral.

[Evidence index · episode selectors](evidence_index.md#model-and-episode-trace-for-p06) · [Claims and demo modes](approved_claims.md#demo-evidence-modes)

## Commands and local artifacts

Use the isolated defense worktree as the working directory. The WP3 harness, machine-readable receipts, and generated fallback are in `.cache/wp3-20261208/`. This is local scratch. The fallback includes embedded thumbnails of recorded RCT frames and is for local defense use.

```powershell
$owner = '<local checkout with the verified owner assets>'
$env:TG_NODE_MODULES = '<bundled Node.js packages directory containing playwright>'
& "$owner/.venv/Scripts/python.exe" .cache/wp3-20261208/input_check.py $owner
node --check .cache/wp3-20261208/browser_check.cjs
node .cache/wp3-20261208/browser_check.cjs
```

The harness invokes the existing `touchguard.sprint_demo` CLI through `offline_launcher.py`. It starts a server on `127.0.0.1:18511`, tests the browser, stops the server, invokes the same CLI with `--export`, then opens `offline-recorded-replay.html` in an offline browser. Saved results are `inputs.json`, `browser_result.json` and `run.log`. The early attempts exited 1: the network probe was initially rejected at DNS resolution instead of the intended socket stage, `--port 0` printed an unusable URL, and the browser harness assumed dropdown order instead of selecting by sequence ID. All three corrections were in scratch tooling. No production source or protected artifacts changed. Final input check, syntax check and browser workflow exited 0. No training, new scientific evaluation or full package release verification ran.

**Remaining gate:** Retest the two paths on the actual defense laptop and display setup in WP5. Final slide IDs remain pending. If inference is unavailable on defense day, open the standalone replay directly and state that it shows recorded observations and saved predictions.
