# Competitive upgrade · prespecified protocol

## Failure detection

Use the original RCT catalog manifest only for its 73 train and 24 validation
catalogs. No frozen test probabilities or features enter this study. Load the
trusted hash-matched local Sparsh cache and filter vectors immediately to the
authorized IDs. Outer folds are two stratified catalog half-splits because the
smallest development class contains two catalog groups. Within each fitting
stage assign sorted, seeded groups round-robin within category. Singleton
category groups are training anchors in inner splits, excluded from inner
assessment, with anchor counts recorded. Keep duplicate-connected clusters and
catalogs atomic. Abort on missing fitting classes, empty folds or catalog leakage.

Reuse the exact catalog-weighted, standardized logistic Sparsh probe in every
recognition fit and the existing cosine prototype functions. Every outer
prediction is out of fold. Within each outer fit, three grouped inner holdouts
fit candidate meta-estimators on two-fold cross-fitted recognition outputs from
the inner training partition. For the final outer model, use three-fold
cross-fitted recognition outputs from the entire outer training partition.
The inner assessment catalog is excluded from every fitted component of its
assessment, including meta-estimator training and geometric centers. Use
uncalibrated recognition probabilities for simple ranks. No new recognition
architecture, dimensionality reduction or temperature fitting is needed.
Do not use true-class distance as an input.

Compare F0 max probability, F1 margin, F2 entropy, F3 negative maximum logit
divided by the per-sample centered logit L2 norm (p=2, epsilon 1e-12),
F4 logistic geometry only, F5 logistic confidence only and F6 combined.
F3 is a fixed centered adaptation of normalized max-logit scoring using raw
decision_function logits. F4–F6 use train-only standardization and C in
[0.05, 0.5]. Select within inner assessment by mean grouped-fold AUROC,
ties by listed order. Choose the strongest F0–F3/F5 confidence baseline the
same way. Lock per-method thresholds at inner assessment's median risk score
to target 50% coverage. Use rank-uniform midranks of each outer model's inner
assessment scores to align heterogeneous score scales for pooled OOF ranking.
Report group-cluster intervals for paired differences. Treat two outer folds
as a coarse stability check. Aggregate complete failure at the catalog level.

Primary paired endpoint is F6 AUROC minus strongest inner-selected
confidence-only AUROC. GO requires gain >= .03, <= -.05 selective risk at
50% matched coverage, no AUPRC deterioration, improvement on a majority
of valid outer folds, leakage checks and reproducibility. If these point
requirements hold but the paired AUROC interval spans zero, label GO
preliminary. Otherwise NO_GO. Missing data are BLOCKED; inadequate
group-supported folds are UNDERPOWERED. Stop searching after the fixed comparison.

## Integration and offline replay

Use 24 development catalogs, two recorded positions at one sensor per catalog,
with a deterministic class-inclusive seeded selection and same-sensor
duplicate-disjoint pairing. Include the already audited geometry-mismatch
training contact if a distinct partner exists. Freeze manifest before decoding.
Use original archive MD5 and existing verified CPU artifact and checkpoint.
Repeat inference on bounded data and repeat Sparsh extraction when the original
pinned environment is available. Integration correctness is a separate test
result. A catalog ID is the available proxy for a specimen in RCT.

For the historical incumbent ledger, retain the 147-pair cohort and existing
costs and budget caps. Compute matched uniform-random utility analytically at
the actual realized request counts of existing comparator schedules and
report the oracle upper bound for capacity floor(n*cap), where the oracle
requests only a positive-gain contact at costs below one. Cluster bootstrap by
catalog with fixed seed 42. Choose the lexicographically first rescue and harm
episode IDs. Neither oracle nor outcomes are operational features.

## External data

Apply order SSVTP, GelSight–HaTT, VidTouch, TacQuad. Eligibility requires
accessible bounded files, verified use terms, trustworthy labels and physical
grouping, a reproducible frozen input convention and usable task mapping.
The absence of a published pretraining source is only unverified non-overlap.
A textile-only dataset may support external method transfer if its pinned
protocol, clip preparation, grouping and timestamps can be verified. Block
ineligible protocols without fitting or selecting by predictive results.
