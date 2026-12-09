# Independent tactile benchmark eligibility

No predictive results were used in candidate screening. Published pretraining sources for the exact Sparsh family include YCB-Slide, Touch-Slide, Touch and Go and ObjectFolder-Real. None is treated as independent. Absence from the published list establishes only unverified non-overlap. [Sparsh sources](https://github.com/facebookresearch/sparsh) · [Pinned DINO-Small model](https://huggingface.co/facebook/sparsh-dino-small/tree/1aa732e94c1dd58294d4553e139c4bbe90e1ba35)

| Candidate | Observations and provenance | Eligibility decision |
|---|---|---|
| SSVTP | RSS 2023 paper and Berkeley project link a dataset collected to track garment features using DIGIT. UniTouch later used six material labels in its evaluation. The reviewed sources do not establish matching downloadable labels, a pinned physical specimen/session manifest, archive checksum, verified usage terms, or independent press pairs for those material labels. | BLOCKED for this sprint. [Project and data](https://sites.google.com/berkeley.edu/ssvtp) · [Original paper](https://www.roboticsproceedings.org/rss19/p018.html) · [UniTouch](https://openaccess.thecvf.com/content/CVPR2024/html/Yang_Binding_Touch_to_Everything_Learning_Unified_Multimodal_Tactile_Representations_CVPR_2024_paper.html) |
| GelSight–HaTT | Stanford lists AVI orientation and location series for 93 HaTT textures and extras. Filenames give material, timestamps and sometimes orientation. Public page supplies a ZIP link, with terms, archive checksum, exact specimen identity mapping, and rest-frame convention unresolved. Cross-sensor input and label mapping would need validation. | BLOCKED. [Official dataset and acquisition](https://sites.google.com/stanford.edu/haptic-texture-generation/dataset) |
| VidTouch | Pinned HF revision 0e23af023af1dacc6f5cbffcdff4280fb0c483af, CC BY 4.0. Release publishes 144 Fabric IDs, 432 DIGIT videos, official 100/22/22 Fabric splits and per-file SHA-256. Supplier labels and later common-label projection distinguish weave, fiber composition, and usage. Clips show sustained lateral strokes, often starting loaded. Session IDs and calibrated force/contact onset are unavailable. | First eligible for a narrow Protocol B weave-transfer pilot with an explicitly loaded frame reference. Protocol A and external reacquisition are blocked by task mapping and contact semantics. [Release and licensing](https://huggingface.co/datasets/AQUILA-espresso/VidTouch/tree/0e23af023af1dacc6f5cbffcdff4280fb0c483af) · [Collection and split](https://huggingface.co/datasets/AQUILA-espresso/VidTouch) |
| TacQuad | Public AnyTouch source describes multi-sensor recordings and the HF snapshot totals about 69 GB. Independent presses, compatible labels/physical IDs, usable small archive boundaries, checksum and terms for a bounded candidate subset were not verified. | BLOCKED in this bounded comparison. [Collection](https://gewu-lab.github.io/AnyTouch/) · [Archive listing](https://huggingface.co/datasets/xxuan01/TacQuad/tree/main) |

## Freeze before media extraction

Evaluate only the two most frequent official common weave labels in
**training**, resolved lexically for ties. Keep their original supplier
label strings as identity mappings. Within each class and official split,
select up to eight training and four validation/test Fabric IDs in
seed-42 SHA-256 order and one recorded video per Fabric ID in lexical
filename order. Require at least six train and two validation and test
fabrics per class with no split overlaps. No external labels map into the
seven RCT categories. Verify checksums and use no additional benchmark
scripts. Limit local video downloads to 300 MB.

Decode at 5 FPS and take the first up to 16 decoded RGB samples. Resize to
240×320 portrait with FFmpeg bilinear filtering. Use the first sampled,
possibly already loaded frame as reference and extract the original frozen
encoder's stride-five pairs ending at the clip midpoint and sampled end.
This is a fixed video adapter for method transfer, not quality-equivalent
to documented RCT rest-image subtraction. Use two-class train-only logistic
recognition, then fit fixed C=.05 F5/F6 with train OOF recognition predictions
from two Fabric-held-out folds. Frozen validation median thresholds target
50% coverage. Report all scores, including undefined AUC if a test has only
one error outcome. Treat this as a descriptive pilot with at most eight test
specimens and unresolved pretraining overlap. No use of subsequent video
trials as a policy action.
