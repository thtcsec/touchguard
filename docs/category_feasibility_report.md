# TouchGuard category feasibility report

Date: 2026-11-01. This report is the real-archive category experiment.
The previous `docs/feasibility_report.md` and `reports/` outputs remain the demo-only stage.
The blocked sequence-only split audit is preserved under `reports/category/blocked_sequence_split/`.

Working title context: TouchGuard — predict or abstain/reacquire on tactile contact sequences.
This is a software study on public RCT data. No robot, partner, UI, or competition document.

## Final verdict

- **Pipeline feasibility:** YES.
- **Category-model usefulness:** YES, limited.
- **Incremental benefit of C over B:** NO.
- **Enough evidence to justify a competition proposal:** **NOT YET**. There is a working pipeline and a category signal, but this is one bounded offline experiment on public data. It is not enough to justify writing a competition proposal in this round.
- **Method-effectiveness decision:** **CONDITIONAL GO** (a verified download or passing tests alone do not establish method effectiveness).

Quality checks in gate C are ordinary input validation (unreadable / near-black / extremely blurred frames). They are not a novel tactile reliability method.

## Archive access

- Official URL: `https://figshare.com/ndownloader/files/65037834`
- Local path: `D:\tu_projects\touchguard\data\raw\rct_dataset.zip`
- Size: 9905561734 bytes (9.2253 GiB)
- Published MD5: `96ea9966d9e203fd8f1acbbf029985f6`
- Local MD5: `96ea9966d9e203fd8f1acbbf029985f6`
- Publisher checksum match: True
- Status: REUSED_EXTRACT — Reused extracted files match provenance from a successfully verified archive.
- Extract provenance: OK — Reused extracted files match provenance from a successfully verified archive.
- Official verified extract: True

## Zip inspection (before extraction)

- Entries: 77004
- Catalog members: ['rct_dataset/material_categories.json']
- Contact image members: 29279
- Force txt members: 3654
- CSV members: 82 (41 AppleDouble `__MACOSX` entries)
- Material directories named in the zip: 122
- Sensor IDs in paths: ['1', '2', '3']
- Position IDs in paths: ['1', '10', '11', '12', '13', '14', '15', '16', '17', '18', '2', '3', '4', '5', '6', '7', '8', '9']
- Suffix counts: `{".csv": 82, ".ds_store": 4, ".jpg": 244, ".json": 3692, ".jsonl": 4, ".md": 2, ".png": 59540, ".txt": 3654, "<none>": 4893}`

Category labels were taken only from `material_categories.json` inside the archive. Filenames were not used as class names.

## Dataset / subset

- Layout: archive
- Frames scanned: 29279
- Sequences: 1832
- Materials: 122
- Sensors: 3
- Positions: 18
- Categories present after official mapping: ['Crafts', 'Metal', 'Paper_Cardboard', 'Plastic_Rubber', 'Small_Items', 'Textiles_Leather', 'Wood_Bamboo_Cork']
- Frames with official category: 29039
- Frames without official catalog match: 240
- Unlabeled sequences (no official top_category): 15
- Records kept after coverage filter: 29039
- Records dropped (unlabeled or sparse class): 240
- Included categories: ['Crafts', 'Metal', 'Paper_Cardboard', 'Plastic_Rubber', 'Small_Items', 'Textiles_Leather', 'Wood_Bamboo_Cork']
- Excluded categories: `{}`
- Directory `material_070020` did not match an `id` / `id_short` in official `material_categories.json`; those frames were left unlabeled. No substitute mapping was invented.
- Opened archive contact files use both `depth_107.png` and `depth_106.8.png`. The adapter accepts integer and dotted depth stems from those inspected names.

## Splits (duplicate-connected sequence components)

Unit: connected component of contact sequences that share any non-null exact-file MD5, including transitive links. Every frame in a sequence and every sequence in a component is assigned to one split.
These groups prevent known exact-duplicate leakage; they do **not** establish independence between materials or eliminate all possible similarities.
**This experiment does not test unseen-material generalization.**

