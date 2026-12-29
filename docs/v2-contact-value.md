# V2 experiment 01 · Choosing a second contact

This is a local exploratory experiment on previously inspected validation data. It leaves the competition pipeline and test cohort unchanged. The frozen classifier and choice of representation reflect past validation work. Only the new decision layer is cross-fitted.

## Fixed design before running

Use the 159 recorded Sparsh logistic validation pairs across 24 catalog IDs. Hold out one whole catalog at a time. Use only the first raw top-two probability gap (1 minus the saved margin uncertainty) for routing. Split the gap into four fixed equal-width bins, assigning exact boundaries to the higher bin. Avoid scaled confidence because temperature was fitted using the full validation set.

For each held-out catalog estimate first-only and equal-fusion error rates in the corresponding bin of other catalogs. Add 20 pseudo-observations at the corresponding pooled rate of the other catalogs for stability. If fewer than five other catalogs populate the bin, use the pooled rates alone. These are fixed design choices, not tuned parameters.

At unit misclassification loss compare estimated first error, estimated fusion error plus contact cost, and a fixed review loss. Break ties in that order except that review precedes an extra contact. A request always pays its cost and ends with equal fusion. Review is an assumed total loss including residual errors and time. There are no measured human outcomes.

Primary contrast is mean realized loss of the accept-or-review rule minus mean loss of the three-action rule. Use the same cross-fitted rates for both. Default contact cost 0.05, review loss 0.60. Include always accept, always fuse and always review. Report action counts, errors, rescues, harms and paired leave-one-catalog-out sensitivity with refitting. Display alternative costs for exploration only. Do not use this run for deployment, model selection or a new test evaluation.

## Reproduce locally

From this checkout with the project Python environment active, run in PowerShell.

```powershell
$env:PYTHONPATH = "src"
python -m touchguard contact-value
Start-Process reports/v2-contact-value/index.html
python -m pytest -q tests/test_contact_value.py
```

The Vietnamese dashboard works offline. The sliders recompute decisions and the sensitivity range in memory. To save a new JSON ledger alongside a dashboard, run e.g. `python -m touchguard contact-value --contact-cost 0.05 --review-loss 0.80 --out reports/v2-contact-value/review80`. Costs range from 0 to 1 in steps of 0.001. The input CSV fingerprint is checked after normalizing line endings.

## Observations

At the fixed contact cost of 0.05, only the first row was the primary scenario. The rest are exploratory scenarios examined after seeing the primary result. Gain is 100 times the reduction in mean loss compared with the accept-or-review rule. Positive values favor allowing another touch. Each refit removes one catalog and repeats the full cross-fitting procedure. The resulting range measures sensitivity to the sample composition.

| Review loss | Accept | Touch | Review | Fixes / new errors | Mean loss | Gain (pp) | Refit range (pp) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0.60 | 23 | 0 | 136 | 0 / 0 | 0.6013 | 0.00 | 0.00 to 0.00 |
| 0.70 | 76 | 14 | 69 | 0 / 0 | 0.6981 | -3.08 | -4.97 to 0.00 |
| 0.80 | 107 | 52 | 0 | 9 / 2 | 0.6453 | +4.15 | -0.46 to +5.85 |
| 0.90 | 107 | 52 | 0 | 9 / 2 | 0.6453 | +2.77 | -1.90 to +3.66 |
| 1.00 | 107 | 52 | 0 | 9 / 2 | 0.6453 | +2.77 | -1.90 to +3.66 |

At 0.60 the largest estimated advantage before paying for contact was 0.0228. The fee exceeded it for every pair. Fourteen of the 23 automatically accepted predictions were wrong. Always reviewing would cost 0.6000 under these assumptions.

At 0.80 the automatic decisions still made 100 errors across 159 pairs. Omitting catalog 0701260 reversed the gain. Fixes and new errors compare fused predictions to first predictions on selected pairs, while the gain also accounts for review and contact costs. Before drawing conclusions, measure review outcomes and costs, then validate a fixed policy on fresh catalogs.
