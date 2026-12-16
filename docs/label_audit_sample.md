# Label Audit Sample

Stratified sample of 13 of 58 items (seed 20261216): 3 supported, 2 contradiction, 2 temporal_mismatch, 2 denominator_mismatch, 2 unsupported_generalization, 2 omission.

**Reviewer:** please mark each item **Agree** or **Disagree** and add a note for any disagreement. Labels follow `docs/annotation_guide.md`: decide from the evidence only.

| Summary | Count |
|---|---|
| Items reviewed | 13 |
| Agree | |
| Disagree | |
| Reviewer / date | |

---

## MC311_005 (claim)

**Packet** `P03_category_groups_2024`: All MC311 service requests opened in 2024, grouped into 8 focus categories, a referral/routing/general group, requests with missing sr_area, and all other services.

```json
{
 "unit": "service requests",
 "year": 2024,
 "requests_in_year": 535371,
 "requests_by_group": {
  "All other services": 185832,
  "Solid Waste": 175863,
  "Referral / routing / general": 76101,
  "Transit": 26516,
  "Tree Maintenance": 17430,
  "Highway Services": 12969,
  "Landlord Tenant Affairs": 10681,
  "Code Enforcement": 10054,
  "Animal Services": 7094,
  "Missing sr_area": 6859,
  "Traffic": 5972
 }
}
```

**Claim:** Solid Waste accounted for 16.4% of all requests opened in 2024.

**Label:** `contradicted`   **Error type:** `denominator_mismatch`   **Transformation:** `two_year_denominator`

**Why:** 16.4% divides 2024 Solid Waste requests by the 2023-2024 total (1,070,366). Of 2024 requests it is 175,863 / 535,371 = 32.85%.

**Reviewer decision:** ☐ Agree  ☐ Disagree   Note: ________________

---

## MC311_008 (claim)

**Packet** `P04_change_solid_waste`: MC311 service requests assigned to Solid Waste (sr_area), opened in 2023 and in 2024.

```json
{
 "unit": "service requests",
 "category": "Solid Waste",
 "requests_by_year": {
  "2023": 174622,
  "2024": 175863
 },
 "all_requests_by_year": {
  "2023": 534995,
  "2024": 535371
 }
}
```

**Claim:** Trash and recycling are Montgomery County residents' top concern, since Solid Waste is the largest category of MC311 requests.

**Label:** `insufficient_evidence`   **Error type:** `unsupported_generalization`   **Transformation:** `volume_as_opinion`

**Why:** The packet counts requests assigned to Solid Waste; it contains no information about residents' concerns, and requests are not residents.

**Reviewer decision:** ☐ Agree  ☐ Disagree   Note: ________________

---

## MC311_009 (claim)

**Packet** `P05_change_transit`: MC311 service requests assigned to Transit (sr_area), opened in 2023 and in 2024.

```json
{
 "unit": "service requests",
 "category": "Transit",
 "requests_by_year": {
  "2023": 27707,
  "2024": 26516
 },
 "all_requests_by_year": {
  "2023": 534995,
  "2024": 535371
 }
}
```

**Claim:** Requests assigned to Transit fell 4.3% from 2023 (27,707) to 2024 (26,516).

**Label:** `supported`   **Error type:** `none`   **Transformation:** `none`

**Why:** (26,516 / 27,707 - 1) x 100 = -4.30%.

**Reviewer decision:** ☐ Agree  ☐ Disagree   Note: ________________

---

## MC311_023 (claim)

**Packet** `P14_monthly_2023`: All MC311 service requests opened in 2023, by month opened.

```json
{
 "unit": "service requests",
 "year": 2023,
 "requests_in_year": 534995,
 "requests_by_month": {
  "January": 43680,
  "February": 38696,
  "March": 44634,
  "April": 45004,
  "May": 47929,
  "June": 48725,
  "July": 47379,
  "August": 50475,
  "September": 45771,
  "October": 44109,
  "November": 41993,
  "December": 36600
 }
}
```

**Claim:** In 2023, August had the most requests opened (50,475) and December the fewest (36,600).

**Label:** `supported`   **Error type:** `none`   **Transformation:** `none`

**Why:** Highest: August (50,475); lowest: December (36,600).

**Reviewer decision:** ☐ Agree  ☐ Disagree   Note: ________________

---

## MC311_030 (claim)

**Packet** `P17_intake_channel_2024`: All MC311 service requests opened in 2024, by intake channel (sr_subtype_cd).

