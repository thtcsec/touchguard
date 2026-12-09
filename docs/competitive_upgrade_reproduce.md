# Reproducing the competitive upgrade

Run commands from the separate worktree. Original inputs are read-only.
Use Python 3.11.9, NumPy 2.4.6, pandas 3.1.0, scikit-learn 1.9.1,
SciPy 1.17.1, Pillow 13.0.0, joblib 1.6.0 and pytest 9.2.0 as measured
for this run. See requirements.txt for the baseline minimums and the
[existing CPU and GPU setup](sprint_defense.md) for optional CUDA 12.1
and pinned official Sparsh source. FFmpeg is needed only for VidTouch.
Use a new output directory for each experiment. Local model binaries and
feature caches are generated or user-owned inputs outside Git. Checkpoint
and cached-feature hashes are verified before scoring.

## RCT integration and tests

```powershell
$owner = 'D:/tu_projects/touchguard'
$python = "$owner/.venv/Scripts/python.exe"
$env:PYTHONPATH = 'src'
& $python -m touchguard verify-archive --zip "$owner/data/raw/rct_dataset.zip"
& $python -m touchguard.upgrade_real --owner $owner --out .cache/real-reproduction prepare
& $python -m touchguard.upgrade_real --owner $owner --out .cache/real-reproduction run
$env:PYTHONPATH = "src;$owner/data/rct/touchguard-sprint-torch;$owner/data/rct/sprint-sparsh-deps"
foreach ($pass in 1,2) {
  & $python -m touchguard.sprint_sparsh --source "$owner/data/rct/sprint-sparsh/source" --weights "$owner/data/rct/sprint-sparsh/dino_vitsmall.safetensors" --archive "$owner/data/raw/rct_dataset.zip" --root "$owner/data/rct/rct_dataset" --manifest .cache/real-reproduction/frames.csv --out ".cache/real-reproduction-$pass.joblib"
  if ($LASTEXITCODE -ne 0) { throw "Sparsh pass failed" }
}
$env:PYTHONPATH = 'src'
& $python -m touchguard.upgrade_real --owner $owner --out .cache/real-reproduction --gpu-first .cache/real-reproduction-1.joblib --gpu-repeat .cache/real-reproduction-2.joblib gpu-compare
& $python -m pytest -q -m 'not real_data'
$env:TG_RCT_OWNER = $owner
& $python -m pytest -q -m real_data
```

