# V2 experiment 02 | First-contact recognition

## Local analysis plan recorded before running

Previously inspected RCT validation data, exploratory only. Use the frozen duplicate-aware split. Fit on train only. No test scoring, tuning, second contacts, force, sensor or catalog identifiers as features. A contact is a complete sequence at one position on one sensor. Sample five evenly spaced frames by descending archive height, repeating frames if needed.

Primary comparison against the reconstructed competition Sparsh logistic head is an equal probability mixture with a 128 px multiscale RGB deformation descriptor. Summarize differences from the shallow frame at four depths with intensity and spatial difference statistics. Use the same train-only standardization and catalog/class weighted logistic head (C=0.05). Check 24 px with identical processing, deepest-only differences at 128 px and standalone heads as diagnostics. These controls measure changes to the auxiliary branch only.

Primary endpoint is seven-class macro F1 on all 351 validation sequences. Report accuracy, catalog-averaged accuracy, per-class recall, sensor breakdown, paired corrections and harms, and sensitivity to dropping each validation catalog. Bootstrap paired differences with 10,000 catalog draws stratified within true class (seed 42). Singleton classes cannot contribute between-catalog variation. Require positive lower bounds for both primary F1 gain and accuracy gain before considering independent replication. No diagnostic arm can replace the primary after seeing results.

## Experiment 03 | Nonlinear head, recorded after experiment 02

The primary RGB mixture gained only 2 correct contacts, and the 24 px control matched its accuracy. Test a different hypothesis on frozen Sparsh alone. A nonlinear decision surface may improve category recognition across objects. Compare the same weighted linear baseline with an RBF SVM (C=3, gamma=scale, train-only standardization and identical sample weights). Include sensor-specific train mean subtraction before standardization as a diagnostic for sensor shift. No tuning.

First audit on five fixed training folds, shuffling catalogs within each class with seed 42 and assigning round-robin. Always retain the sole Small Items training catalog in fit, exclude its class from the six-class training-fold macro F1, count predictions into it as misses. Report pooled out-of-fold results and fold variation. Then report the same seven-class validation comparison as experiment 02 irrespective of direction. Require higher pooled training-fold F1 and positive validation lower bounds for both metrics to advance. Historical validation has been inspected repeatedly. No independent confirmation.

## Results and decision

All numbers below refer to historical validation. Fit used 1,134 sequences from 73 catalogs. Evaluation used 351 sequences from 24 separate catalogs. No new test scores were computed. All predictions use one recorded contact, potentially spanning multiple frames. The RBF classifier only outputs a class here. It has no calibrated confidence for routing.

| Representation and head | Correct | Accuracy (%) | Macro F1 x 100 |
|---|---:|---:|---:|
| Frozen Sparsh logistic | 130 | 37.04 | 26.38 |
| RGB 24 | 85 | 24.22 | 22.95 |
| RGB 128 | 76 | 21.65 | 20.73 |
| Deepest minus shallow 128 | 69 | 19.66 | 20.50 |
| Sparsh + RGB 24 | 132 | 37.61 | 26.85 |
| Sparsh + RGB 128 (primary 02) | 132 | 37.61 | 26.50 |
| Sparsh + deepest minus shallow 128 | 130 | 37.04 | 26.82 |
| Sparsh RBF (primary 03) | 142 | 40.46 | 28.06 |
| Sensor-centered Sparsh RBF | 138 | 39.32 | 25.00 |

Experiment 02 corrected 12 and lost 10. Its paired macro F1 difference was +0.12 points (95% interval -2.44 to +2.50). Both resolutions tied on accuracy. The image comparison only covers the auxiliary descriptor, with integer spatial offsets rounded down at each resolution. No conclusion follows about increasing the resolution of the encoder itself.

Experiment 03 corrected 35 and lost 23. Across catalogs 12 improved, 8 declined and 4 tied. Equal-catalog accuracy moved from 35.53% to 38.51%. Deleting each validation catalog in turn left accuracy gains of 2.10 to 3.90 points and macro F1 gains of 0.37 to 2.40 points with a fixed seven-label denominator. Removing singleton catalogs can leave a class with zero support. Retaining one sequence per duplicate component or omitting the single-frame sequence gave +3.43 accuracy points in each check.

| Paired RBF change | Points | Percentile 95% interval |
|---|---:|---:|
| Accuracy, stratified catalogs | +3.42 | +0.29 to +6.85 |
| Macro F1, stratified catalogs | +1.68 | -1.25 to +3.94 |
| Accuracy, unstratified catalogs (post hoc) | +3.42 | -0.29 to +7.53 |

The stratified analysis holds the catalog counts by class fixed, including one each for Crafts, Small Items and Wood. The unstratified check allows the mix to change. Both condition on the fitted models and omit training variability. These are exploratory intervals without multiplicity adjustment.

Across 1,119 training-fold predictions, RBF accuracy rose from 41.29% to 44.33% and improved in five of five folds. Six-class pooled macro F1 barely changed (32.18 to 32.26 points), improving in two folds. The 15 Small Items sequences were always retained in training. The training and validation endpoints differ in class coverage.

Paper and plastic together accounted for 16 extra correct predictions on validation. The remaining five classes lost four in aggregate. Small Items remained at 0/15, textiles fell from 2/24 to 1/24 and metal from 19/54 to 16/54. Sensors 1, 2 and 3 contributed +6, +7 and -1 respectively. Most of the RBF gain is concentrated in common classes.

**Decision.** Neither comparison cleared the fixed gate. Keep the original baseline. Prioritize more independent catalogs for underrepresented materials, freeze decisions before collecting new data and measure per-class performance across sensors. The analysis does not establish novelty, deployment readiness or improvement on an untouched population.

## Reproduction

Set `TG_RCT_OWNER` to the absolute path of your local data workspace. Run in this checkout using the original local RCT archive and frozen Sparsh cache. The owner path contains data/rct and reports/category. Check the frozen files before use. Two BLAS threads matched the original probabilities exactly on the study machine. A one-thread fit had a maximum probability discrepancy of 0.001995. The script fails if reproduction differs by more than 1e-12.

```powershell
$owner = $env:TG_RCT_OWNER
$python = "$owner/.venv/Scripts/python.exe"
$env:PYTHONPATH = 'src'
$out = "$owner/reports/v2-first-contact"
& $python -m touchguard.first_contact --owner $owner --out $out
& $python -m touchguard.nonlinear_contact --owner $owner --out $out
& $python -m touchguard.first_contact_audit $out
& $python -m touchguard.first_contact_plot $out
```

The extraction checks the manifest and sampled images. The run consults the split metadata for isolation and loads a frozen archive containing all embedding keys. Only train and validation vectors enter the probes. Repeated runs produced byte-identical validation CSVs and JSON metrics. The audit independently scores saved predictions with scikit-learn and checks held-out catalog and duplicate-component isolation.
