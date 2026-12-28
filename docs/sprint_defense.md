# TouchGuard · December 19 defense update

**Team 71 · 触觉材料识别与复采决策**

Lead with the decision question: when a tactile prediction is uncertain, can
an extra press earn its cost? Use the legacy 51.66% as context, then show
33.43% on held-out catalog IDs with the interval and majority comparator.
On the decision slide, show the paired outcomes and the validation evidence
that leaves all three caps at NO_CANDIDATE. This is a defensible contribution
even when the sensor input and classifier are replaceable.

## Updated architecture

```mermaid
flowchart LR
  A["RCT tactile frames and archived rest image"] --> F["Frozen catalog and copy-group manifests"]
  F --> T["Train · fit scaler and classifier or linear probe"]
  F --> V["Validation · select model, calibrate and screen policy"]
  F --> H["Held-out catalogs · compare and audit"]
  T --> V --> H
  I["One recorded contact · raw images"] --> P["Material probabilities · calibrated confidence"]
  I --> Q["Severe image checks · frame evidence"]
  P --> C["Score context · expected gain and lower bound"]
  V --> C
  C --> A1["ACCEPT / REACQUIRE / ABSTAIN"]
  Q --> A1
  A1 --> L["Contact cost, reason and input/model fingerprints"]
  H --> R["Paired replay · rescue, harm, unresolved and utility"]
  R --> D["Offline replay with counterfactual reveal"]
  L --> D1["Live software inference · recorded frames"]
```

## Presentation sequence

| Time | Evidence |
|---|---|
| 0:00–0:45 | Define the decision and cost of another press. |
| 0:45–2:10 | Compare the old split with held-out catalogs, including the majority baseline and rare classes. |
| 2:10–3:00 | Show Sparsh's 42.47% point estimate and the paired interval versus majority. Explain the separate CPU selection lock. |
| 3:00–3:55 | Separate calibration from error ranking. Show the reliability plot and a confident error. |
| 3:55–5:10 | Present 7 rescues, 6 harms and −4.32 utility points for always-two at the assumed cost. |
| 5:10–6:35 | Run a recorded input through actual local inference. Switch to the offline rescue and harm examples and reveal contact two. |
| 6:35–7:30 | Show what NO_CANDIDATE means, what the pretraining study established, and where evidence is sparse. |
| 7:30–8:00 | Close on the perception-to-decision method and prospective intervention trial. |

**The demo's live mode runs software on recorded image inputs.** It has no
sensor and robot control path. The separate replay can reveal a recorded
second press even if the policy abstained. The examples are illustrations
selected by outcome. Use the aggregate denominator when discussing any rate.
The ACCEPT example is illustrative and the 5.12% coverage figure keeps it
in context.

## Launch and reproduce

Use the setup in the [repository README](../README.md). The sprint expects the
frozen finalist artifacts, the extracted labeled RCT data, the original ZIP
and the verified frame cache. Generate that frame cache with
`python -m touchguard.finalist_data --cache reports/finalist_verified_features.joblib`
if it is missing. Keep recurrence runs in fresh directories.

```powershell
$env:PYTHONPATH = "src"
.\.venv\Scripts\python -m touchguard.sprint_features
.\.venv\Scripts\python -m touchguard.sprint --out reports/sprint-reproduction
.\.venv\Scripts\python -m touchguard.sprint_verify --experiment reports/sprint-reproduction
.\.venv\Scripts\python -m touchguard.sprint_demo --experiment reports/sprint-reproduction --port 8511
```

Open `http://127.0.0.1:8511`. Live inference uses the locally fitted model and
allowlisted real inputs. To export a standalone replay with RCT thumbnails:

```powershell
.\.venv\Scripts\python -m touchguard.sprint_demo --experiment reports/sprint-reproduction --export reports/sprint-reproduction/demo.html
```

The [included offline demo](../reports/sprint-cpu/demo.html) needs a browser and
works without a server. Use it as the fallback on the presentation laptop.

### Optional frozen Sparsh probe

On Windows with Python 3.11 and the NVIDIA driver, install the optional
packages into local ignored paths. The CUDA Torch download is about 2.45 GB
and is separate from the CPU sprint environment.

```powershell
.\.venv\Scripts\python -m pip install --target data/rct/touchguard-sprint-torch --index-url https://download.pytorch.org/whl/cu121 torch==2.5.1
.\.venv\Scripts\python -m pip install --target data/rct/sprint-sparsh-deps einops==0.8.2 safetensors==0.8.0
New-Item -ItemType Directory -Force data/rct/sprint-sparsh | Out-Null
git clone https://github.com/facebookresearch/sparsh data/rct/sprint-sparsh/source
git -C data/rct/sprint-sparsh/source checkout fee6a05a97330eca014b59c71ac41596fe3974a7
curl.exe -fL -o data/rct/sprint-sparsh/dino_vitsmall.safetensors https://huggingface.co/facebook/sparsh-dino-small/resolve/1aa732e94c1dd58294d4553e139c4bbe90e1ba35/dino_vitsmall.safetensors
$env:PYTHONPATH = "src;data/rct/touchguard-sprint-torch;data/rct/sprint-sparsh-deps"
.\.venv\Scripts\python -m touchguard.sprint_sparsh
$env:PYTHONPATH = "src"
.\.venv\Scripts\python -m touchguard.sprint --frozen data/rct/sprint-sparsh/features.joblib --out reports/sprint-sparsh-reproduction
.\.venv\Scripts\python -m touchguard.sprint_verify --experiment reports/sprint-sparsh-reproduction
.\.venv\Scripts\python -m touchguard.sprint_probe_audit --study reports/sprint-sparsh-reproduction --out reports/sprint-sparsh-policy-reproduction
.\.venv\Scripts\python -m touchguard.sprint_plot --cpu reports/sprint-reproduction --sparsh reports/sprint-sparsh-reproduction --out reports/sprint-reproduction/evidence.png
```

## Remaining priority

1. Rehearse both modes of the demo and prepare one screen with the paired
   outcomes and validation support. Show the actual contact cost and confidence
   in different fields.
2. If new data are available, record new independently identified specimens
   and actual second presses under a measured budget. Use them as a new
   prospective test. Rank the next model tests as frozen Sparsh, then the
   cheap balanced temporal-moments control, then rest texture with the
   weighting scheme fixed in advance. Reserve T3 for a follow-up if the
   prospective set is large enough to compare encoders.
3. Keep a clear claims boundary. The current study measures unseen catalog IDs
   and offline utility. It does not establish performance on unseen sensors,
   physical reacquisition benefit, or superiority over other teams.

See [sprint results](sprint_results.md) and the
[internal competitor matrix](archive/planning/sprint_competitors.md).
