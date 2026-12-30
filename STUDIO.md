# TouchGuard Studio 2.1.0

**Tactile material classification with traceable decisions to predict, abstain, or request a second touch.**

## Open the app

Extract the entire release ZIP. On Windows with Python 3.11 and pip available, double-click **Start-TouchGuard.cmd**. First launch creates .studio-env in the extracted directory and installs the pinned CPU runtime and scientific dependencies from your configured package index. It then opens the local dashboard. Keep the terminal open. Stop with Ctrl+C. For an existing Python environment run these commands from the extracted folder.

```sh
python -m pip install -r requirements-release.txt
python studio.py --open
```

The default URL is http://127.0.0.1:8765/. Use `python studio.py --port 8766` for another port. No GPU, external inference service, API key, original dataset or research checkpoint is required. After installation the app works offline. Do not expose this single-user server on a network. Other processes on the same machine can read session data.

The [Studio ZIP](https://github.com/thtcsec/touchguard/releases/download/v2.1.0/TouchGuard-Studio-v2.1.0.zip) contains 12 selectable models including the original baseline. The ONNX models run on CPU. A source checkout without the models directory offers the baseline only. To enable the full runtime in a checkout, copy models from the matching release ZIP to the repository root. See [model sources and licenses](MODEL-NOTICES.md).

## Inspect one contact

1. Open a recorded example to see an accepted correct result, an accepted mistake or an abstention. Examples are stored scores. They do not exercise inference.
2. Select **CNN ensemble** for a single frame. The default Sparsh model and the four-model ensemble require different frames from the same press. Choose a single PNG or JPEG from a DIGIT tactile sensor or multiple frames of the same press. Browser selection uses natural filename order. Inspect the frame slider before submitting. Do not combine different samples into one sequence. The model cannot identify an ordinary camera photo as out of domain.
3. Name the sample and choose **Analyze contact**. Files must have matching dimensions, at least 24 pixels per side, no more than 4,194,304 pixels each and at most 4,096 pixels on either side. Limits are 48 frames and 32 MiB combined. Repeated bytes are flagged but count toward the mean.
4. Review the action and scores. **PREDICT** accepts the leading class. **ABSTAIN** withholds the label below the selected model’s threshold. **REACQUIRE** withholds the label if any frame is too dark, flat or blurred. Malformed inputs produce an error. Diagnostics still show scores on a withheld result.
5. Choose **Add second contact** to link another press. Each press has its own report. Keep separate results or choose mean or guarded fusion. Use a different press with the same sample name and model. The comparison is stored in fusion.answer. The first result remains intact. A guarded change needs a positive veto value and available limits (one each from Metal and Plastic/Rubber, zero for other initial classes per session). A low score can still withhold the pair answer. No robot commands are issued. The separate **Batch replay** uses historical GelSight score records, not uploaded images.
6. Download the HTML report, open it and use Print → Save as PDF, or export JSON. History stores at most 50 reports in server memory. Images are not retained by the server. Closing a tab does not clear history. Clearing history or terminating the process removes the server's records. Downloads persist locally.

## Planning

In History, rank the selected model’s first contacts by recoverability, margin, calibrated or conservative value. The default fee is 0.05. The budget constrains suggested repeats. Manual uploads remain independent. The optional XY field takes an initial coordinate followed by alternatives such as [[0,0],[1,2],[4,5]]. Nearest location is an experimental suggestion. Clearing history resets limits.

## REST API v1

All routes below are relative to http://127.0.0.1:8765/api/v1. Use a local HTTP client or the same-origin UI. The API never accepts server-side image paths or URLs.

| Method and path | Result |
| --- | --- |
| GET /health | Build and active classifier |
| GET /plan?method=lower&budget=3&fee=0.05 | Proposed repeats for the chosen model (optional model parameter) |
| GET /models | Registry, model fingerprint and evaluation history |
| GET /examples | Three frozen examples |
| POST /contacts | Classify an ordered JSON array of base64 images and create a report |
| GET /contacts | Recent reports, newest first |
| GET /contacts/{id} | One stored result |
| GET /contacts/{id}/report | Downloadable standalone HTML report |
| GET /contacts/{id}/json | Downloadable JSON report |
| DELETE /contacts | Clear all session reports |

Example with the Python standard library. Pass one or more files in acquisition order. Optional fields include model (a selectable registry ID), locations (XY pairs), parent (previous report ID) and fusion (separate, mean or guarded). The ID must be present in history.

```python
import base64
import json
from pathlib import Path
from urllib.request import Request, urlopen

paths = [Path("frame_01.png"), Path("frame_02.png")]
payload = {"sample": "Part 12", "frames": [
    base64.b64encode(p.read_bytes()).decode("ascii") for p in paths
]}
request = Request("http://127.0.0.1:8765/api/v1/contacts",
                  data=json.dumps(payload).encode(),
                  headers={"Content-Type": "application/json"})
with urlopen(request, timeout=60) as response:
    result = json.load(response)
print(result["action"], result["prediction"], result["id"])
```

Successful creation returns HTTP 201. Use prediction as the accepted label. A null prediction means no label was accepted. Candidate is diagnostic only. Scores depend on the model. Gap is the difference between the two highest scores. Frame diagnostics always use the baseline. The service returns JSON errors for malformed JSON (400), unknown report (404), expired parent (409), oversized request (413), incorrect content type (415), invalid images (422) and a busy classifier (503). A request body must be length-delimited and at most 45 MiB including base64 and JSON.

## Original CPU baseline

See the [2.1 audit](docs/studio-v21.md) for the new models, grouped validation and protocol limitations.

Studio uses a local seven-way CPU classifier trained on 17,444 frames from 1,092 RCT contacts. Preprocessing uses 24 × 24 grayscale pixels, a 16-bin histogram and the frozen scaler. The registry includes the active numeric export and an inactive Sparsh experiment. It is a read-only record. Studio does not load arbitrary model files.

| Frozen category test | Result |
| --- | ---: |
| Correct before gating | 187 / 362 (51.66%) |
| Accepted | 321 / 362 (88.67%) |
| Correct among accepted | 172 / 321 (53.58%) |
| Errors among accepted | 149 / 321 (46.42%) |
| First frame alone, ungated | 172 / 362 |
| Last frame alone, ungated | 151 / 362 |

All 362 clean contact predictions and acceptance decisions reproduced the recorded reference. The maximum absolute score difference was below 0.000006. Studio uses a stricter any-frame quality rule for mixed-quality sequences and separates abstentions from recontact recommendations. The clean replay does not establish equivalence on corrupted inputs. The category split can share materials across train and test. Single-frame scores have no independently tuned acceptance threshold. These results do not support automated industrial acceptance, safety decisions or claims about unfamiliar materials.

## Provenance

- The source classifier is TouchGuard's own logistic regression, exported as numeric JSON. Source model SHA-256 is 806b91238ed9f81c136df54f488606916494f8a74b50afda0bc1aa96d6af32b0. The JSON fingerprint is verified at startup. The package includes no pickle or third-party encoder weights.
- The [RCT dataset](https://faerber-lab.github.io/RCT/) by Jingbo He, Michael Färber and Roberto Calandra is credited under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See the [paper](https://arxiv.org/abs/2606.31694) and [source project](https://github.com/faerber-lab/RCT). Studio provides derived parameters and example predictions, with no raw sensor images.
- Batch replay uses derived results from the [GelSight Young’s Modulus dataset](https://huggingface.co/datasets/mburgjr/GelSight-YoungsModulus) by Michael Burgess, Jialiang Zhao and Laurence Willemet. See [the paper](https://arxiv.org/abs/2406.15304). The replay uses 180 pairs from 90 previously examined objects. IDs are replaced with case numbers. Scores are derived using the historical [Sparsh](https://arxiv.org/abs/2410.24090) pipeline. The frozen cases are for retrospective comparison only. The controls limit changes to the initial predicted class, not total final errors.
- The project has not adopted a separate software license. The research repository retains its original protocols and the competition tag.
