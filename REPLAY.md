# TouchGuard v2.0.0-alpha.4

**When is a second touch worth its cost?**

Start with [the manuscript](docs/v2-alpha4-manuscript.md), [supplement](docs/v2-alpha4-supplement.md), [analysis lock](docs/v2-alpha4.md) and [tables](reports/v2-alpha4-evidence). The primary replication failed. We retain the prior baseline. No test-dependent change to the gate, classifier or location selection is promoted.

## Portable reproduction

From the extracted directory with Python 3.11, in PowerShell run

```powershell
python -m pip install -r requirements.txt
$env:PYTHONPATH="src"
python -m pytest -q tests/test_alpha4.py
python -m touchguard.alpha4
python -m touchguard.alpha4_plot
```

For POSIX shells use `export PYTHONPATH=src`. The tests rebuild both cohorts in a temporary directory. The two modules regenerate action tables, aggregate JSON and the figure in place. The audit checks the entire forward action grid against an independent implementation and the saved estimates. Exact file comparisons assume the original software stack. Original versions include NumPy 2.4.6, pandas 3.1.0, SciPy 1.17.1 and scikit-learn 1.9.1.

Each inputs CSV has one row per sequence, seven decision scores, first logged XY and first-to-last displacement. Blank geometry denotes a missing log. Each actions CSV has one row per eligible anchor and candidate. Filter on request and nearest together for executed replay choices. Other rows describe hypothetical choices. In JSON the points arrays contain the estimate and two percentile limits. The forward historical test location result should be −0.283447 [−1.530612, +0.666667]. The hindsight calculation is post hoc. No data from the historical test should be described as fresh in follow-up work.

## Full local rescore

With the original trusted feature cache in data/rct/sprint-sparsh/features.joblib, extracted logs under data/rct/rct_dataset/materials and data/raw/rct_dataset.zip under the same data root, run `python -m touchguard.alpha4 --owner PATH_TO_DATA_ROOT --out NEW_DIRECTORY`. Pass the directory containing data. The cache is checked before deserialization. This step fits the SVM on training only and checks development scores against the previous evidence. The archived replay starts after encoding and classifier fitting. It excludes the raw dataset and learned weights.

## External confirmation still required

Use the [RCT source](https://faerber-lab.github.io/RCT/) for dataset terms. A separate set of newly acquired materials remains necessary for external confirmation. Touch-Ex acquisition does not supply a matched spatial menu for these episodes. The local Touch3D readiness review did not establish equivalent press phases and rest references. The [DIGIT pose collection](https://huggingface.co/datasets/facebook/digit-pose-estimation) describes two objects for pose estimation, insufficient for this seven-category replication. We did not pool results across tasks.

The archive scan is a screening step. No reliable image projection was established, so the visual policy remains disabled. A visual follow-up needs measured correspondences from robot XY to image pixels for each setup, reserved landmarks and a bound on projection error relative to target separation. Do not infer this mapping by rescaling the bounding box of the recorded positions.
