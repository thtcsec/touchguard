# Team 71 • English defense questions

Use a short answer first. Open an appendix only if asked. The main talk ends on slide 8. The six hidden slides are numbered 9 through 14 in PowerPoint. In a four-minute drill, start with questions 1–5 and allow follow-ups.

## 1. You found problems. What solution did you actually build?

We built software that turns a recorded contact into a reviewable decision. An engineer can see the prediction, check why the system deferred it and replay what a second reading changed. We also built a test for deciding whether a proposed repeat measurement earns its cost. None of the screened policies qualified here.

## 2. What would you tell a Goertek engineer to do tomorrow?

Keep the current process while measuring the cost of a second reading and the cost of a mistake. At our assumed cost the repeated measurements needed eight net corrections. They delivered two. We would run a small controlled comparison before adding that step to every cycle.

## 3. Why fund this when accuracy is only 42.47 percent?

We would fund a limited evaluation, not production deployment. The frozen Sparsh model got 141 of 332 contacts right. The majority rule got 125. The uncertainty interval for that advantage crosses zero. The immediate value is finding where a sensing procedure fails before relying on it.

## 4. What is original if Sparsh and confidence thresholds already exist?

We use established components. Our contribution connects decisions at the first contact with the actual outcomes of combining two recorded contacts. We count newly introduced mistakes as well as rescues, charge for every request and preserve the evidence behind the decision. We make no claim of inventing the encoder.

## 5. Why eight corrections if you only saw seven rescues?

One wrong label costs one unit in our scenario. One extra contact costs 0.05. Taking 147 costs 7.35, so a positive return needs at least eight more correct answers than before. Seven rescues minus five harms gives two. A selective policy would pay for fewer requests.

## 6. Did changing the fusion rule help? (A06, slide 14)

We tested one fixed alternative on the 159 previously inspected validation pairs. Each reading received weight proportional to its largest class probability. One predicted label changed and it remained wrong. Both rules scored 57 of 159. We stopped there and kept the historical test closed to this comparison.

## 7. Does a zero-width interval prove equivalence?

No. In this validation sample every pair had identical correctness under both rules. Resampling these catalogs can only reproduce zero differences. New material samples may behave differently. This comparison gives us no reason to prefer the weighted rule.

## 8. Did the algorithm fail or did you set the cost too high?

At zero cost the observed gain is two divided by 147. That is also the estimated break-even cost per extra contact, about 0.0136. At 0.05 the net estimate is negative. Its interval includes zero. The physical cost remains an open measurement.

## 9. Could uncertain cases alone be worth a second reading?

Possibly. On validation, one supported group showed an estimated gain of 12.7 points per request, but its one-sided lower bound was only 2.3 points. The assumed cost was five points. No policy cleared our screen at the 25, 50 or 75 percent caps.

## 10. Why was the earlier accuracy 51.66 percent? (A01, slide 9)

The older split allowed shared catalogs across training and testing. It used 362 test contacts. The later test used 332 and held out complete catalog IDs. We compare models within the same split because both the protocol and the evaluated contacts changed.

## 11. Did you test on 332 independent objects?

No. We observed repeated contacts from 24 held-out catalog IDs. We accounted for that grouping in the paired interval. Catalog IDs are proxies. Independent specimen identifiers and sensor holdouts are still needed for broader claims.

## 12. How safe are the accepted predictions? (A02, slide 10)

At the fixed cutoff, 26 of 73 accepted contacts were wrong. At the validation-selected cutoff, 50 of 109 were wrong. Those error rates are too high for automatic acceptance in our proposed setting. We would retain human review.

## 13. How can calibration improve while error ranking weakens?

Calibration asks whether stated probabilities match observed rates. Ranking asks which cases an engineer should review first. With multiple classes, scaling can preserve the winning class while changing how confidence ranks different contacts. We saw better calibration and a slightly lower ranking score.

## 14. Was the CPU wrong on slide 6?

The CPU predicted the correct category. Before seeing the label, it estimated about a 74 percent chance of error for this contact. That exceeded the assumed deferral cost of 0.6 when an error costs one. Deferring a correct answer illustrates the workload trade-off.

## 15. Are you running Sparsh or controlling a robot now?

This presentation shows a screenshot of an earlier CPU run on recorded RCT frames. The two examples on slide 7 come from saved Sparsh research. The software can rerun the CPU inference locally. We have no live robot in this experiment.

## 16. Why do you call both examples plastic or rubber if one predicts paper?

Plastic or rubber is the reference class for both. In the first pair, combining the probabilities corrected the paper prediction. In the second pair, the same averaging rule introduced a paper prediction. Neither example tells us in advance which contact to request.

## 17. Did geometry or force features help? (A03, slide 11)

Neither registered development comparison met its target. Geometry changed error ranking AUROC by about minus 0.005. Mechanical fusion changed macro F1 by minus 0.02 percentage points relative to Sparsh. Both intervals include zero.

## 18. Does the frame audit validate recognition? (A04, slide 12)

It checks that we processed the intended recorded images consistently. The two software checks partly overlap. We cannot add their sample counts or use them as independent evidence of model accuracy.

## 19. What did you learn outside RCT? (A05, slide 13)

Our small VidTouch pilot got three of seven held-out fabrics right, matching the majority count. The interval is wide. We also reviewed Touch3D and stopped before inference because we could not verify the reference and contact-phase requirements for that protocol.

## 20. Can Goertek use the assets commercially?

We have not established commercial clearance. We would confirm ownership and permissions for the data, software and encoder, then obtain any necessary rights or substitute compatible components before commercial use.

## 21. How would you prevent another optimistic result?

We would lock the measurement action, fusion rule, cost model and decision threshold before evaluation. We would keep new physical specimens separate, compare with the existing workflow on matched samples and report total loss with uncertainty alongside cycle time.

## 22. What result would make you stop?

If an independent trial cannot show lower expected loss than the existing process within the cycle-time budget, we would stop recommending the extra step. We would investigate whether the first model, the contact action or the fusion rule is the limiting factor.
