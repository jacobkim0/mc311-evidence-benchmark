# Data Source and Data Plan: MC311 Service Requests

**Project:** Evidence-Grounded Evaluation of AI-Generated Community Service Summaries (DATA-490, American University)
**Supervisor:** Dr. Zois Boukouvalas
**Author:** Jacob Kim
**Last updated:** 2026-11-16

---

## 1. Source

| Resource | Link | Used for | Accessed |
|---|---|---|---|
| Dataset page | https://data.montgomerycountymd.gov/d/xtyh-brr2 | Metadata, field descriptions, update frequency | 2026-11-16 |
| Dataset identifier | `xtyh-brr2` | All queries | — |
| API endpoint (SODA) | https://data.montgomerycountymd.gov/resource/xtyh-brr2.json | Year/category counts; full extraction | 2026-11-06 (counts), 2026-11-14 (extraction) |
| Column metadata | https://data.montgomerycountymd.gov/api/views/xtyh-brr2/columns.json | Live schema → `docs/schema_raw.csv` | 2026-11-06 |
| Official catalog | https://catalog.data.gov/dataset/mc311-service-requests | Cross-reference of publisher and license | 2026-11-16 |

### Source metadata (dataset page "About" tab, accessed 2026-11-16)
- **Dataset changelog:** "No changes have been archived yet" (checked 2026-11-16); no archived schema changes to account for.
- **Provided by:** Montgomery County, MD Government, Public Information Office
- **Date created:** 2012-08-20. Records begin July 1, 2012.
- **Data last updated:** 2026-11-15. **Update frequency:** multiple times daily.
- **Metadata last updated:** 2024-07-31
- **Row identifier:** SR ID (`sr_num`)
- **Size:** 25 columns. Total rows: 8,004,712 on 2026-11-14 (API), 8,004,985 on 2026-11-16 (portal).
- **License / terms of use:** No named license on the dataset page or data.gov (data.gov access level: "public"; checked 2026-11-16). Use is governed by the portal's Terms of Use (https://data.montgomerycountymd.gov/terms-of-use), a non-exclusive agreement with Montgomery County. Data are provided "as is" with no warranty of completeness, accuracy or timeliness, and the County may require use to stop. Applications using the data must display the County's disclaimer (see Terms of Use).

**Nature of the data.** Each row is a service request handled by the MC311 call center. Requests are **not** unique residents, **not** survey responses and **not** measures of residents' opinions or community priorities. The data contain no narrative transcripts.

---

## 2. Scope and sampling decision

**Period:** requests **opened** from 2023-01-01 (inclusive) to 2025-01-01 (exclusive), i.e., calendar years 2023 and 2024.

**Why this period:**
- Both years are **complete**. 2012 begins in July and 2026 is still in progress.
- They are far enough in the past (about 2 years) that cases are resolved: **99.64% are Closed** at extraction.
- **Two years** make temporal-comparison claims possible (2023 vs. 2024), which the benchmark needs for denominator and time-mismatch error types.
- Annual volume is stable across complete years (about 530–585k), so neither year is unusual in size.

| Year | Requests opened |
|---|---|
| 2023 | 534,995 |
| 2024 | 535,371 |
| **Total** | **1,070,366** |

**All categories are retained** in the extract. Totals and denominators (e.g., "X% of all requests") require the full population, not only the focus categories.

---

## 3. Extraction

- **Script:** `src/extract.py`
- **Method:** Socrata SODA API with server-side `$where` filter, `$select` limited to approved fields, fixed `$order=:id`, 50,000 rows per page, retry with backoff, app token from `.env` (never committed)
- **Filter:** `created >= '2023-01-01T00:00:00' AND created < '2025-01-01T00:00:00'`
- **Result:** 1,070,366 rows, exactly matching the server-side `count(*)` for the same filter
- **Snapshot:** `data/raw/mc311_2023_2024.parquet` (git-ignored; values stored as text)
- **Manifest:** `data/extraction_manifest.json` records the full query, extraction timestamp (UTC), expected vs. downloaded rows, duplicate count, SHA-256 hash of the snapshot, code commit and package versions

Because the source updates multiple times daily, **the saved snapshot (identified by its hash) is the fixed version of record.** A re-extraction on a later date may differ slightly.

---

## 4. Fields

The full field list with official descriptions, types, missing rates and retention decisions is in **`docs/data_dictionary.csv`**.

- **Retained (12):** `created`, `closed`, `sr_stat_id`, `department`, `sr_area`, `sr_sub_area`, `sr_type`, `sr_subtype_cd`, `x_councildist`, `number_of_days_open`, `within_sla_window`, `x_sla`
- **Internal only (1):** `sr_num`. Used to verify uniqueness, then dropped from processed data and the benchmark.
- **Excluded (11):** `x_city`, `x_state`, `x_zipcode`, `x_electiondist`, `x_mdstatedist`, `x_congdist`, `x_cong_memb`, `x_councilmbr`, `last_upd`, `sla_yes`, `sla_no`
- **Pending (1):** `faq_ques_text` ("Attached Solution (Topic)"). Described as the solution selected to resolve the request, which suggests a staff-selected standard option, not resident text. It stays excluded until its values are inspected.

