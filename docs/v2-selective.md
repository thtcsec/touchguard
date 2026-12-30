# When is a second touch worth its cost?

## Experiment 06 · Selective recontact

Plan recorded before fitting the gate. The RCT validation outcomes have been inspected in earlier studies. This is exploratory development on unseen catalogs of known categories. Keep the competition release and RCT test cohort unchanged.

Use the frozen mean-window RBF classifier and the same equal decision-score fusion as alpha.1. Generate out-of-fold predictions on the five training catalog folds of experiment 03. Keep the sole Small Items catalog in the training partition of each classifier and out of gate fitting. Match contacts within each held-out fold by the frozen position and duplicate rules, seed 42. Train one ridge regression with alpha 50 on standardized first-contact signals to predict realized correctness change (+1, 0, −1). Use top score, top-two gap, similarity to nearest training catalog, cosine distance between the two windows of the same press and disagreement with the deep-window RBF. No second-contact signal, material identifier or label enters the decision.

Primary rule requests another contact only if estimated improvement exceeds 0.05, the assumed cost in error units. Compare net benefit against stopping on the 159 fixed validation pairs. Report 10,000 paired within-class catalog bootstrap draws (seed 42), always repeat, random repeat in expectation and lowest-margin first at equal count. Diagnostics rank the top 10%, 25% and 50% by score, rounding down. Ranking needs the whole batch. Do not select thresholds on validation. Treat as a candidate for further independent study only if the primary lower bound exceeds zero and net benefit beats the matched margin rule.

Secondary question for first-contact recognition. Average mean-window and deep-window RBF decision scores equally, without any extra touch. Compare seven-class macro F1 and accuracy with mean-only across all 351 validation contacts, reporting paired intervals. No hyperparameter search or external test reuse.

## Follow-up after inspecting experiment 06

The matched margin control looked stronger than ridge, especially for the lowest 10% of validation margins. This observation motivates a post hoc check. Compute a single 10th percentile threshold from the 502 training first-contact margins and freeze it. Strictly lower gaps request a repeat. Compare against never, always and ridge across 30 new deterministic pairings (seeds 100 through 129) and the original ordering reversed. Use the same 351 contacts, not new samples. Summarize the median and range across re-pairings, without treating them as independent. Also report training-fold outcomes for the fixed first-press mean/deep ensemble. No model promotion.

## Findings

The primary gate failed the promotion rule. At the assumed 0.05 repeat fee its expected random comparator at the same count was −0.55 points. The lowest-margin batch control spent the same amount and returned +1.01 points. Ridge selected 28 repeats and returned −0.88 points.

| Decision | Requests | Fixed | Broken | Net points per 100 pairs |
|---|---:|---:|---:|---:|
| Never repeat | 0 | 0 | 0 | 0 |
| Repeat all | 159 | 10 | 7 | −3.11 |
| Ridge | 28 | 1 | 1 | −0.88 |
| Lowest gaps, matched count | 28 | 5 | 2 | +1.01 |
| Lowest gaps, 10% budget | 15 | 5 | 0 | +2.67 |
| Training percentile, exploratory | 20 | 5 | 1 | +1.89 |

The training threshold of 0.99529 is on the RBF decision-score scale. A batch rank cannot be implemented for an isolated new contact. The follow-up threshold can decide one contact at a time, but the choice of percentile was informed by the observed validation comparisons. The interval for this fixed rule (−0.58 to +4.29 points) omits that selection uncertainty. Across 30 alternative pairings its median was +1.24 points, range −2.52 to +3.05, positive for 24. Reversing contact order returned −0.53 points. These checks reuse contacts and cannot establish independent replication.

A mean/deep ensemble corrected 15 first-contact mistakes and introduced 7 versus mean alone. Accuracy rose from 142/351 (40.46%) to 150/351 (42.74%), paired difference +2.28 points (95% interval 0.00 to +4.52). Seven-class macro F1 rose from 28.06 to 28.39 points (difference interval −1.17 to +1.58). Balanced accuracy fell by 0.57 points. Both models scored 44.33% accuracy across training folds, with six-class macro F1 falling from 32.26 to 30.92. Keep the original baseline. Independent objects and controlled order randomization are needed before deployment.

## Local replay

From this checkout with the project virtual environment active, point TG_RCT_OWNER at the original data workspace. The script checks the exact alpha.1 windows archive, then verifies the mean-model decisions against the tracked reference.

```powershell
$env:PYTHONPATH = 'src'
python -m touchguard.selective "$env:TG_RCT_OWNER/reports/v2-unseen/windows.npz" --out reports/v2-alpha2
python -m pytest -q tests/test_selective.py
Start-Process reports/v2-alpha2/index.html
```

The dashboard holds selected actions fixed as cost changes. Its alternate-order plot shows the exploratory threshold rule. The machine-readable records separate training pairs, first-contact predictions, replay decisions and sensitivity checks. Bootstrap intervals condition on the fitted models and selected action sets.
