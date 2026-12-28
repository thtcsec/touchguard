# TouchGuard proposal outline (English draft)

**Working title:** TouchGuard: Auditable Tactile Data Quality and Decision Support for Physical AI.

**Status:** Internal draft for a 15 November 2026 submission. This is not a completed official template, not a signed application, and not an advisor-endorsed document.

**Date of this draft:** 2026-11-01.

Advisor names, affiliations, consent, faculty endorsement, stamps and signatures are **pending**. The applicant will invite advisors and obtain consent personally. This draft does **not** claim that any advisor has agreed.

Official proposal DOCX and summary XLSX templates were **not found** in `D:\tu_projects\touchguard`. Template field mapping is pending.

## 1. Problem and use scenario

Physical-AI systems that use vision-based tactile contact sequences need more than a class label. A dataset can be incomplete, checksum-mismatched, or split so that identical frames appear in train and test. A model can still emit a confident prediction on a black or unreadable input. Those failures are data-quality and decision-support failures: the user cannot see *whether the input was verified*, *whether the evaluation was leak-checked*, or *why the system predicted versus abstained*.

**Scenario (laboratory, not factory-validated).** A researcher or data engineer is preparing a tactile contact-sequence corpus for a downstream physical-AI experiment. Before they trust a material-category score, they need to:

1. Confirm that the archive they opened is the published file (size and MD5).
2. Confirm that category labels came from the official catalog, not from filenames.
3. Split sequences so that known exact-file copies are not scored as independent test evidence.
4. Obtain either a category prediction or an explicit **abstain / recommend reacquisition** decision, with a recorded reason.
5. Export the verification, split audit, metrics and per-sequence decisions as evidence they can show a collaborator.

TouchGuard is a software workflow for that path. It does not move a robot, execute reacquisition, or certify safety.

## 2. Intended users and workflow

| User | What they do with TouchGuard |
|---|---|
| Student / researcher building a tactile experiment | Verify a public archive, inspect splits, run a frozen baseline, read predict vs reacquire recommendations. |
| Dataset curator | Record provenance, catalog coverage, unlabeled IDs, and duplicate-connected groups. |
| Reviewer / collaborator | Read exported JSON/Markdown evidence instead of trusting a single accuracy number. |

They are **not** claimed to be industrial operators, clinicians, or robot safety officers. No partner workflow has been observed.

**Intended workflow (implemented as CLI, not a GUI):** verify archive → inspect zip/extract with provenance → scan frames + official catalog → duplicate-connected split + audit → train a fixed baseline on train only → freeze gates on validation only → evaluate A/B/C on held-out sequences → export tables and per-sequence decisions.

## 3. Proposed system architecture

```text
                    published archive (Figshare rct_dataset.zip)
                                    |
                          checksum + size check
                                    |
                    extract catalog + contact frames + provenance
                                    |
                    official material_categories.json mapping
                                    |
              duplicate-connected sequence components → train/val/test
                                    |
         train-only scaler + logistic baseline (24×24 gray + histogram)
                                    |
              val-only gate freeze (~90% coverage comparator)
                                    |
                 test: A always-predict | B confidence | C quality+B
                                    |
         export: audit JSON, metrics, per-sequence recommend_A/B/C
```

Each box is a separable evidence step. A later UI, robot loop, or new model would consume these artifacts; they are **not** part of the current implementation.

## 4. Existing implementation and evidence

All numbers below are from committed reports at git `004819695245f481f58f514497071040bee542ba`, principally `docs/category_feasibility_report.md`, `reports/category/eval/eval.json`, `reports/category/splits/audit.json`, and `reports/category/archive_verify.json`.

### 4.1 Provenance and integrity — IMPLEMENTED / MEASURED

- Local archive: 9,905,561,734 bytes (9.2253 GiB).
- Local MD5 `96ea9966d9e203fd8f1acbbf029985f6` matches the Figshare-published MD5.
- Zip: 77,004 entries; 29,279 contact images; 122 `material_*` directories; official catalog `rct_dataset/material_categories.json`.
- Extract reuse requires a file manifest tied to that verified archive (`touchguard_extract_provenance.json`). A catalog file alone is not treated as official.

### 4.2 Labels and coverage — IMPLEMENTED / MEASURED

- Labels taken only from official `material_categories.json` (`id` / `id_short` / `top_category`).
- Seven classes with adequate sequence coverage: Crafts, Metal, Paper_Cardboard, Plastic_Rubber, Small_Items, Textiles_Leather, Wood_Bamboo_Cork.
- 29,039 frames with an official category; 240 frames / 15 sequences unlabeled.
- Directory `material_070020` has no matching official list id and was **left unlabeled**. No substitute mapping was invented.

