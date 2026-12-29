# When is a second touch worth its cost?

TouchGuard classifies materials from recorded tactile images and measures which mistakes a second contact fixes or creates.

## Experiment 04 | Local design before observing temporal results

Target new catalogs of known categories, not open-set recognition. Use experiments 02 and 03 splits, checks and fixed RBF head. Extract separate mid and deep Sparsh paired-frame embeddings per contact using the frozen pipeline. Verify their arithmetic mean against the previous cache. Primary representation is the concatenation of mean and signed deep-minus-mid change. Controls use mid or deep alone. Contrast to mean RBF and report logistic reference. No parameter search. Repeat the five training folds, evaluate historical validation once and report paired catalog bootstrap differences. Require improved pooled training macro F1 and positive stratified lower limits for validation accuracy and macro F1 versus mean RBF. Keep all failures.

On the fixed 159 validation pairs, compare first prediction and equal mean of two RBF decision score vectors per pair, fee 0.05, no gate tuning. Report fixes, harms and paired catalog uncertainty. Scores are not calibrated probabilities. Report gain by low/high similarity to training catalogs using cosine of mean embedding to closest training catalog prototype. Fix boundary at median nearest-other-catalog similarity in train, exclude own catalog. No use of contact two for routing. This is a diagnostic, not a policy claim. No test evaluation.

## Experiment 05 | Touch-Ex cross-dataset stress test

Protocol recorded after checking metadata, before external prediction. Use frozen RCT-only mean RBF (primary), temporal RBF and logistic as diagnostics. All seven outputs remain available. No fine-tuning, thresholding, prompt or remapping after scoring. Report the two native test splits separately and combined, validation separately. One decision per interaction. Map metal to Metal, plastic, pet plastic, tpu and rubber to Plastic_Rubber, cotton to Textiles_Leather. Exclude ceramic, nylon bristles and the paper-wrapped tin can body. Keep the official no-contact baseline. Take frames at zero-based positions 60 and 119 paired with positions 55 and 114. These are ordinal proxies under sliding or rotation, not press depths. Report object-equal accuracy, contact accuracy, support, predictions outside mapped classes and always-plastic reference. Never pool these scores with RCT. No paired repeat claim here.

Source [Touch-Ex by Gemma McLean, supervised by Daniel Hao](https://huggingface.co/datasets/gemixin/touch-ex/tree/889c8ada115dacb0d5019151ab257ecd757171fb), University of Leicester, CC BY 4.0. Local transformations include temporal sampling, baseline subtraction, embedding and coarse taxonomy mapping. Only evaluation files used. This is a limited object-level transfer pilot. Physical identities across repositories and complete foundation-model pretraining membership cannot be verified.
