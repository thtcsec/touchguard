# TouchGuard evaluation tables

Primary unit: contact sequence (not frame).

## Clean held-out test

| Gate | Coverage | Selective risk | Ungated acc | Ungated macro-F1 | Accepted seqs |
|---|---:|---:|---:|---:|---:|
| A ungated_classifier | 1.000 | 0.4834 | 0.5166 | 0.4725 | 362 |
| B confidence_abstention | 0.887 | 0.4642 | 0.5166 | 0.4725 | 321 |
| C quality_plus_confidence | 0.887 | 0.4642 | 0.5166 | 0.4725 | 321 |

The quality+confidence gate (C) did not improve selective risk over confidence-only abstention (B) on clean test sequences at the frozen validation operating point.

## Rejection rates by corruption (gate C coverage complement)

| Type | Severity | Reject C | Reject B | Accepted C |
|---|---|---:|---:|---:|
| black | severe | 1.000 | 0.000 | 0 |
| blur | mild | 0.113 | 0.113 | 321 |
| blur | medium | 0.497 | 0.108 | 182 |
| blur | severe | 0.986 | 0.077 | 5 |
| darken | mild | 0.000 | 0.000 | 362 |
| darken | medium | 0.000 | 0.000 | 362 |
| darken | severe | 0.997 | 0.000 | 1 |
