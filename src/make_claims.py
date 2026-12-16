"""
make_claims.py - Generate candidate claims, labels and the frozen dev/test split.

For each evidence packet: at least one SUPPORTED claim, plus controlled FLAWED
claims made by documented transformations (docs/annotation_guide.md):

  contradiction              count changed, direction flipped, rank or leader wrong
  temporal_mismatch          value from the wrong year, or a year the evidence doesn't split out
  denominator_mismatch       right numerator, wrong base (e.g., two-year total, all vs recorded-district)
  unsupported_generalization opinions, causes or satisfaction the data cannot show
  omission                   a summary that leaves out a larger item it should have included

All claim numbers (correct and flawed) are computed from the packet, never typed.
Each item stores the INTENDED label; validate.py recomputes it independently from the
machine-readable `check` and fails if the two disagree.

Usage (from the project root):  python src/make_claims.py
"""

import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BENCH = ROOT / "data" / "benchmark"
SEED = 20261216
TEST_SHARE = 0.4
MAX_SEED_TRIES = 1000


def n(x):
    return f"{int(round(x)):,}"


def pct(x):
    return f"{x:.1f}%"


def share(a, b):
    return a / b * 100


def days(x):
    x = int(x) if float(x).is_integer() else x
    return f"{x} business day" + ("" if x == 1 else "s")


def ordinal(k):
    return {1: "largest", 2: "second-largest", 3: "third-largest", 4: "fourth-largest", 5: "fifth-largest"}.get(k, f"No. {k}")


def top(mapping, k=1):
    return sorted(mapping, key=lambda key: (-mapping[key], key))[:k]


def bottom(mapping):
    return sorted(mapping, key=lambda key: (mapping[key], key))[0]


