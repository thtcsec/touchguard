# Final research protocol

Use the original catalog-disjoint manifest and already-inspected 332-contact
test cohort. No change is made to the two prior experiment packages.
Treat any new test comparison as exploratory. The earlier CPU run has four
zero-accuracy catalogs. The Sparsh count is determined independently from its
saved predictions.

The fixed shortlist compares the exact catalog-weighted logistic reference
with two L2 strengths, class weighting, unweighted fitting, seeded
class-balanced over-sampling, per-contact unit normalization and a linear
SVM. Every fitted scaler and model uses training rows only. The SVM uses
softmax over decision scores with a single temperature fit on validation.
The standardization variant uses the incumbent scaler. Unit normalization
replaces scaling and shares classifier regularization. Oversampling occurs
after training-only scaling. No MLP is admitted since only 73 independent
training catalogs support this search. No encoder fine-tuning is performed.

Rank by validation macro-F1, with shortlist order resolving ties. Evaluate
the incumbent and the best validation-ranked non-incumbent on test.
A candidate may replace the Sparsh incumbent only when it improves
validation macro-F1 and its paired 95% catalog-cluster accuracy interval
versus the incumbent has a positive lower bound on validation. This
conservative screen is a fixed decision rule, not a proof of superiority
after comparing several models. The demo keeps the CPU model; the new
research head is separate. The alternate preprocessing cache replaces the
archive rest image with the earliest compatible same-contact frame and is
evaluated as a fixed **validation-only** sensitivity diagnostic with both
heads fitted from the same training rows. It is ineligible for promotion.

Fit temperature on validation for the incumbent and challenger.
Evaluate raw and scaled maximum probability, margin, entropy and fixed
embedding geometry scores. For abstention, compare threshold policies
from validation score quantiles at 25%, 50%, 75% target coverage and
the scaled-error cost cutoff. Require at least 20% realized coverage on
validation, then select by error-plus-abstention cost, preferring greater
coverage when tied. Cost of abstention is 0.60 wrong-decision units.

For paired replay keep the original matching, arithmetic fusion, budgets
and contact cost. Compute distance to the nearest training catalog and
predicted-class prototype gap using the first contact alone. Catalog
prototypes are equal-weight means of unit-normalized training contacts.
Use these geometry scores as two additional context axes in the existing
validation benefit screen. Estimate validation bin utility with the original
shrinkage and catalog bootstrap, freeze before test scoring and report all
baseline comparators. Compare rescue and harm discrimination descriptively.
Never use the recorded second contact to construct a routing feature.

Representation audit uses cosine similarity, leave-own-catalog-out nearest
training prototype, within- and between-catalog similarities, centered
effective rank, and distance to training prototypes of the true and predicted
class. True labels are included only in diagnostics after model and policy
lock. Geometry and image differences are observational. No claim about a
causal specimen failure or a physical reacquisition experiment follows.
