"""
aggregate.py - Build evidence packets from the exploration tables.

Provenance chain:
  extract.py -> data/raw (hashed snapshot)
  -> 01_acquire_clean.ipynb -> data/processed
  -> 02_explore.ipynb -> results/tables/*.csv
  -> aggregate.py -> data/benchmark/evidence_packets.json

Each packet is a small, self-contained set of AGGREGATE facts (counts, medians,
percentages with explicit denominators). No row-level records, no identifiers.

Usage (from the project root):  python src/aggregate.py
"""

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
TAB = ROOT / "results" / "tables"
OUT = ROOT / "data" / "benchmark" / "evidence_packets.json"
MANIFEST = ROOT / "data" / "extraction_manifest.json"

FOCUS = ["Solid Waste", "Transit", "Tree Maintenance", "Highway Services",
         "Landlord Tenant Affairs", "Code Enforcement", "Animal Services", "Traffic"]
DISTRICT_ELIGIBLE_MIN_PCT = 75.0
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September",
          "October", "November", "December"]

BASE_CAVEATS = [
    "Counts are MC311 service requests, not unique residents; one person can file many requests.",
    "Request volume reflects reporting and routing, not residents' opinions or community priorities.",
]
AREA_CAVEAT = ("sr_area is the County department area ASSIGNED TO RESOLVE the request, "
               "not the resident's own description of the issue.")


def slug(text):
    return "".join(ch.lower() if ch.isalnum() else "_" for ch in text).strip("_").replace("__", "_")


def read(name):
    df = pd.read_csv(TAB / name, index_col=0)
    df.columns = [str(c) for c in df.columns]
    return df


def source_block():
    extracted_on, sha = "2026-11-14", None
    if MANIFEST.exists():
        m = json.loads(MANIFEST.read_text())
        extracted_on = m.get("extracted_at_utc", extracted_on)[:10]
        sha = m.get("output_sha256")
    return {
        "dataset_id": "xtyh-brr2",
        "jurisdiction": "Montgomery County, MD",
        "extracted_on": extracted_on,
        "snapshot_sha256": sha,
        "period": "requests opened 2023-01-01 to 2024-12-31",
        "filters": {"created_from": "2023-01-01T00:00:00", "created_before": "2025-01-01T00:00:00"},
    }


def packet(pid, family, table, population, aggregation, evidence, caveats):
    return {
        "packet_id": pid,
        "family": family,
        "source": source_block(),
        "population": population,
        "aggregation": aggregation,
        "evidence": evidence,
        "caveats": BASE_CAVEATS + caveats,
        "provenance": {
            "table": f"results/tables/{table}",
            "built_by": "src/aggregate.py",
            "upstream": ["src/extract.py", "notebooks/01_acquire_clean.ipynb", "notebooks/02_explore.ipynb"],
        },
    }


