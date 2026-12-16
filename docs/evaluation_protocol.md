# Evaluation Protocol (frozen test plan)

**Version:** 1.0, 2026-12-16. Written and fixed **before** any LLM output was seen.
**For approval:** Week 5 gate (baseline, frozen prompt, held-out split).

## 1. What is evaluated
Each item pairs one **evidence packet** with one **candidate claim** (`data/benchmark/evaluation_items.json`). The system must output one label: `supported`, `contradicted` or `insufficient_evidence`. Labels and rules are in `docs/annotation_guide.md`.

## 2. Split (fixed)
- 32 packets / 58 items. Split at the **packet** level, stratified by packet family, seed recorded in `data/benchmark/split.json`.
- **Dev:** 20 packets / 37 items, used for prompt checks only.
- **Test:** 12 packets / 21 items. Scored **once**, with the frozen prompt. Every label and error type appears in both splits.

## 3. Systems
| System | What it is | Script |
|---|---|---|
| Rule baseline | Deterministic, transparent; reads claim text + packet only. Rules were debugged on dev only. | `src/baseline.py` |
| LLM | One model, one fixed prompt, structured JSON output | `src/evaluate.py` |

**LLM configuration:** model `claude-sonnet-5-5` (Anthropic Messages API), prompt `prompts/review_prompt_v1.txt`, `max_tokens` 400. The current Python SDK exposes no temperature setting, so the model runs at the provider's default sampling. Consistency is measured by running dev twice (`src/compare_runs.py`).

**The model sees** only the packet's population, aggregation, evidence and caveats, plus the claim. **It never sees** the label, error type, transformation, check, reference value or explanation. The script asserts this for every prompt.

## 4. Procedure
1. Supervisor approves sending aggregated packets to the model. Then set `LLM_APPROVED=yes` and `ANTHROPIC_API_KEY` in `.env`.
2. **Dev run 1** → check for invalid outputs and instruction problems. If the prompt has to change, save it as `review_prompt_v2.txt` (never edit v1) and record why in the contributions log.
3. **Dev run 2** with the same prompt → agreement rate between runs.
4. **Freeze:** `python src/evaluate.py --freeze` records the prompt hash, model and parameters. The script refuses a test run if any of them change.
5. **Test run, once:** `python src/evaluate.py --split test`.
6. **Score** the LLM and the baseline on test with `src/score.py`. Raw outputs, predictions and run config are kept under `results/llm/<run_id>/`.

## 5. Metrics (test split)
- Confusion matrix, per-class precision / recall / F1 with support counts, macro-F1, accuracy.
- **Uncertainty:** Wilson 95% interval for accuracy and per-error-type rates; packet-level bootstrap 95% interval for macro-F1. With 21 test items, one item is about 5 percentage points, so small differences are not interpreted.
- **By error type:** share of items labeled correctly.
- **False accusations** (supported claims flagged as flawed) vs **missed errors** (flawed claims accepted).
- **At least five qualitative failure analyses**, drawn from the misses list.
- Invalid outputs count as wrong.

## 6. Confirmatory vs exploratory
- **Confirmatory:** LLM vs rule baseline on test, frozen prompt, single run.
- **Exploratory, labeled as such:** dev-set results, run-to-run agreement, any second prompt or model, and any analysis decided after seeing test results.

## 7. Data handling
Only the aggregated evidence packets are sent: counts, medians and percentages, with no row-level records or identifiers. `src/validate.py` scans the benchmark for identifying fields before any run. API keys stay in `.env`, which is git-ignored.
