# Results: baseline_dev (dev split)

**37 items from 20 packets.** Accuracy **33/37 = 89.2%** (95% CI 75%–96%). Macro-F1 **0.857** (packet bootstrap 95% CI 0.74–0.98).

| Class | Precision | Recall | F1 | Support |
|---|---|---|---|---|
| supported | 0.86 | 0.95 | 0.91 | 20 |
| contradicted | 1.00 | 0.85 | 0.92 | 13 |
| insufficient_evidence | 0.75 | 0.75 | 0.75 | 4 |

**Confusion matrix** (rows = gold, columns = predicted)

| gold \ predicted | supported | contradicted | insufficient | invalid |
|---|---|---|---|---|
| supported | 19 | 0 | 1 | 0 |
| contradicted | 2 | 11 | 0 | 0 |
| insufficient | 1 | 0 | 3 | 0 |

- **False accusations** (supported claim flagged): 1 of 20
- **Missed errors** (flawed claim accepted): 3 of 17
- **Invalid outputs:** 0

| Error type | Correct | n | Rate | Wilson 95% |
|---|---|---|---|---|
| contradiction | 6 | 6 | 100% | 61%–100% |
| denominator_mismatch | 1 | 2 | 50% | 10%–90% |
| none (supported) | 19 | 20 | 95% | 76%–99% |
| omission | 3 | 3 | 100% | 44%–100% |
| temporal_mismatch | 1 | 3 | 33% | 6%–79% |
| unsupported_generalization | 3 | 3 | 100% | 44%–100% |

## Misses

- `MC311_032` (supported): gold **supported**, predicted **insufficient_evidence**. General Information requests outnumbered Service Request - Fulfillment requests in both 2023 and 2024.
- `MC311_037` (temporal_mismatch): gold **contradicted**, predicted **supported**. In 2024, the median closed Tree Maintenance request was open for 21 business days.
- `MC311_047` (temporal_mismatch): gold **insufficient_evidence**, predicted **supported**. In 2024, 59.3% of Tree Maintenance requests were within the SLA window.
- `MC311_053` (denominator_mismatch): gold **contradicted**, predicted **supported**. District 6 accounted for 23.3% of all Solid Waste requests.

_With n = 37, a single item moves accuracy by 2.7 points; treat small differences as noise._