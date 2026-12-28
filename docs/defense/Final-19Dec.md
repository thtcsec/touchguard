# Team 71 defense package for 19 December 2026

**Third Prize** in the Fourth Tsinghua University–Goertek Innovation Proposal Competition. The [competition release](https://github.com/thtcsec/touchguard/releases/tag/v1.0.0-competition) preserves the original submission tree and award notice.

Open the [PowerPoint](TouchGuard-Final-Defense.pptx) and use normal slide advance. Slides 1–8 are the main presentation. Slides 9–14 are hidden appendices. The [English notes](Final-Notes-EN.md) mirror the spoken paragraphs in PowerPoint. The [22 questions](Final-QA-EN.md) cover the main objections and point to relevant appendices. Earlier WP scripts, hashes and live demonstration instructions describe previous versions.

The prepared script targets 7:40 for 731 spoken words. P06 shows an earlier CPU inference on recorded frames. P07 shows two historical Sparsh examples. No live sensor or browser is required.

## What the evidence supports

On the [historical Sparsh replay](../../reports/competitive-upgrade/history/utility.json), 7 corrections and 5 new errors across 147 pairs produced a net gain of 2 correct classifications. Suppose a mistake costs one unit and each extra contact costs 0.05. Always taking another reading then costs 7.35 units. A positive net return requires at least eight net corrections. Keeping all seven rescues and eliminating all five harms would still leave a shortfall of 0.35 units under these assumptions. This thought experiment fixes the number of rescues. A different action could change that count. A selective rule pays only for requests it actually makes.

The observed net utility per pair was −3.64 percentage points, with a 95% interval from −7.67 to +0.56. This leaves the sign uncertain. The [existing validation screen](../../reports/final-research/selection_lock.json) did not qualify a policy. The recommended next step is a prospective comparison with measured error costs, review time and cycle time before changing the screening process.

## Validation-only follow-up

The [protocol](fusion_protocol.md) was committed before running the alternative. Reproduce the [saved output](fusion_validation.json) from the repository root with the project dependencies installed.

```console
python src/touchguard/fusion_audit.py
python -m pytest -q tests/test_fusion_audit.py
```

The comparison uses 159 pairs from 24 validation catalogs that had already informed earlier work. First-only scored 52. Both equal averaging and weighting by maximum class probability scored 57, with 13 rescues and 8 harms each. One label changed between the fusion rules and both were wrong on that pair. Every paired correctness difference is zero, so the empirical bootstrap interval for their difference collapses to zero. This does not establish population equivalence.

With every extra contact charged, the weighted rule had −1.86 points of net utility versus first-only, with a catalog bootstrap interval of −8.09 to +4.26 points. It failed the predeclared screen. There was no follow-up comparison on the historical test, no new model selection and no change to the operational policy.

The result of the trial proposed on P08 is unknown. The use case does not imply a commercial agreement with Goertek.
