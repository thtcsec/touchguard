# TouchGuard evaluation tables

Primary unit: contact sequence (not frame).

## Clean held-out test

| Gate | Coverage | Selective risk | Ungated acc | Ungated macro-F1 | Accepted seqs |
|---|---:|---:|---:|---:|---:|
| A ungated_classifier | 1.000 | 1.0000 | 0.0000 | 0.0000 | 6 |
| B confidence_abstention | 1.000 | 1.0000 | 0.0000 | 0.0000 | 6 |
| C quality_plus_confidence | 1.000 | 1.0000 | 0.0000 | 0.0000 | 6 |

The quality+confidence gate (C) did not improve selective risk over confidence-only abstention (B) on clean test sequences at the frozen validation operating point.

## Rejection rates by corruption (gate C coverage complement)

| Type | Severity | Reject C | Reject B | Accepted C |
|---|---|---:|---:|---:|
| black | severe | 1.000 | 0.000 | 0 |
| blur | mild | 0.000 | 0.000 | 6 |
| blur | medium | 0.000 | 0.000 | 6 |
| blur | severe | 0.000 | 0.000 | 6 |
| darken | mild | 0.000 | 0.000 | 6 |
| darken | medium | 1.000 | 0.000 | 0 |
| darken | severe | 1.000 | 0.000 | 0 |
