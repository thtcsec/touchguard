# December 16 follow-up protocol

This is a development check on previously inspected records. We have already seen historical results for both validation and test. The test ledger is closed to new fusion comparisons. Keep the installed model and policy frozen regardless of outcome.

## One alternative

For every validation pair in reports/final-research/pairs_incumbent_val.csv, join the two raw incumbent distributions in probabilities_val.csv by sequence ID. Weight each distribution by its largest probability and normalize the sum. Use the first maximum in ledger class order. Compare this single fixed rule with equal averaging, without tuning. Pay 0.05 for every second contact, including a discarded or unhelpful one. This tests fusion after acquisition and does not choose contacts.

Require exact reproduction of first, second and equal-mean labels. Report wins and losses versus equal averaging, rescues and harms versus first-only, changed labels, net utility and an interval for both contrasts. Resample whole catalog IDs with replacement 20,000 times with NumPy default_rng seed 711216. Compute pair-weighted means on the paired draws. Use percentile 95% intervals. A promising signal requires BOTH lower endpoints above zero. Even then, require a new independent study before promotion. Report all outcomes and stop after this comparison.

## Historical arithmetic

For the previously reported always-two replay, compute the number of net corrections needed to cover the assumed cost. Hold observed rescues fixed and remove all harms as a thought experiment. This is arithmetic on published counts, independent of the new rule. Do not report it as measured performance or an upper bound on other policies.
