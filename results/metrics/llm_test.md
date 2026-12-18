# Results: llm_test (test split)

**21 items from 12 packets.** Accuracy **21/21 = 100.0%** (95% CI 85%–100%). Macro-F1 **1.000** (packet bootstrap 95% CI 1.00–1.00).

| Class | Precision | Recall | F1 | Support |
|---|---|---|---|---|
| supported | 1.00 | 1.00 | 1.00 | 12 |
| contradicted | 1.00 | 1.00 | 1.00 | 7 |
| insufficient_evidence | 1.00 | 1.00 | 1.00 | 2 |

**Confusion matrix** (rows = gold, columns = predicted)

| gold \ predicted | supported | contradicted | insufficient | invalid |
|---|---|---|---|---|
| supported | 12 | 0 | 0 | 0 |
| contradicted | 0 | 7 | 0 | 0 |
| insufficient | 0 | 0 | 2 | 0 |

- **False accusations** (supported claim flagged): 0 of 12
- **Missed errors** (flawed claim accepted): 0 of 9
- **Invalid outputs:** 0

| Error type | Correct | n | Rate | Wilson 95% |
|---|---|---|---|---|
| contradiction | 2 | 2 | 100% | 34%–100% |
| denominator_mismatch | 2 | 2 | 100% | 34%–100% |
| none (supported) | 12 | 12 | 100% | 76%–100% |
| omission | 1 | 1 | 100% | 21%–100% |
| temporal_mismatch | 2 | 2 | 100% | 34%–100% |
| unsupported_generalization | 2 | 2 | 100% | 34%–100% |

## Misses


_With n = 21, a single item moves accuracy by 4.8 points; treat small differences as noise._