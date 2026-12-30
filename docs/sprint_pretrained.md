# Frozen tactile encoders · feasibility

## Sparsh DINO-Small

Sparsh studies self-supervised ViTs for DIGIT, GelSight 2017 and GelSight Mini.
The authors describe DIGIT pretraining on approximately 360,000 unlabeled
YCB-Slide and Touch-Slide samples, plus the GelSight portion of the mixture.
DINO-Small consumes two background-subtracted RGB images stacked into six
channels. The model card specifies a five-sample lag on nominal 60 FPS streams
and the official configuration uses 320×240 input and 16×16 patches. The
downloaded safetensors is 87,593,104 bytes. Code and weight distribution are
subject to the upstream CC BY-NC 4.0 project and model license. The experiment
uses a local checkpoint. Studio 2.1 distributes a converted ONNX encoder in its [release bundle](../MODEL-NOTICES.md). Confirm
permission for any use outside the license terms. [Paper](https://arxiv.org/abs/2410.24090) ·
[Official repository and license](https://github.com/facebookresearch/sparsh) ·
[Model card and checkpoint](https://huggingface.co/facebook/sparsh-dino-small)

The probe loads the pinned official encoder with strict weight matching and
uses mean normalized patch-token embeddings over middle and deepest depth
windows. It fits a catalog-weighted logistic head on the same RCT training
catalogs. No fine-tuning is required. The nominal stride represents sample
positions in a depth progression on RCT. It does not correspond to a measured
80 ms motion window. For incompatible archive image and rest geometries, the
adapter uses the earliest same-shape frame in that contact and records the
affected sequence IDs. This retains the fixed test cohort and changes the
background estimate for those records. The chosen pooling and fallback are
TouchGuard adaptations, and the authors' benchmark scores do not predict
TouchGuard material performance.

The frozen encoder **ran on the target RTX 4050** with PyTorch 2.5.1 and
CUDA 12.1. The loaded model has 21,894,144 parameters. A batch of 16
windows used **230.5 MiB peak allocated** and **276.0 MiB peak reserved**
PyTorch GPU memory. Memory figures exclude the driver and CUDA context.
Feature extraction took about 183 seconds for the 1,817 contacts on the
first complete pass. One sequence, `0701320__p1__s3`, needed the fallback.

The probe scored **0.264 validation macro-F1** and **42.47% held-out
accuracy**, with **0.356 macro-F1** and **37.74% balanced accuracy**.
The paired difference versus frame mean was +9.04 pp (95% catalog-cluster
interval −2.67 to +21.77). Versus majority it was +4.82 pp (−8.57 to +18.40).
Small Items remained at zero recall. This makes Sparsh the leading
representation candidate for a prospective evaluation. The frozen same-split
comparison leaves the majority-improvement claim unconfirmed, and the
separately locked CPU decision model is still used in the demo.
[Probe metrics](../reports/sprint-sparsh/metrics.json) ·
[Checkpoint, feature and environment fingerprints](../reports/sprint-sparsh/protocol_lock.json)

Independent re-extraction reproduced all 1,817 feature vectors exactly.
The separate linear-head fit reproduced the saved probabilities, decisions
and selection lock byte-for-byte. Repeating the routing follow-up also
reproduced its saved outputs. [Probe verification](../reports/sprint-sparsh/verification.json) ·
[Policy verification](../reports/sprint-sparsh-policy/verification.json)

Several integration failures occurred before training. A partial Torch install
and the upstream decoder-import dependencies blocked initial startup. The
adapter then hit mismatched frame and rest geometry during the first feature
pass. A later cache handoff carried Torch's version object into its metadata,
which the CPU-only environment could not deserialize. The final adapter
loads upstream encoder components directly, records the geometry fallback
and stores the version as plain text. Extracted embeddings were preserved
during the metadata conversion.

### Calibration and routing follow-up

Applying the same validation-only calibration and cost protocol to the fixed
probe reduced NLL **1.734 → 1.494** and ECE **0.237 → 0.078**. Error AUROC
from maximum probability was **0.624 raw** and **0.601 scaled**. At the fixed
abstention cost, it accepted **73/332 (21.99%)**, with **35.62% selective
risk**. Those results improve on the CPU scenario's coverage and risk on this
draw, with considerable residual error.

In the 147 scored pairs, Sparsh always-two had **seven rescues and five harms**.
Accuracy moved from **42.18% to 43.54%** and the scenario utility was
**−3.64 points**. The margin comparator at 25% cap had +0.92 points of utility
(95% catalog-cluster interval −2.01 to +3.71). The validation context screen
still returned `NO_CANDIDATE` across all budgets. This is a separately locked
exploratory result on the same replay observations.
[Protocol](sprint_probe_protocol.md) · [Policy metrics](../reports/sprint-sparsh-policy/metrics.json)

## T3-Tiny

T3 uses sensor-specific encoders and a shared trunk. Its FoTa dataset covers
more than three million observations from 13 sensors and 11 tasks. It includes
DIGIT and multiple GelSight variants. Its image protocol resizes to 256×256
and center-crops to 224×224 RGB before forming 16×16 patches. Authors report
12M parameters for Tiny and 45M for Small, including all encoders and
decoders. The released Tiny trunk is a 16.1 MB file and the DIGIT encoder is a
separate checkpoint. GitHub code and the released collection are marked MIT.
Frozen DIGIT encoder plus trunk and a train-only linear head is the first
RCT test. Fine-tuning can follow only with a strong validation reason and
sufficient independent catalogs. Full Tiny FP32 weights would occupy about
46 MiB at the reported parameter count before activations, workspace, and
runtime overhead. This is a storage estimate. T3 inference memory and RCT
accuracy were not measured in this sprint. [Paper and architecture](https://openreview.net/pdf?id=KXsropnmNI) ·
[Official implementation and license](https://github.com/gist-ailab/tectile-t3) ·
[Published Tiny checkpoints](https://huggingface.co/datasets/alanz-mit/FoundationTactile/tree/main/models/t3_tiny)

## Compatibility boundary

Both published approaches accept vision-based tactile inputs resembling RCT's
DIGIT frames. Source-language support for DIGIT is a feasibility signal.
TouchGuard needs a separate sensor-disjoint experiment for a cross-sensor
claim. The archive contains three DIGIT devices, and the sprint keeps them
within the original catalog-disjoint design. Fine-tuning either encoder would
consume GPU memory and limited catalog labels for model selection. Frozen
features allow all preprocessing, calibration and policy fitting to stay
within the existing split contract.
