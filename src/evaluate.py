"""
evaluate.py - Frozen-prompt LLM evaluation with full logging.

The model sees ONLY the evidence packet (population, aggregation, evidence, caveats)
and the candidate claim - never the label, error type, check or explanation.

Guardrails:
  * Real API calls require LLM_APPROVED=yes in .env (supervisor approval of the
    data-handling plan) and ANTHROPIC_API_KEY. Only aggregated packets are sent.
  * The TEST split runs only with a frozen prompt: `--freeze` records the prompt's
    SHA-256, model and parameters in prompts/frozen.json; a test run refuses to start
    if any of them differ.

Usage (from the project root):
  python src/evaluate.py --split dev --dry-run        # print the first prompt, no calls
  python src/evaluate.py --split dev --mock           # full pipeline with a fake model
  python src/evaluate.py --split dev                  # real calls on dev (prompt work)
  python src/evaluate.py --freeze                     # lock prompt + model + params
  python src/evaluate.py --split test                 # one scored run on test

Outputs: results/llm/<run_id>/{predictions.jsonl, raw_outputs.jsonl, config.json}
"""

import argparse
import hashlib
import json
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BENCH = ROOT / "data" / "benchmark"
PROMPT = ROOT / "prompts" / "review_prompt_v1.txt"
FROZEN = ROOT / "prompts" / "frozen.json"
RESULTS = ROOT / "results" / "llm"

MODEL = "claude-sonnet-5-5"
# The current Anthropic Python SDK (2.x) does not accept a temperature argument, so the model
# runs with the provider's default sampling. Determinism is checked empirically instead:
# run dev twice and compare (see README / report).
PARAMS = {"max_tokens": 400}
LABELS = {"supported", "contradicted", "insufficient_evidence"}
HIDDEN = ["expected_label", "error_type", "transformation", "check", "reference_value", "reference_explanation"]


def load_env():
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text().splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


def load_prompt():
    text = PROMPT.read_text()
    system = text.split("=== SYSTEM ===", 1)[1].split("=== USER ===", 1)[0].strip()
    user = text.split("=== USER ===", 1)[1].strip()
    return system, user, hashlib.sha256(text.encode()).hexdigest()


def render(user_tmpl, packet, item):
    msg = (user_tmpl
           .replace("{population}", packet["population"])
           .replace("{aggregation}", packet["aggregation"])
           .replace("{evidence}", json.dumps(packet["evidence"], indent=1))
           .replace("{caveats}", "\n".join(f"- {c}" for c in packet["caveats"]))
           .replace("{claim}", item["candidate_claim"]))
    leak = item["reference_explanation"] in msg or any(f'"{h}"' in msg for h in HIDDEN)
    assert not leak, f"{item['case_id']}: hidden field would leak into the prompt"
    return msg


def parse(text):
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        return None, "no JSON object in output"
    try:
        obj = json.loads(m.group(0))
    except json.JSONDecodeError as e:
        return None, f"invalid JSON: {e}"
    if obj.get("label") not in LABELS:
        return None, f"label not in allowed set: {obj.get('label')!r}"
    return obj, None


# ----------------------------------------------------------------------------- model callers
def make_mock():
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from baseline import predict

    def call(system, user, item, packet):
        label, rule = predict(item["candidate_claim"], packet["evidence"])
        out = json.dumps({"label": label, "cited_fields": [], "reasoning": f"mock model ({rule})"})
        return out, {"input_tokens": 0, "output_tokens": 0}, {}
    return call, "mock-baseline", "n/a"


def make_anthropic(model):
    import anthropic
    client = anthropic.Anthropic()

    def call(system, user, item, packet):
        kwargs = dict(model=model, system=system, max_tokens=PARAMS["max_tokens"],
                      messages=[{"role": "user", "content": user}])
        notes = {}
        for attempt in range(3):
            try:
                resp = client.messages.create(**kwargs)
                text = "".join(getattr(b, "text", "") for b in resp.content)
                usage = {"input_tokens": resp.usage.input_tokens, "output_tokens": resp.usage.output_tokens}
                notes["model_reported"] = resp.model
                return text, usage, notes
            except (anthropic.RateLimitError, anthropic.APIConnectionError, anthropic.InternalServerError):
                time.sleep(2 ** (attempt + 1))
        raise RuntimeError("API failed after 3 attempts")
    return call, model, anthropic.__version__


