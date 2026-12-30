# Alpha 3 evidence | Experiments 10–13

Start with the [study](../../docs/v2-alpha3.md) and the [prior-art comparison](../../docs/v2-alpha3-literature.md). The registered primary location comparison holds the request mask fixed while changing the candidate choice.

| File | Contents |
|---|---|
| [12/location.json](12/location.json) | Fitted coefficients, policy comparisons, reverse ordering and decision criteria |
| [12/forward_actions.csv](12/forward_actions.csv) | All 633 recorded choices across 159 first contacts. Restrict to request=True for the 79 requested alternatives |
| [12/forward.csv](12/forward.csv) | One row per anchor and the corresponding uniform expectation |
| [12/reverse.csv](12/reverse.csv) | Same analysis with reversed first and original partner |
| [12/sensitivity.csv](12/sensitivity.csv) | Post hoc precision and all-anchor checks. Precision zero uses unrounded XY |
| [12/xy.csv](12/xy.csv) | Rounded first recorded coordinates for 1,480 contacts |
| [12/oof.csv](12/oof.csv) and [12/train_actions.csv](12/train_actions.csv) | Training-fold scores and candidate-level training outcomes |
| [bench/metrics.json](bench/metrics.json) | Representation and transfer summaries |
| [bench/ordinary.csv](bench/ordinary.csv) and [bench/held_sensor.csv](bench/held_sensor.csv) | RCT validation predictions in the two evaluation settings |
| [inventory.csv](inventory.csv) and [bench/external.csv](bench/external.csv) | Native Touch-Ex training inventory and frozen-model predictions for mapped examples |

The records derive from [RCT, He et al.](https://faerber-lab.github.io/RCT/) and [Touch-Ex, McLean and Hao](https://huggingface.co/datasets/gemixin/touch-ex/tree/889c8ada115dacb0d5019151ab257ecd757171fb) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Filtering, sampling, coordinate rounding, label mapping, action enumeration and predictions are TouchGuard transformations. The experiments use [Sparsh](https://github.com/facebookresearch/sparsh). No raw images, weights or private submission files are included.
