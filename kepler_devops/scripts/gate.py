"""Kepler's release gate: recompute every decision from teammates' inputs.

Gates run in this order (cheapest first, as the guide says "run heavier
comparisons on shortlisted builds"):
  1. CI tests        (Kepler's ci_test_results.csv)          -> reject
  2. input schema    (Sol's sensor schema vs Vega run_spec)   -> block_schema
  3. integrity       (Orion registry digest vs Sable's store)  -> block_integrity
  4. science scores  (Lumi's limits vs Lumi's scores)         -> hold / parallel
  5. approval        (named approver in Directorate list)     -> promote / awaiting_approval

Run:  python scripts/gate.py
"""
from common import doc, index, rows

MIN_DAYS_SCORED = 90  # physics today needs ~3 months in parallel; open question for AI
# Variables judged on the UPPER confidence bound instead of the point score.
# Empty = point score everywhere (matches the recorded log). {"RR24"} = strict rain gate.
STRICT_PARAMS: set[str] = set()
# Which may_approve values (approvers_Directorate_DEMO.csv) can promote each release kind.
# "promotion" (Head of Research) covers both; "physics_build_promotion" (Head of Computing)
# covers physics only; "rollback_only" (duty lead) promotes nothing.
APPROVAL_RIGHTS = {
    "ai": {"promotion"},
    "physics": {"promotion", "physics_build_promotion"},
}


def score_gate(limits: list[dict], scores: list[dict], min_days: int) -> tuple[str, list[str]]:
    """Decide whether a candidate's forecast scores are good enough.

    limits: Lumi's rows for every (param_id, lead_h): keys metric, direction, limit
    scores: this release's rows: keys param_id, lead_h, score, ci_low, ci_high, n_days_scored
    Returns ("pass" | "hold" | "parallel", reasons)

      - "parallel" when the candidate has not been scored long enough (n_days_scored < min_days)
      - "hold" when any (param, lead) misses its limit, or a limit has no score
      - otherwise "pass"
    STRICT_PARAMS picks variables judged on the pessimistic CI bound instead of the point score
    (see README_LINKS.md section 4 for what each choice does to R06).
    """
    # Not scored long enough (or not at all) -> keep running in the parallel suite
    if not scores or min(int(s["n_days_scored"]) for s in scores) < min_days:
        days = min((int(s["n_days_scored"]) for s in scores), default=0)
        return "parallel", [f"{days} days scored < {min_days} required"]
    by_key = {(s["param_id"], s["lead_h"]): s for s in scores}
    reasons = []
    for lim in limits:  # every limit must be met: one bad (variable, lead) holds the release
        key = (lim["param_id"], lim["lead_h"])
        s = by_key.get(key)
        if s is None:  # a limit nobody scored is a failure, not a skip
            reasons.append(f"{key[0]}@{key[1]}h not scored")
            continue
        # Lumi's direction says which side of the limit is bad. Strict mode judges the
        # pessimistic end of the confidence interval: the upper bound for an error (MAE),
        # the lower bound for a skill score (ETS, ACC).
        direction = lim.get("direction")
        if direction == "lower_is_better":
            col, worse, sign = ("ci_high" if key[0] in STRICT_PARAMS else "score"), float.__gt__, ">"
        elif direction == "higher_is_better":
            col, worse, sign = ("ci_low" if key[0] in STRICT_PARAMS else "score"), float.__lt__, "<"
        else:  # a guessed direction can promote a model that got worse
            raise ValueError(f"unknown direction {direction!r} for {key[0]}@{key[1]}h in Lumi's gate limits")
        if worse(float(s[col]), float(lim["limit"])):
            reasons.append(f"{key[0]}@{key[1]}h {col} {s[col]}{sign}{lim['limit']}")
    return ("hold", reasons) if reasons else ("pass", [])


def evaluate(release_id: str) -> tuple[str, list[str]]:
    rel = index("release_registry", "release_id")[release_id]
    ci = index("ci_tests", "release_id")[release_id]
    spec = doc("run_spec")["models"][rel["model_id"]]

    # 1. CI: unit tests and (physics) numerical tolerance
    if ci["unit_tests"] != "pass" or ci["numerics_check"].startswith("fail"):
        return "reject", [f"CI: unit={ci['unit_tests']} numerics={ci['numerics_check']}"]
    # 2. Input contract: the build must be tested against the schema operations will feed it
    if rel["schema_version"] != spec["input_schema"]:
        return "block_schema", [f"built for {rel['schema_version']}, run_spec expects {spec['input_schema']} (replay with Sol's sample first)"]
    # 3. Integrity: weights digest must match Sable's immutable record
    if rel["kind"] == "ai":
        cand = index("model_registry", "candidate_id")[rel["candidate_ref"]]
        stored = index("model_store_hashes", "artifact_ref").get(cand["candidate_id"], {}).get("expected_digest")
        if stored != rel["weights_digest"] or cand["weights_digest"] != rel["weights_digest"]:
            return "block_integrity", [f"weights {rel['weights_digest']} vs Sable {stored}"]
    # 4. Science
    limits = rows("gate_limits")
    scores = [s for s in rows("candidate_scores") if s["release_id"] == release_id]
    verdict, reasons = score_gate(limits, scores, MIN_DAYS_SCORED)
    if verdict != "pass":
        return verdict, reasons
    # 5. Approval by a named approver allowed to promote THIS kind of build
    approvers = index("approvers", "approver_id")
    ap = approvers.get(rel["approver_id"])
    if not ap or ap["may_approve"] not in APPROVAL_RIGHTS[rel["kind"]]:
        right = ap["may_approve"] if ap else "no approver"
        return "awaiting_approval", [f"scores pass; {rel['kind']} release needs one of "
                                     f"{sorted(APPROVAL_RIGHTS[rel['kind']])} (has {right})"]
    return "promote", [f"approved by {ap['name']} at {rel['approved_utc']}"]


def main(argv: list[str] | None = None) -> int:
    """No args: table of all releases. --release R07: one decision, exit 0 only on promote (for CI)."""
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--release")
    a = ap.parse_args(argv)
    if a.release:
        decision, reasons = evaluate(a.release)
        print(f"{a.release}: {decision} - {'; '.join(reasons)}")
        return 0 if decision == "promote" else 1
    recorded = index("release_gate", "release_id")
    print(f"{'release':8}{'model':6}{'computed':18}{'recorded':14}reasons")
    for rid in recorded:
        try:
            decision, reasons = evaluate(rid)
        except NotImplementedError as e:
            decision, reasons = "?", [str(e)]
        rec = recorded[rid]["decision"]
        # rolled_back is a post-promotion event: at gate time it was a promote
        same = decision == rec or (rec == "rolled_back" and decision == "promote")
        flag = "" if same or decision == "?" else "  <-- differs"
        print(f"{rid:8}{recorded[rid]['model_id']:6}{decision:18}{rec:14}{'; '.join(reasons)}{flag}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
