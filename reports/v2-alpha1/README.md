# Alpha 1 evidence

From the repository root, install the base requirements, put `src` on `PYTHONPATH` and run the following command with Python 3.11.

```sh
python -m touchguard.unseen_audit reports/v2-alpha1
```

This checks saved predictions, fold isolation, pairing and denominators. It does not train a model. [Full GPU extraction and model fitting](../../docs/v2-unseen.md#full-reproduction) require separate assets.

| File | Observation |
|---|---|
| [folds.csv](folds.csv) | 1,119 out-of-fold RCT predictions across six represented categories |
| [validation.csv](validation.csv) | 351 contacts on 24 held-out validation catalogs |
| [pairs.csv](pairs.csv) | 159 disjoint pairs from those contacts, with first and combined predictions |
| [touch_ex_inventory.csv](touch_ex_inventory.csv) | 162 source interactions with exclusion indicated by an empty label |
| [external.csv](external.csv) | 126 mapped interactions including 36 validation and 90 test examples |
| [results.json](results.json) | Metrics, denominators, split summaries and uncertainty estimates |

In the JSON, scores and differences are fractions. Multiply by 100 for the point scale in the figure. The mean and temporal classifiers use RBF kernels. Their second-contact rule averages decision scores. A positive net benefit means fewer errors after paying for every repeat.

Derived RCT records from [He, Färber and Calandra](https://faerber-lab.github.io/RCT/) and Touch-Ex records from [McLean and Hao](https://huggingface.co/datasets/gemixin/touch-ex/tree/889c8ada115dacb0d5019151ab257ecd757171fb) are attributed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Changes include filtering, grouping, label mapping and model predictions. The encoder is [Sparsh](https://github.com/facebookresearch/sparsh). Raw images and weights are excluded.
