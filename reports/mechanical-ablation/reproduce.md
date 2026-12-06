# Local reproduction and verification

Work from the mechanical research worktree. The original RCT archive and extracted inputs remain in the owner workspace. Reproduction uses the existing cache, two CPU threads, the captured [Windows/Python environment](execution_primary.json), and no GPU. The initial 54-contact sample took 1.03 s for one pass and 1.74 s for both. Final freeze took 9.94 s. Evaluations took 39.21 s and 19.01 s. Archived research outputs total about 12 MB. CPU peak memory was not measured.

The registered protocol lock SHA-256 is `ebe229b075c3bca311b9e70f62078e2d508ac0ddbb5a02c8f9edd96623b4681d`. Both recorded evaluations used `38a72c92da51fca122261ef4c50dcc2c44c0fc69`. The lock validates the protocol, code, force ledger, development assignment source, frame manifest, cache, extracted features and fold/cohort files before model fitting. The raw frame ledger lists matched records for the 0.5 mm excluded contact as well. Filter by contact status for the analysis cohort.

```powershell
$owner = 'D:/tu_projects/touchguard'
$py = "$owner/.venv/Scripts/python.exe"
$env:PYTHONPATH = 'src'
$env:TG_RCT_OWNER = $owner
& $py -m touchguard.mechanical_ablation sample --owner $owner --out .cache/mechanical-check
& $py -m touchguard.mechanical_ablation freeze --owner $owner --out .cache/mechanical-lock-check
Get-FileHash .cache/mechanical-lock-check/protocol_lock.json, reports/mechanical-ablation/protocol_lock.json
& $py -m touchguard.mechanical_ablation evaluate --owner $owner --out .cache/mechanical-fit-a
& $py -m touchguard.mechanical_ablation evaluate --owner $owner --out .cache/mechanical-fit-b
& $py -m touchguard.mechanical_verify --owner $owner --first .cache/mechanical-fit-a --repeat .cache/mechanical-fit-b --output .cache/mechanical-verification.json
& $py -m pytest -q -rs
& $py -m touchguard.finalist_verify
& $py -m touchguard.sprint_verify --experiment reports/sprint-cpu
& $py -m touchguard.sprint_verify --experiment reports/sprint-sparsh
& $py -m touchguard.final_research_verify --experiment reports/final-research
```

Use fresh output directory names on subsequent reruns. The six fixture-dependent regression checks can be run from the owner checkout with the isolated worktree's absolute `src` in `PYTHONPATH`, `PYTHONDONTWRITEBYTECODE=1`, and `-p no:cacheprovider` to avoid writing pytest state to that checkout.

```powershell
& $py -m pytest -q -rs -p no:cacheprovider tests/test_demo_server.py tests/test_infer_smoke_category.py
```

| Check | Exit | Observed result |
|---|---:|---|
| Real-data integration, `mechanical_ablation sample` | 0 | 54 contacts from 30 catalogs checked. 44 eligible contacts, 24 eligible catalogs and 704 matched image checksums. Five repeated-height cases, three ambiguous joins and two missing logs. Feature and provenance match exactly on repeat. The final analysis preserves decreasing force values in 1,349 eligible contacts. |
| Frozen cohort preparation | 0 | 1,351 eligible contacts and 97 catalog groups. Two outer and six inner fit/assessment partitions. |
| Independent evaluation passes | 0, 0 | Eight methods and 10,808 matched OOF predictions per pass. Twelve joint sensor/model cells and 2,702 predictions per pass. |
| `mechanical_verify` | 0 | Eight evidence files byte-identical across runs, including predictions, parameters, fold manifests and metrics. Independent float64 replay matched all 1,351 fusion classifications with 1.21e-7 or less probability error against stored inference. Recomputed macro-F1 independently for eight methods. |
| `pytest -q -rs` in isolated worktree | 0 | 88 passed and six skipped in 74.78 s. Both marked real-data checks and four new tests passed. Skips were six tests requiring the ignored legacy category model. |
| Legacy fixture-dependent tests in original checkout | 0 | Those six tests passed separately in 3.41 s using original read-only fixtures and the new branch's source. |
| Finalist verifier | 0 | Verified 61 classifier, calibration and routing result groups. |
| CPU sprint verifier | 0 | Verified nine test models, eight validation models and both routing ledgers. |
| Sparsh sprint verifier | 0 | Verified ten test models, nine validation models and both routing ledgers. |
| Final-research verifier | 0 | Verified eight validation probes, two test probes and 108 reliability/replay groups. |

Corrections and failures were retained in the local record. The first timed sample stopped on integer/string metadata comparison. It passed after switching to the repository's type-preserving reader. The first candidate execution stopped before any fit on position IDs >6, so the fixed metadata vocabulary was extended to 18 and the lock regenerated before candidate fitting. The first postfit serialization stopped on a NumPy boolean. A JSON-only correction regenerated the code fingerprint. No cohort, feature definition, fitted head, statistical test or decision criterion changed in that correction. The independent replay initially required float64-level numerical agreement with stored float32 visual scaling, and failed with differences on the order of 1e-7. The final replay uses a 5e-7 absolute tolerance with exact agreement required for class labels. The two program runs still require exact bytes. The pinned pandas emits a deprecation warning about explicit CSV round-trip float parsing.

[Locked protocol](protocol.md) · [Reproduction hashes](reproduction.json) · [Execution timing and environment](execution_primary.json) · [Main research result](results.md).
