# MC311 Evidence-Grounded Benchmark

Undergraduate research project (DATA-490, American University) testing whether a large language model (LLM) can tell **evidence-supported** summaries of public Montgomery County MC311 service-request data from **misleading** ones: contradictions, unsupported generalizations, omissions, and wrong time periods or denominators.

**Author:** Jacob Kim
**Faculty supervisor:** Dr. Zois Boukouvalas

> **What the data is and isn't.** Each row is one service request handled by MC311, the county's 311 service. Requests are **not** residents, survey responses or opinions. One person can file many requests, and many residents file none.

---

## Status

| Stage | Status |
|---|---|
| Week 1: source inspection, scope, data dictionary | ✅ Done |
| Week 2: extraction, cleaning, quality report, exploration | ✅ Done |
| Week 3–4: benchmark schema, evidence packets, labeled claims | ⏳ In progress |
| Week 5–6: deterministic baseline, frozen prompt, LLM evaluation | ⬜ Planned |
| Week 7–8: results, report, presentation, handover | ⬜ Planned |

**Data so far:** 1,070,366 requests opened in 2023–2024. 0 duplicates, 0 invalid dates, 0 rows removed; 99.6% closed at extraction. See [`docs/data_source.md`](docs/data_source.md).

---

## Repository layout

| Path | Contents |
|---|---|
| `src/extract.py` | Filtered, paginated, fixed-order download from the county API, plus manifest |
| `src/aggregate.py`, `make_claims.py`, `validate.py`, `baseline.py`, `evaluate.py` | Benchmark and evaluation pipeline *(in progress)* |
| `notebooks/01_acquire_clean.ipynb` | Hash check, type conversion, 13 quality checks, removal log, derived fields, district coverage |
| `notebooks/02_explore.ipynb` | Monthly volume, category rankings, channels, timeliness, districts |
| `data/raw/` | Original download (**git-ignored**) |
| `data/processed/` | Cleaned, de-identified dataset |
| `data/extraction_manifest.json` | Exact query, timestamp, row counts, SHA-256 hash, versions |
| `data/benchmark/` | Benchmark JSON and schema *(in progress)* |
| `docs/data_source.md` | Source, terms of use, scope decision, privacy review, cleaning results, limitations |
| `docs/data_dictionary.csv` | All 25 source fields: official description, type, missing rate, kept or excluded |
| `docs/data_quality.csv`, `rows_removed.csv`, `district_coverage_by_category.csv` | Cleaning outputs |
| `docs/annotation_guide.md` | Labeling rules *(in progress)* |
| `docs/contributions_log.md` | Dated work log, including AI-assistance disclosure |
| `prompts/` | Versioned LLM prompts. Never edit a frozen version; add `_v2` instead. |
| `results/figures/`, `results/tables/` | Figures and the CSVs behind them |

---

## How to rebuild

```bash
# 1. Environment (Python 3.11)
conda create -n mc311 python=3.11 -y
conda activate mc311
pip install -r requirements.txt

# 2. Socrata app token (recommended for the full download)
#    Create one at data.montgomerycountymd.gov → Developer Settings
echo "SOCRATA_APP_TOKEN=your_token" > .env

# 3. Download (about 5 minutes)
python src/extract.py --test   # 1,000-row check; nothing saved
python src/extract.py          # full pull → data/raw/ + data/extraction_manifest.json

# 4. Clean, then explore
#    Open each notebook in VS Code or Jupyter, select the mc311 kernel, and Run All:
#    notebooks/01_acquire_clean.ipynb  →  data/processed/ and docs/*.csv
#    notebooks/02_explore.ipynb        →  results/figures/ and results/tables/
```

The source updates several times a day, so a new download will differ slightly and produce a different hash. The version of record is the snapshot identified in `data/extraction_manifest.json`.

---

## Data source and terms of use

- **Dataset:** MC311 Service Requests (`xtyh-brr2`), Montgomery County, MD Government
- **Page:** https://data.montgomerycountymd.gov/d/xtyh-brr2
- **API:** https://data.montgomerycountymd.gov/resource/xtyh-brr2.json
- **Terms of use:** https://data.montgomerycountymd.gov/terms-of-use

### Data disclaimer

*Required by Section 5 (Attribution) of the County's Terms of Use:*

> The data made available here has been modified for use from its original source, which is Montgomery County, Maryland. *[Paste the rest of the disclaimer word for word from Section 5 of the Terms of Use.]*

This project is not affiliated with or endorsed by Montgomery County, Maryland.

---

## Project rules

- Never commit API keys, credentials or raw data (`.env` and `data/raw/` are git-ignored).
- Only approved, non-identifying fields are downloaded. Geography is limited to council district.
- No external LLM calls involving the data until the supervisor approves the data-handling plan. Only aggregated evidence packets are ever sent.
- At prediction time, the LLM never sees `expected_label` or `reference_explanation`.
- The test set is split by **evidence packet** and fixed before any prompt refinement.
- All generative-AI assistance is disclosed in `docs/contributions_log.md`.