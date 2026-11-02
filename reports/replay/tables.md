# Two-contact offline replay (eligible cohort)

Exploratory reuse of the previously inspected test split. Denominator = eligible episodes.

Validation episodes: 97. Test episodes: 101.
Frozen threshold τ = 0.360006186645478.

| Policy | N | Accepted | Coverage | Selective risk | Correct acc/N | Wrong acc/N | Mean contacts | Request 2 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A | 101 | 101 | 1.0000 | 0.5545 | 0.4455 | 0.5545 | 1.000 | 0.0000 |
| B | 101 | 89 | 0.8812 | 0.5618 | 0.3861 | 0.4950 | 1.000 | 0.0000 |
| C | 101 | 101 | 1.0000 | 0.4356 | 0.5644 | 0.4356 | 2.000 | 1.0000 |
| D | 101 | 94 | 0.9307 | 0.5638 | 0.4059 | 0.5248 | 1.119 | 0.1188 |
| E | 101 | 94 | 0.9307 | 0.5638 | 0.4059 | 0.5248 | 1.119 | 0.1188 |

## Budget controls on test (mean over seeds 101, 202, 303)

- F_D: target p=0.0928, achieved request 0.0891 (min 0.0693, max 0.0990), coverage 0.8845, risk 0.5596.
- F_E: target p=0.0928, achieved request 0.0891 (min 0.0693, max 0.0990), coverage 0.8845, risk 0.5596.

## Policy D transitions (test)

- Recovery (first wrong → final correct): 0
- Harm (first correct → final wrong): 0
- Final abstain: 7
- Confidently wrong first contact accepted without request: 50

## Ungated episode-cohort accuracy (classifies every episode)

- A: accuracy 0.4455, macro-F1 0.3848
- C: accuracy 0.5644, macro-F1 0.4876

