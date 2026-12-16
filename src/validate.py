"""
validate.py - Audit the benchmark before anyone (or any model) uses it.

Checks, and exits with an error if any fail:
  1. Both JSON files match data/benchmark/schema.json
  2. IDs are unique; every item points to an existing packet
  3. LABEL AUDIT: each item's expected_label is recomputed from its packet via its
     machine-readable check, and must agree with the label the author intended
  4. Every packet has at least one supported claim
  5. Split is at packet level: no packet has items in both dev and test
  6. Privacy: no excluded/identifying fields or record IDs anywhere in the benchmark
  7. Targets from the brief: 30-50 packets, 40-60 items, >=25% supported, every error type present

Usage (from the project root):  python src/validate.py
"""

import json
import re
import sys
from collections import Counter
from pathlib import Path

from jsonschema import Draft202012Validator

sys.path.insert(0, str(Path(__file__).resolve().parent))
from checks import label  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
BENCH = ROOT / "data" / "benchmark"
ERROR_TYPES = ["contradiction", "temporal_mismatch", "denominator_mismatch", "unsupported_generalization", "omission"]
FORBIDDEN = ["sr_num", "x_zipcode", "x_city", "x_cong_memb", "x_councilmbr", "x_electiondist", "x_mdstatedist",
             "x_congdist", "faq_ques_text", "last_upd", "latitude", "longitude", "address", "phone_number", "email_address"]

problems = []


def fail(msg):
    problems.append(msg)


def main():
    schema = json.loads((BENCH / "schema.json").read_text())
    packets = json.loads((BENCH / "evidence_packets.json").read_text())
    items = json.loads((BENCH / "evaluation_items.json").read_text())

    # 1. schema
    v = Draft202012Validator(schema)
    for name, doc in [("evidence_packets.json", packets), ("evaluation_items.json", items)]:
        for err in sorted(v.iter_errors(doc), key=lambda e: list(e.path)):
            fail(f"schema: {name} {list(err.path)}: {err.message[:160]}")

    # 2. ids
    pids = [p["packet_id"] for p in packets]
    cids = [i["case_id"] for i in items]
    for dup in [k for k, c in Counter(pids).items() if c > 1]:
        fail(f"duplicate packet_id {dup}")
    for dup in [k for k, c in Counter(cids).items() if c > 1]:
        fail(f"duplicate case_id {dup}")
    by = {p["packet_id"]: p for p in packets}
    for it in items:
        if it["packet_id"] not in by:
            fail(f"{it['case_id']}: unknown packet {it['packet_id']}")

    # 3. label audit (recompute from evidence)
    for it in items:
        p = by.get(it["packet_id"])
        if not p:
            continue
        try:
            computed = label(it["check"], p["evidence"])
        except (KeyError, ZeroDivisionError, TypeError) as e:
            fail(f"{it['case_id']}: check cannot be evaluated against its packet ({e!r})")
            continue
        if computed != it["expected_label"]:
            fail(f"{it['case_id']}: intended label '{it['expected_label']}' but evidence gives '{computed}'")

    # 4. at least one supported claim per packet
    supported = Counter(i["packet_id"] for i in items if i["expected_label"] == "supported")
    for pid in pids:
        if supported[pid] == 0:
            fail(f"{pid}: no supported claim")

    # 5. packet-level split
    splits = {}
    for it in items:
        splits.setdefault(it["packet_id"], set()).add(it["split"])
    for pid, s in splits.items():
        if len(s) > 1:
            fail(f"{pid}: items in both dev and test")

    # 6. privacy scan
    text = json.dumps(packets) + json.dumps(items)
    for field in FORBIDDEN:
        if re.search(rf"\b{re.escape(field)}\b", text):
            fail(f"privacy: forbidden field name '{field}' appears in the benchmark")
    if re.search(r"\b1[0-9]{9}\b", text):
        fail("privacy: a 10-digit number that looks like an SR ID appears in the benchmark")

    # 7. targets
    n_sup = sum(i["expected_label"] == "supported" for i in items)
    if not 30 <= len(packets) <= 50:
        fail(f"target: {len(packets)} packets (brief: 30-50)")
    if not 40 <= len(items) <= 60:
        fail(f"target: {len(items)} items (brief: 40-60)")
    if n_sup / len(items) < 0.25:
        fail(f"target: only {n_sup / len(items):.0%} supported (brief: >= 25%)")
    present = {i["error_type"] for i in items}
    for et in ERROR_TYPES:
        if et not in present:
            fail(f"target: no items of error type '{et}'")

    # report
    print(f"Packets: {len(packets)}   Items: {len(items)}   Supported: {n_sup} ({n_sup / len(items):.0%})")
    print("\nLabels:        ", dict(Counter(i["expected_label"] for i in items)))
    print("Error types:   ", dict(Counter(i["error_type"] or "none (supported)" for i in items)))
    test_items = [i for i in items if i["split"] == "test"]
    print(f"\nSplit: {sum(1 for s in splits.values() if 'test' in s)} test packets / {len(test_items)} test items; "
          f"{sum(1 for s in splits.values() if 'dev' in s)} dev packets / {len(items) - len(test_items)} dev items")
    print("Test error types:", dict(Counter(i["error_type"] or "none" for i in test_items)))

    if problems:
        print(f"\nFAILED: {len(problems)} problem(s)")
        for p in problems:
            print("  -", p)
        sys.exit(1)
    print("\nAll checks passed: schema, IDs, label audit, supported-per-packet, packet-level split, privacy, targets.")


if __name__ == "__main__":
    main()