# ----------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=["dev", "test"], default="dev")
    ap.add_argument("--model", default=MODEL)
    ap.add_argument("--mock", action="store_true", help="fake model (the rule baseline); no API calls")
    ap.add_argument("--dry-run", action="store_true", help="print the first prompt and exit")
    ap.add_argument("--limit", type=int, help="only the first N items (dev only)")
    ap.add_argument("--freeze", action="store_true", help="lock prompt hash, model and params")
    args = ap.parse_args()

    load_env()
    system, user_tmpl, sha = load_prompt()

    if args.freeze:
        FROZEN.write_text(json.dumps({"prompt_file": str(PROMPT.relative_to(ROOT)), "prompt_sha256": sha,
                                      "model": args.model, "params": PARAMS,
                                      "frozen_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}, indent=2))
        print(f"Frozen: {PROMPT.name} sha256={sha[:12]}..., model={args.model}, params={PARAMS} -> {FROZEN.relative_to(ROOT)}")
        return

    if args.split == "test":
        if args.limit:
            sys.exit("--limit is not allowed on test: the test set is scored in full, once.")
        if not FROZEN.exists():
            sys.exit("Refusing to run on test: no prompts/frozen.json. Finish prompt work on dev, then --freeze.")
        fz = json.loads(FROZEN.read_text())
        if (fz["prompt_sha256"], fz["model"], fz["params"]) != (sha, args.model, PARAMS) and not args.mock:
            sys.exit("Refusing to run on test: prompt, model or params differ from prompts/frozen.json.")

    packets = {p["packet_id"]: p for p in json.loads((BENCH / "evidence_packets.json").read_text())}
    items = [i for i in json.loads((BENCH / "evaluation_items.json").read_text()) if i["split"] == args.split]
    if args.limit:
        items = items[: args.limit]

    if args.dry_run:
        it = items[0]
        print("=== SYSTEM ===\n" + system + "\n\n=== USER ===\n" + render(user_tmpl, packets[it["packet_id"]], it))
        return

    if args.mock:
        call, model_id, sdk = make_mock()
    else:
        if os.environ.get("LLM_APPROVED", "").lower() != "yes":
            sys.exit("Refusing to call an external LLM: set LLM_APPROVED=yes in .env only after your supervisor "
                     "approves the data-handling plan.")
        if not os.environ.get("ANTHROPIC_API_KEY"):
            sys.exit("ANTHROPIC_API_KEY is not set (add it to .env).")
        call, model_id, sdk = make_anthropic(args.model)

    started = datetime.now(timezone.utc)
    run_id = f"{started:%Y%m%dT%H%M%SZ}_{args.split}_{'mock' if args.mock else re.sub(r'[^a-z0-9]+', '-', model_id)}"
    out = RESULTS / run_id
    out.mkdir(parents=True, exist_ok=True)
    tokens = {"input_tokens": 0, "output_tokens": 0}
    errors = 0
    with (out / "predictions.jsonl").open("w") as fp, (out / "raw_outputs.jsonl").open("w") as fr:
        for n, it in enumerate(items, 1):
            p = packets[it["packet_id"]]
            user = render(user_tmpl, p, it)
            t0 = time.time()
            try:
                text, usage, notes = call(system, user, it, p)
                err = None
            except Exception as e:  # logged, counted, run continues
                text, usage, notes, err = "", {"input_tokens": 0, "output_tokens": 0}, {}, f"api_error: {e!r}"
            obj, perr = parse(text) if not err else (None, err)
            err = err or perr
            errors += bool(err)
            for k in tokens:
                tokens[k] += usage.get(k, 0)
            fr.write(json.dumps({"case_id": it["case_id"], "prompt_sha256": sha,
                                 "user_message_sha256": hashlib.sha256(user.encode()).hexdigest(),
                                 "raw_output": text, "usage": usage, "latency_s": round(time.time() - t0, 2),
                                 "error": err, "notes": notes}) + "\n")
            fp.write(json.dumps({"case_id": it["case_id"], "split": it["split"],
                                 "prediction": obj["label"] if obj else "invalid_output",
                                 "cited_fields": obj.get("cited_fields", []) if obj else [],
                                 "reasoning": obj.get("reasoning", "") if obj else "", "system": model_id}) + "\n")
            print(f"  [{n}/{len(items)}] {it['case_id']} -> {obj['label'] if obj else 'INVALID (' + err + ')'}")

    (out / "config.json").write_text(json.dumps({
        "run_id": run_id, "split": args.split, "n_items": len(items), "model": model_id, "params": PARAMS,
        "prompt_file": str(PROMPT.relative_to(ROOT)), "prompt_sha256": sha,
        "frozen": FROZEN.exists() and json.loads(FROZEN.read_text())["prompt_sha256"] == sha,
        "inference_started_utc": started.isoformat(timespec="seconds"),
        "inference_finished_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "sdk_version": sdk, "token_usage": tokens, "errors_or_invalid_outputs": errors,
        "cost_note": "compute from token_usage x the provider's published per-token prices on the run date",
    }, indent=2))
    print(f"\nRun {run_id}: {len(items)} items, {errors} errors/invalid, tokens {tokens} -> {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
