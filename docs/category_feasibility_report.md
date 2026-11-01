# TouchGuard category feasibility report

Date: 2026-11-01. This report is the real-archive category experiment.

The previous `docs/feasibility_report.md` and `reports/` outputs remain the **demo-only** stage and were not overwritten.

Working title context: TouchGuard — predict or abstain/reacquire on tactile contact sequences. This is a software study on public RCT data. No robot, partner, UI, or competition document.

## Final verdict

- **Pipeline feasibility:** **YES.** The sequence-disjoint baseline, A/B/C gates, synthetic corruptions, majority/balanced-random references, matched-coverage B vs C comparison, and FAILED deployment-readiness check are implemented and covered by tests (`21 passed`).
- **Category-model usefulness:** **NOT EVALUATED.** The official RCT archive did not finish downloading, so no `material_categories.json` or multi-material contact frames were opened.
- **Incremental benefit of C over B:** **NOT EVALUATED** on real category labels. The demo-only stage previously showed no benefit; that result is not reused as a category-task result.
- **Enough evidence to justify a competition proposal:** **NO.** A negative/blocked archive outcome is not a substitute for a valid category experiment.

Quality checks in gate C remain ordinary input validation (unreadable / near-black / extremely blurred frames). They are not a novel tactile reliability method.

## Archive access — BLOCKED

Official source, verified on 2026-11-01 before download:

| Item | Value |
|---|---|
| Project page | https://faerber-lab.github.io/RCT/ |
| Figshare item (as listed by RCT) | https://figshare.com/s/a5ed417ba6602ccad0f6 |
| File | `rct_dataset.zip`, Figshare id `65037834` |
| Reported size | 9.23 GB |
| Published MD5 | `96ea9966d9e203fd8f1acbbf029985f6` |
| License | CC BY 4.0 |

Disk before download: **D: 109 GB free**, **C: ~47–52 GB free**. Space was sufficient.

What actually happened:

1. `curl.exe -4` HEAD/GET to the official ndownloader URL returns **HTTP 403** from AWS WAF (`awselb/2.0`, 520-byte HTML). Resume (`Range`) is also 403. Non-browser clients cannot fetch the zip.
2. A browser download was used after CLI WAF failure. Two incomplete files remained in the local Downloads folder (~1.90 GiB and ~1.57 GiB). Last growth observed 2026-11-01 16:26:34 local; no further size change through 16:32:20. Those partials are kept locally and are not in this repository.
3. **Publisher checksum:** not run. The partial files are locked and incomplete. A local MD5 of a truncated zip would not be claimed as Figshare verification.
4. **Zip inspection:** not possible. The ZIP central directory is at the end of the file; incomplete objects cannot be listed or selectively extracted.
5. Therefore **no official category mapping, material counts, sensor IDs, or sequence IDs were read from the archive.** Category labels were not inferred from filenames.

Status: **BLOCKED** on access/integrity. Recorded in `reports/category/archive_verify.json`.

## Dataset / subset

Not constructed. Prefer-all-categories filtering, exclusions, and imbalance disclosure require the catalog JSON inside the zip.

Author-reported RCT totals (project page, not re-counted from files): 29,279 frames, 122 materials, 7 top-level categories, 1,832 contact sequences, 3 DIGIT sensors. Those numbers are **not** treated as an on-disk audit.

## Splits, model, gates, A/B/C

**NOT RUN** on real category data. The held-out test set was never opened because there was no split.

The code path that would have run, once a verified zip exists:

```text
python -m touchguard verify-archive --zip data/raw/rct_dataset.zip
python -m touchguard inspect-zip --zip data/raw/rct_dataset.zip --out reports/category/zip_listing.json
python -m touchguard extract-archive --zip data/raw/rct_dataset.zip --dest data/rct --out reports/category/extract.json
python -m touchguard run-category --zip data/raw/rct_dataset.zip --extract-dir data/rct --work reports/category --report docs/category_feasibility_report.md
```

That command would:

- Extract only `material_categories.json`, contact frames, and force `.txt` (not vision/rest payloads).
- Use official `id` / `id_short` / `top_category` mapping only.
- Keep categories with at least 3 sequences; disclose exclusions and imbalance.
- Build whole-sequence-disjoint train/val/test splits, audit overlaps/duplicates/class coverage, and state that the same material may appear in several splits (**not** unseen-material generalization).
- Fit the existing 24×24 grayscale + histogram + `StandardScaler` + balanced logistic regression (no model search). Target first fit under 15 minutes.
- Report majority-class and class-balanced random sequence-level accuracy / macro-F1 from train labels only.
- Freeze the ~90% coverage policy on validation as a **labelled coverage-based comparator, not a reliability guarantee**.
- Mark deployment readiness **FAILED** if validation is near chance or the model is confidently wrong, rather than treating a coverage hit as success.
- Allow at most one validation-only corrective rerun (drop classes missing from train/val). Never tune on test.
- Evaluate A (no gate), B (confidence abstention), C (quality + confidence) on clean data and paired synthetic corruptions, including matched-coverage B vs C. Undefined risk stays undefined at zero acceptance.

None of those steps were executed on archive frames.

## Tests run in this round

```text
D:\tu_projects\touchguard
$env:PYTHONPATH = "src"
.\.venv\Scripts\python -m pytest -q
```

**21 passed** (2026-11-01), including archive inspect/extract safety, majority and balanced-random references, FAILED readiness on a confidently wrong validator, matched-coverage comparison that does not reward extra rejections, and a synthetic category CLI pipeline that writes extra gate metadata without touching `reports/`.

Demo `reports/` was not regenerated.

## Environment

See `reports/category/environment.json`.

- Python 3.11.9
- numpy 2.4.6, pillow 13.0.0, pandas 3.1.0, scikit-learn 1.9.1, matplotlib 3.11.2, pyyaml 6.0.3
- Windows 10.0.26200, CPU-only
- Actual commands: `reports/category/commands.txt`

## What this is not

- Not a completed 7-class category result.
- Not unseen-material generalization.
- Not a sensor-held-out study (explicitly out of scope this round).
- Not a foundation-model, extra-dataset, or robot result.
- Not evidence that ordinary quality checks are a tactile reliability method.
- Not a competition proposal.

## How to unblock

When Edge finishes `rct_dataset.zip` (or a complete copy is placed at `data/raw/rct_dataset.zip`):

1. Confirm size is on the order of 9.23 GB.
2. Verify MD5 `96ea9966d9e203fd8f1acbbf029985f6` before extract. If it does not match, stay BLOCKED.
3. Inspect zip entries, then extract the category subset and run `python -m touchguard run-category`.
4. Rewrite this report from the generated metrics; do not keep this blocked placeholder if the experiment actually runs.

Until that happens, further proposal work is **not** justified.
