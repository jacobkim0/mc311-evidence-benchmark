"""
baseline.py - Transparent, deterministic (non-LLM) verifier.

Reads ONLY the claim text and its evidence packet - never expected_label, error_type,
transformation, check or reference fields - and applies five fixed rules in order:

  R1 lexicon     opinion / cause / satisfaction words          -> insufficient_evidence
  R2 ranking     ordinal ("second-largest"), leader ("most", "busiest", "highest"),
                 bottom ("fewest", "lowest") or top-set ("largest ... A, B and C",
                 "mainly", "peaked", "concentrated") checked against the packet mapping
                 that contains the named entities                -> contradicted if wrong
  R3 direction   "rose/increased" vs "fell/decreased" against the 2023->2024 change
  R4 numbers     every number in the claim must equal a packet value, a share
                 (value / denominator x 100) or a year-over-year % change
  R5 default     nothing checkable found                         -> insufficient_evidence
                 everything checkable passed                     -> supported

Development: rules were debugged on the DEV split only (fixes: digits inside words such as
"MC311", "same business day" read as 0, percentage fields stored in the packet). Test items
were not inspected when writing or fixing rules.

Known blind spots (by design; documented in the report): a correct number attached to
the wrong year or slot still "matches" (temporal swaps), comparisons ("outnumbered",
"ahead of") are not parsed, period words ("in 2024") are not bound to values, the base
named in "of all X requests" is not bound to a denominator, and a claim with both a
leader and a bottom word ("most ... fewest") is checked only against the bottom word.
The last one was noticed on a TEST item after scoring and deliberately left unfixed.

Usage (from the project root):  python src/baseline.py [--split dev|test|all]
Writes results/baseline/predictions.jsonl
"""

import argparse
import itertools
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BENCH = ROOT / "data" / "benchmark"
OUT = ROOT / "results" / "baseline" / "predictions.jsonl"

LEXICON = re.compile(r"\b(residents?'?|because|satisf\w*|care\w*|concerns?|opinions?|prefer\w*|understaffed|happy|unhappy)\b", re.I)
ORDINALS = {"second": 2, "third": 3, "fourth": 4, "fifth": 5}
LEADER = re.compile(r"\b(most|largest|busiest|highest|most common)\b", re.I)
BOTTOM = re.compile(r"\b(fewest|lowest|least)\b", re.I)
TOPSET = re.compile(r"\b(largest|mainly|main|peaked|concentrated)\b", re.I)
UP = re.compile(r"\b(rose|increased|grew|up)\b", re.I)
DOWN = re.compile(r"\b(fell|decreased|declined|dropped|down)\b", re.I)
PCT_TOL = 0.05 + 1e-9


# ----------------------------------------------------------------------------- evidence helpers
def mappings(node, path=()):
    """All dicts of >=2 numeric values in the evidence, with their paths."""
    out = []
    if isinstance(node, dict):
        nums = {k: v for k, v in node.items() if isinstance(v, (int, float)) and not isinstance(v, bool)}
        if len(nums) >= 2 and len(nums) == len(node):
            out.append((path, nums))
        for k, v in node.items():
            out += mappings(v, path + (k,))
    return out


def leaves(node):
    if isinstance(node, dict):
        for v in node.values():
            yield from leaves(v)
    elif isinstance(node, (int, float)) and not isinstance(node, bool):
        yield float(node)


def candidate_numbers(ev):
    vals = set(leaves(ev))
    dens = set()
    for k, v in ev.items():
        if re.search(r"total|in_year|with_district|2023_2024", k) and isinstance(v, (int, float)):
            dens.add(float(v))
        if k in ("requests_by_year", "all_requests_by_year") and isinstance(v, dict):
            dens |= {float(x) for x in v.values()}
    for _, m in mappings(ev):
        dens.add(float(sum(m.values())))
    shares = {a / d * 100 for a in vals for d in dens if d and a <= d}
    changes = set()
    for _, m in mappings(ev):
        if set(m) >= {"2023", "2024"} and m["2023"]:
            changes.add((m["2024"] / m["2023"] - 1) * 100)
    pct_fields = set()
    for path, m in mappings(ev):
        if any("pct" in str(k) for k in path):
            pct_fields |= {float(v) for v in m.values()}
    pct_fields |= {float(v) for k, v in ev.items() if "pct" in k and isinstance(v, (int, float))}
    return vals, shares | pct_fields, {abs(c) for c in changes}