### 4.3 Duplicate-aware splits — IMPLEMENTED / MEASURED

- Split unit: connected component of sequences that share any non-null exact-file MD5, including transitive links. Seed 42. No seed search.
- 1,809 components (1,802 size-1, 6 size-2, 1 size-3); 7 linked groups.
- Train 17,444 frames / 1,092 sequences / 1,085 components; val 5,805 / 363 / 362; test 5,790 / 362 / 362.
- Achieved component mix: train 0.5998, val 0.2001, test 0.2001 (target 0.60 / 0.20 / 0.20).
- Sequence overlap, component overlap, and remaining cross-split MD5 groups: **zero**.
- 121 materials still appear in more than one split. This is **not** unseen-material generalization.
- These groups prevent *known exact-file copies* from crossing splits. They do not make materials independent or remove all similarity.
- The earlier sequence-only split that leaked 33 MD5 groups is archived in `reports/category/blocked_sequence_split/` and was not used for metrics.

### 4.4 Sequence-level category baseline — IMPLEMENTED / MEASURED

- Features: 24×24 grayscale pixels + 16-bin histogram. Paths, material IDs and filenames are not features.
- Model: `StandardScaler` + class-balanced `LogisticRegression`. Train-only fit. No model search.
- Train time: 193.31855259998702 s (features 176.28872189999674 s, fit 17.02983069999027 s).
- Held-out test (362 sequences, 7 classes, chance 0.143):

| Gate | Coverage | Selective risk | Ungated accuracy | Ungated macro-F1 | Accepted |
|---|---:|---:|---:|---:|---:|
| A ungated | 1.000 | 0.4834 | 0.5166 | 0.4725 | 362 |
| B confidence | 0.887 | 0.4642 | 0.5166 | 0.4725 | 321 |
| C quality+confidence | 0.887 | 0.4642 | 0.5166 | 0.4725 | 321 |

- Majority-class reference (Paper_Cardboard, train labels only): accuracy 0.3398, macro-F1 0.0725.
- Class-balanced random expected accuracy 0.1429.
- 187 / 362 ungated sequences were correct (eval.json `n_correct_accepted` for gate A).

### 4.5 Predict / abstain / recommend reacquisition — IMPLEMENTED / MEASURED

- Gate B threshold frozen on validation only: 0.360006186645478, achieved val coverage 0.9008264462809917. The ~90% target is a **labelled coverage comparator, not a reliability guarantee**.
- Deployment readiness recorded as **NOT_CLAIMED**.
- On clean test data, B and C are identical (same 321 accepted sequences, same selective risk 0.4642). C did **not** outperform B on clean data.
- Quality checks are ordinary input validation (unreadable / near-black / extremely blurred frames).
- Synthetic black/severe copies: gate C coverage 0.000, accepted 0, selective risk **undefined**. Gate B coverage 1.000 (it still predicts).
- Recorded decision field is `recommend_{A,B,C}` ∈ {`predict`, `reacquire`}. Reacquisition is a **recommendation**. It was not executed on a robot and was not evaluated as a physical action.

### 4.6 Exportable evidence — IMPLEMENTED

CLI writes `archive_verify.json`, `splits/audit.json`, `train_meta.json`, `gates/gate.json`, `eval/eval.json`, Markdown tables, and per-sequence CSVs (local; large CSVs are gitignored).

## 5. Candidate engineering contribution and limitations

**What is being proposed as useful engineering, not as a newly discovered scientific law.**

RCT (He, Färber, Calandra, 2026) already published the dataset, official category catalog, and analyses of contact-sequence leakage and material/sensor generalization. TouchGuard does **not** claim those findings as its invention.

The candidate contribution is an **integrated, auditable workflow** that a second person can replay:

- refuse to train or evaluate on an unverified archive;
- keep exact-file duplicates inside one split unit and fail closed if they still leak;
- emit predict vs reacquire with a stored reason (low confidence and/or quality fail);
- export the chain of artifacts.

That is incremental *utility relative to running RCT training scripts alone*. It is **not** a claim of a novel classifier, a newly discovered leakage phenomenon, or a validated reliability method.

**Limitations (must stay in the proposal):**

- Offline software study on public RCT files.
- No robot, no industrial partner, no deployment validation.
- Same materials appear in train/val/test.
- Clean-data C = B; quality checks helped on some synthetic corruptions only.
- Baseline accuracy 0.5166 is above majority 0.3398 and chance 0.143, but error among accepted sequences remains high (selective risk 0.4642 at coverage 0.887).
- Force `.txt` files were extracted and **not** used as features.
- No UI in this repository.

## 6. Measurable future validation objectives (targets, not results)

These are **targets for work after this prototype**. They are not current measurements.

