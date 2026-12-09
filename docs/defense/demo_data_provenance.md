# Demo data provenance

**Status:** Audited for WP8B on the defense worktree `codex/touchguard-defense-prep` at `5d995cd17d5b823e914590a33e6405d37d900b94`.  
**Scope:** Default judge-facing demo path only. No new experiments were run for this document.

## Verdict

| Question | Answer |
|---|---|
| Does the default live demo use recorded RCT tactile images? | **Yes.** |
| Fresh CPU inference or saved predictions? | **Live `/infer`:** fresh CPU `frame_mean` inference on recorded frames. **Saved replay / export:** saved CPU predictions. |
| Physical sensor or robot connected? | **No.** |
| Synthetic/mock data in the default user-facing demo? | **No.** Synthetic RCT fixtures appear in **tests only**. |

## Data-flow diagram

```text
Owner-local RCT extract
  data/rct/rct_dataset/materials/.../contact_frames/*.png
        │
        ▼
reports/category/manifest.csv  ──►  DemoData.frames / preview
        │
        ├──────────────────────────────┐
        ▼                              ▼
 LIVE path (/infer)              REPLAY / EXPORT path
  load model.joblib               probabilities_test.csv
  image_descriptors(...)          contact_decisions.csv / pairs_test.csv
  predict_proba → frame_mean      prediction_card(saved probs)
  quality severe-screen flags
        │                              │
        └──────────────┬───────────────┘
                       ▼
              sprint_demo.html UI
                       │
                       ├─ optional: final-research saved Sparsh panel
                       └─ optional: competitive-upgrade/history utility panel
```

## Exact source paths

Paths marked **owner-local** are read from the original checkout that owns large assets (`D:\tu_projects\touchguard` on this host). The defense worktree points at the same logical relative paths when those assets are available.

| Role | Path |
|---|---|
| Demo CLI / server | `src/touchguard/sprint_demo.py` |
| Demo UI | `src/touchguard/sprint_demo.html` |
| Quality / image-size config | `configs/default.yaml` |
| CPU selection lock | `reports/sprint-cpu/selection_lock.json` (`selected=frame_mean`) |
| CPU checkpoint | `reports/sprint-cpu/model.joblib` (**owner-local**; SHA-256 must match lock) |
| CPU saved probabilities | `reports/sprint-cpu/probabilities_test.csv` |
| CPU pair ledger | `reports/sprint-cpu/pairs_test.csv` |
| CPU contact decisions | `reports/sprint-cpu/contact_decisions.csv` |
| Frame manifest | `reports/category/manifest.csv` (**owner-local**) |
| Extracted RCT images | `data/rct/rct_dataset/` (**owner-local**) |
| RCT archive (rest-texture / provenance; not opened by selected `frame_mean` live path) | `data/raw/rct_dataset.zip` (**owner-local**) |
| Optional Sparsh research lock / metrics / probs | `reports/final-research/{selection_lock.json,metrics.json,probabilities_test.csv}` |
| Optional Sparsh utility ledger | `reports/competitive-upgrade/history/utility.json` |

## Model provenance

| Item | Value |
|---|---|
| Live / default CPU model | `frame_mean` |
| CPU `model_sha256` | `d9c80ab6a9b2bcb4436882802aecf1b3619a64a69017be2de7522edc06516739` |
| CPU selection lock SHA-256 | `2de436feb094b3dfe3f109066813d64e39fe79f32517ee45d122df1c58de8966` |
| Sparsh research panel | Saved `incumbent` predictions only; not the live CPU model |

## Default demo sequence IDs

`DemoData.__init__` selects one pair per CPU transition, plus one extra first-contact ACCEPT episode:

| Demo example label | First-contact sequence | Frames in manifest | CPU decision (saved ledger) |
|---|---|---|---|
| harm | `0700000__p2__s1` | 16 | ABSTAIN |
| neutral | `0700000__p4__s1` | 16 | ABSTAIN |
| unresolved | `0700000__p1__s2` | 16 | ABSTAIN |
| rescue | `0700720__p2__s3` | 16 | ABSTAIN |
| accepted | `0700170__p3__s2` | 16 | ACCEPT |

