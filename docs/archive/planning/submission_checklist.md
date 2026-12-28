# Submission checklist

Date: 2026-11-01. Target deadline stated by the user: **15 November 2026**. Internal freeze date for forms: **14 November 2026**.

This file records organizer guidance **as confirmed by the user**, plus repository status. It is not an official form.

## A. Organizer guidance confirmed by the user

| Guidance | Status |
|---|---|
| Overseas university students are eligible | Confirmed by user |
| English proposal and online defense are allowed | Confirmed by user |
| Chinese is preferred | Confirmed by user (Chinese text **not** drafted in this commit) |
| Personal and university information may be English | Confirmed by user |
| Scans are accepted for the stated paper / faculty-review requirements | Confirmed by user |
| Handwritten electronic signatures are required where applicable | Confirmed by user |
| Solo entrants without an advisor may leave the advisor signature blank | Confirmed by user |
| Borrowing prior technical experience is allowed if the **new problem, solution and outcomes** are new | Confirmed by user |

Interpretation used in the drafts: RCT is prior technical experience (dataset, catalog, leakage literature). The **new problem** proposed here is auditable tactile data quality and decision support (verify → leak-check splits → predict/abstain with recorded reasons → export evidence). The **new outcomes** are the TouchGuard CLI, provenance/split audits, and the measured baseline/gate tables — not RCT’s own generalization results.

## B. Official templates

Two official templates are required: **proposal DOCX** and **summary XLSX**.

Workspace search on 2026-11-01 under `D:\tu_projects\touchguard` for `*.docx` / `*.xlsx`: **none found**.

| Template | Location | Population |
|---|---|---|
| Proposal DOCX | Not in workspace | **Pending** — do not invent sections or word limits |
| Summary XLSX | Not in workspace | **Pending** — do not invent column names |

Until those files are added to the workspace (or a path is supplied), final form filling cannot start. The Markdown drafts in `docs/proposal_outline_en.md` are the content source for later copy-paste.

## C. People, consent, signatures

| Field | Value |
|---|---|
| Applicant name | **Pending user** |
| Applicant English name (if different) | **Pending user** |
| University / school / faculty | **Pending user** |
| Student ID | **Pending user** |
| Contact email / phone | **Pending user** |
| Team role (solo vs team) | **Pending user** |
| Advisor 1 name | **Pending** — do not fabricate |
| Advisor 1 affiliation / title | **Pending** |
| Advisor 1 consent | **Not obtained in this repository** |
| Advisor 2 name | **Pending** |
| Advisor 2 consent | **Not obtained in this repository** |
| Faculty endorsement / stamp | **Pending user** |
| Handwritten electronic signature (applicant) | **Pending user** |
| Advisor signature | Leave **blank** unless the user confirms an advisor and a signature |
| Funding statements | **Do not invent** |

The user will personally invite advisors and obtain consent or signatures. **Never claim either advisor has agreed.**

## D. Technical package (this repository)

| Item | Status |
|---|---|
| Private GitHub repo | Exists (`thtcsec/touchguard`) — confirm whether organizers need a URL |
| English outline | `docs/proposal_outline_en.md` |
| Claims / evidence matrix | `docs/claims_evidence_matrix.md` |
| Demo plan | `docs/demo_plan.md` |
| Category evidence report | `docs/category_feasibility_report.md` (do not rewrite for the proposal) |
| Data audit | `docs/data_audit.md` |
| Chinese proposal | **Missing** (preferred by organizers; English allowed) |
| UI / video recording | **Not built**; walkthrough is from saved files |
| Raw RCT zip / frames | Local only; **not** submitted unless organizers require a data statement |
| New experiments after evidence freeze | **Stopped** |

## E. Pre-submit claim scan (must pass)

Before any external upload, every sentence in the DOCX/XLSX must survive `docs/claims_evidence_matrix.md`.

Refuse to submit if the forms say any of:

- C is better than B on clean data;
- the method is robot-validated or industrial;
- reacquisition was executed or shown to help;
- unseen-material generalization;
- leakage was discovered here as novel science;
- a named advisor has approved the work.

## F. Open actions for the user

1. Place the official DOCX and XLSX into the workspace or provide their paths.
2. Supply applicant / university fields.
3. Invite advisors; only then fill advisor rows.
4. Decide whether to add a Chinese version.
5. Produce scans and handwritten electronic signatures as the forms require.
6. Do not request new model searches before 15 November.