| ID | Target (to be measured later) | Not yet |
|---|---|---|
| T1 | Unseen-material holdout: sequence-level macro-F1 on materials absent from train | NOT RUN |
| T2 | Sensor holdout on the full category task with corruptions | NOT RUN on category data |
| T3 | Does following a `reacquire` recommendation, when a new contact is actually collected, change selective risk? | NOT RUN (no robot) |
| T4 | Human reviewer time to audit one TouchGuard evidence bundle vs a metrics-only report | NOT RUN |
| T5 | False-accept rate on a pre-registered set of invalid inputs (black, missing catalog, checksum mismatch) | Partial (synthetic black only) |

Do not cite T1–T5 as completed outcomes.

## 7. Expected outputs for the submission window

By 14 November 2026, if templates and personal fields arrive:

- This outline, claims/evidence matrix, demo plan, and checklist (this commit).
- Official proposal DOCX and summary XLSX **once templates are supplied**.
- A 2–3 minute walkthrough from **existing** saved outputs (`docs/demo_plan.md`).
- No new model search, no new dataset, no paid API, no hardware purchase.

## 8. Feasibility, resources, qualitative value

**Feasibility.** The pipeline already ran on one CPU-only Windows workstation (Python 3.11.9). Category `run-category` wall time for the recorded pass was about 71 minutes; training was 193 s. Disk: zip ~9.23 GiB plus extract on D:. No cloud budget is required.

**Resources requested in this draft:** none beyond the applicant’s existing computer and the public RCT archive. No funding figure is stated. No paid API.

**Qualitative economic / social value (not quantified).** If tactile datasets used in physical-AI research carry checksum, split-audit and abstain records, reviewers waste less time on leaked or unverified scores, and unsafe over-trust of a black-frame prediction is harder to hide. That is a research-hygiene argument. It is **not** a market forecast, cost-saving estimate, or public-safety claim.

## 9. Risks and mitigation

| Risk | Mitigation already in the prototype | Residual |
|---|---|---|
| Unverified data treated as official | Checksum gate + extract provenance | Operator can still ignore the CLI |
| Exact-file train/test copies | Duplicate-connected components; fail closed | Other similarities remain |
| Over-claiming C as reliability | Clean B = C is reported; coverage policy labelled as comparator | Readers may still over-read rejection of synthetic black |
| Treating reacquire as a proven fix | Wording: recommendation only | Demo can still sound operational |
| Advisor / template delay | User owns invitations and signatures; drafts do not forge them | Submission fields may stay blank |
| Time to 15 November | Freeze models; write from existing evidence only | Chinese preferred version still pending |

## 10. Schedule through 14 November 2026

| Date | Work | Owner |
|---|---|---|
| 1 Nov | Freeze evidence; claims matrix; demo plan; this outline | Drafts in repo |
| 2–4 Nov | User locates official DOCX/XLSX; no new training | User + drafts |
| 5–7 Nov | Map this outline onto templates; record pending advisor fields | User |
| 5–10 Nov | User invites advisors; collect consent if they agree | User only |
| 8–11 Nov | Optional Chinese proposal text (organizers prefer Chinese; English allowed) | User |
| 11–13 Nov | Scans / handwritten electronic signatures where the forms require them; advisor signature left blank if none | User |
| 14 Nov | Final completeness check; no new experiments | User |
| 15 Nov | Organizer deadline (external; not performed by this repository) | User |

No open-ended model experimentation is planned in this window.

## 11. References and dataset attribution

- He, J., Färber, M., and Calandra, R. *RCT: A Robot-Collected Touch–Vision–Language Dataset for Tactile Generalization*. arXiv:2606.31694, 2026. https://arxiv.org/abs/2606.31694
- RCT project page: https://faerber-lab.github.io/RCT/
- RCT code (Apache-2.0): https://github.com/faerber-lab/RCT
- Dataset: Figshare file `rct_dataset.zip`, file id `65037834`, published MD5 `96ea9966d9e203fd8f1acbbf029985f6`, dataset license **CC BY 4.0**. Item page as listed by the authors: https://figshare.com/s/a5ed417ba6602ccad0f6
- Materials in RCT come from the Musterkiste sample set (Modulor GmbH), as stated by the RCT authors. TouchGuard does not redistribute RCT frames or that catalog.
- TouchGuard code in this repository currently has **no software license** attached. RCT licenses apply to RCT artifacts only.

## 12. Sentence that must not appear in the official forms

Do not write that TouchGuard is a novel tactile classifier, that it discovered sequence leakage, that gate C is more reliable than B on clean RCT contacts, that reacquisition was tested on a robot, that the method generalizes to unseen materials, or that any named advisor has approved this proposal.
