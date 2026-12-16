# Annotation Guide: MC311 Evidence-Grounded Benchmark (Track A)

**Version:** 1.0, 2026-12-16. Rules fixed before any LLM evaluation.
**Files:** `data/benchmark/evidence_packets.json`, `data/benchmark/evaluation_items.json`, `data/benchmark/schema.json`
**Built by:** `src/aggregate.py` → `src/make_claims.py` → audited by `src/validate.py`

---

## 1. Unit of evaluation

- **Claim:** one sentence checked against **one** evidence packet.
- **Summary:** used only for omission items. A short statement that presents a list, ranking or "main" items as complete. It is judged as a whole, not sentence by sentence.

A label is decided **only from the evidence packet**. Outside knowledge about Montgomery County, MC311 or the world is not used, even when it's true.

---

## 2. Labels and decision rules

Apply the rules in this order:

| Step | Question | If yes |
|---|---|---|
| 1 | Does the claim assert something the packet **cannot** measure: opinions, satisfaction, causes, resident counts, or a period or group the packet doesn't break out? | **insufficient_evidence** |
| 2 | Does any number, ranking, direction, leader or listed set in the claim **disagree** with the packet, after the rounding rule below? | **contradicted** |
| 3 | Is every part of the claim recomputable from the packet and correct? | **supported** |

- **A claim is supported only if every part is supported.** One false part makes it contradicted. One part outside the evidence, with no false part, makes it insufficient_evidence.
- **Rounding rule:** percentages in claims are stated to 1 decimal place. A claimed percentage is correct if it is within **±0.05 percentage points** of the value computed from the packet. Counts must match exactly. Medians must match exactly.
- **Denominators are part of the claim.** "X% of all requests" and "X% of requests with a recorded district" are different claims. The claim must use the denominator it names.

---

## 3. Error types

Each non-supported item records one `error_type` and one `transformation` (how the flaw was made).

| error_type | Label it produces | Transformations used | Example from the benchmark |
|---|---|---|---|
| `contradiction` | contradicted | `count_changed`, `direction_flipped`, `rank_changed`, `leader_changed` | "Requests assigned to Highway Services fell 13.4% from 2023 to 2024." (they rose) |
| `temporal_mismatch` | contradicted, or insufficient_evidence when the packet doesn't split out the stated period | `year_swapped`, `period_pooled`, `period_not_in_evidence` | "Solid Waste received 174,622 requests in 2024." (that's the 2023 count) |
| `denominator_mismatch` | contradicted | `two_year_denominator`, `subset_as_total` | "District 6 accounted for 23.3% of all Solid Waste requests." (23.3% is of requests *with a recorded district*; of all requests it is 20.2%) |
| `unsupported_generalization` | insufficient_evidence | `volume_as_opinion`, `causal_claim_added`, `metric_as_satisfaction` | "Trash and recycling are Montgomery County residents' top concern, since Solid Waste is the largest category of MC311 requests." |
| `omission` | contradicted | `major_item_omitted` | "In 2024, requests reached MC311 mainly through the web and by email." (leaves out Phone, 76.7% of requests) |

### Omission rule (fixed in advance)
A summary is an **omission** error, labeled **contradicted**, when it presents *k* items as the largest, main or peak items and **at least one item larger than a listed item is left out**. The summary is compared with the packet's true top *k*. Residual groupings ("All other services", "Referral / routing / general") don't count as omitted items, and no omission summary uses them.

### Unsupported generalization rule
Request data describe **requests handled by the County**. Any claim about residents' concerns, opinions, satisfaction, needs or behavior, or about **why** a number changed, is insufficient_evidence, even when the number quoted beside it is correct.

---

## 4. How items are made

1. **Evidence packets** (`src/aggregate.py`) are built only from the saved tables in `results/tables/`, which come from the cleaned data. Each packet stores its population, aggregation method, explicit denominators, caveats and provenance. Packets contain aggregates only.
2. **Claims** (`src/make_claims.py`): every packet gets at least one supported claim. Flawed claims are made by the transformations above. **Every number in every claim, correct or flawed, is computed from the packet in code.** None are typed by hand.
3. **Each item carries a machine-readable `check`**: a structured statement of exactly what the claim asserts, written against packet fields.
4. **Labels are set twice, independently.** The author sets the intended label when writing the claim. `src/validate.py` then recomputes the label from the packet using the `check` and **fails if the two disagree**. No LLM is used to create or label items.
5. **Human review:** the faculty supervisor reviews a stratified sample (`docs/label_audit_sample.md`) and decides ambiguous cases. Decisions are recorded there and in the contributions log.

---

## 5. Dev / test split

- The split is at the **packet** level, so claims from the same packet are never in both splits.
- The split is stratified by packet family, with about 40% of packets per family in test. Singleton families stay in dev.
- The seed is the first from 20261216 upward that puts every label and every error type in both dev and test. The seed used is recorded in `data/benchmark/split.json`.
- **The split is fixed before any prompt is written or any model output is seen.** Prompt refinement uses dev only. Test is scored once, with the frozen prompt.

---

## 6. What the evaluator (model or baseline) sees

At prediction time, only the evidence packet (`population`, `aggregation`, `evidence`, `caveats`) and the `candidate_claim` are shown. **Never shown:** `expected_label`, `error_type`, `transformation`, `check`, `reference_value`, `reference_explanation`.

---

## 7. Known limitations

- All claims are synthetic, generated from templates, so they are more regular in wording than real AI-written summaries.
- 58 items give wide uncertainty on per-class scores. Results will report counts next to percentages.
- Omission is tested only in its simplest form, a ranked list missing a larger item. Subtler selective reporting isn't covered.
- The benchmark checks consistency with the evidence. It doesn't check whether the evidence itself is complete or accurate (see `docs/data_source.md`, Limitations).
