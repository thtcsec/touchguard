# Final defense claims · Team 71

## What to show

Lead with held-out catalog evaluation and the candidate's limits.
Show the working CPU demonstration first, then the saved Sparsh comparison
for the same input. Reveal a recorded rescue and a harm. Explain why the
validation lower bound failed to clear the extra-contact cost. The CPU
demonstration and the Sparsh research results remain separate experiments.

| Claim | Evidence | Limitation | Status |
|---|---|---|---|
| The evaluation groups catalog IDs and checked copy components across splits | Original manifest and verifier; all new probes use the same SHA-256 split | Catalog IDs are specimen proxies; the test cohort has been inspected | Verified |
| Frozen Sparsh reached 42.47% on the held-out catalogs | 141/332; macro-F1 .356; matching reproduced predictions | Accuracy gain versus majority has an interval spanning zero | Supported with caveats |
| A new linear head supersedes the incumbent | Best SVM validation macro-F1 .268; failed paired validation promotion rule | Lower held-out macro-F1; same exploratory test | Not demonstrated |
| Several failed catalogs overlap other classes in representation space | Five zero-accuracy catalogs; mean other-class similarity exceeds true-class similarity in each | Descriptive; no causal attribution to depth, category labels or sensor | Supported with caveats |
| Calibration improves the incumbent's held-out probability calibration | NLL 1.734 → 1.494; ECE .237 → .078 | Raw maximum-probability error AUROC .624 → .601 after scaling | Supported with caveats |
| Reacquisition can both rescue and harm an existing prediction | Incumbent 7 rescues / 5 harms; SVM 10 / 7 on 147 recorded pairs | Recorded replay uses fixed contact cost and existing contacts | Verified |
| Embedding-aware reacquisition improves net utility | Expanded validation screen returned NO_CANDIDATE at all caps | Geometry was weak for rescue ranking and few transitions were observed | Not demonstrated |
| The demo runs genuine local inference and provides traceable replay | CPU endpoint matches saved predictions; model and selection fingerprints retained | Recorded image inputs; Sparsh panel is saved comparison evidence | Verified |
| Recognition of independently replicated specimens, unseen sensors or physical trials | Requires new study with measured costs and independent physical identifiers | Existing public archives do not establish these outcomes | Future work |

## Demo and next experiment

Open the [standalone offline demo](../reports/final-research/demo.html) or
launch the loopback server after the existing CPU model is available.

```powershell
$env:PYTHONPATH = "src"
.\.venv\Scripts\python -m touchguard.sprint_demo --research reports/final-research --port 8511
```

Use **Run local inference** to compute a CPU prediction from the actual
recorded frames. The saved Sparsh comparison shows a calibrated prediction
for that input plus the research head fingerprint. It remains explicitly
labeled as saved evidence. Open the trace to view full hashes. In offline
replay, the counterfactual button reveals an existing contact and its
fusion outcome even when the routing decision declined another contact.

The next experiment should collect independently identified physical
specimens from the failure-prone classes, register rest images across
sensors, and measure real second-contact costs. Freeze the Sparsh logistic
head, the geometry metrics and routing costs before collecting evaluation
outcomes. Prioritize Small Items and balanced within-class repeats before
adding a higher-capacity head.
