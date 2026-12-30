# TouchGuard v2.0.0-alpha.5 | Local research snapshot

**When is a second touch worth its cost?**

[Manuscript](docs/v2-alpha5-manuscript.md) · [Supplement](docs/v2-alpha5-supplement.md) · [Local lock](docs/v2-alpha5.md) · [Prospective design](docs/alpha5/prospective.md) · [Evidence](reports/v2-alpha5-evidence)

The primary result fails the adoption criteria. No threshold was retuned and no replacement model was deployed. The pooled 64-object contrast is −3.9453 points per 100 (−7.8516 to −0.2344). The two direct policies use the same seven-way classifier. Only three mapped categories are represented. The five-way refit is a separate task with overlapping objects. Both sets are now seen.

## Portable replay

Use Python 3.11 from the package root. PowerShell commands follow. On POSIX set PYTHONPATH with export instead. The replay requires no GPU, external files or network once dependencies are installed.

```powershell
python -m pip install -r requirements.txt
$env:PYTHONPATH="src"
python -m pytest -q tests/test_alpha5.py
python -m touchguard.alpha5
python -m touchguard.alpha5_audit
```

Tests rebuild the models from RCT training-fold scores and check the archived results in a temporary directory. The following commands regenerate the action tables and plot in place. Tested with NumPy 2.4.6, pandas 3.1.0, SciPy 1.17.1 and scikit-learn 1.9.1. Solver or bootstrap differences may affect exact comparisons across versions.

## Reading the evidence

- The inventory records object IDs, native split and SHA-256 of each decoded array. The two incomplete training objects are documented in the supplement. Direct and refit CSVs contain per-grasp class decision scores.
- In the pair tables, value estimates signed gain before cost. Request uses a strict 0.05 cutoff. Legacy uses the earlier gap threshold with fixed recorded partners. Matched and risk take the same volume as request. Keep denotes a potential veto, applied only after a paid request in the veto variants. Change records the unvetoed counterfactual.
- In results.json, each net or contrast array contains estimate, lower limit and upper limit in points per 100. The bootstrap interval conditions on the fitted models. Matched and risk controls use fixed assigned requests. The additional rank files use a different, post hoc budget and rerank within every draw. Balanced means the unweighted mean over observed categories. Clipping and family exclusions retain the fitted models.
- The original RCT test cohort was inspected in earlier work. RCT numbers are diagnostics. The prospective schedule contains only fictional sites.

## Source-level verification

The [external collection](https://huggingface.co/datasets/mburgjr/GelSight-YoungsModulus/tree/288be3dd295c3b67220df74da98a125e37231dfd) supplies distinct grasp IDs and augmentations. See [Burgess et al.](https://arxiv.org/abs/2406.15304) for acquisition context. [RCT](https://faerber-lab.github.io/RCT/) supplies training contacts. The package excludes raw arrays, local feature caches, and third-party weights.

To verify the external images without inference, set CACHE to a separate writable download directory and run `python -m touchguard.gel5_verify CACHE`. This retrieves the pinned archive directory and selected members via curl byte ranges, validates CRCs and compares all decoded hashes and clipping counts to the inventory.

For full rescoring use the original trusted RCT asset root with data/rct/sprint-sparsh containing source, dino_vitsmall.safetensors and features.joblib. The hashes and upstream commit are pinned. Use CUDA PyTorch 2.5.1, torchvision 0.20.1, safetensors 0.8.0 and einops 0.8.2. Run `python -m touchguard.gel5 OWNER CACHE` then `python -m touchguard.alpha5 --owner OWNER --cache CACHE --out NEW_DIRECTORY`. Replace uppercase arguments with paths. The optional external encoder path does not regenerate the original RCT training-fold features.

## Publication boundary

The test is an external check of the repeat decision on recorded grasps. There is no claim of seven-category external coverage, measured energy savings or prospective robot validation. See [Jitkrittum et al.](https://arxiv.org/abs/2307.02764) for related cascade deferral and [Böhm et al.](https://arxiv.org/abs/2403.13701) for active tactile sampling. Our narrower contribution is the signed error accounting and threshold-versus-ranking analysis under this particular transfer.
