# WP12 · Public-release readiness audit

**Repository:** `thtcsec/touchguard`<br>
**Inspection date:** 2026-12-09<br>
**Original audit target:** `origin/main` @ `7a5ed7af48ce553fa72a64f86a36c42a105079d1`<br>
**WP12 closeout baseline:** `codex/touchguard-defense-prep` @ `c91b3e0b7464dab7e3cd461c595bdf6f2fb9ab74`<br>
**Visibility at closeout:** **PRIVATE** (`gh repo view` → `isPrivate: true`, rechecked 2026-12-09)<br>
**Visibility changed:** **No**

This audit classifies findings for a *future* public release. It does **not** authorize making the repository public, adding a license, rewriting history, or deleting branches/files.

## Audit freshness and current-baseline rechecks

The original inventory, history, and release-surface findings below were gathered against `origin/main` at `7a5ed7af48ce553fa72a64f86a36c42a105079d1`. They are not a complete audit of the newer defense-preparation history. WP12 closeout used `codex/touchguard-defense-prep` at `c91b3e0b7464dab7e3cd461c595bdf6f2fb9ab74`; only the checks listed here were revalidated against that baseline:

| Area | Rechecked result |
|---|---|
| README internal links | All internal links in both rewritten READMEs resolve; the `#reproduction` anchor exists. The RCT project URL is external. |
| Quick start | `requirements.txt`, `src/touchguard/__main__.py`, the `serve-demo` CLI command, and the local `/` and `/replay` routes exist. The demo was not launched. |
| Scientific claims | README figures and caveats match the owner-approved TG-04 claim: 42.47% (141/332), 37.65% majority, paired interval −8.616 to +18.438 points, spanning zero; superiority is not established. CPU `frame_mean` is identified separately. |
| Public/release surface | `gh repo view` reports private; no `LICENSE`/`COPYING`, `.github/workflows` paths, or tags were found at the baseline. A tracked-path scan found no `data/raw` paths or files with common archive/checkpoint extensions (`zip`, `joblib`, `safetensors`, `pt`, `pth`, `ckpt`, `onnx`, `pkl`, `bin`). |
| Local-only items | `codex/submission-20261115` remains a local branch. The defense PPTX and submission checklist are tracked. `_wp8b1_qa/` is untracked in the original defense worktree and was excluded from the isolated closeout worktree. |

The scan-coverage table below describes the **original audit target** unless a result is explicitly identified above as rechecked. Absolute-path and author-email history searches, high-signal secret searches across the newer defense history, and the defense PPTX contents were not repeated. These remain review items; no full commercial secret scanner was run.

## Executive summary

| Class | Count (unique issues) |
|---|---:|
| BLOCKER | 1 |
| NEEDS REVIEW | 9 |
| PASS | 7 |

**Not ready for an unrestricted public open-source release** until the license blocker and path/PII review items are resolved or accepted with documented risk.

## Scan coverage (honest)

| Scan | Executed? | Result summary |
|---|---|---|
| Tracked file inventory on `origin/main` | Yes (~355 paths) | No raw `.joblib` / `.safetensors` / RCT zip in Git |
| Filename pattern search (secret/credential/pem/key) | Yes | Only `docs/submission_checklist.md` matched “submission” |
| Working-tree / HEAD content patterns (private keys, `ghp_`, `github_pat_`, AWS `AKIA`) | Yes | **No matches** |
| Full-history `git grep` over `$(git rev-list --all)` for high-signal secret patterns | Attempted | No private-key / token-style blobs found via per-commit `git grep -l` |
| History search for absolute Windows paths (`D:\tu_projects`, `C:\Users`) | Yes (`git log -S`) | Multiple commits introduced absolute `D:\tu_projects\...` paths into docs/reports |
| Author emails from `git log` | Yes | `tht.csec2005@gmail.com`, `156418841+thtcsec@users.noreply.github.com` |
| GitHub Actions / workflow artifacts | Yes | **No** `.github/workflows`; no Actions logs to audit |
| Tags | Yes | None |
| Remote branches | Yes | `main`, defense-prep, several feature branches |

