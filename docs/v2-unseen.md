# When is a second touch worth its cost?

TouchGuard classifies materials from recorded tactile images and measures which mistakes a second contact fixes or creates.

## Experiment 04 | Local design before observing temporal results

Target new catalogs of known categories, not open-set recognition. Use experiments 02 and 03 splits, checks and fixed RBF head. Extract separate mid and deep Sparsh paired-frame embeddings per contact using the frozen pipeline. Verify their arithmetic mean against the previous cache. Primary representation is the concatenation of mean and signed deep-minus-mid change. Controls use mid or deep alone. Contrast to mean RBF and report logistic reference. No parameter search. Repeat the five training folds, evaluate historical validation once and report paired catalog bootstrap differences. Require improved pooled training macro F1 and positive stratified lower limits for validation accuracy and macro F1 versus mean RBF. Keep all failures.

On the fixed 159 validation pairs, compare first prediction and equal mean of two RBF decision score vectors per pair, fee 0.05, no gate tuning. Report fixes, harms and paired catalog uncertainty. Scores are not calibrated probabilities. Report gain by low/high similarity to training catalogs using cosine of mean embedding to closest training catalog prototype. Fix boundary at median nearest-other-catalog similarity in train, exclude own catalog. No use of contact two for routing. This is a diagnostic, not a policy claim. No test evaluation.