The marked test uses the shipped integration manifest and generated GPU
verification artifact and re-runs the CPU check in pytest's temporary folder.
Acquire RCT using the original README, file 65037834, and the published
checksum. Cloning the repo alone does not supply the 9.23 GiB archive,
extracted images, or optional encoder environment. Rights are separate:
RCT CC BY 4.0 data, Sparsh CC BY-NC 4.0 code/weights, and no declared
TouchGuard code license. [RCT dataset](https://faerber-lab.github.io/RCT/) ·
[Sparsh model](https://huggingface.co/facebook/sparsh-dino-small)

## Failure intelligence, historical audit and demo

```powershell
$env:PYTHONPATH = 'src'
& $python -m touchguard.upgrade_failure --embeddings "$owner/data/rct/sprint-sparsh/features.joblib" --out .cache/failure-reproduction
& $python -m touchguard.upgrade_cpu_cost --embeddings "$owner/data/rct/sprint-sparsh/features.joblib" --out .cache/geometry-cost.json
& $python -m touchguard.upgrade_plot --metrics .cache/failure-reproduction/metrics.json --out .cache/failure-reproduction/risk_coverage.png
& $python -m touchguard.upgrade_history --owner $owner --out .cache/replay-reproduction
& $python -m touchguard.finalist_verify
& $python -m touchguard.sprint_verify --experiment reports/sprint-cpu
& $python -m touchguard.sprint_verify --experiment reports/sprint-sparsh
& $python -m touchguard.final_research_verify --experiment reports/final-research
& $python -m touchguard.sprint_demo --experiment "$owner/reports/sprint-cpu" --root "$owner/data/rct/rct_dataset" --manifest "$owner/reports/category/manifest.csv" --archive "$owner/data/raw/rct_dataset.zip" --research reports/final-research --upgrade-evidence reports/competitive-upgrade/history/utility.json --port 8511
```

Open the loopback server at `http://127.0.0.1:8511`. For local-only replay,
replace `--port 8511` with `--export .cache/upgrade-demo.html`. The optional panel
contains saved numbers and source IDs. Local CPU inference remains the default
live action and uses only recorded RCT inputs. Recorded replay can display both
counterfactuals. Scientific software tests, real archive integration, and
research metrics are separate status categories. There is no physical robot
deployment evaluation.

## VidTouch device and data pilot

Download only the six named metadata files from the pinned release into
`.cache/vidtouch`. The module verifies each of the five checksummed input
metadata files and every selected video against the publisher's checksum
file. It downloads only the selected clips, bounded to 300 MB. It does not
execute upstream scripts.

```powershell
New-Item -ItemType Directory -Force .cache/vidtouch | Out-Null
$base = 'https://huggingface.co/datasets/AQUILA-espresso/VidTouch/resolve/0e23af023af1dacc6f5cbffcdff4280fb0c483af'
foreach ($file in @('metadata/fabrics.csv','TACs/metadata.csv','checksums.sha256','splits/fabric_common_v2.json','release_manifest.json','LICENSE')) {
  $name = Split-Path $file -Leaf
  curl.exe -fsSL -o ".cache/vidtouch/$name" "$base/$file"
  if ($LASTEXITCODE -ne 0) { throw "VidTouch metadata unavailable" }
}
$env:PYTHONPATH = "src;$owner/data/rct/touchguard-sprint-torch;$owner/data/rct/sprint-sparsh-deps"
& $python -m touchguard.upgrade_external --owner $owner --out .cache/vidtouch-reproduction freeze
& $python -m touchguard.upgrade_external --owner $owner --out .cache/vidtouch-reproduction execute
```

## Execution record

| Check | Observed result |
|---|---|
| Original checkout `pytest -q` | exit 0, 86 passed, 16.19 s |
| Worktree `pytest -q -m 'not real_data'` | exit 0, 83 passed, six skipped for unavailable ignored frozen fixtures in the isolated worktree, one explicitly deselected, 13.97 s |
| Worktree `pytest -q -m real_data` | exit 0, one real-data integration test passed, 89 deselected, 83.10 s |
| Original four artifact verifiers | exit 0, 61 finalist groups, 9/8 CPU sprint test/validation heads, 10/9 Sparsh sprint heads, 108 final-research reliability/replay groups |
| RCT integration | exit 0, 24 pairs and 771 frames, first CPU experiment 92.65 s; GPU 11.94 s and 9.01 s |
| Development study | exit 0, 1,485 scored development contacts, two valid outer folds; repeated in 10.52 s with identical scores, folds and metrics excluding timing |
| VidTouch | exit 0, 30 clips, 85.0 MB and seven test fabrics; 87.44 s first pass including download; prediction CSV matched on repeat |
| Historical replay and position | exit 0, 147 pairs independently recomputed, six-position refit matched 6/6 saved labels; position refit about 3.25 s |
| Demo | exit 0, five real live CPU examples agreed within 1e-7, Chromium verified research evidence, separate saved Sparsh and offline controls |

Initial output serialization caught non-JSON NumPy cluster IDs in the
new development audit. The fix serialized group identifiers as strings.
The first historical CSV audit inferred numeric position predictions;
reading them as class strings fixed the new audit adapter. The first
VidTouch manifest read targeted the wrong metadata key; the published
common-label filter was read before downloading any clips. All three
attempts failed before producing their respective final metrics.
No acceptance rule changed.

The original branches and records remained in the original workspace.
All experiments ran locally. No raw media, unpublished material, or
third-party weights were uploaded or committed by this workstream.
