"""
score.py - Metrics for any predictions file (baseline or LLM run).

Reports, for one split:
  * confusion matrix (+ figure)
  * per-class precision / recall / F1 with support counts, macro-F1, accuracy
  * uncertainty: Wilson 95% interval for accuracy and rates; packet-level bootstrap
    95% interval for macro-F1 (claims from one packet are not independent)
  * results by error type (detected = correct label)
  * false accusations (supported claim flagged as flawed) vs missed errors
    (flawed claim accepted as supported)
  * every miss, for the qualitative failure analysis
Invalid model outputs count as wrong.

Usage (from the project root):
  python src/score.py results/baseline/predictions.jsonl --split test --name baseline_test
  python src/score.py results/llm/<run_id>/predictions.jsonl --split test --name llm_test
Writes results/metrics/<name>.json, results/metrics/<name>.md, results/figures/confusion_<name>.png
"""

import argparse
import json
import math
import random
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BENCH = ROOT / "data" / "benchmark"
LABELS = ["supported", "contradicted", "insufficient_evidence"]
SHORT = {"supported": "supported", "contradicted": "contradicted", "insufficient_evidence": "insufficient",
         "invalid_output": "invalid"}
BOOT = 2000
SEED = 20261217


def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0, c - h), min(1, c + h))