Defense walkthrough primary case: `0700000__p4__s1` at the 50% cap → Plastic/Rubber, **ABSTAIN**, estimated classification error `0.7418128979630307`, severe-screen flags **0/16**.

Verified ACCEPT demo case: `0700170__p3__s2` → Plastic/Rubber, **ACCEPT**, estimated error `0.502693` vs assumed abstention cost `0.6`.

## Mode × data-source table

| Demo mode | Input images | Prediction source | Decision source | Physical sensor |
|---|---|---|---|---|
| Live CPU (`/infer`) | Recorded RCT PNGs under `data/rct/rct_dataset` | Fresh `model.joblib` inference | Computed by `sprint_policy.action` on the fresh probabilities | None |
| Saved CPU replay (online UI “Saved replay”) | Same recorded preview thumbnails | `probabilities_test.csv` columns for `frame_mean` | Cards rebuilt from saved probs + pair quality counts | None |
| Standalone offline export (`--export`) | Embedded recorded thumbnails | Saved CPU probabilities baked into HTML | Saved replay cards | None |
| Sparsh research panel | N/A for prediction; may show recorded previews for context | `reports/final-research/probabilities_test.csv` | Display-only saved research comparison / utility examples | None |
| Tests / fixtures | Synthetic RCT under pytest fixtures | Test-only models | Test-only | None |

## Answers to the WP8B checklist

1. **Default live demo uses actual recorded RCT tactile images?** Yes. `DemoData.frames` resolves `relative_image_path` under the RCT root and rejects paths outside that root.
2. **Exact sequence IDs / image files?** The five first-contact IDs above. Example primary case middle preview: `materials/material_0700000/tactile_data/position_4/sensor_1/contact_frames/depth_106.2.png`.
3. **Fresh CPU inference or saved predictions?** Live button → fresh inference. Saved replay / offline export → saved predictions.
4. **Saved CPU predictions / replay ledgers?** `probabilities_test.csv`, `pairs_test.csv`, `contact_decisions.csv`, and pre-rendered cards in `DemoData.replay()`.
5. **Saved Sparsh research results?** Optional `--research reports/final-research` panel and `--upgrade-evidence` utility ledger. Not used as the live CPU predictor.
6. **Synthetic/mock in default user-facing demo?** No matches in `sprint_demo.py` / `sprint_demo.html`.
7. **Synthetic only in tests/dev?** Yes. Pytest uses `synthetic_rct` fixtures (`tests/test_splits.py`, `tests/test_infer_sequence.py`, etc.).
8. **Offline fallback?** Recorded RCT thumbnails + saved CPU predictions; Sparsh panel remains saved research if included at export time.
9. **Live physical sensor/robot?** No. Labels must remain “recorded tactile input” / “recorded data”.

## Explicit limitations

- Recorded RCT input is **not** live physical sensing.
- CPU `frame_mean` and Sparsh `incumbent` are **different models**.
- Catalog IDs are grouping proxies, not proven independent physical specimens.
- Assumed abstention / contact costs are analysis parameters, not measured factory costs.
- Venue laptop/projector validation remains separate from this provenance audit.
- On the defense worktree alone, large owner-local assets may be absent until the owner checkout paths are available; the code paths above still define the intended default demo.

## P01 cover-image provenance (related)

| Field | Finding |
|---|---|
| Claimed source | RCT sequence `0700000__p4__s1`, CPU demo middle preview, cropped |
| Verified source file | `.../position_4/sensor_1/contact_frames/depth_106.2.png` |
| Manifest MD5 | `8dd21cf17833e35a1b0da2140821a3f9` |
| Prior PPTX asset | Tall center-crop of that frame (verified by low center-crop MSE vs source) |
| WP8B decision | Replace the abstract crop with the **full genuine source frame** from the same sequence |