def build():
    P = []
    tot = read("explore_totals_by_year.csv")["requests"]
    T = {str(y): int(v) for y, v in tot.items()}

    # P01 - annual totals
    P.append(packet("P01_totals_by_year", "totals", "explore_totals_by_year.csv",
        "All MC311 service requests opened in 2023 and in 2024.",
        "Count of requests by calendar year of the opened date.",
        {"unit": "service requests", "requests_by_year": T, "requests_2023_2024": sum(T.values())},
        []))

    # P02-P03 - category groups by year
    g = read("explore_category_groups.csv")
    for y in ["2023", "2024"]:
        P.append(packet(f"P{len(P)+1:02d}_category_groups_{y}", "category_groups", "explore_category_groups.csv",
            f"All MC311 service requests opened in {y}, grouped into 8 focus categories, a referral/routing/general group, "
            "requests with missing sr_area, and all other services.",
            "Count of requests by category_group (derived from sr_area in 01_acquire_clean.ipynb).",
            {"unit": "service requests", "year": int(y), "requests_in_year": T[y],
             "requests_by_group": {k: int(v) for k, v in g[y].items()}},
            [AREA_CAVEAT, "'All other services' and 'Referral / routing / general' are residual groupings, not single service areas."]))

    # P04-P11 - year-over-year change per focus category
    for cat in FOCUS:
        P.append(packet(f"P{len(P)+1:02d}_change_{slug(cat)}", "category_change", "explore_category_groups.csv",
            f"MC311 service requests assigned to {cat} (sr_area), opened in 2023 and in 2024.",
            "Count of requests by calendar year; all-request totals given as denominators.",
            {"unit": "service requests", "category": cat,
             "requests_by_year": {y: int(g.loc[cat, y]) for y in ["2023", "2024"]},
             "all_requests_by_year": T},
            [AREA_CAVEAT]))

    # P12-P13 - top request areas by year (complete leading ranks only)
    top = read("explore_top15_sr_area.csv")
    for y in ["2023", "2024"]:
        ranks = top[f"rank_{y}"].astype(int)
        k = 0
        while (k + 1) in set(ranks):
            k += 1
        sub = top[ranks <= k]
        P.append(packet(f"P{len(P)+1:02d}_top_areas_{y}", "top_areas", "explore_top15_sr_area.csv",
            f"MC311 service requests opened in {y}, by sr_area; the {k} largest areas (complete ranks 1-{k}).",
            f"Count of requests by sr_area; areas ranked by {y} count. Only the top {k} are listed; "
            "every area not listed is smaller than all listed areas.",
            {"unit": "service requests", "year": int(y), "requests_in_year": T[y], "areas_listed": k,
             "requests_by_area": {a: int(v) for a, v in sub[y].items()}},
            [AREA_CAVEAT, "Requests with missing sr_area are not ranked."]))

    # P14-P15 - monthly volume by year
    mon = read("explore_monthly_volume.csv")
    for y in ["2023", "2024"]:
        P.append(packet(f"P{len(P)+1:02d}_monthly_{y}", "monthly", "explore_monthly_volume.csv",
            f"All MC311 service requests opened in {y}, by month opened.",
            "Count of requests by calendar month of the opened date.",
            {"unit": "service requests", "year": int(y), "requests_in_year": T[y],
             "requests_by_month": {MONTHS[int(m) - 1]: int(v) for m, v in mon[y].items()}},
            []))

    # P16-P17 - intake channel by year
    ch = read("explore_intake_channel.csv")
    for y in ["2023", "2024"]:
        P.append(packet(f"P{len(P)+1:02d}_intake_channel_{y}", "intake_channel", "explore_intake_channel.csv",
            f"All MC311 service requests opened in {y}, by intake channel (sr_subtype_cd).",
            "Count of requests by intake channel.",
            {"unit": "service requests", "year": int(y), "requests_in_year": T[y],
             "requests_by_channel": {c: int(v) for c, v in ch[y].items() if int(v) > 0}},
            ["Channel labels are as recorded by MC311; 'Internal' and 'ABS' channels are County-side intake."]))

    # P18 - request type, both years
    rt = read("explore_request_type.csv").drop(index="total")
    P.append(packet(f"P{len(P)+1:02d}_request_type", "request_type", "explore_request_type.csv",
        "All MC311 service requests opened in 2023 and in 2024, by request type (sr_type).",
        "Count of requests by sr_type and calendar year.",
        {"unit": "service requests",
         "requests_by_type": {y: {t: int(rt.loc[t, y]) for t in rt.index} for y in ["2023", "2024"]},
         "requests_by_year": T},
        ["'General Information' requests answer a question; 'Service Request - Fulfillment' requests need County action."]))

    # P19-P26 - days open by focus category
    dd = read("explore_days_open_by_category.csv")
    for cat in FOCUS:
        r = dd.loc[cat]
        P.append(packet(f"P{len(P)+1:02d}_days_open_{slug(cat)}", "days_open", "explore_days_open_by_category.csv",
            f"CLOSED MC311 service requests assigned to {cat}, opened in 2023 and in 2024.",
            "Median and 90th percentile of number_of_days_open, by year opened; closed requests only.",
            {"unit": "county business days", "category": cat, "population": "closed requests only",
             "median_days_open": {y: float(r[f"median_{y}"]) for y in ["2023", "2024"]},
             "p90_days_open": {y: float(r[f"p90_{y}"]) for y in ["2023", "2024"]},
             "closed_requests": {y: int(r[f"n_{y}"]) for y in ["2023", "2024"]}},
            [AREA_CAVEAT, "Business days exclude weekends, County holidays and closure days (e.g., snow days).",
             "Days open measures time until the County marked the request closed, not whether the issue was resolved "
             "to the resident's satisfaction."]))

    # P27 - SLA window, focus categories, both years combined
    sla = read("explore_sla_by_category.csv")
    P.append(packet(f"P{len(P)+1:02d}_sla_window", "sla", "explore_sla_by_category.csv",
        "MC311 service requests in the 8 focus categories, opened 2023-2024 (both years combined).",
        "Percentage of requests in each category by within_sla_window value (Yes / No).",
        {"unit": "percent of the category's requests", "period": "2023-2024 combined (not split by year)",
         "pct_within_sla": {c: float(sla.loc[c, "Yes"]) for c in FOCUS},
         "pct_outside_sla": {c: float(sla.loc[c, "No"]) for c in FOCUS},
         "requests_2023_2024": {c: int(g.loc[c, "total"]) for c in FOCUS}},
        [AREA_CAVEAT, "within_sla_window records whether the County met its own service-level target, "
         "as measured by CountyStat; it is not a measure of resident satisfaction."]))

    # P28+ - council districts, eligible categories only
    dist = read("explore_district_counts.csv")
    for cat in dist.index:
        counts = {d: int(v) for d, v in dist.loc[cat].items()}
        with_d, total = sum(counts.values()), int(g.loc[cat, "total"])
        coverage = with_d / total * 100
        if coverage < DISTRICT_ELIGIBLE_MIN_PCT:
            continue
        P.append(packet(f"P{len(P)+1:02d}_district_{slug(cat)}", "district", "explore_district_counts.csv",
            f"MC311 service requests assigned to {cat}, opened 2023-2024 (both years combined).",
            "Count of requests by Montgomery County Council district, for requests with a recorded district.",
            {"unit": "service requests", "category": cat, "period": "2023-2024 combined (not split by year)",
             "requests_total": total, "requests_with_district": with_d,
             "district_coverage_pct": round(coverage, 1),
             "requests_by_district": counts},
            [AREA_CAVEAT, f"Council district is recorded only where a location exists; {100 - coverage:.1f}% of "
             f"{cat} requests have no district and are excluded from the district counts.",
             "District counts reflect where requests were reported, not district population or residents' views."]))
    return P


if __name__ == "__main__":
    packets = build()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(packets, indent=2))
    print(f"{len(packets)} evidence packets -> {OUT.relative_to(ROOT)}")
