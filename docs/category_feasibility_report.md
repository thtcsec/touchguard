# TouchGuard category feasibility report

Date: 2026-11-01. This report is the real-archive category experiment.
The previous `docs/feasibility_report.md` and `reports/` outputs remain the demo-only stage.

Working title context: TouchGuard — predict or abstain/reacquire on tactile contact sequences.
This is a software study on public RCT data. No robot, partner, UI, or competition document.

## Final verdict

- **Pipeline feasibility:** NO / BLOCKED.
- **Category-model usefulness:** NO / unusable.
- **Incremental benefit of C over B:** NO.
- **Enough evidence to justify a competition proposal:** **NO**. Experiment blocked: Split audit blocked: 33 exact-image MD5 groups cross splits (6 sequences). Evaluation refused; this is not a clean held-out test.
- **Method-effectiveness decision:** **NO-GO** (a verified download or passing tests alone do not establish method effectiveness).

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

Category labels were taken only from `material_categories.json` inside the archive. Filenames were not used as class names. Evaluation did not complete.
BLOCKED: Split audit blocked: 33 exact-image MD5 groups cross splits (6 sequences). Evaluation refused; this is not a clean held-out test.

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

## Splits (sequence-disjoint)

Unit: contact sequence `(material, position, sensor)`. Same material **may** appear in different splits.
**This experiment does not test unseen-material generalization.**

| Split | Frames | Sequences | Materials | Sensors | Labels |
|---|---:|---:|---:|---:|---:|
| train | 17412 | 1091 | 121 | 3 | 7 |
| val | 5816 | 363 | 115 | 3 | 7 |
| test | 5811 | 363 | 116 | 3 | 7 |

- Sequence overlap: `{"train_val": [], "train_test": [], "val_test": []}`
- Cross-split MD5 duplicates blocked: True
- Duplicate MD5 groups: 33
- Sequences in duplicate groups: ['0710340__p3__s1', '0710340__p3__s3', '701440__p10__s1', '701440__p10__s2', '701440__p3__s1', '701440__p3__s3']
- Materials in more than one split: 121
- Sequences per label (train): `{"Crafts": 37, "Metal": 226, "Paper_Cardboard": 367, "Plastic_Rubber": 283, "Small_Items": 26, "Textiles_Leather": 89, "Wood_Bamboo_Cork": 63}`
- Sequences per label (val): `{"Crafts": 13, "Metal": 75, "Paper_Cardboard": 123, "Plastic_Rubber": 94, "Small_Items": 8, "Textiles_Leather": 29, "Wood_Bamboo_Cork": 21}`
- Sequences per label (test): `{"Crafts": 13, "Metal": 75, "Paper_Cardboard": 123, "Plastic_Rubber": 94, "Small_Items": 8, "Textiles_Leather": 29, "Wood_Bamboo_Cork": 21}`

## Model

- Baseline: `None` with `None`
- Train seconds (features + fit): None
- Fit-only seconds: None
- Train frames / sequences: None / None
- No additional models were searched.

## Validation gate (frozen before test)

- n_val_sequences: None
- Coverage policy: labelled ~90% coverage comparator, **not** a reliability guarantee.
- Confidence threshold: None
- Achieved val coverage: None
- Deployment readiness: **None**
- Reasons: None
- Uncertainty: None

If validation is unusable or the model is confidently wrong, readiness is FAILED. Hitting the coverage target does not convert that into a successful gate.

## Reference predictors (sequence-level)

### validation
- Majority-class (None): accuracy undefined, macro-F1 undefined
- Class-balanced random (expected acc undefined): draw accuracy undefined, mean accuracy undefined, mean macro-F1 undefined

### test
- Majority-class (None): accuracy undefined, macro-F1 undefined
- Class-balanced random (expected acc undefined): draw accuracy undefined, mean accuracy undefined, mean macro-F1 undefined

## Clean held-out test (untouched until after validation freeze)

Chance accuracy for 7 classes is 0.143.

| Gate | Coverage | Selective risk | Ungated acc | Ungated macro-F1 | Accepted | Clean reject |
|---|---:|---:|---:|---:|---:|---:|
| A  | undefined | undefined | undefined | undefined | None | undefined |
| B  | undefined | undefined | undefined | undefined | None | undefined |
| C  | undefined | undefined | undefined | undefined | None | undefined |

Matched-coverage B vs C: 



## Synthetic corruptions (paired copies of the same test sequences)

These are software stress tests, not verified sensor-failure models.

| Type | Severity | Cover B | Cover C | Risk B | Risk C | Accepted C |
|---|---|---:|---:|---:|---:|---:|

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
  "utc_time": "2026-11-01T10:33:54.917514+00:00",
  "disk_free_bytes_work": 97305309184,
  "disk_free_bytes_extract": 97305309184,
  "figshare_url": "https://figshare.com/ndownloader/files/65037834"
}
```

Commands actually run:

```
verify-archive --zip D:\tu_projects\touchguard\data\raw\rct_dataset.zip
inspect --root D:\tu_projects\touchguard\data\rct\rct_dataset --categories D:\tu_projects\touchguard\data\rct\rct_dataset\material_categories.json
manifest --root D:\tu_projects\touchguard\data\rct\rct_dataset --out D:\tu_projects\touchguard\reports\category\manifest.csv
split --manifest D:\tu_projects\touchguard\reports\category\manifest.csv --out-dir D:\tu_projects\touchguard\reports\category\splits
```

## Corrective rerun

No corrective rerun.

## What this is not

- Not unseen-material generalization.
- Not a sensor-held-out study (not run in this round).
- Not a foundation-model result.
- Not industrial or robot-in-the-loop validation.
- Not a claim that ordinary quality checks are a novel tactile reliability method.

