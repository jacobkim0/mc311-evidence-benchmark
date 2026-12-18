# Results: llm_dev (dev split)

**37 items from 20 packets.** Accuracy **36/37 = 97.3%** (95% CI 86%–100%). Macro-F1 **0.940** (packet bootstrap 95% CI 0.86–1.00).

| Class | Precision | Recall | F1 | Support |
|---|---|---|---|---|
| supported | 1.00 | 1.00 | 1.00 | 20 |
| contradicted | 0.93 | 1.00 | 0.96 | 13 |
| insufficient_evidence | 1.00 | 0.75 | 0.86 | 4 |

**Confusion matrix** (rows = gold, columns = predicted)

| gold \ predicted | supported | contradicted | insufficient | invalid |
|---|---|---|---|---|
| supported | 20 | 0 | 0 | 0 |
| contradicted | 0 | 13 | 0 | 0 |
| insufficient | 0 | 1 | 3 | 0 |

- **False accusations** (supported claim flagged): 0 of 20
- **Missed errors** (flawed claim accepted): 0 of 17
- **Invalid outputs:** 0

| Error type | Correct | n | Rate | Wilson 95% |
|---|---|---|---|---|
| contradiction | 6 | 6 | 100% | 61%–100% |
| denominator_mismatch | 2 | 2 | 100% | 34%–100% |
| none (supported) | 20 | 20 | 100% | 84%–100% |
| omission | 3 | 3 | 100% | 44%–100% |
| temporal_mismatch | 2 | 3 | 67% | 21%–94% |
| unsupported_generalization | 3 | 3 | 100% | 44%–100% |

## Misses

- `MC311_047` (temporal_mismatch): gold **insufficient_evidence**, predicted **contradicted**. In 2024, 59.3% of Tree Maintenance requests were within the SLA window.

_With n = 37, a single item moves accuracy by 2.7 points; treat small differences as noise._