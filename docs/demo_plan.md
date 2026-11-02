# Demonstrator walkthrough (2–3 minutes)

Date: 2026-11-01. Live single-sequence inference against the **frozen** category model and validation gate. Do not retrain. Do not rerun `run-category` or the corruption suite.

This walkthrough uses `python -m touchguard infer-sequence` and the local UI at http://127.0.0.1:8501/ . Selected sequences are **illustrations**, not a claim about overall accuracy.

## Props

| Step | What to open |
|---|---|
| Problem | This file, or the UI header |
| Clean prediction | `0700050__p2__s2` (RCT extract) |
| Low-confidence abstention | `0700010__p1__s2` |
| Synthetic invalid input | saved black copy of `0700000__p2__s1` |
| Aggregate evidence | expandable Evidence section, or `reports/category/eval/eval.json` |

If `reports/category/model/model.joblib` is missing, stop. Do not substitute the demo-stage contact-position model.

Launch:

```powershell
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe -m touchguard serve-demo
```

URL: http://127.0.0.1:8501/

CLI equivalents are in the README.

## Minute 0:00–0:25 — Problem

Say:

> A tactile-data researcher has one recorded contact sequence and needs to know: can it be processed, which material category does the baseline predict, and should they accept that prediction or obtain another contact? TouchGuard is offline decision support. There is no robot in this demo.

Do not say “novel classifier”, “SAFE”, “certified”, or “industrial safety.”

## Minute 0:25–1:00 — Clean prediction

Select illustration `0700050__p2__s2`.

Show, in order: contact frames (label as RCT data, CC BY 4.0), predicted category, confidence score, frozen threshold, recommendation **PREDICT**.

Recorded values from the category test row, reproduced by the frozen model: Plastic_Rubber / Plastic_Rubber, confidence about 0.6747, threshold 0.360006186645478, quality fail none.

Say: **PREDICT means the configured gate accepted the input. It does not establish that the prediction is correct.**

Immediately give the aggregate from frozen `eval.json` (do not hard-code a different number): ungated accuracy **0.5166**, macro-F1 **0.4725**, majority **0.3398**, on **362** test sequences. Many accepted rows are still wrong.

## Minute 1:00–1:35 — Low-confidence abstention

Select illustration `0700010__p1__s2`.

Recorded values: label Plastic_Rubber, prediction Metal, confidence about 0.3581, below the frozen threshold, quality fail none, recommendation **REACQUIRE**.

Say: this is a **recommendation**, not a robot motion. We did not measure whether a new contact would be correct.

If asked about other examples, open an accepted-wrong held-out row. Those sequences are listed; they are not hidden.

## Minute 1:35–2:05 — Synthetic invalid input

Select illustration `0700000__p2__s1` (synthetic black). Label it as a software black copy, not a real sensor failure.

Gate C records `constant_or_black` and recommends **REACQUIRE**. Gate B still accepts because confidence is 1.0. That is ordinary input validation.

On **clean** data, recorded B and C coverage and selective risk are identical. Do not say C is generally more reliable.

## Minute 2:05–2:25 — Two-contact replay (optional extra)

Open http://127.0.0.1:8501/replay . State that this is exploratory replay of **recorded** contacts, not a robot.

Show the cohort table: adaptive D did **not** beat one-contact B. Recoveries = 0. Fifty confidently wrong first contacts never asked for a second look. Always-two C lowered episode error at double cost.

If no improvement example is listed, say so. Show the confidently wrong illustration and the unresolved two-contact abstention.

## Minute 2:25–2:45 — Aggregate evidence and next question

Open the Evidence expander (hashes, gate A/B/C, unresolved metadata: force signals NOT PROVIDED) and close with:

1. Archive checksum matched; this demo uses that frozen category model.
2. Duplicate-connected splits: known exact-file copies do not cross splits.
3. Baseline 0.5166 / 0.4725 vs majority 0.3398 — a sequence-level starting point, not a product.
4. Same materials may appear across splits. No unseen-material claim.
5. Exploratory two-contact replay of **recorded** contacts found **no demonstrated adaptive benefit** at the existing frozen threshold. Always-two lowered episode error at double cost; confidence-triggered request did not harvest that effect. This is not robot reacquisition.

Readiness remains **NOT_CLAIMED**. Checksums are provenance, not proof of reliability.

## What not to do on camera

- Do not browse arbitrary disks in the UI.
- Do not download or unzip the 9.23 GiB archive live.
- Do not run the full corruption suite.
- Do not show RCT frames as TouchGuard originals.
- Do not fill advisor names or say they approved.
