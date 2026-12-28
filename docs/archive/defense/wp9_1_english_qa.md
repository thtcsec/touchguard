# WP9.1 · English adversarial Q&A

Adapted from `wp9_adversarial_qa.md`. Answers target **20–40 seconds** of natural spoken English.  
Source of truth: `approved_claims.md` · `evidence_index.md`. Do not strengthen claims beyond evidence.

---

## A. Research validity and generalization

### Q1. Why doesn’t 42.47% establish superiority over majority?

**Answer:** Sparsh’s point estimate is 4.82 percentage points above the matched majority baseline, but the catalog-clustered paired 95% interval is −8.616 to +18.438 and crosses zero. So we cannot claim established superiority.  
**Evidence:** TG-04 · `final-research/metrics.json` `paired_vs_majority`  
**Must NOT claim:** Significant or proven majority superiority.  
**Follow-up:** “A positive point estimate is not enough when the interval is wide and includes zero. We would need stronger or independent confirmatory evidence.”

### Q2. Can this historical test set be treated as confirmatory validation?

**Answer:** No. This holdout was already inspected. We report a bounded historical comparison. Train/validation selection is locked, but this test set is not a fresh sealed confirmatory cohort.  
**Evidence:** TG-02 · TG-04  
**Must NOT claim:** Brand-new sealed generalization proof.  
**Follow-up:** “Confirmatory validation needs a cohort not inspected in this workflow. We do not claim that.”

### Q3. What does the CPU demo actually show?

**Answer:** Fresh local CPU `frame_mean` inference on recorded RCT frames, with Accept/Abstain reasons and a savable review record. It does not measure line throughput, and it is not the Sparsh 42.47% result.  
**Evidence:** TG-13 · `sprint_demo.py` · WP3/WP5 prep-host checks  
**Must NOT claim:** Live physical sensing, or that 42.47% is the CPU score.  
**Follow-up:** “The UI mode says recorded input. Sparsh numbers live in a separate research ledger.”

---

## B. Dataset leakage and catalog independence

### Q4. Do catalog IDs guarantee independent physical specimens?

**Answer:** No. Catalog IDs are grouping proxies. We enforce ID separation and audited duplicate links, but we cannot independently prove two catalogs are distinct physical specimens or rule out undetected aliases.  
**Evidence:** TG-02 · split audit  
**Must NOT claim:** Each catalog is a verified unique specimen.  
**Follow-up:** “Physical identity verification is outside the archive evidence we have.”

### Q5. Did you prevent train/val/test leakage?

**Answer:** The catalog-blocked protocol groups by catalog and keeps audited duplicate components together. That reduces known leakage paths; it does not prove every transformed copy was caught.  
**Evidence:** TG-02 · `split_duplicate_aware.csv`  
**Must NOT claim:** Zero leakage or a perfectly clean split.  
**Follow-up:** “Undetected aliases remain an open risk, which is why we keep historical and exploratory wording.”

### Q6. Why is the older 51.66% higher than 42.47%?

**Answer:** 51.66% comes from an earlier sequence split that can overlap catalogs across sets. 42.47% is frozen Sparsh under catalog-blocked evaluation. Different protocols — not a paired progress curve.  
**Evidence:** TG-03 (appendix) · TG-04  
**Must NOT claim:** Later work “got worse” under the same definition.  
**Follow-up:** “Compare denominators and leakage controls before comparing the percentages.”

---

## C. Model performance and calibration

### Q7. Why doesn’t temperature scaling improve error detection?

**Answer:** Temperature scaling improves calibration: NLL 1.734→1.494, ECE 0.237→0.078. Ranking errors by maximum class probability, AUROC falls 0.624→0.601. Calibration and error ranking answer different questions.  
**Evidence:** TG-05  
**Must NOT claim:** Calibration makes the system better at catching mistakes.  
**Follow-up:** “Lower ECE means probabilities align better with outcomes; it does not automatically improve error ranking.”

### Q8. Why was the geometry-assisted failure detector rejected?

