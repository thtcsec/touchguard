# TouchGuard • Second touch review

**Tactile material classification with traceable decisions to predict, abstain, or request a second touch.**

Open **TouchGuard.html** in a browser. This file is self-contained, works offline and uses 180 recorded pairs from 90 GelSight objects. The review compares stopping with acquiring another observation. It does not invoke the separate category abstention workflow or send commands to hardware.

## Try it

1. Start at the defaults. Cautious calibration with early skipping pays for two repeats. It corrects one answer and spoils none on this batch.
2. Choose **Highest expected gain**, then **No limits**. At cost 0.05 and budget 27, eight answers improve and one deteriorates. Select the red square to inspect the case.
3. Choose **Check after repeat**. You still pay for 27 acquisitions. The limits prevent the new error while sacrificing seven corrections. **Skip when limit reached** retains exactly the same answers but pays for only two acquisitions. Unused slots remain unused.
4. Adjust the limits. Each change spends one slot from the initial prediction. The breakdown in Material outcomes instead uses recorded true labels. Export full trace saves all 180 rows including retrospective outcomes, even when you have filtered the display. An unused partner's recorded result is present for auditing and was unavailable to the request policy.

Cost is measured in correct-answer equivalents. Net utility equals 100 times (corrections minus new errors minus total cost) divided by all first contacts. The cost slider changes the acquisition rule for calibrated and cautious modes. Fixed ranking, gap and robust cutoffs use cost for display only. Limits reset for each batch. The defaults are product examples, not validated operating limits.

## New score batches

Use the ZIP root, Python 3.11 and PowerShell. The example uses no true labels. It requires the seven decision scores from the compatible frozen TouchGuard RCT classifier. Do not substitute probabilities, free-form labels or images.

```powershell
python -m pip install -r requirements.txt
$env:PYTHONPATH="src"
$ev="reports/v2-alpha7-evidence"
python -m touchguard.batch7 "$ev/first_scores.csv" "$ev/second_scores.csv" decisions.csv --method lower --mode skip --limits 1 1 0 --budget 27 --fee 0.05
```

Use the provided CSV header exactly. Both files identify rows by the first observation's anchor. The second file supplies the next observation's seven scores on that key. Correct pairing and sensor compatibility are the caller's responsibility. The CLI reads both files offline. The Python function `touchguard.batch7.decide(first, fetch)` accepts a first-score DataFrame indexed by unique anchor and calls fetch(anchor) only for approved acquisitions. The callable returns the seven scores in the same order. Use recorded observations only. This software has no physical controller.

The optional limits are ordered Metal, Plastic/Rubber and Wood/Bamboo/Cork. Other initial predictions have zero change allowance in limited modes. The CLI creates a new output file and refuses to overwrite an existing file. Inspect scheduled, requested, reason, answer and cost. A skipped repeat keeps the initial answer. Use mode open to disable limits, limited to check after a paid repeat, or skip to avoid paying once a cap is spent.

## Audit and regeneration

```powershell
python -m pytest -q tests/test_alpha7.py
python -m touchguard.alpha7
python -m touchguard.review7 TouchGuard.html
```

The main script regenerates analysis tables using source out-of-fold scores, GelSight scores and the supplied compressed feature matrix. Re-extracting the latter requires the original local assets, pinned encoder and CUDA environment described in the alpha 5 project history. Use `python -m touchguard.representation7 OWNER reports/v2-alpha7-evidence`. The portable route omits the download and raw images.

### What changed in testing

| Policy on the same 180 pairs | Paid | Fixes | New errors | Net per 100 |
| --- | ---: | ---: | ---: | ---: |
| Highest value | 27 | 8 | 1 | +3.14 |
| Pilot calibration | 25 | 7 | 1 | +2.64 |
| Cautious calibration | 6 | 1 | 0 | +0.39 |
| Robust cutoff | 13 | 4 | 1 | +1.31 |
| Highest value, check after repeat | 27 | 1 | 0 | −0.19 |
| Highest value, skip at limit | 2 | 1 | 0 | +0.50 |

Cautious calibration uses the 20th percentile of 300 isotonic fits resampling pilot families. The displayed 20–80% range is a sensitivity summary. The robust cutoff uses the best pilot objective under a 25% adverse class-mixture shift. Both use a global 15% cap in this comparison.

The original pilot and evaluation sets share 22 inferred families. We therefore grouped the 180 objects into 65 name-based families and held each family out in one of five folds. Each fold is a separate batch, so per-batch limits reset. The cautious rule without limits earned +0.22 points with six fixes and four harms on the 360 pooled pairs. With early limits it scored −0.15, with two fixes and two harms. The robust cutoff without limits scored −1.31. Neither provides dependable improvement under these conditions.

Pilot subsets of 10, 25, 50 and 90 objects yielded mean signed-change prediction MSE of 0.17345, 0.15854, 0.15043 and 0.14903 across 100 seeded draws per size. The 90-object draws reuse the same full pilot. Smaller sets can select zero contacts. These are repeated simulations on seen data.

Adding temporal difference and patch dispersion to the mean Sparsh embedding reduced macro F1 from 44.04 to 33.53 on the original replay and from 35.81 to 32.93 under grouped folds. The mean model remains the reference. No live classifier has been replaced.

[Evidence](reports/v2-alpha7-evidence)

Full historical encoder refits require the local features.npz archive. The online inspector, recorded replay and score-based comparisons do not need this archive.