def prf(gold, pred):
    out = {}
    for lab in LABELS:
        tp = sum(g == lab and p == lab for g, p in zip(gold, pred))
        fp = sum(g != lab and p == lab for g, p in zip(gold, pred))
        fn = sum(g == lab and p != lab for g, p in zip(gold, pred))
        P = tp / (tp + fp) if tp + fp else 0.0
        R = tp / (tp + fn) if tp + fn else 0.0
        F = 2 * P * R / (P + R) if P + R else 0.0
        out[lab] = {"precision": round(P, 3), "recall": round(R, 3), "f1": round(F, 3), "support": tp + fn}
    present = [l for l in LABELS if out[l]["support"] > 0]
    macro = sum(out[l]["f1"] for l in present) / len(present)
    return out, macro


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("predictions")
    ap.add_argument("--split", choices=["dev", "test", "all"], default="test")
    ap.add_argument("--name", required=True)
    args = ap.parse_args()

    items = {i["case_id"]: i for i in json.loads((BENCH / "evaluation_items.json").read_text())}
    preds = [json.loads(l) for l in Path(args.predictions).read_text().splitlines() if l.strip()]
    preds = [p for p in preds if args.split == "all" or items[p["case_id"]]["split"] == args.split]
    expected = [i for i in items.values() if args.split == "all" or i["split"] == args.split]
    missing = {i["case_id"] for i in expected} - {p["case_id"] for p in preds}
    if missing:
        raise SystemExit(f"{len(missing)} items of the {args.split} split have no prediction: {sorted(missing)[:5]}...")

    rows = [(items[p["case_id"]], p["prediction"]) for p in preds]
    gold = [it["expected_label"] for it, _ in rows]
    pred = [pr for _, pr in rows]
    n = len(rows)
    correct = sum(g == p for g, p in zip(gold, pred))
    per_class, macro = prf(gold, pred)

    # packet-level bootstrap for macro-F1
    rng = random.Random(SEED)
    by_packet = {}
    for (it, pr) in rows:
        by_packet.setdefault(it["packet_id"], []).append((it["expected_label"], pr))
    keys = sorted(by_packet)
    boots = []
    for _ in range(BOOT):
        sample = [r for k in (rng.choice(keys) for _ in keys) for r in by_packet[k]]
        boots.append(prf([g for g, _ in sample], [p for _, p in sample])[1])
    boots.sort()
    macro_ci = (boots[int(0.025 * BOOT)], boots[int(0.975 * BOOT) - 1])

    cm = {g: {p: 0 for p in LABELS + ["invalid_output"]} for g in LABELS}
    for g, p in zip(gold, pred):
        cm[g][p if p in cm[g] else "invalid_output"] += 1

    by_type = {}
    for it, pr in rows:
        et = it["error_type"] or "none (supported)"
        d = by_type.setdefault(et, {"n": 0, "correct": 0})
        d["n"] += 1
        d["correct"] += pr == it["expected_label"]
    for d in by_type.values():
        lo, hi = wilson(d["correct"], d["n"])
        d["rate"] = round(d["correct"] / d["n"], 3)
        d["wilson_95"] = [round(lo, 3), round(hi, 3)]

    sup = [(it, pr) for it, pr in rows if it["expected_label"] == "supported"]
    flawed = [(it, pr) for it, pr in rows if it["expected_label"] != "supported"]
    false_acc = sum(pr != "supported" for _, pr in sup)
    missed = sum(pr == "supported" for _, pr in flawed)

    acc_ci = wilson(correct, n)
    metrics = {
        "name": args.name, "split": args.split, "predictions_file": str(Path(args.predictions)),
        "n_items": n, "n_packets": len(keys), "accuracy": round(correct / n, 3),
        "accuracy_wilson_95": [round(acc_ci[0], 3), round(acc_ci[1], 3)],
        "macro_f1": round(macro, 3), "macro_f1_bootstrap_95": [round(macro_ci[0], 3), round(macro_ci[1], 3)],
        "per_class": per_class, "confusion_matrix": cm,
        "invalid_outputs": sum(p == "invalid_output" for p in pred),
        "false_accusations": {"count": false_acc, "of_supported": len(sup),
                              "rate": round(false_acc / len(sup), 3) if sup else None},
        "missed_errors": {"count": missed, "of_flawed": len(flawed),
                          "rate": round(missed / len(flawed), 3) if flawed else None},
        "by_error_type": by_type,
        "misses": [{"case_id": it["case_id"], "error_type": it["error_type"], "gold": it["expected_label"],
                    "predicted": pr, "claim": it["candidate_claim"]} for it, pr in rows if pr != it["expected_label"]],
    }

    mdir = ROOT / "results" / "metrics"
    mdir.mkdir(parents=True, exist_ok=True)
    (mdir / f"{args.name}.json").write_text(json.dumps(metrics, indent=2))

    # markdown summary
    L = [f"# Results: {args.name} ({args.split} split)", "",
         f"**{n} items from {len(keys)} packets.** Accuracy **{correct}/{n} = {correct / n:.1%}** "
         f"(95% CI {acc_ci[0]:.0%}–{acc_ci[1]:.0%}). Macro-F1 **{macro:.3f}** "
         f"(packet bootstrap 95% CI {macro_ci[0]:.2f}–{macro_ci[1]:.2f}).", "",
         "| Class | Precision | Recall | F1 | Support |", "|---|---|---|---|---|"]
    L += [f"| {l} | {v['precision']:.2f} | {v['recall']:.2f} | {v['f1']:.2f} | {v['support']} |" for l, v in per_class.items()]
    L += ["", "**Confusion matrix** (rows = gold, columns = predicted)", "",
          "| gold \\ predicted | " + " | ".join(SHORT[c] for c in LABELS + ["invalid_output"]) + " |",
          "|---|" + "---|" * 4]
    L += [f"| {SHORT[g]} | " + " | ".join(str(cm[g][c]) for c in LABELS + ["invalid_output"]) + " |" for g in LABELS]
    L += ["", f"- **False accusations** (supported claim flagged): {false_acc} of {len(sup)}",
          f"- **Missed errors** (flawed claim accepted): {missed} of {len(flawed)}",
          f"- **Invalid outputs:** {metrics['invalid_outputs']}", "",
          "| Error type | Correct | n | Rate | Wilson 95% |", "|---|---|---|---|---|"]
    L += [f"| {et} | {d['correct']} | {d['n']} | {d['rate']:.0%} | {d['wilson_95'][0]:.0%}–{d['wilson_95'][1]:.0%} |"
          for et, d in sorted(by_type.items())]
    L += ["", "## Misses", ""] + [f"- `{m['case_id']}` ({m['error_type'] or 'supported'}): gold **{m['gold']}**, "
                                  f"predicted **{m['predicted']}**. {m['claim']}" for m in metrics["misses"]]
    L += ["", f"_With n = {n}, a single item moves accuracy by {100 / n:.1f} points; treat small differences as noise._"]
    (mdir / f"{args.name}.md").write_text("\n".join(L))

    # confusion matrix figure
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap
    cmap = LinearSegmentedColormap.from_list("blue", ["#f4f8fd", "#84b9f3", "#1757ac"])
    M = [[cm[g][p] for p in LABELS] for g in LABELS]
    fig, ax = plt.subplots(figsize=(5.2, 4.2))
    ax.imshow(M, cmap=cmap, vmin=0, vmax=max(max(r) for r in M) or 1)
    for i in range(3):
        for j in range(3):
            v = M[i][j]
            ax.text(j, i, str(v), ha="center", va="center", fontsize=13,
                    color="white" if v > 0.55 * (max(max(r) for r in M) or 1) else "#191919")
    ticks = [SHORT[l] for l in LABELS]
    ax.set_xticks(range(3), ticks)
    ax.set_yticks(range(3), ticks)
    ax.set_xlabel("Predicted", color="#666666")
    ax.set_ylabel("Gold label", color="#666666")
    ax.set_title(f"{args.name}: {correct}/{n} correct, macro-F1 {macro:.2f}", loc="left", fontsize=11, fontweight="bold")
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(length=0, colors="#666666")
    fdir = ROOT / "results" / "figures"
    fdir.mkdir(parents=True, exist_ok=True)
    fig.savefig(fdir / f"confusion_{args.name}.png", dpi=200, bbox_inches="tight", facecolor="white")
    print("\n".join(L[:3]))
    print(f"-> results/metrics/{args.name}.json, .md; results/figures/confusion_{args.name}.png")


if __name__ == "__main__":
    main()
