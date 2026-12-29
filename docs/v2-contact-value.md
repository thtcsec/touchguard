# V2 experiment 01 · Choosing a second contact

This is a local exploratory experiment on previously inspected validation data. It leaves the competition pipeline and test cohort unchanged. The frozen classifier and choice of representation reflect past validation work. Only the new decision layer is cross-fitted.

## Fixed design before running

Use the 159 recorded Sparsh logistic validation pairs across 24 catalog IDs. Hold out one whole catalog at a time. Use only the first raw top-two probability gap (1 minus the saved margin uncertainty) for routing. Split the gap into four fixed equal-width bins, assigning exact boundaries to the higher bin. Avoid scaled confidence because temperature was fitted using the full validation set.

For each held-out catalog estimate first-only and equal-fusion error rates in the corresponding bin of other catalogs. Add 20 pseudo-observations at the corresponding pooled rate of the other catalogs for stability. If fewer than five other catalogs populate the bin, use the pooled rates alone. These are fixed design choices, not tuned parameters.

At unit misclassification loss compare estimated first error, estimated fusion error plus contact cost, and a fixed review loss. Break ties in that order except that review precedes an extra contact. A request always pays its cost and ends with equal fusion. Review is an assumed total loss including residual errors and time. There are no measured human outcomes.

Primary contrast is mean realized loss of the accept-or-review rule minus mean loss of the three-action rule. Use the same cross-fitted rates for both. Default contact cost 0.05, review loss 0.60. Include always accept, always fuse and always review. Report action counts, errors, rescues, harms and paired leave-one-catalog-out sensitivity with refitting. Display alternative costs for exploration only. Do not use this run for deployment, model selection or a new test evaluation.
