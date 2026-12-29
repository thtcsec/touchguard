# V2 experiment 02 | First-contact recognition

## Local analysis plan recorded before running

Previously inspected RCT validation data, exploratory only. Use the frozen duplicate-aware split. Fit on train only. No test scoring, tuning, second contacts, force, sensor or catalog identifiers as features. A contact is a complete sequence at one position on one sensor. Sample five evenly spaced frames by descending archive height, repeating frames if needed.

Primary comparison against the reconstructed competition Sparsh logistic head is an equal probability mixture with a 128 px multiscale RGB deformation descriptor. Summarize differences from the shallow frame at four depths with intensity and spatial difference statistics. Use the same train-only standardization and catalog/class weighted logistic head (C=0.05). Check 24 px with identical processing, deepest-only differences at 128 px and standalone heads as diagnostics. These controls measure changes to the auxiliary branch only.

Primary endpoint is seven-class macro F1 on all 351 validation sequences. Report accuracy, catalog-averaged accuracy, per-class recall, sensor breakdown, paired corrections and harms, and sensitivity to dropping each validation catalog. Bootstrap paired differences with 10,000 catalog draws stratified within true class (seed 42). Singleton classes cannot contribute between-catalog variation. Require positive lower bounds for both primary F1 gain and accuracy gain before considering independent replication. No diagnostic arm can replace the primary after seeing results.

## Experiment 03 | Nonlinear head, recorded after experiment 02

The primary RGB mixture gained only 2 correct contacts, and the 24 px control matched its accuracy. Test a different hypothesis on frozen Sparsh alone. A nonlinear decision surface may improve category recognition across objects. Compare the same weighted linear baseline with an RBF SVM (C=3, gamma=scale, train-only standardization and identical sample weights). Include sensor-specific train mean subtraction before standardization as a diagnostic for sensor shift. No tuning.

First audit on five fixed training folds, shuffling catalogs within each class with seed 42 and assigning round-robin. Always retain the sole Small Items training catalog in fit, exclude its class from the six-class training-fold macro F1, count predictions into it as misses. Report pooled out-of-fold results and fold variation. Then report the same seven-class validation comparison as experiment 02 irrespective of direction. Require higher pooled training-fold F1 and positive validation lower bounds for both metrics to advance. Historical validation has been inspected repeatedly. No independent confirmation.
