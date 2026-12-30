# TouchGuard v2.0.0-alpha.6

**When is a second touch worth its cost?**

[Plan](docs/v2-alpha6.md) · [Paper](docs/v2-alpha6-manuscript.md) · [Supplement](docs/v2-alpha6-supplement.md) · [Related work](docs/v2-alpha6-literature.md) · [Tables](reports/v2-alpha6-evidence)

Local exploratory snapshot. The locked primary evaluation is holdout. Prior objects are labeled seen. Both sensor orders reuse the same TacQuad pairs. Keep the baseline. All cohorts are now seen.

## Portable reproduction

From the extracted directory use Python 3.11. Set PYTHONPATH to src. In PowerShell run

```powershell
python -m pip install -r requirements.txt
$env:PYTHONPATH="src"
python -m pytest -q tests/test_alpha6.py
python -m touchguard.alpha6
python -m touchguard.alpha6_audit
python -m touchguard.ridge6
```

The portable run starts with decision scores and refits the gate, controls and pilot calibration. It does not require image downloads or a GPU. Tests use a temporary directory. The subsequent commands regenerate tables and the graphic in place. The tested setup used NumPy 2.4.6, pandas 3.1.0, SciPy 1.17.1 and scikit-learn 1.9.1. A different solver or RNG can change exact comparisons.

Read results.json under holdout → budget → 15 → vs_margin for the primary contrast. Arrays contain estimate, lower and upper limits in points per 100. MSE and bias remain in signed-change units. Margin is stored with a negative sign for descending ordering. Columns prefixed take_ mark assignments under the 15% budget. The pilot_draws file describes a sensitivity analysis with the calibration map refit. The separate ridge files are post hoc. Reproducing the model-selection history requires the local Git repository.

## Full asset path

With the original trusted owner workspace, pinned Sparsh source and weights, CUDA PyTorch 2.5.1, torchvision 0.20.1, safetensors 0.8.0, einops 0.8.2 and curl, run the following with paths substituted for OWNER, CACHE and NEW.

```powershell
python -m touchguard.tacquad6 OWNER CACHE
python -m touchguard.alpha6 --owner OWNER --cache CACHE --out NEW
```

TacQuad downloads only selected ZIP byte ranges at revision 7b46e7836f6688788eb52e6988d563ea334f5dd0, verifies the directory digest and member CRCs, and uses the frozen mapping in docs/tacquad6.csv. The extraction assumes frame zero is a usable pre-contact reference. Contact windows use zero-based indices. The RCT cache is under data/rct/sprint-sparsh and the original pinned GelSight features under reports/v2-alpha5/features.npz in OWNER. Raw captures, encoder weights and feature caches are excluded. File hashes lock original bytes and newly serialized equivalents may differ. See the source links in the related work note.