**Claim limit:** A full commercial secret-scanning product (e.g. gitleaks with custom rulesets against every blob) was **not** run. Do **not** treat this audit as “secrets cleared.”

## Findings

### BLOCKER

| ID | Finding | Evidence | Notes |
|---|---|---|---|
| B1 | **No TouchGuard software license** | No `LICENSE` / `COPYING` on the original audit target or current closeout baseline | Public visitors cannot determine reuse rights for TouchGuard-authored code. Upstream RCT/Sparsh licenses do **not** license this repository’s original code. **Recommend:** owner chooses a license (see § License recommendation) before opening the repo. **Do not add LICENSE in WP12 without approval.** |

### NEEDS REVIEW

| ID | Finding | Evidence | Suggested disposition |
|---|---|---|---|
| R1 | Absolute local paths (`D:\tu_projects\touchguard\...`) in tracked docs/reports | e.g. `docs/category_feasibility_report.md`, `docs/feasibility_report.md`, `docs/submission_checklist.md`, `docs/defense/demo_data_provenance.md`, `reports/category/commands.txt`, Sparsh extraction logs under `reports/sprint-sparsh/`, `reports/final-research/shallow_extraction.txt` | Redact to relative paths in a dedicated cleanup PR, or accept as low-sensitivity host layout leakage |
| R2 | Personal author email in Git history | `git log` → `tht.csec2005@gmail.com` | Expected for Git authorship; decide whether public history should use noreply only going forward (history rewrite **not** recommended without explicit approval) |
| R3 | Competition / submission operational docs | `docs/submission_checklist.md`, proposal drafts with pending personal fields | Review for personal data before public release; checklist currently has pending applicant fields rather than filled secrets |
| R4 | Defense package volume (PPTX, oral scripts, Q&A) | `docs/defense/*`, including `TouchGuard-Final-Defense.pptx` (~1.0 MB) | Confirm no embedded personal IDs, signatures, or institutional logos beyond factual text; PPTX binary not fully text-audited here |
| R5 | Institutional / competition naming in docs | e.g. `docs/finalist_defense.md` names the Fourth Tsinghua University–Goertek Innovation Proposal Competition; Team 71 appears in multiple defense docs | Factual competition context is documentable; ensure public README does **not** imply endorsement (WP12 README avoids logos and endorsement language) |
| R6 | Local-only branch `codex/submission-20261115` | Present locally; **not** listed on `origin/*` remotes at inspection | Keep unpushed, or audit before any push; public remotes currently omit it |
| R7 | Untracked local QA tree `_wp8b1_qa/` | Worktree only | Must not be committed; contains slide renders/crops |
| R8 | Large research CSVs with RCT-relative image paths + MD5s | e.g. `reports/mechanical-ablation/force_image_frames.csv` (~3.7 MB) | Does not embed pixels; still discloses dataset structure/identifiers—acceptable under RCT CC BY attribution norms, but confirm redistribution comfort |
| R9 | High-signal secret-pattern scan not repeated over the current defense history | The original limited scan targeted `origin/main`; newer defense commits were not scanned in this closeout | Re-run an approved scan before any visibility change. No comprehensive “all clear” is claimed. |

### PASS

| ID | Finding | Evidence |
|---|---|---|
| P1 | Repository remains private | `gh repo view` → PRIVATE |
| P2 | Raw RCT archive / extracts not in Git | `.gitignore` + inventory; no `data/raw` tracked |
| P3 | Model checkpoints not in Git | No tracked `.joblib` / `.pt` / `.safetensors` |
| P4 | No GitHub Actions to leak logs/artifacts | No `.github/` workflows |
| P5 | No tags exposing alternate trees | Empty tag list |
| P7 | Demo binds locally | `serve-demo` / `demo_server.py` → `127.0.0.1` |
| P8 | No common third-party model-weight binaries found in tracked files | Current-baseline filename scan found no `.joblib`, `.safetensors`, `.pt`, `.pth`, `.ckpt`, `.onnx`, `.pkl`, or `.bin`; third-party terms still need release review |