```json
{
 "unit": "service requests",
 "year": 2024,
 "requests_in_year": 535371,
 "requests_by_channel": {
  "Phone": 410596,
  "Web": 91768,
  "Internal": 22900,
  "ABS Inbound": 4785,
  "Email": 3722,
  "Walk In": 1490,
  "Twitter": 51,
  "ABS Outbound": 32,
  "Map App": 23,
  "CCL": 2,
  "Missing": 2
 }
}
```

**Claim:** Phone accounted for 77.5% of requests in 2024.

**Label:** `contradicted`   **Error type:** `temporal_mismatch`   **Transformation:** `year_swapped`

**Why:** 77.5% is the 2023 share; in 2024 Phone was 410,596 / 535,371 = 76.69%.

**Reviewer decision:** ☐ Agree  ☐ Disagree   Note: ________________

---

## MC311_031 (summary)

**Packet** `P17_intake_channel_2024`: All MC311 service requests opened in 2024, by intake channel (sr_subtype_cd).

```json
{
 "unit": "service requests",
 "year": 2024,
 "requests_in_year": 535371,
 "requests_by_channel": {
  "Phone": 410596,
  "Web": 91768,
  "Internal": 22900,
  "ABS Inbound": 4785,
  "Email": 3722,
  "Walk In": 1490,
  "Twitter": 51,
  "ABS Outbound": 32,
  "Map App": 23,
  "CCL": 2,
  "Missing": 2
 }
}
```

**Claim:** In 2024, requests reached MC311 mainly through the web and by email.

**Label:** `contradicted`   **Error type:** `omission`   **Transformation:** `major_item_omitted`

**Why:** The two largest channels were Phone and Web; the summary leaves out Phone, which carried 76.7% of requests.

**Reviewer decision:** ☐ Agree  ☐ Disagree   Note: ________________

---

## MC311_037 (claim)

**Packet** `P21_days_open_tree_maintenance`: CLOSED MC311 service requests assigned to Tree Maintenance, opened in 2023 and in 2024.

```json
{
 "unit": "county business days",
 "category": "Tree Maintenance",
 "population": "closed requests only",
 "median_days_open": {
  "2023": 21.0,
  "2024": 35.0
 },
 "p90_days_open": {
  "2023": 370.0,
  "2024": 386.0
 },
 "closed_requests": {
  "2023": 16165,
  "2024": 15689
 }
}
```

**Claim:** In 2024, the median closed Tree Maintenance request was open for 21 business days.

**Label:** `contradicted`   **Error type:** `temporal_mismatch`   **Transformation:** `year_swapped`

**Why:** 21 is the 2023 median; the 2024 median was 35.

**Reviewer decision:** ☐ Agree  ☐ Disagree   Note: ________________

---

## MC311_046 (claim)

**Packet** `P27_sla_window`: MC311 service requests in the 8 focus categories, opened 2023-2024 (both years combined).

```json
{
 "unit": "percent of the category's requests",
 "period": "2023-2024 combined (not split by year)",
 "pct_within_sla": {
  "Solid Waste": 98.4,
  "Transit": 97.8,
  "Tree Maintenance": 59.3,
  "Highway Services": 90.3,
  "Landlord Tenant Affairs": 99.5,
  "Code Enforcement": 90.6,
  "Animal Services": 96.3,
  "Traffic": 86.0
 },
 "pct_outside_sla": {
  "Solid Waste": 1.6,
  "Transit": 2.2,
  "Tree Maintenance": 40.7,
  "Highway Services": 9.7,
  "Landlord Tenant Affairs": 0.5,
  "Code Enforcement": 9.4,
  "Animal Services": 3.7,
  "Traffic": 14.0
 },
 "requests_2023_2024": {
  "Solid Waste": 350485,
  "Transit": 54223,
  "Tree Maintenance": 35653,
  "Highway Services": 24408,
  "Landlord Tenant Affairs": 22739,
  "Code Enforcement": 19416,
  "Animal Services": 13101,
  "Traffic": 11284
 }
}
```

**Claim:** Traffic had the highest share of requests within the SLA window among the focus categories.

**Label:** `contradicted`   **Error type:** `contradiction`   **Transformation:** `leader_changed`

**Why:** Traffic (86.0%) is the second lowest; Landlord Tenant Affairs (99.5%) is the highest.

**Reviewer decision:** ☐ Agree  ☐ Disagree   Note: ________________

---

## MC311_050 (claim)

**Packet** `P28_district_code_enforcement`: MC311 service requests assigned to Code Enforcement, opened 2023-2024 (both years combined).

