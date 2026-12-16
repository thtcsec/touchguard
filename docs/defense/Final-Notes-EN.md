# TouchGuard English speaker notes

Use slides 1–8 for the talk. Slides 9–14 are hidden appendices for questions. The target is 7 minutes 40 seconds. These are planned times. Only the paragraphs under each heading are spoken.

## P01  When is another touch worth it? (0:00 to 0:40)

Imagine a robot screening a sample. It thinks the material is plastic, but the evidence is weak. Should it accept the label, ask an engineer, or touch the sample again?

We are Team 71. We built TouchGuard to answer a question that matters before adding a second measurement to every cycle. How many mistakes would it actually prevent?

## P02  How the software makes a decision (0:40 to 1:35)

Each contact gives us a short sequence of tactile images. We use recorded sequences from the RCT dataset. Our CPU model proposes a material class. A separate rule decides whether to accept the label or defer it for review.

An engineer can inspect the recorded frames and see exactly why the system deferred a decision. Even a clear image can lead to a wrong answer.

The lower row shows a separate research experiment. We used a frozen tactile encoder called Sparsh to study recognition, uncertainty and the value of another contact.

## P03  What the catalog holdout tells us (1:35 to 2:50)

Repeated contacts with the same sample can make recognition look easier. So we kept each catalog together and checked for copies across groups.

The historical test includes 332 contacts from 24 held-out catalogs. Catalogs are proxies for physical samples. We have inspected this test set before, so these comparisons are exploratory.

With a logistic classifier, Sparsh got 141 contacts right. That is 42.47 percent accuracy. Always choosing the most common class scored 37.65 percent, a gap of 4.82 percentage points.

Look at the zero line. The 95 percent interval accounts for contacts sharing a catalog, and it crosses zero. We cannot claim a clear accuracy advantage. Can confidence still help us decide which predictions to trust?

## P04  Calibration and error ranking (2:50 to 3:50)

We asked two questions. First, when the model reports a probability, how closely does that match what actually happens? We adjusted the probabilities using validation data. Both calibration measures on the left improved on the holdout.

Second, if an engineer can review only a few samples, will low confidence bring the mistakes to the front of the queue? Here the ranking score fell from about zero point six two to zero point six zero. Better calibration gave us no improvement in finding mistakes.

Neither of our additional tests on geometry and mechanical response met its target.

## P05  What changed across 147 pairs? (3:50 to 5:00)

We replayed 147 recorded pairs. For each pair we compared the first prediction with the result of averaging both sets of class probabilities.

Seven mistakes became correct. Five correct answers became wrong. That leaves two extra correct answers across 147 extra contacts, a gain of 1.36 percentage points.

We assigned one unit of loss to a mistake and assumed that another reading costs five hundredths of a unit. Net utility fell by 3.64 percentage points. The interval crosses zero, so we cannot establish a benefit.

Could we ask only when another reading would help? On 159 separate validation pairs, no policy passed our screen at any of the three budgets.

## P06  Why defer a correct answer? (5:00 to 5:55)

Here is a screenshot from an earlier run of our CPU model. Its top prediction was plastic or rubber. All sixteen frames passed the image quality check. Why did the system still ask for review?

For this contact, the model estimated a 74 percent chance of error. With a wrong answer costing one unit, the estimated loss exceeded the assumed review cost of zero point six.

We then checked the label. The CPU was right. Sending a correct answer for review also takes time. We need to count that cost.

## P07  Eight net corrections needed, two observed (5:55 to 6:45)

Here are two saved Sparsh examples. Both samples were plastic or rubber. In the first row, combining the readings fixed a paper prediction. In the second, the same rule turned a correct answer into paper.

At our assumed cost, those 147 readings cost 7.35 units. We needed eight net corrections. We got two.

Even keeping all seven rescues and avoiding all five harms would fall short. To make this work, we need more rescues, cheaper measurements or fewer requests.

## P08  Proposed Goertek trial (6:45 to 7:40)

Our recommendation today is to hold off on adding a second touch to every cycle.

We propose a controlled trial with Goertek using independently identified material samples. We would compare single readings, paired readings and human review against the existing screening process.

We would measure the actual cost of mistakes, repeat contacts and review time. A new step earns its place only if it lowers total loss while meeting the cycle time limit.

With TouchGuard, an engineer can see which mistakes an extra touch fixes and which it creates. Thank you.

## A01  Historical baseline (Optional answer during questions.)

Why was the earlier accuracy higher? The earlier split allowed the same catalog in training and testing. It covered 362 contacts. The later test held out entire catalogs and covered 332 contacts. We also could not reproduce the earlier fit exactly.

For a fair comparison, use the last two rows. The CPU model had lower accuracy than the majority baseline. The CPU example illustrates how we document a decision.

## A02  Coverage and risk (Optional answer during questions.)

How reliable are accepted predictions? At the fixed cutoff, Sparsh accepted 73 contacts and got 26 of them wrong. At the cutoff chosen on validation data it accepted 109 and got 50 wrong.

Coverage uses all 332 contacts. Risk uses only accepted contacts. We have no evidence that either setting meets a production requirement.

## A03  Development comparisons (Optional answer during questions.)

We tested two ideas on different development cohorts. Embedding geometry did not improve error ranking in the first test. In the second test, adding mechanical signals changed macro F1 by less than a tenth of a percentage point.

All three intervals include zero. A different sensor or measurement protocol could produce a different result.

## A04  Software verification (Optional answer during questions.)

These checks tested whether the software processed the intended images consistently. We checked 771 frames in one run and verified 704 image checksums in another.

Some contacts occur in both checks. Adding the counts would overstate the evidence. These checks cannot establish real robot performance.

## A05  VidTouch pilot (Optional answer during questions.)

On VidTouch we tested two weave types, with one clip per held-out fabric. We classified three of seven fabrics correctly, the same count as the majority baseline.

The interval is very wide. This small pilot leaves transfer to new fabrics unresolved. We also could not rule out overlap with encoder pretraining.

## A06  Confidence-weighted fusion (Optional answer during questions.)

Would giving more weight to the more confident reading help? We tested one fixed rule using only the previously inspected validation data. We weighted each distribution by its largest probability.

Both methods got 57 of 159 pairs right. The weighted rule changed a single label and that label remained wrong. Both methods gained five correct answers before cost. Neither justified taking a second reading for every pair under our assumption.

We did not apply this alternative to the historical test set. This result does not establish equivalence on new samples.