def join(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


ITEMS = []


def add(pkt, text, label, check, ref_value, explanation, error_type=None, transformation="none", item_type="claim"):
    ITEMS.append({
        "packet_id": pkt["packet_id"], "track": "A", "item_type": item_type,
        "candidate_claim": text, "expected_label": label, "error_type": error_type,
        "transformation": transformation, "check": check, "reference_value": ref_value,
        "reference_explanation": explanation, "synthetic_claim": True, "real_data": True,
    })


def NC(reason):
    return {"type": "not_calculable", "reason": reason}


# ----------------------------------------------------------------------------- families
def totals(p):
    e = p["evidence"]; T = e["requests_by_year"]
    add(p, f"MC311 handled {n(T['2024'])} service requests opened in 2024, slightly more than the {n(T['2023'])} opened in 2023.",
        "supported",
        {"type": "all", "checks": [
            {"type": "value", "path": ["requests_by_year", "2024"], "claimed": T["2024"]},
            {"type": "value", "path": ["requests_by_year", "2023"], "claimed": T["2023"]},
            {"type": "compare", "left_path": ["requests_by_year", "2024"], "right_path": ["requests_by_year", "2023"], "claimed": "greater"}]},
        T, f"2024: {n(T['2024'])}; 2023: {n(T['2023'])}; 2024 is higher.")
    wrong = T["2024"] + 18000
    add(p, f"MC311 handled {n(wrong)} service requests opened in 2024.", "contradicted",
        {"type": "value", "path": ["requests_by_year", "2024"], "claimed": wrong},
        T["2024"], f"The evidence shows {n(T['2024'])} requests in 2024, not {n(wrong)}.",
        "contradiction", "count_changed")


def category_groups(p, all_two_year):
    e = p["evidence"]; y = str(e["year"]); c = e["requests_by_group"]["Solid Waste"]; T = e["requests_in_year"]
    s = share(c, T)
    add(p, f"Requests assigned to Solid Waste made up {pct(s)} of all requests opened in {y}.", "supported",
        {"type": "share", "num_path": ["requests_by_group", "Solid Waste"], "den_path": ["requests_in_year"], "claimed_pct": round(s, 1)},
        round(s, 2), f"{n(c)} / {n(T)} = {s:.2f}%.")
    if y == "2024":
        wrong = share(c, all_two_year)
        add(p, f"Solid Waste accounted for {pct(wrong)} of all requests opened in 2024.", "contradicted",
            {"type": "share", "num_path": ["requests_by_group", "Solid Waste"], "den_path": ["requests_in_year"], "claimed_pct": round(wrong, 1)},
            round(s, 2), f"{pct(wrong)} divides 2024 Solid Waste requests by the 2023-2024 total ({n(all_two_year)}). "
            f"Of 2024 requests it is {n(c)} / {n(T)} = {s:.2f}%.",
            "denominator_mismatch", "two_year_denominator")


def category_change(p):
    e = p["evidence"]; cat = e["category"]; a, b = e["requests_by_year"]["2023"], e["requests_by_year"]["2024"]
    ch = (b / a - 1) * 100
    word = "rose" if ch >= 0 else "fell"
    path = {"from_path": ["requests_by_year", "2023"], "to_path": ["requests_by_year", "2024"]}
    add(p, f"Requests assigned to {cat} {word} {abs(ch):.1f}% from 2023 ({n(a)}) to 2024 ({n(b)}).", "supported",
        {"type": "all", "checks": [
            {"type": "change_pct", **path, "claimed_pct": round(ch, 1)},
            {"type": "value", "path": ["requests_by_year", "2023"], "claimed": a},
            {"type": "value", "path": ["requests_by_year", "2024"], "claimed": b}]},
        round(ch, 2), f"({n(b)} / {n(a)} - 1) x 100 = {ch:+.2f}%.")
    if cat in ("Highway Services", "Landlord Tenant Affairs"):
        flip = "fell" if ch >= 0 else "rose"
        add(p, f"Requests assigned to {cat} {flip} {abs(ch):.1f}% from 2023 to 2024.", "contradicted",
            {"type": "change_pct", **path, "claimed_pct": round(-ch, 1)},
            round(ch, 2), f"Requests {word} from {n(a)} to {n(b)} ({ch:+.1f}%); the claim reverses the direction.",
            "contradiction", "direction_flipped")
    if cat == "Solid Waste":
        add(p, f"Solid Waste received {n(a)} requests in 2024.", "contradicted",
            {"type": "value", "path": ["requests_by_year", "2024"], "claimed": a},
            b, f"{n(a)} is the 2023 count; 2024 was {n(b)}.", "temporal_mismatch", "year_swapped")
        add(p, "Trash and recycling are Montgomery County residents' top concern, since Solid Waste is the "
               "largest category of MC311 requests.", "insufficient_evidence",
            NC("Request counts do not measure residents' concerns or priorities."), None,
            "The packet counts requests assigned to Solid Waste; it contains no information about residents' "
            "concerns, and requests are not residents.", "unsupported_generalization", "volume_as_opinion")
    if cat == "Animal Services":
        add(p, f"Animal Services requests rose {ch:.1f}% in 2024 because more pets were abandoned that year.",
            "insufficient_evidence", NC("The packet contains no information on causes or on pet abandonment."), None,
            f"The {ch:+.1f}% rise is supported, but the stated cause is not in the evidence.",
            "unsupported_generalization", "causal_claim_added")


def top_areas(p):
    e = p["evidence"]; y = str(e["year"]); m = e["requests_by_area"]
    path = ["requests_by_area"]
    if y == "2023":
        a, b = "Residential Construction", "CSC"
        r = 1 + sum(v > m[a] for v in m.values())
        add(p, f"In 2023, {a} was the {ordinal(r)} request area, ahead of {b}.", "supported",
            {"type": "all", "checks": [
                {"type": "rank", "mapping_path": path, "entity": a, "claimed_rank": r},
                {"type": "compare", "left_path": path + [a], "right_path": path + [b], "claimed": "greater"}]},
            r, f"{a}: {n(m[a])} (rank {r}); {b}: {n(m[b])}.")
    else:
        a = top(m, 2)[1]
        add(p, f"{a} was the second-largest request area in 2024, with {n(m[a])} requests.", "supported",
            {"type": "all", "checks": [
                {"type": "rank", "mapping_path": path, "entity": a, "claimed_rank": 2},
                {"type": "value", "path": path + [a], "claimed": m[a]}]},
            2, f"Ranked by 2024 count, {a} ({n(m[a])}) is second after {top(m)[0]}.")
        add(p, f"{a} was the third-largest request area in 2024.", "contradicted",
            {"type": "rank", "mapping_path": path, "entity": a, "claimed_rank": 3},
            2, f"{a} ranks second in 2024, not third.", "contradiction", "rank_changed")
        t3 = top(m, 3)
        listed = [t3[0], "Transit", "Tree Maintenance"]
        add(p, f"The three largest request areas in 2024 were {join(listed)}.", "contradicted",
            {"type": "top_k", "mapping_path": path, "k": 3, "listed": listed},
            sorted(t3), f"The top three were {join(t3)}; the summary leaves out {t3[1]} ({n(m[t3[1]])}), "
            f"which is larger than Tree Maintenance ({n(m['Tree Maintenance'])}).",
            "omission", "major_item_omitted", item_type="summary")


def monthly(p):
    e = p["evidence"]; y = str(e["year"]); m = e["requests_by_month"]; T = e["requests_in_year"]
    path = ["requests_by_month"]
    hi, lo = top(m)[0], bottom(m)
    if y == "2023":
        add(p, f"In 2023, {hi} had the most requests opened ({n(m[hi])}) and {lo} the fewest ({n(m[lo])}).", "supported",
            {"type": "all", "checks": [
                {"type": "argmax", "mapping_path": path, "claimed": hi},
                {"type": "argmin", "mapping_path": path, "claimed": lo},
                {"type": "value", "path": path + [hi], "claimed": m[hi]},
                {"type": "value", "path": path + [lo], "claimed": m[lo]}]},
            {"max": hi, "min": lo}, f"Highest: {hi} ({n(m[hi])}); lowest: {lo} ({n(m[lo])}).")
    else:
        add(p, f"{hi} was the busiest month of 2024, with {n(m[hi])} requests opened.", "supported",
            {"type": "all", "checks": [
                {"type": "argmax", "mapping_path": path, "claimed": hi},
                {"type": "value", "path": path + [hi], "claimed": m[hi]}]},
            hi, f"{hi} had {n(m[hi])}, the highest monthly count in 2024.")


def monthly_2024_flawed(p, all_two_year):
    e = p["evidence"]; m = e["requests_by_month"]; T = e["requests_in_year"]; path = ["requests_by_month"]
    hi = top(m)[0]
    wrong = share(m[hi], all_two_year); right = share(m[hi], T)
    add(p, f"Requests opened in {hi} 2024 made up {pct(wrong)} of all requests opened in 2024.", "contradicted",
        {"type": "share", "num_path": path + [hi], "den_path": ["requests_in_year"], "claimed_pct": round(wrong, 1)},
        round(right, 2), f"{pct(wrong)} divides by the 2023-2024 total ({n(all_two_year)}). "
        f"Of 2024 requests it is {n(m[hi])} / {n(T)} = {right:.2f}%.", "denominator_mismatch", "two_year_denominator")
    t2 = top(m, 2)
    listed = ["January", "April"]
    add(p, f"Monthly request volume in 2024 peaked in {join(listed)}.", "contradicted",
        {"type": "top_k", "mapping_path": path, "k": 2, "listed": listed},
        sorted(t2), f"The two highest months were {join(t2)} ({n(m[t2[0]])} and {n(m[t2[1]])}); the summary leaves out "
        f"{t2[0]}, the busiest month.", "omission", "major_item_omitted", item_type="summary")


def intake(p, other_year_share):
    e = p["evidence"]; y = str(e["year"]); m = e["requests_by_channel"]; T = e["requests_in_year"]
    path = ["requests_by_channel"]
    lead = top(m)[0]; s = share(m[lead], T)
    if y == "2023":
        add(p, f"{lead} was the most common intake channel in 2023, accounting for {pct(s)} of requests.", "supported",
            {"type": "all", "checks": [
                {"type": "argmax", "mapping_path": path, "claimed": lead},
                {"type": "share", "num_path": path + [lead], "den_path": ["requests_in_year"], "claimed_pct": round(s, 1)}]},
            {"leader": lead, "pct": round(s, 2)}, f"{lead}: {n(m[lead])} / {n(T)} = {s:.2f}%.")
        second = top(m, 2)[1]
        add(p, f"{second} was the most common intake channel in 2023.", "contradicted",
            {"type": "argmax", "mapping_path": path, "claimed": second},
            lead, f"{lead} ({n(m[lead])}) far exceeds {second} ({n(m[second])}).", "contradiction", "leader_changed")
    else:
        w = share(m["Web"], T)
        add(p, f"In 2024, {pct(w)} of requests came in through the web.", "supported",
            {"type": "share", "num_path": path + ["Web"], "den_path": ["requests_in_year"], "claimed_pct": round(w, 1)},
            round(w, 2), f"{n(m['Web'])} / {n(T)} = {w:.2f}%.")
        add(p, f"{lead} accounted for {pct(other_year_share)} of requests in 2024.", "contradicted",
            {"type": "share", "num_path": path + [lead], "den_path": ["requests_in_year"], "claimed_pct": round(other_year_share, 1)},
            round(s, 2), f"{pct(other_year_share)} is the 2023 share; in 2024 {lead} was {n(m[lead])} / {n(T)} = {s:.2f}%.",
            "temporal_mismatch", "year_swapped")
        t2 = top(m, 2); listed = ["Web", "Email"]
        add(p, f"In 2024, requests reached MC311 mainly through the web and by email.", "contradicted",
            {"type": "top_k", "mapping_path": path, "k": 2, "listed": listed},
            sorted(t2), f"The two largest channels were {join(t2)}; the summary leaves out {lead}, "
            f"which carried {s:.1f}% of requests.", "omission", "major_item_omitted", item_type="summary")
    return s


def request_type(p):
    e = p["evidence"]; r = e["requests_by_type"]; GI, SR = "General Information", "Service Request - Fulfillment"
    add(p, "General Information requests outnumbered Service Request - Fulfillment requests in both 2023 and 2024.", "supported",
        {"type": "all", "checks": [
            {"type": "compare", "left_path": ["requests_by_type", y, GI], "right_path": ["requests_by_type", y, SR], "claimed": "greater"}
            for y in ["2023", "2024"]]},
        {y: [r[y][GI], r[y][SR]] for y in ["2023", "2024"]},
        f"2023: {n(r['2023'][GI])} vs {n(r['2023'][SR])}; 2024: {n(r['2024'][GI])} vs {n(r['2024'][SR])}.")
    gi_two = r["2023"][GI] + r["2024"][GI]; t_two = sum(e["requests_by_year"].values())
    wrong = share(gi_two, t_two); right = share(r["2023"][GI], e["requests_by_year"]["2023"])
    add(p, f"General Information requests made up {pct(wrong)} of requests opened in 2023.", "contradicted",
        {"type": "share", "num_path": ["requests_by_type", "2023", GI], "den_path": ["requests_by_year", "2023"], "claimed_pct": round(wrong, 1)},
        round(right, 2), f"{pct(wrong)} is the 2023-2024 combined share. For 2023 alone: "
        f"{n(r['2023'][GI])} / {n(e['requests_by_year']['2023'])} = {right:.2f}%.", "temporal_mismatch", "period_pooled")


def days_open(p):
    e = p["evidence"]; cat = e["category"]; md = e["median_days_open"]
    path = ["median_days_open", "2024"]
    stated = ("was closed on the same business day it was opened" if md["2024"] == 0
              else f"was open for {days(md['2024'])}")
    add(p, f"The median closed {cat} request opened in 2024 {stated}.", "supported",
        {"type": "value", "path": path, "claimed": md["2024"]}, md["2024"],
        f"Median business days open, closed {cat} requests opened in 2024: {md['2024']:g}.")
    if cat == "Tree Maintenance":
        add(p, f"In 2024, the median closed Tree Maintenance request was open for {days(md['2023'])}.", "contradicted",
            {"type": "value", "path": path, "claimed": md["2023"]}, md["2024"],
            f"{md['2023']:g} is the 2023 median; the 2024 median was {md['2024']:g}.", "temporal_mismatch", "year_swapped")
        add(p, "Tree Maintenance requests stay open the longest because the County's tree crews are understaffed.",
            "insufficient_evidence", NC("The packet has no staffing data and no comparison across categories."), None,
            "The packet reports how long Tree Maintenance requests stayed open; it says nothing about staffing or causes.",
            "unsupported_generalization", "causal_claim_added")
    if cat == "Code Enforcement":
        wrong = md["2024"] + 3
        add(p, f"The median closed Code Enforcement request opened in 2024 was open for {days(wrong)}.", "contradicted",
            {"type": "value", "path": path, "claimed": wrong}, md["2024"],
            f"The 2024 median was {md['2024']:g}, not {wrong:g}.", "contradiction", "count_changed")


def sla(p):
    e = p["evidence"]; m = e["pct_within_sla"]; path = ["pct_within_sla"]
    lead = top(m)[0]
    add(p, f"Across 2023-2024, {pct(m[lead])} of {lead} requests were within the SLA window, the highest share "
           "among the eight focus categories.", "supported",
        {"type": "all", "checks": [
            {"type": "argmax", "mapping_path": path, "claimed": lead},
            {"type": "value", "path": path + [lead], "claimed": m[lead], "tol": 0.05}]},
        {"leader": lead, "pct": m[lead]}, f"{lead}: {m[lead]}%, the highest value in pct_within_sla.")
    add(p, "Traffic had the highest share of requests within the SLA window among the focus categories.", "contradicted",
        {"type": "argmax", "mapping_path": path, "claimed": "Traffic"}, lead,
        f"Traffic ({m['Traffic']}%) is the second lowest; {lead} ({m[lead]}%) is the highest.", "contradiction", "leader_changed")
    tree = m["Tree Maintenance"]
    add(p, f"In 2024, {pct(tree)} of Tree Maintenance requests were within the SLA window.", "insufficient_evidence",
        NC("The packet reports 2023-2024 combined; it does not give a 2024-only figure."), None,
        f"{tree}% is the 2023-2024 combined share; the evidence cannot confirm or refute a 2024-only figure.",
        "temporal_mismatch", "period_not_in_evidence")
    a = m["Animal Services"]
    add(p, f"More than {int(a)}% of residents who contacted Animal Services were satisfied with the outcome.",
        "insufficient_evidence", NC("within_sla_window measures the County's timeliness target, not satisfaction."), None,
        f"{a}% of Animal Services requests were within the SLA window; that is a timeliness measure, "
        "not resident satisfaction, and requests are not residents.", "unsupported_generalization", "metric_as_satisfaction")


def district(p):
    e = p["evidence"]; cat = e["category"]; m = e["requests_by_district"]; W = e["requests_with_district"]; T = e["requests_total"]
    path = ["requests_by_district"]
    lead, low = top(m)[0], bottom(m)
    s_rec, s_all = share(m[lead], W), share(m[lead], T)
    if cat == "Traffic":
        add(p, f"Among Traffic requests with a recorded council district, District {low} had the fewest ({n(m[low])}).", "supported",
            {"type": "all", "checks": [{"type": "argmin", "mapping_path": path, "claimed": low},
                                       {"type": "value", "path": path + [low], "claimed": m[low]}]},
            low, f"District {low}: {n(m[low])}, the lowest district count.")
        return
    add(p, f"Among {cat} requests with a recorded council district, District {lead} had the most "
           f"({n(m[lead])}, or {pct(s_rec)}).", "supported",
        {"type": "all", "checks": [
            {"type": "argmax", "mapping_path": path, "claimed": lead},
            {"type": "value", "path": path + [lead], "claimed": m[lead]},
            {"type": "share", "num_path": path + [lead], "den_path": ["requests_with_district"], "claimed_pct": round(s_rec, 1)}]},
        {"leader": lead, "pct_of_recorded": round(s_rec, 2)}, f"District {lead}: {n(m[lead])} / {n(W)} = {s_rec:.2f}%.")
    if cat in ("Solid Waste", "Code Enforcement"):
        add(p, f"District {lead} accounted for {pct(s_rec)} of all {cat} requests.", "contradicted",
            {"type": "share", "num_path": path + [lead], "den_path": ["requests_total"], "claimed_pct": round(s_rec, 1)},
            round(s_all, 2), f"{pct(s_rec)} uses only requests with a recorded district ({n(W)}) as the base. "
            f"Of all {cat} requests it is {n(m[lead])} / {n(T)} = {s_all:.2f}%.", "denominator_mismatch", "subset_as_total")
    if cat == "Solid Waste":
        t2 = top(m, 2); listed = sorted(top(m, 3)[1:3])
        add(p, f"Among Solid Waste requests with a recorded district, requests were concentrated in Districts {join(listed)}.",
            "contradicted", {"type": "top_k", "mapping_path": path, "k": 2, "listed": listed},
            sorted(t2), f"The two largest districts were {join(t2)}; the summary leaves out District {lead}, the largest "
            f"({n(m[lead])}).", "omission", "major_item_omitted", item_type="summary")
    if cat == "Tree Maintenance":
        add(p, f"District {low} had the most Tree Maintenance requests with a recorded district.", "contradicted",
            {"type": "argmax", "mapping_path": path, "claimed": low}, lead,
            f"District {low} had the fewest ({n(m[low])}); District {lead} had the most ({n(m[lead])}).",
            "contradiction", "leader_changed")
        add(p, f"Residents of District {lead} care more about tree maintenance than residents of other districts.",
            "insufficient_evidence", NC("Request counts by district do not measure residents' views, and districts differ in size."),
            None, f"District {lead} had the most Tree Maintenance requests, but request counts say nothing about how much "
            "residents care, and are not adjusted for district size or tree cover.", "unsupported_generalization", "volume_as_opinion")


# ----------------------------------------------------------------------------- build
def split_packets(packets, seed):
    """Stratified by family; singleton families stay in dev."""
    rng = random.Random(seed)
    fams = {}
    for p in packets:
        fams.setdefault(p["family"], []).append(p["packet_id"])
    test = []
    for fam in sorted(fams):
        ids = sorted(fams[fam])
        if len(ids) < 2:
            continue
        rng.shuffle(ids)
        test += ids[:max(1, round(TEST_SHARE * len(ids)))]
    return set(test)


def covers_everything(test):
    """Every label and every error type must appear in BOTH dev and test."""
    kinds = lambda its: {it["expected_label"] for it in its} | {it["error_type"] for it in its}
    dev_items = [it for it in ITEMS if it["packet_id"] not in test]
    test_items = [it for it in ITEMS if it["packet_id"] in test]
    wanted = kinds(ITEMS)
    return kinds(dev_items) == wanted and kinds(test_items) == wanted


def choose_split(packets):
    """First seed from SEED upward whose stratified split covers every label and error type
    in both dev and test. Decided before any prompt work or model output."""
    for seed in range(SEED, SEED + MAX_SEED_TRIES):
        test = split_packets(packets, seed)
        if covers_everything(test):
            return test, seed, seed - SEED + 1
    raise SystemExit("No seed satisfied the coverage rule; lower TEST_SHARE or add items.")


def main():
    packets = json.loads((BENCH / "evidence_packets.json").read_text())
    by = {p["packet_id"]: p for p in packets}
    fam = lambda f: [p for p in packets if p["family"] == f]
    two_year = by["P01_totals_by_year"]["evidence"]["requests_2023_2024"]

    for p in fam("totals"): totals(p)
    for p in fam("category_groups"): category_groups(p, two_year)
    for p in fam("category_change"): category_change(p)
    for p in fam("top_areas"): top_areas(p)
    for p in fam("monthly"):
        monthly(p)
        if p["evidence"]["year"] == 2024:
            monthly_2024_flawed(p, two_year)
    share_2023 = None
    for p in sorted(fam("intake_channel"), key=lambda p: p["evidence"]["year"]):
        s = intake(p, share_2023)
        share_2023 = s if p["evidence"]["year"] == 2023 else share_2023
    for p in fam("request_type"): request_type(p)
    for p in fam("days_open"): days_open(p)
    for p in fam("sla"): sla(p)
    for p in fam("district"): district(p)

    test, seed_used, tries = choose_split(packets)
    order = {p["packet_id"]: i for i, p in enumerate(packets)}
    ITEMS.sort(key=lambda it: order[it["packet_id"]])
    for i, it in enumerate(ITEMS, 1):
        it["case_id"] = f"MC311_{i:03d}"
        it["split"] = "test" if it["packet_id"] in test else "dev"
    items = [{k: it[k] for k in ["case_id", "track", "packet_id", "split", "item_type", "candidate_claim", "expected_label",
                                 "error_type", "transformation", "check", "reference_value", "reference_explanation",
                                 "synthetic_claim", "real_data"]} for it in ITEMS]

    (BENCH / "evaluation_items.json").write_text(json.dumps(items, indent=2))
    (BENCH / "split.json").write_text(json.dumps({
        "base_seed": SEED, "seed_used": seed_used, "seeds_tried": tries,
        "rule": f"stratified by packet family, {int(TEST_SHARE*100)}% of packets per family (min 1) to test, singleton "
        "families in dev; first seed from base_seed whose split puts every label and error type in both dev and test; "
        "fixed before any prompt refinement or model output",
        "test_packets": sorted(test), "dev_packets": sorted(set(by) - test)}, indent=2))
    print(f"{len(items)} evaluation items -> data/benchmark/evaluation_items.json")
    print(f"split: {len(test)} test packets, {len(by) - len(test)} dev packets (seed {seed_used}, try {tries}) "
          "-> data/benchmark/split.json")


if __name__ == "__main__":
    main()
