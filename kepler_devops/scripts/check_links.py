"""Referential-integrity check across every teammate's file.

Each LINK says: values in <child file>.<column> must exist in <parent file>.<column>.
This is the "how do things link up" map in executable form: if a teammate renames
an ID, this script tells you exactly which hand-off broke.

Run:  python scripts/check_links.py
"""
from common import rows

# (child, column, parent, column, why it matters)   ';' in a cell = list of IDs
LINKS = [
    ("forecast_runs", "release_id", "release_registry", "release_id", "Vega's runs name a Kepler release"),
    ("forecast_runs", "input_id", "input_manifest", "input_id", "every run names Sol's input manifest"),
    ("forecast_runs", "grid_id", "grid", "grid_id", "Sol's shared grid table"),
    ("forecast_runs", "fallback_run_id", "forecast_runs", "run_id", "fallback points to a real run"),
    ("release_registry", "candidate_ref", "model_registry", "candidate_id", "AI release = Orion's registered candidate"),
    ("release_registry", "approver_id", "approvers", "approver_id", "named approver, not an e-mail"),
    ("release_gate", "release_id", "release_registry", "release_id", "gate row per release"),
    ("release_gate", "previous_release", "release_registry", "release_id", "rollback target exists"),
    ("ci_tests", "release_id", "release_registry", "release_id", "CI ran for the release"),
    ("candidate_scores", "release_id", "release_registry", "release_id", "Lumi scored a known release"),
    ("candidate_scores", "param_id", "parameter", "param_id", "Sol's parameter IDs"),
    ("gate_limits", "param_id", "parameter", "param_id", "Lumi's limits use shared params"),
    ("model_registry", "train_id", "training_runs", "train_id", "candidate traces to Orion's training run"),
    ("model_store_hashes", "artifact_ref", "model_registry", "candidate_id", "Sable holds a hash per candidate"),
    ("verification_pairs", "run_id", "forecast_runs", "run_id", "scores join to runs by run_id"),
    ("verification_pairs", "wigos_id", "station", "wigos_id", "Sol's station table"),
    ("receipts", "run_id", "forecast_runs", "run_id", "delivered package traces to a run"),
    ("receipts", "endpoint_id", "members", "endpoint_id", "endpoint belongs to a member state"),
    ("integrity_log", "run_id", "forecast_runs", "run_id", "incident names affected runs"),
    ("rollback_log", "from_release", "release_registry", "release_id", ""),
    ("rollback_log", "to_release", "release_registry", "release_id", ""),
    ("rollback_log", "trigger_event", "integrity_log", "event_id", "rollback caused by Sable's event"),
    ("rollback_log", "withdrawn_runs", "forecast_runs", "run_id", ""),
    ("rollback_log", "fallback_missing_endpoints", "members", "endpoint_id", "unreached endpoints are real"),
]


def main() -> int:
    failures = 0
    for child, ccol, parent, pcol, why in LINKS:
        keys = {r[pcol] for r in rows(parent)}
        # physics releases cite a signed git tag instead of an Orion candidate
        values = [v for r in rows(child) for v in r[ccol].split(";") if v and not v.startswith("git:")]
        missing = sorted({v for v in values if v not in keys})
        status = "OK  " if not missing else "FAIL"
        failures += bool(missing)
        print(f"{status} {child}.{ccol:<16} -> {parent}.{pcol:<14} ({len(values)} refs) {why}")
        if missing:
            print(f"       missing in {parent}: {missing}")
    print(f"\n{len(LINKS) - failures}/{len(LINKS)} links intact")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
