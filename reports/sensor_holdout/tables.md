# TouchGuard evaluation tables

Primary unit: contact sequence (not frame).

## Clean held-out test

| Gate | Coverage | Selective risk | Ungated acc | Ungated macro-F1 | Accepted seqs |
|---|---:|---:|---:|---:|---:|
| A ungated_classifier | 1.000 | 0.8333 | 0.1667 | 0.0476 | 6 |
| B confidence_abstention | 1.000 | 0.8333 | 0.1667 | 0.0476 | 6 |
| C quality_plus_confidence | 1.000 | 0.8333 | 0.1667 | 0.0476 | 6 |

The quality+confidence gate (C) did not improve selective risk over confidence-only abstention (B) on clean test sequences at the frozen validation operating point.

