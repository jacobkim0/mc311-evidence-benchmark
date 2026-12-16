"""
checks.py - Machine-checkable assertions for benchmark claims.

Every evaluation item carries a `check`: a structured statement of what the claim
asserts, written against paths in its evidence packet. evaluate() recomputes the
reference value from the packet and returns:

    True   -> claim matches the evidence        (label: supported)
    False  -> claim conflicts with the evidence (label: contradicted)
    None   -> evidence cannot settle the claim  (label: insufficient_evidence)

Used by validate.py (to audit labels) and baseline.py (deterministic verifier).
"""

PCT_TOL = 0.05 + 1e-9   # claims state percentages to 1 decimal place

LABEL_OF = {True: "supported", False: "contradicted", None: "insufficient_evidence"}


def get(evidence, path):
    node = evidence
    for key in path:
        node = node[key]
    return node


def _ranked_keys(mapping):
    """Keys sorted by value, largest first (ties broken by key for determinism)."""
    return sorted(mapping, key=lambda k: (-mapping[k], str(k)))


def reference(check, evidence):
    """The true value(s) the claim should be compared against."""
    t = check["type"]
    if t == "value":
        return get(evidence, check["path"])
    if t == "share":
        return get(evidence, check["num_path"]) / get(evidence, check["den_path"]) * 100
    if t == "change_pct":
        a, b = get(evidence, check["from_path"]), get(evidence, check["to_path"])
        return (b / a - 1) * 100
    if t == "rank":
        m = get(evidence, check["mapping_path"])
        return 1 + sum(v > m[check["entity"]] for v in m.values())
    if t == "compare":
        l, r = get(evidence, check["left_path"]), get(evidence, check["right_path"])
        return "greater" if l > r else "less" if l < r else "equal"
    if t == "argmax":
        return _ranked_keys(get(evidence, check["mapping_path"]))[0]
    if t == "argmin":
        return _ranked_keys(get(evidence, check["mapping_path"]))[-1]
    if t == "top_k":
        return sorted(_ranked_keys(get(evidence, check["mapping_path"]))[: check["k"]])
    if t == "all":
        return [reference(c, evidence) for c in check["checks"]]
    if t == "not_calculable":
        return None
    raise ValueError(f"unknown check type: {t}")


def evaluate(check, evidence):
    t = check["type"]
    if t == "not_calculable":
        return None
    if t == "all":
        results = [evaluate(c, evidence) for c in check["checks"]]
        if any(r is False for r in results):
            return False
        return None if any(r is None for r in results) else True
    ref = reference(check, evidence)
    if t == "value":
        return abs(ref - check["claimed"]) <= check.get("tol", 0)
    if t in ("share", "change_pct"):
        return abs(ref - check["claimed_pct"]) <= check.get("tol_pp", PCT_TOL)
    if t == "rank":
        return ref == check["claimed_rank"]
    if t == "compare":
        return ref == check["claimed"]
    if t in ("argmax", "argmin"):
        return str(ref) == str(check["claimed"])
    if t == "top_k":
        return ref == sorted(check["listed"])
    raise ValueError(f"unknown check type: {t}")


def label(check, evidence):
    return LABEL_OF[evaluate(check, evidence)]
