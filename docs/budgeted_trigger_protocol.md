# Budgeted contact trigger protocol

Frozen 2026-11-03 before candidate comparisons. Exploratory development: historical test outcomes motivated this experiment.

Reuse exact episodes_val/test.json from reports/replay, with first contacts unchanged. Verify model/gate against the demo freeze, class order, split and episode hashes. Prior replay did not persist sequence scores; reconstruct validation from the frozen model and test from saved frame vectors, checking prediction, confidence and quality against historical sequence outputs. Hash the reconstructed caches and actual input files. No fitting or recalibration.

Candidates only: request budgets 25%, 50%, 75%. For each, sort valid validation first-contact confidence scores; set request threshold to nextafter(the kth smallest, +infinity), k=ceil(target*N)-number of quality-invalid first contacts (bounded to valid count). Quality failures always request. Strict score<threshold; all ties request together. Achieved budgets can exceed targets. Final acceptance threshold remains 0.360006186645478.

Use quality-valid evidence only; mean two sequence vectors when requested, otherwise first vector. Zero valid vectors -> terminal ABSTAIN. Apply final threshold after fusion; no third contact. Score is uncalibrated. Also evaluate identical schedules without final confidence abstention (still abstain on zero valid evidence).

Validation selection: candidates only; coverage>=0.90, mean contacts<=1.50. Minimize wrong accepted/N; ties maximize correct accepted/N, then minimize contacts, then lower target. None eligible -> NO_CANDIDATE, no new test comparison. Save selection and configuration hash before loading test scores.

If selected, evaluate only that candidate on test with one-contact ungated/selective, original adaptive, always-two ungated/selective. Primary random controls: Bernoulli probability equal to selected achieved validation request fraction, seeds 1001..1020. Same valid fusion/final threshold. Additional batch diagnostic: exactly the adaptive test request count assigned by seeded shuffle (same seeds), count only, no labels. Report ungated counterparts for each schedule.

Metrics: N, accepted/rejected, coverage, errors/accepted (undefined at zero), correct accepted/N, wrong accepted/N, contacts and requests; accuracy/macro-F1 without abstention; recovery/harm/abstention and confidently wrong bypasses. Paired differences; descriptive 200-resample material-cluster intervals, seed 42. No independent-frame inference. Assess cost/error/coverage dominance and random ranges, never claim superiority from tiny differences.

Materials overlap splits, catalog IDs do not establish specimen UUID, sparse classes remain, and the previously inspected test is exploratory. No physical reacquisition, safety, or deployment claim. This ends routing threshold experiments in this iteration.
