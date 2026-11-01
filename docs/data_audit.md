# RCT data audit

Access date: 2026-11-01.

This audit records what was actually inspected. It does not invent archive internals that were not opened.

## Sources

| Source | URL | Status on 2026-11-01 |
|---|---|---|
| Project page | https://faerber-lab.github.io/RCT/ | Accessible |
| Code | https://github.com/faerber-lab/RCT | Accessible (Apache-2.0) |
| Paper | https://arxiv.org/abs/2606.31694 | Accessible |
| Dataset share | https://figshare.com/s/a5ed417ba6602ccad0f6 | Accessible as a private Figshare item; ZIP is not previewable |

## License and attribution

- Dataset license stated on the project page, GitHub README, and Figshare item: **CC BY 4.0**.
- Code license (GitHub `LICENSE` / README): **Apache-2.0**.
- Authors (CITATION.cff and project page): Jingbo He, Michael Färber, Roberto Calandra (TU Dresden / ScaDS.AI / LASR Lab).
- Paper: He, Färber, Calandra, *RCT: A Robot-Collected Touch–Vision–Language Dataset for Tactile Generalization*, arXiv:2606.31694, 2026.
- Materials in RCT come from the Musterkiste sample set (Modulor GmbH), as stated by the authors. TouchGuard does not redistribute that catalog.

RCT is prior work on contact-sequence leakage and sensor/material generalization. TouchGuard is a separate feasibility study of prediction / abstention / reacquisition. It does not claim RCT's results, novelty, or industrial validation.

## Figshare archive (opened 2026-11-01)

Browser download of `rct_dataset.zip` completed locally. Non-browser GET remains WAF-blocked (HTTP 403). The zip was moved to `data/raw/rct_dataset.zip` on D: (not committed).

- File id: `65037834`
- Actual size: **9,905,561,734 bytes** (9.2253 GiB)
- Local MD5: `96ea9966d9e203fd8f1acbbf029985f6` (matches published MD5)
- Zip entries: 77,004; catalog `rct_dataset/material_categories.json`; 29,279 contact PNGs; 122 `material_*` directories; sensors 1–3; positions 1–18
- Contact names in the opened zip: `depth_106.8.png` and `depth_107.png` (integer and dotted stems)
- Official list catalog is 216 Musterkiste entries with `id`, `id_short`, `top_category`. Directory `material_070020` has no matching list id and was left unlabeled.
- Category evaluation after a sequence-disjoint split was **blocked** because 33 exact-image MD5 groups (6 sequences) crossed splits. See `docs/category_feasibility_report.md`.

## Files actually inspected

### GitHub repository (code + website)

Inspected via the GitHub API and raw files:

- `README.md`, `CHANGES.md`, `CITATION.cff`, `tvl_modifications.patch`
- `tools/splits/make_trajectory_split.py`
- `tools/splits/make_axis_holdout_split.py`
- `tools/splits/make_category_holdout_split.py`
- `tools/splits/make_material_holdout_split.py`
- `tools/splits/make_random_split.py`
- `tools/splits/make_density_filter.py`
- `tools/analysis/viz_depth_progression.py`
- `tools/analysis/diagnose_rct_depth_signal.py`
- `docs/README.md`, `docs/index.html`
- Demo tree `docs/static/data/material_0701420/` (one material)

### Schema taken only from those files

**Archive / paper-code layout** (from `viz_depth_progression.py` and `diagnose_rct_depth_signal.py`):

```
{rct_root}/materials/material_{id}/
    vision/material_image.JPG | material_image.png
    frame/sensor_{S}.png
    tactile_data/position_{P}/sensor_{S}/contact_frames/depth_{x.x}.png
```

Tactile path regex used by RCT itself:

`material_{id}/tactile_data/position_{P}/sensor_{S}/contact_frames/depth_{x.x}.png`

**TVL overlay CSV** (from `RCTDataset` in `tvl_modifications.patch`):

- Columns unpacked as: `vision, tactile, background, caption`
- Other split scripts also read `url`, `tactile`, `caption`
- CSV is described as the sole source of truth for that overlay; there is no `contact.json`