def entity_keys(claim, mapping):
    """Mapping keys named in the claim, in the order they appear."""
    found = []
    if all(str(k).isdigit() for k in mapping):
        for grp in re.findall(r"Districts? ((?:\d+)(?:(?:, | and |, and )\d+)*)", claim):
            found += re.findall(r"\d+", grp)
    else:
        for k in mapping:
            m = re.search(rf"(?<![\w-]){re.escape(str(k))}(?![\w-])", claim, re.I)
            if m:
                found.append((m.start(), str(k)))
        found = [k for _, k in sorted(found)]
    return [k for k in found if k in mapping]


def ranked(m):
    return sorted(m, key=lambda k: (-m[k], str(k)))


def claim_numbers(claim):
    text = re.sub(r"\bDistricts? \d+(?:(?:, | and |, and )\d+)*", " ", claim)
    text = re.sub(r"\b20(?:23|24)\b(?:-20(?:23|24))?", " ", text)
    out = []
    if re.search(r"\bsame business day\b", text, re.I):
        out.append((0.0, False))
    for m in re.finditer(r"(?<![A-Za-z\d.])(\d[\d,]*\.?\d*)\s*(%)?", text):
        raw = m.group(1).rstrip(".").replace(",", "")
        if raw:
            out.append((float(raw), bool(m.group(2))))
    return out


# ----------------------------------------------------------------------------- rules
def predict(claim, evidence):
    if LEXICON.search(claim):
        return "insufficient_evidence", "R1_lexicon"

    checked = False
    maps = mappings(evidence)
    nums_in_claim = {v for v, _ in claim_numbers(claim)}

    def pick(min_entities):
        best = None
        for path, m in maps:
            keys = entity_keys(claim, m)
            if len(keys) >= min_entities:
                score = (len(keys), len(nums_in_claim & {float(v) for v in m.values()}))
                if best is None or score > best[0]:
                    best = (score, path, m, keys)
        return best

    # R2 ranking
    ordm = re.search(r"\b(second|third|fourth|fifth)-largest\b", claim, re.I)
    hit = pick(1)
    if hit:
        _, path, m, keys = hit
        order = ranked(m)
        if ordm:
            checked = True
            if order.index(keys[0]) + 1 != ORDINALS[ordm.group(1).lower()]:
                return "contradicted", "R2_ordinal"
        elif len(keys) >= 2 and TOPSET.search(claim) and not BOTTOM.search(claim):
            checked = True
            if sorted(keys) != sorted(order[:len(keys)]):
                return "contradicted", "R2_topset"
        elif BOTTOM.search(claim):
            checked = True
            if keys[0] != order[-1]:
                return "contradicted", "R2_bottom"
        elif LEADER.search(claim):
            checked = True
            if keys[0] != order[0]:
                return "contradicted", "R2_leader"

    # R3 direction of change
    yr = evidence.get("requests_by_year")
    if isinstance(yr, dict) and {"2023", "2024"} <= set(yr) and (UP.search(claim) or DOWN.search(claim)):
        checked = True
        went_up = yr["2024"] > yr["2023"]
        if (UP.search(claim) and not went_up) or (DOWN.search(claim) and went_up):
            return "contradicted", "R3_direction"

    # R4 numbers
    vals, shares, changes = candidate_numbers(evidence)
    for v, is_pct in claim_numbers(claim):
        checked = True
        if is_pct:
            if not any(abs(v - c) <= PCT_TOL for c in shares | changes):
                return "contradicted", "R4_percent"
        elif v not in vals:
            return "contradicted", "R4_number"

    # R5 default
    return ("supported", "R5_all_checks_passed") if checked else ("insufficient_evidence", "R5_nothing_checkable")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=["dev", "test", "all"], default="all")
    args = ap.parse_args()
    packets = {p["packet_id"]: p for p in json.loads((BENCH / "evidence_packets.json").read_text())}
    items = json.loads((BENCH / "evaluation_items.json").read_text())
    if args.split != "all":
        items = [i for i in items if i["split"] == args.split]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w") as f:
        for it in items:
            label, rule = predict(it["candidate_claim"], packets[it["packet_id"]]["evidence"])
            f.write(json.dumps({"case_id": it["case_id"], "split": it["split"], "prediction": label,
                                "rule": rule, "system": "baseline_rules_v1"}) + "\n")
    print(f"{len(items)} baseline predictions -> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