**Answer:** In the locked development comparison versus the strongest inner confidence baseline, error AUROC changed by −0.0047, the interval crossed zero, and the preset practical gate was missed — **NO_GO**. That verdict is limited to this comparison.  
**Evidence:** TG-07 · failure metrics  
**Must NOT claim:** Geometry can never help.  
**Follow-up:** “NO_GO rejects the registered design and criteria, not the entire modality.”

### Q9. Why was common-travel mechanical fusion rejected?

**Answer:** On matched development contacts, seven-class macro-F1 versus frozen Sparsh changed by about −0.02 percentage points and missed the +3.00-point gate — **NO_GO**. Features are logged force magnitude and relative robot travel, not calibrated hardness.  
**Evidence:** TG-08  
**Must NOT claim:** Measured material hardness, or that mechanical signals are universally useless.  
**Follow-up:** “We lack verified physical force units and a true indentation zero; we report system-response fusion that did not clear the gate.”

---

## D. Reacquisition and industrial utility

### Q10. What does NO_CANDIDATE mean?

**Answer:** It is the validation **policy screen**: under the locked cost and 25%/50%/75% caps, no supported on-demand reacquisition policy was selected. It is not a material-class label for one contact.  
**Evidence:** TG-10 · selection lock · utility `operational_status`  
**Must NOT claim:** “This specimen is class NO_CANDIDATE.”  
**Follow-up:** “Contact-level outputs remain class and Accept/Abstain; NO_CANDIDATE is policy-level.”

### Q11. Why don’t 7 rescues and 5 harms prove reacquisition is useful?

**Answer:** They show a second recorded contact can help or hurt. Net correct-count gain is only 2/147 ≈ 1.36 pp. At cost 0.05, net utility is −3.64 pp with an interval that crosses zero, and validation found no candidate policy.  
**Evidence:** TG-09 · TG-10  
**Must NOT claim:** Proven industrial value, or that reacquisition never helps.  
**Follow-up:** “Individual rescues are not a deployable policy; screening and intervals are the decision evidence.”

### Q12. Why is 0.0136 break-even assumption-dependent?

**Answer:** It is the point-estimate net correct gain 2/147 divided into normalized loss units per extra contact. Real factory cost was not measured; changing the cost assumption can flip the utility sign.  
**Evidence:** TG-09 utility definition / sensitivity  
**Must NOT claim:** A calibrated industrial break-even threshold.  
**Follow-up:** “This is an analysis scenario parameter, not a measured currency or cycle-time cost.”

---

## E. Practical deployment and Goertek relevance

### Q13. Have you deployed this on a Goertek line or robot?

**Answer:** No. The proposed use case is sample screening with human review. Evidence today is recorded-data research plus prep-host software demo. Physical robot or line deployment has **not** been evaluated.  
**Evidence:** TG-01 · TG-13  
**Must NOT claim:** Completed Goertek integration or production deployment.  
**Follow-up:** “Controlled physical validation and any pilot remain proposed roadmap steps.”

### Q14. What remains unvalidated before industrial deployment?

**Answer:** At least: independent physical specimen confirmation, measured contact cost, controlled physical reacquisition, defense-laptop and projector checks, timed oral delivery, and pilot metrics such as macro-F1, selective risk, coverage, latency, and human-review rate — without inventing target values.  
**Evidence:** WP6 / WP8C readiness · P07 roadmap  
**Must NOT claim:** Software checks equal production readiness.  
**Follow-up:** “Software feasibility is step one; steps two through four still need evidence.”

### Q15. If live inference fails today, what are you still claiming?

**Answer:** We switch to offline replay and label it as saved predictions. Scientific conclusions still come from locked research ledgers. Demo failure does not change NO_GO, NO_CANDIDATE, or intervals that cross zero, and it does not create a deployment success.  
**Evidence:** TG-13 · WP3/WP5 fallback · recovery card  
**Must NOT claim:** Offline page equals computation that just finished live.  
**Follow-up:** “We follow the on-screen mode label — OFFLINE RECORDED REPLAY.”

---

## Four-minute drill order

If time is short: **Q1 → Q4 → Q7 → Q10 → Q11 → Q13**.
