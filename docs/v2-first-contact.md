# V2 experiment 02 | First-contact recognition

## Local analysis plan recorded before running

Previously inspected RCT validation data, exploratory only. Use the frozen duplicate-aware split. Fit on train only. No test scoring, tuning, second contacts, force, sensor or catalog identifiers as features. A contact is a complete sequence at one position on one sensor. Sample five evenly spaced frames by descending archive height, repeating frames if needed.

Primary comparison against the reconstructed competition Sparsh logistic head is an equal probability mixture with a 128 px multiscale RGB deformation descriptor. Summarize differences from the shallow frame at four depths with intensity and spatial difference statistics. Use the same train-only standardization and catalog/class weighted logistic head (C=0.05). Check 24 px with identical processing, deepest-only differences at 128 px and standalone heads as diagnostics. These controls measure changes to the auxiliary branch only.

Primary endpoint is seven-class macro F1 on all 351 validation sequences. Report accuracy, catalog-averaged accuracy, per-class recall, sensor breakdown, paired corrections and harms, and sensitivity to dropping each validation catalog. Bootstrap paired differences with 10,000 catalog draws stratified within true class (seed 42). Singleton classes cannot contribute between-catalog variation. Require positive lower bounds for both primary F1 gain and accuracy gain before considering independent replication. No diagnostic arm can replace the primary after seeing results.
