# Results: baseline_test (test split)

**21 items from 12 packets.** Accuracy **18/21 = 85.7%** (95% CI 65%–95%). Macro-F1 **0.883** (packet bootstrap 95% CI 0.69–1.00).

| Class | Precision | Recall | F1 | Support |
|---|---|---|---|---|
| supported | 0.85 | 0.92 | 0.88 | 12 |
| contradicted | 0.83 | 0.71 | 0.77 | 7 |
| insufficient_evidence | 1.00 | 1.00 | 1.00 | 2 |

**Confusion matrix** (rows = gold, columns = predicted)

| gold \ predicted | supported | contradicted | insufficient | invalid |
|---|---|---|---|---|
| supported | 11 | 1 | 0 | 0 |
| contradicted | 2 | 5 | 0 | 0 |
| insufficient | 0 | 0 | 2 | 0 |

- **False accusations** (supported claim flagged): 1 of 12
- **Missed errors** (flawed claim accepted): 2 of 9
- **Invalid outputs:** 0

| Error type | Correct | n | Rate | Wilson 95% |
|---|---|---|---|---|
| contradiction | 2 | 2 | 100% | 34%–100% |
| denominator_mismatch | 1 | 2 | 50% | 10%–90% |
| none (supported) | 11 | 12 | 92% | 65%–98% |
| omission | 1 | 1 | 100% | 21%–100% |
| temporal_mismatch | 1 | 2 | 50% | 10%–90% |
| unsupported_generalization | 2 | 2 | 100% | 34%–100% |

## Misses

- `MC311_007` (temporal_mismatch): gold **contradicted**, predicted **supported**. Solid Waste received 174,622 requests in 2024.
- `MC311_023` (supported): gold **supported**, predicted **contradicted**. In 2023, August had the most requests opened (50,475) and December the fewest (36,600).
- `MC311_050` (denominator_mismatch): gold **contradicted**, predicted **supported**. District 6 accounted for 24.6% of all Code Enforcement requests.

_With n = 21, a single item moves accuracy by 4.8 points; treat small differences as noise._