**Interpretation notes from official descriptions:**
- `sr_area` is the "Area in the County Department **assigned to resolve**" the request, the handling unit and not the resident's own description of the issue. Claims are worded accordingly ("requests assigned to Solid Waste," not "residents complained about…").
- `number_of_days_open` is measured in **county business days**, not calendar days.
- `sr_stat_id` is status "since the last daily update" and can change after the snapshot.
- `within_sla_window` is described as a day count, but observed values are categorical labels. The metadata appears outdated (last updated 2024-07-31).

---

## 5. Privacy review

- The source contains **no names of residents, phone numbers, emails, street addresses, coordinates or free-text narratives.**
- Excluded fields are **never downloaded**. `$select` requests approved fields only.
- **ZIP code is excluded**, since it is finer geography than needed. Geography is limited to **council district** (7 districts).
- Officials' names (Congress member, council member) are excluded as unnecessary.
- `sr_num` (a public record ID, not personal) is dropped from processed data and the benchmark.
- The benchmark will contain **aggregates only** (counts, percentages, rankings), never row-level records.
- **No external LLM calls involving source data** have been made. Any future LLM use will send only aggregated evidence packets, after supervisor approval of the data-handling plan and review of the provider's terms and AU requirements.

---

## 6. Cleaning and data quality

Notebook: `notebooks/01_acquire_clean.ipynb`. Outputs: `docs/data_quality.csv`, `docs/rows_removed.csv`, `docs/district_coverage_by_category.csv`, `data/processed/mc311_2023_2024_clean.parquet`.

The notebook first verifies the raw snapshot against the manifest hash and row count.

### Quality checks (n = 1,070,366)
| Check | Rows | % |
|---|---|---|
| Duplicate `sr_num` | 0 | 0.00 |
| `created` missing / unparseable | 0 | 0.00 |
| `created` outside 2023–2024 | 0 | 0.00 |
| `closed` before `created` | 0 | 0.00 |
| Status Closed but no closed date | 0 | 0.00 |
| Status In Progress but has closed date | 0 | 0.00 |
| Negative `number_of_days_open` | 0 | 0.00 |
| `number_of_days_open` differs from weekday count by >1 | 26,143 | 2.44 |
| `sr_area` missing | 13,007 | 1.22 |
| `sr_sub_area` missing | 274,875 | 25.68 |
| `sr_subtype_cd` (source) missing | 4 | 0.00 |
| `x_councildist` missing | 573,408 | 53.57 |
| `x_sla` missing | 159 | 0.01 |

**Status:** Closed 1,066,497. In Progress 3,869. The 3,869 open requests are exactly the rows with no `closed` date.

**Days-open discrepancy:** per the dataset description, county business days exclude weekends, county holidays and inclement-weather closures (e.g., snow days). The weekday check excludes only weekends, so the 26,143 flagged rows (2.4%) are consistent with holidays and closures. Rows are kept.

### Removal rules
Only invalid rows are removed (duplicates, missing or out-of-period `created`, `closed` before `created`). **0 rows were removed.** The cleaned dataset has **1,070,366 rows.**

Rows with missing categories or districts are **kept and labeled**, so totals and denominators remain complete.

---

## 7. Category rules

**Focus categories (8),** all present with stable labels in both years:

| Category (`sr_area`) | 2023 | 2024 | Change |
|---|---|---|---|
| Solid Waste | 174,622 | 175,863 | +0.7% |
| Transit | 27,707 | 26,516 | −4.3% |
| Tree Maintenance | 18,223 | 17,430 | −4.4% |
| Highway Services | 11,439 | 12,969 | +13.4% |
| Landlord Tenant Affairs | 12,058 | 10,681 | −11.4% |
| Code Enforcement | 9,362 | 10,054 | +7.4% |
| Animal Services | 6,007 | 7,094 | +18.1% |
| Traffic | 5,312 | 5,972 | +12.4% |

Together these account for about **49.7%** of all requests in each year. Claims about "most requests" must state the exact denominator.

**`category_group` (derived):**
- the 8 focus categories
- **Referral / routing / general** *(provisional list)*: State of Maryland, District of Columbia, PG County, Howard County, Frederick County, Transfer to ECC, CSC, General Information, Customer Service, General Inquiry, General Questions, Other, Federal, WSSC, PEPCO, MCPS, MNCPPC, Gaithersburg, Takoma Park
- **Missing sr_area** (13,007 rows)
- **All other services**

Exact `sr_area` labels are used without merging. For example, Code Enforcement, Environmental Code Enforcement and Zoning & Site Plan Enforcement stay separate, as do Traffic and Traffic Division.

*Alternative for discussion:* `sr_type` officially separates "General Information" from "Service Request Fulfillment" and may be a more objective filter than the hand-made referral list.

---

## 8. Geography rule

Council

# 9. Limitations 
- **Intake channels.** Requests originate from the call center (CSC), the County web portal and department walk-ins (e.g., DHCA). The dataset summary says "via email or phone," which understates the channels observed in `sr_subtype_cd`.