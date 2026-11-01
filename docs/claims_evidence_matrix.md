# Claims / evidence matrix

Date: 2026-11-01. Evidence freeze: git `004819695245f481f58f514497071040bee542ba`.

Statuses:

- **IMPLEMENTED** — code path exists in this repository.
- **MEASURED** — a number or audit was recorded on the RCT archive or synthetic tests.
- **PROPOSED** — future work or submission packaging; not a current result.
- **NOT ESTABLISHED** — must not be claimed.

Permitted wording is the strongest statement that the evidence supports. Stronger wording is out of bounds.

| ID | Claim | Status | Evidence | Permitted wording | Limitation |
|---|---|---|---|---|---|
| C01 | TouchGuard verifies a tactile archive against a published checksum | IMPLEMENTED / MEASURED | `src/touchguard/download.py` `verify_archive`; `reports/category/archive_verify.json`; `docs/category_feasibility_report.md` Archive access | “Local MD5 `96ea9966d9e203fd8f1acbbf029985f6` matches the Figshare-published MD5 for `rct_dataset.zip` (9,905,561,734 bytes).” | One file, one download path. Non-browser GET was WAF-blocked. |
| C02 | Extracted files are reused only with provenance tied to that checksum | IMPLEMENTED / MEASURED | `validate_extract_reuse`, `write_extract_provenance`; tests in `tests/test_archive.py` | “A `material_categories.json` file alone is not treated as official RCT data.” | Provenance is local metadata, not a third-party notary. |
| C03 | Category labels come from the official catalog | IMPLEMENTED / MEASURED | `src/touchguard/rct.py` `load_categories`; `docs/data_audit.md`; 29,039 labelled frames | “Labels are `top_category` from official `material_categories.json`.” | Filenames are not classes. `material_070020` is unlabeled. |
| C04 | Unmatched material IDs are left unlabeled | IMPLEMENTED / MEASURED | category report Dataset / subset; 240 frames / 15 sequences | “Directory `material_070020` was not mapped to a category.” | Do not invent 0700200/0700020. |
| C05 | Duplicate-connected components keep exact-file copies in one split | IMPLEMENTED / MEASURED | `src/touchguard/splits.py` `build_duplicate_components`; `reports/category/splits/audit.json`; `tests/test_duplicate_components.py` | “After grouping, remaining cross-split MD5 groups = 0; 7 linked components.” | Does not imply material independence or no visual similarity. |
| C06 | Sequence-only splits can leak exact images | MEASURED (archived negative result) | `reports/category/blocked_sequence_split/audit.json` (33 MD5 groups, 6 sequences) | “A sequence-only split on this archive leaked exact-file copies; that run was blocked and archived.” | RCT already studied sequence leakage. Do not claim discovery. |
| C07 | Held-out 7-class ungated accuracy is 0.5166 | MEASURED | `docs/category_feasibility_report.md` table; `reports/category/eval/eval.json` `clean_test.A.ungated_accuracy` = 0.5165745856353591 | “Ungated sequence-level accuracy 0.5166 (187/362 correct), macro-F1 0.4725.” | Same materials may appear in train/val/test. Not unseen-material. |
| C08 | The baseline beats a majority-class reference | MEASURED | majority accuracy 0.3398 / macro-F1 0.0725 on the same 362 sequences | “Above majority Paper_Cardboard (0.3398) and chance (0.143).” | Still high selective risk (0.4834 ungated, 0.4642 at B/C). |
| C09 | Gate B abstains using a val-frozen confidence threshold | IMPLEMENTED / MEASURED | threshold 0.360006186645478; val coverage 0.9008264462809917; test B coverage 0.887, 41 rejected | “B is a coverage comparator frozen on validation, not a reliability guarantee.” | Hitting ~90% coverage does not mean the gate is successful. |
| C10 | Gate C outperforms B on clean RCT contacts | NOT ESTABLISHED | Clean B and C: coverage 0.887, selective risk 0.4642, 321 accepted, identical | **Forbidden.** Say: “On clean test sequences, C matched B; no incremental benefit.” | Matched-coverage comparison also found no C benefit. |
| C11 | Quality checks reject some invalid synthetic inputs | MEASURED | black/severe: C accepted 0, selective risk undefined; `quality_fail=constant_or_black` on local `test_sequences_corrupted.csv` | “On synthetic black copies, C rejected all 362 sequences; B accepted all of them.” | Software corruption, not a sensor-failure model. Darken mild/medium were not rejected. |
| C12 | If nothing is accepted, selective risk is undefined | IMPLEMENTED / MEASURED | `src/touchguard/metrics.py`; black/severe Risk C undefined | “Zero accepts ⇒ selective risk undefined, not 0.” | Do not convert undefined to 0 in slides. |
| C13 | The system recommends reacquisition | IMPLEMENTED | `recommend_*` in `src/touchguard/model.py` `apply_gates`; values `predict` / `reacquire` | “The recorded decision is a recommendation to predict or reacquire.” | **Not** an executed robot action. Outcome of reacquiring is NOT ESTABLISHED. |
| C14 | Reacquisition improves classification or safety | NOT ESTABLISHED | No robot loop; no second-contact experiment | **Forbidden.** | Demo may only show the recommendation string. |
| C15 | TouchGuard is a novel tactile classifier | NOT ESTABLISHED | Fixed `LogisticRegression`, no model search | **Forbidden.** Call it a baseline. | RCT and standard sklearn methods pre-exist. |
| C16 | TouchGuard discovered sequence leakage | NOT ESTABLISHED | RCT paper/code already address leakage | **Forbidden** as invention. Permitted: “We applied an exact-MD5 connected-component split on this archive and audited it.” | |
| C17 | Unseen-material generalization | NOT ESTABLISHED | 121 materials in more than one split | **Forbidden.** | Material-holdout is a future target (T1), not a result. |
| C18 | Robot / industrial / deployment validation | NOT ESTABLISHED | Reports: no robot, partner, or deployment; readiness NOT_CLAIMED | **Forbidden.** | Software study only. |
| C19 | Tests prove scientific effectiveness | NOT ESTABLISHED | Synthetic pytest suite (37 passed at last recorded run) | “Tests check implementation (splits, provenance, metrics wiring).” | Not a substitute for RCT metrics. |
| C20 | Exportable experiment evidence | IMPLEMENTED | `reports/category/*.json`, `tables.md`, local per-sequence CSVs | “Verification, audit, metrics and decisions can be written to files.” | Large CSVs/images are local/gitignored; raw RCT data is not in git. |
| C21 | Integrated auditable workflow is feasible on public RCT files | MEASURED (conditional) | Category report: pipeline YES; method-effectiveness CONDITIONAL GO | “A checksummed, leak-checked, gated baseline can be run and exported offline.” | Does not establish reliability or competition-winning novelty. |
| C22 | Advisor / university / faculty have approved this proposal | NOT ESTABLISHED | No consent record in the repository | **Forbidden** until the user confirms. Leave signature fields blank if solo. | User will invite advisors personally. |
| C23 | Official DOCX/XLSX forms are filled | PROPOSED | Templates absent from the workspace | “Template population pending.” | Do not invent required fields. |
| C24 | A GUI demonstrator exists | PROPOSED | `docs/demo_plan.md` only | “Walkthrough uses saved CLI outputs; no frontend in this round.” | Do not screenshot a non-existent app. |
| C25 | Force signals are used as features | NOT ESTABLISHED | `n_frames_with_force`: 0 in inspect summary | “Force txt was extracted and not parsed into the model.” | |
| C26 | Demo-stage contact-position numbers are category results | NOT ESTABLISHED | `docs/feasibility_report.md` vs category report | **Forbidden** to mix. Demo was 6-way position on one material, ungated acc 0. | Keep demo and category files separate. |

## Review notes

Supported for the proposal: C01–C09, C11–C13, C20–C21, with the listed limitations.

Could not be supported (do not put in slides or forms): C10, C14–C18, C22–C26 as positive claims.

The category feasibility report’s line “Enough evidence to justify a competition proposal: NOT YET” is a **research-report** judgment from the offline study. The applicant’s later decision to prepare a submission is a **process** decision. Do not silently rewrite that research report. In the proposal, state that the scientific claim remains conditional and that the submission presents an engineering workflow with those limits attached.
