"""
audit_sample.py - Stratified label sample for supervisor review.

Picks 2 items per error type plus 3 supported items (seeded), and writes
docs/label_audit_sample.md with the evidence, claim, label and explanation,
plus a line for the reviewer's decision.

Usage (from the project root):  python src/audit_sample.py
"""

import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BENCH = ROOT / "data" / "benchmark"
OUT = ROOT / "docs" / "label_audit_sample.md"
SEED = 20261216
PER_TYPE = {"supported": 3, "contradiction": 2, "temporal_mismatch": 2, "denominator_mismatch": 2,
            "unsupported_generalization": 2, "omission": 2}


def main():
    packets = {p["packet_id"]: p for p in json.loads((BENCH / "evidence_packets.json").read_text())}
    items = json.loads((BENCH / "evaluation_items.json").read_text())
    rng = random.Random(SEED)
    chosen = []
    for kind, k in PER_TYPE.items():
        pool = [i for i in items if (i["error_type"] or "supported") == kind]
        chosen += rng.sample(pool, min(k, len(pool)))
    chosen.sort(key=lambda i: i["case_id"])

    lines = [
        "# Label Audit Sample",
        "",
        f"Stratified sample of {len(chosen)} of {len(items)} items (seed {SEED}): "
        + ", ".join(f"{k} {v}" for v, k in PER_TYPE.items()) + ".",
        "",
        "**Reviewer:** please mark each item **Agree** or **Disagree** and add a note for any disagreement. "
        "Labels follow `docs/annotation_guide.md`: decide from the evidence only.",
        "",
        "| Summary | Count |", "|---|---|",
        f"| Items reviewed | {len(chosen)} |", "| Agree | |", "| Disagree | |", "| Reviewer / date | |",
        "",
    ]
    for it in chosen:
        p = packets[it["packet_id"]]
        lines += [
            "---", "",
            f"## {it['case_id']} ({it['item_type']})", "",
            f"**Packet** `{p['packet_id']}`: {p['population']}", "",
            "```json", json.dumps(p["evidence"], indent=1), "```", "",
            f"**Claim:** {it['candidate_claim']}", "",
            f"**Label:** `{it['expected_label']}`   **Error type:** `{it['error_type'] or 'none'}`   "
            f"**Transformation:** `{it['transformation']}`", "",
            f"**Why:** {it['reference_explanation']}", "",
            "**Reviewer decision:** ☐ Agree  ☐ Disagree   Note: ________________", "",
        ]
    OUT.write_text("\n".join(lines))
    print(f"{len(chosen)} items -> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