**Category catalog** (from `make_category_holdout_split.py`):

- File: `material_categories.json`
- Entries include `id`, `id_short`, `top_category` (and visualization code also reads `name_en` / `name_de`)
- IDs may be 6- or 7-digit; lookup tries as-is, zero-padded to 7, and stripped zeros

**Website demo layout** (from `docs/README.md` and the GitHub tree; files opened):

```
material_0701420/
    vision/material_image.webp
    frame/sensor_{1..3}.webp          # no-contact rest frames
    tactile_data/position_{1..6}/sensor_{1..3}/frame_{00..NN}.webp
```

Position 1 / sensor 1 contains `frame_00.webp` … `frame_15.webp` (16 contact frames, ~16–20 KB WebP each). Docs state frames were converted from source PNGs to WebP (q90).

**Force / depth on the demo:** original `force_data/position_P_sensor_S.txt` files are **not** in the GitHub demo tree. The project page embeds a `DATA` object whose comment says:

- `z` = robot height in mm (deeper press = lower z)
- `|fz|` read per-frame from the raw force log
- `frame_NN.webp` order is shallow → deep
- a few position/sensor pairs are not strictly monotonic in force

Those arrays were extracted from `docs/index.html` and stored as `force_depth.json` when the demo is downloaded. The Figshare `.txt` format was not opened, so the archive adapter does **not** parse force files.

## Identifiers that are actually available

From paper + project page (author-reported totals, not re-counted from the zip):

- 29,279 tactile frames
- 122 materials
- 7 top-level categories (counts as published): Paper/Cardboard 45, Plastic/Rubber 33, Metal 20, Textiles/Leather 10, Wood/Bamboo/Cork 7, Crafts 4, Small Items 3
- 1,832 contact sequences
- 3 DIGIT sensors
- 0.10 mm depth step, typically 15–17 frames per press
- per-frame `|fz|`

From **inspected demo files** (countable):

- material ID: `0701420` (described on the page as a perforated grid panel)
- sensors: `1`, `2`, `3`
- positions: `1` … `6`
- sequences: 18 (6 positions × 3 sensors)
- contact frames: 16 per inspected press (`frame_00`–`frame_15`)
- category: **not present** in the demo files (`material_categories.json` is inside the undownloaded zip)

A contact sequence identifier, consistent with RCT's `(material, position, sensor)` grouping, is `material__p{position}__s{sensor}`.

## Representative subset

- Public GitHub demo: on the order of **6 MB** (docs: ~18 KB/frame, ~320 KB/press, ~6 MB for 18 presses). This is a valid parser/smoke subset.
- It is **not** a valid category-classification evaluation set: one material, no category JSON, WebP conversions rather than original PNGs.
- Full Figshare zip: **9.23 GB**. Requires an explicit user download. No smaller official shard was listed on the item page.

## Missing information / concrete blockers

1. **Exact-image copies exist across some contact sequences.** The blocked sequence-only split is archived in `reports/category/blocked_sequence_split/`. The current split assigns duplicate-connected sequence components together; this prevents known MD5 leakage but does not make materials independent.
2. **Force `.txt` schema still unused.** Contact-frame features do not include force. The adapter does not guess a txt layout.
3. **Directory `material_070020`** has no matching `id` / `id_short` in official `material_categories.json` (240 unlabeled frames). No substitute mapping was invented.
4. Website demo frames remain **WebP conversions**, not the released PNGs.

## What TouchGuard will and will not do

- DONE: inspect public code, paper, project page, Figshare item metadata, the public demo material, and the checksum-matched Figshare zip.
- DONE: extract catalog + contact frames + force txt to `data/rct` on D: (not committed).
- DONE: 7-class held-out A/B/C evaluation on duplicate-connected sequence components (see `docs/category_feasibility_report.md`). Gate C did not beat B on clean test sequences.
- Fallback already recorded: demo-stage **contact-position classification** on one public material. That is not category recognition and not unseen-material generalization.
