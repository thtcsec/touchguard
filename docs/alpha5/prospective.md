# Prospective spatial benchmark | acquisition protocol draft

The example is fictional. No robot ran. This tool schedules observations and validates records offline. It does not issue motion commands. Site coordinates are placeholders and must be replaced by verified specimen-local safe positions.

1. Assign a stable physical specimen ID across all conditions, a material category, a sensor and a pilot or confirmation split. Keep sibling cuts and product families together. Use a separate development pilot for contact settings and variance estimation. Record acquisition date, calibration, raw rest images, firmware, measurement units and sensor serial in a separate session manifest. Mask category labels when collecting observations.
2. Select four distinct reachable sites before viewing scores. Record actual location independently in the specimen frame. For visual guidance, reserve landmarks for registration validation and require maximum error below half the minimum inter-site separation. Otherwise omit visual targeting. Define force, dwell, reset and wear limits on the pilot with the equipment operator.
3. Freeze the specimen list, seed and schedule before collecting. Record actual order and every failure. Each block starts with the first scheduled location as anchor. The remaining three are the available alternatives in randomized collection order. Use neutral reset between trials. Record actual movement time, duration, integrated energy, peak normal force and raw sequence hash for each visit. Keep failed blocks separately with reasons and report their attrition.
4. Use the same gate and fusion across spatial policies. Score nearest versus the exact uniform mean at the same requests, with one paired contrast per specimen. Summarize performance against stop, first-answer harms and the best recorded choice in hindsight. Report timing and joules separately. Reset-to-site measurements cannot estimate direct travel from the anchor. For a causal comparison, randomize one live follow-up policy per new specimen and log the actual path and costs, with no reuse of indented sites.
5. Estimate recruitment from pilot dispersion. For a one-point target and specimen-level SD 0.05, a two-sided normal approximation with 80% power and 5% size requires 196 independent specimens. At SD 0.10 it requires 784. Recalculate using a pilot simulation that preserves family clusters and rare requests. Freeze exclusions, estimand, budget and sample size before confirmation. Do not use the present GelSight objects for that confirmation.

From the replay package root with src on PYTHONPATH, run the following in PowerShell.

```powershell
python -m touchguard.prospective docs/alpha5/example-sites.csv --seed 42 | Set-Content -Encoding utf8 schedule.csv
python -m touchguard.prospective docs/alpha5/example-sites.csv --seed 42 --log completed.csv
```

Fill a copy of the schedule named completed.csv. Use unique contact IDs and SHA-256 hashes of the raw frame sequence. Supply the rest image ID even when reused. The checker rejects duplicate or missing visits, changed order, inconsistent splits, duplicate hashes, absent identifiers and invalid measurements. A valid CSV cannot establish physical safety, calibration, independence or file authenticity.