- Components: 1809
- Linked (multi-sequence) components: 7
- Size histogram: `{"1": 1802, "2": 6, "3": 1}`
- Achieved proportions: `{"target": {"train": 0.6, "val": 0.2, "test": 0.2}, "frames": {"train": 0.6007, "val": 0.1999, "test": 0.1994}, "sequences": {"train": 0.601, "val": 0.1998, "test": 0.1992}, "components": {"train": 0.5998, "val": 0.2001, "test": 0.2001}}`
- Class coverage: `{"train": {"present": ["Crafts", "Metal", "Paper_Cardboard", "Plastic_Rubber", "Small_Items", "Textiles_Leather", "Wood_Bamboo_Cork"], "missing": []}, "val": {"present": ["Crafts", "Metal", "Paper_Cardboard", "Plastic_Rubber", "Small_Items", "Textiles_Leather", "Wood_Bamboo_Cork"], "missing": []}, "test": {"present": ["Crafts", "Metal", "Paper_Cardboard", "Plastic_Rubber", "Small_Items", "Textiles_Leather", "Wood_Bamboo_Cork"], "missing": []}}`

| Split | Frames | Sequences | Components | Materials | Sensors | Labels |
|---|---:|---:|---:|---:|---:|---:|
| train | 17444 | 1092 | 1085 | 121 | 3 | 7 |
| val | 5805 | 363 | 362 | 114 | 3 | 7 |
| test | 5790 | 362 | 362 | 117 | 3 | 7 |

- Sequence overlap: `{"train_val": [], "train_test": [], "val_test": []}`
- Component overlap: `{"train_val": [], "train_test": [], "val_test": []}`
- Cross-split MD5 duplicates blocked: False
- Component overlap blocked: False
- Duplicate MD5 groups remaining: 0
- Sequences in remaining duplicate groups: []
- Linked component sequence IDs: `[["0700070__p1__s2", "0700070__p1__s3"], ["0701490__p4__s2", "0701490__p4__s3"], ["0701490__p8__s1", "0701490__p8__s3"], ["0710340__p3__s1", "0710340__p3__s3"], ["701440__p10__s1", "701440__p10__s2", "701440__p10__s3"], ["701440__p2__s1", "701440__p2__s3"], ["701440__p3__s1", "701440__p3__s3"]]`
- Materials in more than one split: 121
- Sequences per label (train): `{"Crafts": 37, "Metal": 227, "Paper_Cardboard": 367, "Plastic_Rubber": 283, "Small_Items": 26, "Textiles_Leather": 89, "Wood_Bamboo_Cork": 63}`
- Sequences per label (val): `{"Crafts": 13, "Metal": 75, "Paper_Cardboard": 123, "Plastic_Rubber": 94, "Small_Items": 8, "Textiles_Leather": 29, "Wood_Bamboo_Cork": 21}`
- Sequences per label (test): `{"Crafts": 13, "Metal": 74, "Paper_Cardboard": 123, "Plastic_Rubber": 94, "Small_Items": 8, "Textiles_Leather": 29, "Wood_Bamboo_Cork": 21}`

## Model

- Baseline: `StandardScaler + LogisticRegression` with `24x24_grayscale_pixels_plus_16bin_histogram`
- Train seconds (features + fit): 193.31855259998702
- Fit-only seconds: 17.02983069999027
- Train frames / sequences: 17444 / 1092
- No additional models were searched.

## Validation gate (frozen before test)

- n_val_sequences: 363
- Coverage policy: labelled ~90% coverage comparator, **not** a reliability guarantee.
- Confidence threshold: 0.360006186645478
- Achieved val coverage: 0.9008264462809917
- Deployment readiness: **NOT_CLAIMED**
- Reasons: ['Validation is above the near-chance / confidently-wrong failure bar. This is not a deployment-ready claim.']
- Uncertainty: Validation uses 363 sequences. Interval estimates are wide at this sample size; do not treat a single operating point as stable.

If validation is unusable or the model is confidently wrong, readiness is FAILED. Hitting the coverage target does not convert that into a successful gate.

## Reference predictors (sequence-level)

### validation
- Majority-class (Paper_Cardboard): accuracy 0.3388, macro-F1 0.0723
- Class-balanced random (expected acc 0.1429): draw accuracy 0.1543, mean accuracy 0.1436, mean macro-F1 0.1195

### test
- Majority-class (Paper_Cardboard): accuracy 0.3398, macro-F1 0.0725
- Class-balanced random (expected acc 0.1429): draw accuracy 0.1464, mean accuracy 0.1445, mean macro-F1 0.1206

## Clean held-out test (untouched until after validation freeze)

Chance accuracy for 7 classes is 0.143.
If a gate accepts zero predictions, selective risk is undefined and accepted count is 0.

