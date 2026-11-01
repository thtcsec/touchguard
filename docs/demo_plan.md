# Demonstrator plan (2–3 minutes, no frontend)

Date: 2026-11-01. Uses **saved** category-stage outputs. Do not rerun `run-category` or the corruption suite for this walkthrough.

**Not a GUI.** Open the files in an editor or print selected JSON/CSV rows. Raw RCT images are local and are not required on camera; if an image is shown, label it as RCT data (CC BY 4.0) and do not dump the zip.

Script time: about 150–180 seconds.

## Props (committed vs local)

| Step | File | In git? |
|---|---|---|
| Provenance | `reports/category/archive_verify.json` | Yes |
| Duplicate audit | `reports/category/splits/audit.json` | Yes |
| Metrics | `docs/category_feasibility_report.md` or `reports/category/tables.md` | Yes |
| Clean decisions | `reports/category/eval/test_sequences_clean.csv` | Local only (gitignored) |
| Black-input decisions | `reports/category/eval/test_sequences_corrupted.csv` | Local only (gitignored) |
| Gate threshold | `reports/category/gates/gate.json` | Yes |
| Archived leak | `reports/category/blocked_sequence_split/status.json` | Yes |

If the two CSVs are missing on the demo machine, stop after the audit/metrics slides. **Do not** regenerate corruptions to obtain screenshots.

Frozen confidence threshold (validation): **0.360006186645478**.

## Minute 0:00–0:25 — What it is

Say:

> TouchGuard is an auditable workflow for tactile contact sequences: verify the file you opened, split without known exact copies across train and test, then either predict a material category or recommend reacquisition with a stored reason. There is no robot in this demo.

Show the title from `docs/proposal_outline_en.md`. Do not say “novel classifier” or “industrial safety.”

## Minute 0:25–0:50 — Provenance verification

Open `reports/category/archive_verify.json` and point to:

- `size_bytes`: 9905561734
- `local_md5` and `published_md5`: both `96ea9966d9e203fd8f1acbbf029985f6`
- `published_md5_matched`: true
- `official`: true

Optional one-liner (does **not** extract or train):

```powershell
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe -m touchguard verify-archive --zip data/raw/rct_dataset.zip
```

Only run this if the zip is still at `data/raw/rct_dataset.zip`. Prefer showing the saved JSON to stay inside 3 minutes.

Say: the catalog JSON by itself would not have been enough; reuse requires provenance from this checksum.

## Minute 0:50–1:15 — Duplicate audit

Open `reports/category/splits/audit.json`:

- `unit`: `duplicate_connected_sequence_component`
- `n_components`: 1809; `n_linked_components`: 7
- `overlap` and `component_overlap` empty
- `blocked_for_duplicate_leakage`: false
- One linked example: `701440__p10__s1`, `s2`, `s3` in `comp_1704` (Metal), kept in **train** together

Then flash `reports/category/blocked_sequence_split/status.json`: the previous sequence-only split had 33 exact-MD5 groups crossing splits and was **blocked**, not scored.

Say: this prevents known identical files from counting as independent test evidence. It does **not** mean materials are unseen or independent.

## Minute 1:15–1:40 — One clean prediction

From local `reports/category/eval/test_sequences_clean.csv`, sequence **`0700050__p2__s2`**:

| Field | Saved value |
|---|---|
| label / pred | Plastic_Rubber / Plastic_Rubber |
| confidence | 0.674706 |
| quality_fail | empty |
| accept_C | True |
| recommend_C | predict |
| split | test |
| n_frames | 16 |

This is **one** accepted correct prediction. Immediately state the aggregate: ungated accuracy **0.5166**, macro-F1 **0.4725**, majority **0.3398**, on **362** test sequences (`docs/category_feasibility_report.md`). Many accepted rows are still wrong (B/C selective risk **0.4642** at coverage **0.887**).

## Minute 1:40–2:05 — One real abstention

Same CSV, sequence **`0700010__p1__s2`**:

| Field | Saved value |
|---|---|
| label | Plastic_Rubber |
| pred | Metal |
| confidence | 0.358097 |
| quality_fail | empty |
| accept_A | True |
| accept_B / accept_C | False / False |
| recommend_B / recommend_C | reacquire / reacquire |
| n_frames | 16 |

Reason to record on the slide: **confidence 0.358097 < frozen threshold 0.360006186645478**; no quality failure. Gate A would still have predicted Metal. B and C recommend reacquire.

Say: this is a **recommendation**, not a robot motion, and we did not measure whether a new contact would be correct.

## Minute 2:05–2:30 — Synthetic black-input rejection

From local `reports/category/eval/test_sequences_corrupted.csv`, first black/severe row **`0700000__p2__s1`**:

| Field | Saved value |
|---|---|
| corruption | black / severe |
| pred | Metal |
| confidence | 1.0 |
| quality_fail | constant_or_black |
| accept_B | True |
| accept_C | False |
| recommend_C | reacquire |

Aggregate from the committed table: black/severe C coverage **0.000**, accepted **0**, selective risk **undefined**; B coverage **1.000**.

Say: on this synthetic black copy, confidence-only B still predicts (confidence 1.0). C refuses because the quality check recorded `constant_or_black`. That is ordinary input validation. On **clean** data, B and C were identical — do not say C is generally more reliable.

## Minute 2:30–3:00 — Evidence summary and limits

Show `reports/category/tables.md` (three-line A/B/C table) and close with:

1. Archive checksum matched; official catalog used; `070020` unlabeled.
2. Duplicate-connected splits: 0 remaining cross-split exact MD5 groups.
3. Baseline 0.5166 / 0.4725 vs majority 0.3398 — useful as a sequence-level starting point, not a product.
4. Reacquire is logged, not executed.
5. No unseen-material, robot, industrial, or deployment claim. Readiness: **NOT_CLAIMED**.

If time remains, point to `docs/claims_evidence_matrix.md` rather than improvising.

## What not to do on camera

- Do not open a web UI (none exists).
- Do not download or unzip the 9.23 GiB archive live.
- Do not run the full corruption suite.
- Do not show third-party dataset images as if they were TouchGuard originals.
- Do not fill advisor names or say they approved.
