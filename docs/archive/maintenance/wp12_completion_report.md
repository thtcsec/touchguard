# WP12 · Completion report

**Date:** 2026-12-09<br>
**Repo:** `thtcsec/touchguard` (visibility **PRIVATE** — unchanged)<br>
**Closeout baseline:** `codex/touchguard-defense-prep` @ `c91b3e0b7464dab7e3cd461c595bdf6f2fb9ab74`<br>
**Closeout branch:** `docs/wp12-readme-public-readiness` (based on the closeout baseline)<br>
**Git actions:** One local commit containing only the four WP12 files; no push, PR, merge, rebase, or history rewrite.

## Files inspected

- `README.md`, `README.zh-CN.md` (pre-redesign)
- `docs/maintenance/wp11_chinese_readme_audit.md`
- `docs/defense/approved_claims.md`
- `docs/final_research_results.md`
- `docs/defense/demo_data_provenance.md`
- `docs/competitive_upgrade_report.md`
- `docs/competitive_upgrade_reproduce.md`
- `docs/submission_checklist.md`, `docs/finalist_defense.md` (competition naming)
- `src/touchguard/demo_server.py`, `cli.py` (`serve-demo`)
- Top-level layout; `origin/main` tracked inventory (~355 files)
- Remote/local branches; tags; `.github` absence
- History/path/secret pattern scans (see public-readiness audit)
- Current closeout baseline, README links and quick-start paths, current repository visibility, and selected tracked release-surface paths (see audit freshness section)

## README changes

Both `README.md` and `README.zh-CN.md` were rewritten as visitor-facing entry points.

**Removed from the landing page:** chronological experiment archives, long CLI reproductions, WP narrative, repeated caveat stacks, historical metric tables.

**Retained with care:** locked Sparsh 42.47% / majority 37.65% / interval spanning zero; NO_GO / NO_CANDIDATE / 7–5 replay; CPU vs Sparsh demo labelling; licensing boundaries.

## New information architecture (shared)

1. Title + one-sentence positioning
2. Problem statement (`predict` / `abstain` / `reacquire`)
3. Why the problem is difficult
4. System overview + text architecture diagram
5. Current research results (compact)
6. Demo preview + quick start
7. Limitations and non-claims
8. Dig deeper (links)
9. Data, attribution, licensing, citation

No demo screenshot added (no verified committed UI image). No logos / partner branding.

## English–Chinese parity

| Check | Result |
|---|---|
| Same section order | **Pass** |
| Same scientific claims / metrics / interval | **Pass** |
| Same architecture and demo description | **Pass** |
| Same quick-start capability | **Pass** |
| Same licensing / attribution boundaries | **Pass** |
| Natural ZH (not literal MT) | **Pass** (technical Simplified Chinese with retained English identifiers) |

## Public-readiness blockers

From `wp12_public_readiness_audit.md`:

| Class | Items |
|---|---|
| **BLOCKER** | B1 — no TouchGuard `LICENSE` |
| **NEEDS REVIEW** | Absolute `D:\tu_projects\...` paths; author email in history; submission/defense materials; PPTX binary review; competition naming docs; local submission branch; `_wp8b1_qa/`; large path/MD5 CSVs; secret-pattern scan of newer defense history |
| **PASS (rechecked at closeout baseline)** | Still private; no raw data or common checkpoint/archive binaries in tracked paths; no workflow paths |

**Not claimed:** a full commercial secret-scan “all clear.”

## License recommendation

Recommend owner-approved **Apache-2.0** (or MIT) for TouchGuard-authored code only, plus a third-party notice for RCT (CC BY 4.0 / Apache-2.0), Sparsh (CC BY-NC 4.0), and VidTouch terms. **No LICENSE file added.**

## Branding recommendation

Text-only TouchGuard branding. Optional factual competition attribution in deeper docs only. No Tsinghua/Goertek logos; no endorsement or deployment claims. WP12 READMEs follow this.

## Tests and checks actually performed

| Check | Result |
|---|---|
| README internal links | Pass (14 links per README; all internal targets and `#reproduction` resolve) |
| Quick-start paths | Pass (`requirements.txt`, package entrypoint, `serve-demo`, and local UI routes exist) |
| Scientific claims and bilingual parity | Pass against owner-approved TG-04 wording; interval spans zero and the CPU demo is separately identified |
| `gh repo view` visibility | PRIVATE (rechecked against the current closeout baseline) |
| Current tracked release surface | No license, workflow paths, tags, or common dataset/model binaries found; exact scope is documented in the audit |
| History scans and defense PPTX review | Not repeated across the newer defense history; remain unresolved/review items |
| `pytest` | **Not re-run** in WP12 (no code/behaviour change) |
| Demo live launch / screenshot capture | **Not performed** |

## Confirmation

- Repository visibility remains **private**.
- No history rewrite, deletions, LICENSE, logos, push, or PR.
- The original defense-preparation worktree was left unchanged, including its pre-existing `_wp8b1_qa/` tree. The research checkout and its separate `.gitignore` modification were also left untouched.
- The isolated closeout worktree and local commit contain only the two README files and these two maintenance reports.