| Gate | Coverage | Selective risk | Ungated acc | Ungated macro-F1 | Accepted | Clean reject |
|---|---:|---:|---:|---:|---:|---:|
| A ungated_classifier | 1.000 | 0.4834 | 0.5166 | 0.4725 | 362 | 0.000 |
| B confidence_abstention | 0.887 | 0.4642 | 0.5166 | 0.4725 | 321 | 0.113 |
| C quality_plus_confidence | 0.887 | 0.4642 | 0.5166 | 0.4725 | 321 | 0.113 |

Matched-coverage B vs C: At matched accepted counts, C did not have lower selective risk than confidence-only ranking. Quality checks did not show an incremental benefit.

The quality+confidence gate (C) did not improve selective risk over confidence-only abstention (B) on clean test sequences at the frozen validation operating point.

## Synthetic corruptions (paired copies of the same test sequences)

These are software stress tests, not verified sensor-failure models.

| Type | Severity | Cover B | Cover C | Risk B | Risk C | Accepted C |
|---|---|---:|---:|---:|---:|---:|
| black | severe | 1.000 | 0.000 | 0.7956 | undefined | 0 |
| blur | mild | 0.887 | 0.887 | 0.4704 | 0.4704 | 321 |
| blur | medium | 0.892 | 0.503 | 0.4706 | 0.4890 | 182 |
| blur | severe | 0.923 | 0.014 | 0.5838 | 1.0000 | 5 |
| darken | mild | 1.000 | 1.000 | 0.7956 | 0.7956 | 362 |
| darken | medium | 1.000 | 1.000 | 0.7956 | 0.7956 | 362 |
| darken | severe | 1.000 | 0.003 | 0.7956 | 0.0000 | 1 |

## Environment and commands

```json
{
  "python": "3.11.9 (tags/v3.11.9:de54cf5, Apr  2 2024, 10:12:12) [MSC v.1938 64 bit (AMD64)]",
  "platform": "Windows-10-10.0.26200-SP0",
  "executable": "D:\\tu_projects\\touchguard\\.venv\\Scripts\\python.exe",
  "cwd": "D:\\tu_projects\\touchguard",
  "packages": {
    "numpy": "2.4.6",
    "pillow": "13.0.0",
    "pandas": "3.1.0",
    "scikit-learn": "1.9.1",
    "matplotlib": "3.11.2",
    "pyyaml": "6.0.3"
  },
  "utc_time": "2026-11-01T11:13:41.027085+00:00",
  "disk_free_bytes_work": 97312313344,
  "disk_free_bytes_extract": 97312313344,
  "figshare_url": "https://figshare.com/ndownloader/files/65037834"
}
```

Commands actually run:

```
verify-archive --zip D:\tu_projects\touchguard\data\raw\rct_dataset.zip
inspect --root D:\tu_projects\touchguard\data\rct\rct_dataset --categories D:\tu_projects\touchguard\data\rct\rct_dataset\material_categories.json
manifest --root D:\tu_projects\touchguard\data\rct\rct_dataset --out D:\tu_projects\touchguard\reports\category\manifest.csv
split --manifest D:\tu_projects\touchguard\reports\category\manifest.csv --out-dir D:\tu_projects\touchguard\reports\category\splits
train --root D:\tu_projects\touchguard\data\rct\rct_dataset --splits D:\tu_projects\touchguard\reports\category\splits --out D:\tu_projects\touchguard\reports\category\model
calibrate --root D:\tu_projects\touchguard\data\rct\rct_dataset --splits D:\tu_projects\touchguard\reports\category\splits --model D:\tu_projects\touchguard\reports\category\model --out D:\tu_projects\touchguard\reports\category\gates
evaluate --root D:\tu_projects\touchguard\data\rct\rct_dataset --splits D:\tu_projects\touchguard\reports\category\splits --model D:\tu_projects\touchguard\reports\category\model --gates D:\tu_projects\touchguard\reports\category\gates --out D:\tu_projects\touchguard\reports\category\eval
report --eval D:\tu_projects\touchguard\reports\category\eval --out D:\tu_projects\touchguard\reports\category
```

## Corrective rerun

No corrective rerun.

## What this is not

- Not unseen-material generalization.
- Not a sensor-held-out study (not run in this round).
- Not a foundation-model result.
- Not industrial or robot-in-the-loop validation.
- Not a claim that ordinary quality checks are a novel tactile reliability method.

