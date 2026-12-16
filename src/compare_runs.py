"""
compare_runs.py - Agreement between two prediction runs on the same items.

The model runs at the provider's default sampling (no temperature control in the
current SDK), so run the dev split twice and report how often the labels agree.

Usage:  python src/compare_runs.py results/llm/<run_a>/predictions.jsonl results/llm/<run_b>/predictions.jsonl
"""

import json
import sys
from pathlib import Path


def load(p):
    return {r["case_id"]: r["prediction"] for r in map(json.loads, Path(p).read_text().splitlines()) if r}


a, b = load(sys.argv[1]), load(sys.argv[2])
common = sorted(set(a) & set(b))
same = [c for c in common if a[c] == b[c]]
print(f"{len(same)}/{len(common)} items got the same label in both runs ({len(same) / len(common):.1%}).")
for c in common:
    if a[c] != b[c]:
        print(f"  {c}: {a[c]} vs {b[c]}")