## Dependency and security posture

| Item | Status |
|---|---|
| `requirements.txt` | Scientific Python stack (numpy, pillow, pandas, scikit-learn, scipy, matplotlib, pyyaml, joblib, pytest) |
| Lockfile / SBOM | Not present |
| Automated Dependabot / CI vuln scan | Not present |
| Assessment | **NEEDS REVIEW** for production hardening; acceptable for research prototype if documented |

## Branches and publication surface

Remote branches that would become visible if the repo is made public while they remain:

- `origin/main`
- `origin/codex/touchguard-defense-prep`
- `origin/feature/budgeted-contact-trigger`
- `origin/feature/local-sequence-demo`
- `origin/feature/two-contact-replay`
- `origin/fix/data-provenance-and-fit-splits`

Local-only branches (not on `origin` at inspection) still exist in some clones (e.g. competitive-upgrade, final-research, mechanical-ablation, submission-20261115). The local `docs/wp12-readme-public-readiness` closeout branch is also not pushed. **NEEDS REVIEW** before any broad remote push.

## License recommendation (do not apply without approval)

### Ownership assumptions (unverified legally)

- TouchGuard-authored Python under `src/touchguard/`, tests, configs, and original Markdown/reports appear to be project-team work.
- Commit history shows GitHub user `thtcsec` / email `tht.csec2005@gmail.com` as author in this clone—**not** a legal ownership determination.
- Competition participation does not by itself transfer copyright to Tsinghua or Goertek.

### Distinguish components

| Component | Suggested treatment |
|---|---|
| TouchGuard-authored code & original docs | Choose an explicit OSS license **after owner approval**. **Recommendation:** **Apache-2.0** (aligns with RCT code license; clear patent language) or **MIT** if maximal simplicity is preferred. |
| RCT dataset | Remains **CC BY 4.0**; cite and attribute; do not claim TouchGuard owns it |
| RCT upstream code | **Apache-2.0**; separate from TouchGuard license |
| Sparsh code/weights | **CC BY-NC 4.0**; not redistributed here; commercial use restricted upstream |
| VidTouch (external pilot) | Follow Hugging Face / dataset terms recorded in competitive-upgrade docs |
| Defense PPTX / competition narratives | Copyright in slides/text remains with authors; institutional names are factual references only |

### Recommended release packaging (future)

1. Add `LICENSE` for TouchGuard-authored code only (owner-approved).
2. Add `NOTICE` or `THIRD_PARTY.md` listing RCT / Sparsh / VidTouch terms.
3. Keep data/checkpoints out of Git (current practice).

## Branding recommendation

| Do | Don't |
|---|---|
| Optional one-line factual competition attribution in docs (e.g. Team 71 / named competition) **if** still accurate | Do **not** add Tsinghua or Goertek logos |
| Keep README brand as “TouchGuard” text only | Do **not** imply official university or company maintenance/endorsement |
| Describe industrial screening as a proposed scenario | Do **not** claim Goertek deployment or commercial partnership |
| Prefer relative paths and competition-neutral README landing | Do **not** put partner marks on the first screen |

WP12 README redesign follows this recommendation: no logos, no endorsement claims, no competition branding on the landing page.

## README readiness (content)

Post–WP12 redesign on the isolated closeout branch:

- Problem-led structure with shared EN/ZH information architecture.
- Compact primary metrics + interval caveat.
- Architecture diagram (text).
- Short quick start; deep links for reproduction.
- No demo screenshot (none verified/committed).

## Residual blockers before flipping visibility

1. **B1** — Choose and add TouchGuard license (owner approval required).
2. Decide disposition for **R1–R9** (especially absolute paths, defense PPTX review, branch surface, and the newer history scan).
3. Optional: run a dedicated secret scanner (gitleaks/trufflehog) and attach the report.
4. Confirm whether remote feature/defense branches should remain when the repo becomes public.

**Visibility remains private until the owner explicitly changes it.**