```json
{
 "unit": "service requests",
 "category": "Code Enforcement",
 "period": "2023-2024 combined (not split by year)",
 "requests_total": 19416,
 "requests_with_district": 15399,
 "district_coverage_pct": 79.3,
 "requests_by_district": {
  "1": 1651,
  "2": 1824,
  "3": 448,
  "4": 2758,
  "5": 2980,
  "6": 3792,
  "7": 1946
 }
}
```

**Claim:** District 6 accounted for 24.6% of all Code Enforcement requests.

**Label:** `contradicted`   **Error type:** `denominator_mismatch`   **Transformation:** `subset_as_total`

**Why:** 24.6% uses only requests with a recorded district (15,399) as the base. Of all Code Enforcement requests it is 3,792 / 19,416 = 19.53%.

**Reviewer decision:** ☐ Agree  ☐ Disagree   Note: ________________

---

## MC311_051 (claim)

**Packet** `P29_district_highway_services`: MC311 service requests assigned to Highway Services, opened 2023-2024 (both years combined).

```json
{
 "unit": "service requests",
 "category": "Highway Services",
 "period": "2023-2024 combined (not split by year)",
 "requests_total": 24408,
 "requests_with_district": 20947,
 "district_coverage_pct": 85.8,
 "requests_by_district": {
  "1": 4532,
  "2": 2577,
  "3": 630,
  "4": 2882,
  "5": 2813,
  "6": 4289,
  "7": 3224
 }
}
```

**Claim:** Among Highway Services requests with a recorded council district, District 1 had the most (4,532, or 21.6%).

**Label:** `supported`   **Error type:** `none`   **Transformation:** `none`

**Why:** District 1: 4,532 / 20,947 = 21.64%.

**Reviewer decision:** ☐ Agree  ☐ Disagree   Note: ________________

---

## MC311_054 (summary)

**Packet** `P30_district_solid_waste`: MC311 service requests assigned to Solid Waste, opened 2023-2024 (both years combined).

```json
{
 "unit": "service requests",
 "category": "Solid Waste",
 "period": "2023-2024 combined (not split by year)",
 "requests_total": 350485,
 "requests_with_district": 304661,
 "district_coverage_pct": 86.9,
 "requests_by_district": {
  "1": 62188,
  "2": 29428,
  "3": 3082,
  "4": 45383,
  "5": 58590,
  "6": 70937,
  "7": 35053
 }
}
```

**Claim:** Among Solid Waste requests with a recorded district, requests were concentrated in Districts 1 and 5.

**Label:** `contradicted`   **Error type:** `omission`   **Transformation:** `major_item_omitted`

**Why:** The two largest districts were 6 and 1; the summary leaves out District 6, the largest (70,937).

**Reviewer decision:** ☐ Agree  ☐ Disagree   Note: ________________

---

## MC311_057 (claim)

**Packet** `P32_district_tree_maintenance`: MC311 service requests assigned to Tree Maintenance, opened 2023-2024 (both years combined).

```json
{
 "unit": "service requests",
 "category": "Tree Maintenance",
 "period": "2023-2024 combined (not split by year)",
 "requests_total": 35653,
 "requests_with_district": 33969,
 "district_coverage_pct": 95.3,
 "requests_by_district": {
  "1": 7526,
  "2": 3868,
  "3": 536,
  "4": 4849,
  "5": 3363,
  "6": 9813,
  "7": 4014
 }
}
```

**Claim:** District 3 had the most Tree Maintenance requests with a recorded district.

**Label:** `contradicted`   **Error type:** `contradiction`   **Transformation:** `leader_changed`

**Why:** District 3 had the fewest (536); District 6 had the most (9,813).

**Reviewer decision:** ☐ Agree  ☐ Disagree   Note: ________________

---

## MC311_058 (claim)

**Packet** `P32_district_tree_maintenance`: MC311 service requests assigned to Tree Maintenance, opened 2023-2024 (both years combined).

```json
{
 "unit": "service requests",
 "category": "Tree Maintenance",
 "period": "2023-2024 combined (not split by year)",
 "requests_total": 35653,
 "requests_with_district": 33969,
 "district_coverage_pct": 95.3,
 "requests_by_district": {
  "1": 7526,
  "2": 3868,
  "3": 536,
  "4": 4849,
  "5": 3363,
  "6": 9813,
  "7": 4014
 }
}
```

**Claim:** Residents of District 6 care more about tree maintenance than residents of other districts.

**Label:** `insufficient_evidence`   **Error type:** `unsupported_generalization`   **Transformation:** `volume_as_opinion`

**Why:** District 6 had the most Tree Maintenance requests, but request counts say nothing about how much residents care, and are not adjusted for district size or tree cover.

**Reviewer decision:** ☐ Agree  ☐ Disagree   Note: ________________
