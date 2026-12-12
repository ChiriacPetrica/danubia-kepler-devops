"""Plan and record a rollback (guide step 4 + case note "Sensor revision and fallback").

A rollback must:
  - point operations back to previous_release (or, for a model's first release, to the
    fallback model in Vega's run_spec),
  - withdraw only the faulty release's products that are STILL VALID (Sable's validity window),
  - tell each national endpoint which run to discard and which run replaces it, so an older
    valid forecast is never confused with the withdrawn one,
  - be timed to the national receipt of the replacement at EVERY endpoint that got the
    withdrawn run (an endpoint with no replacement is reported, never averaged away),
  - and timed again until the previous release is back in operations, through delivery,
  - be decided by someone allowed to roll back this kind of release.

Run:  python scripts/rollback.py R09 EV11                        plan only
      python scripts/rollback.py R09 EV11 --record APR-DUTY     plan + append rollback_log row
"""
import argparse
import csv
from datetime import datetime, timedelta
from pathlib import Path

from common import OUT, doc, lookup, rows

FMT = "%Y-%m-%dT%H:%MZ"
LOG_FIELDS = ["rollback_id", "from_release", "to_release", "trigger_event", "decided_by", "started_utc",
              "fallback_delivered_utc", "ai_restored_run", "withdrawn_runs", "minutes_trigger_to_fallback_receipt",
              "fallback_missing_endpoints", "previous_release_receipt_utc", "minutes_trigger_to_previous_release_receipt"]
# Who may decide a rollback (may_approve in approvers_Directorate_DEMO.csv): the duty lead
# for any release, plus anyone allowed to PROMOTE that kind of release (gate.APPROVAL_RIGHTS).
ROLLBACK_RIGHTS = {
    "ai": {"rollback_only", "promotion"},
    "physics": {"rollback_only", "promotion", "physics_build_promotion"},
}


def _t(s: str) -> datetime:
    return datetime.strptime(s, FMT)


def plan_rollback(from_release: str, trigger_event: str) -> dict:
    rel = lookup("release_registry", "release_id", from_release)
    event = lookup("integrity_log", "event_id", trigger_event)
    trigger = _t(event["received_utc"])
    hours = doc("signing_policy")["validity_hours"]

    previous = lookup("release_gate", "release_id", from_release)["previous_release"] or None
    fallback_model = doc("run_spec")["models"][rel["model_id"]]["fallback_model"]

    runs = [r for r in rows("forecast_runs") if r["release_id"] == from_release]
    still_valid = [r for r in runs if _t(r["analysis_utc"]) <= trigger < _t(r["analysis_utc"]) + timedelta(hours=hours)]
    withdraw = sorted({r["run_id"] for r in still_valid} | ({event["run_id"]} if event["run_id"] in {r["run_id"] for r in runs} else set()))
    replacements = {r["run_id"]: r["fallback_run_id"] for r in runs if r["run_id"] in withdraw}

    receipts = [r for r in rows("receipts") if r["run_id"] in withdraw]
    endpoints = sorted({r["endpoint_id"] for r in receipts})
    target = previous or f"fallback model {fallback_model}"
    notices = {
        ep: "; ".join(
            f"WITHDRAW {run} (release {from_release}, cause {trigger_event}) -> use {replacements.get(run) or 'next cycle'}"
            f" (operations now on {target})"
            for run in withdraw if any(r["endpoint_id"] == ep and r["run_id"] == run for r in receipts))
        for ep in endpoints
    }
    return {"from_release": from_release, "to_release": previous, "fallback_model": fallback_model,
            "trigger_event": trigger_event, "trigger_utc": event["received_utc"],
            "withdraw_runs": withdraw, "replacements": replacements,
            "notify_endpoints": endpoints, "notices": notices}


def _last_receipt(run_id: str, endpoints: set[str] | None = None) -> datetime | None:
    """When the LAST of these endpoints received run_id (None if nobody did)."""
    got = [_t(r["received_at"]) for r in rows("receipts")
           if r["run_id"] == run_id and (endpoints is None or r["endpoint_id"] in endpoints)]
    return max(got, default=None)


def timing(trigger_event: str, withdrawn_run: str) -> dict:
    """Minutes from the trigger until EVERY endpoint that had the withdrawn run holds its replacement.

    Endpoints with no replacement receipt are listed in fallback_missing_endpoints: until that
    list is empty the rollback has not reached everyone, whatever the minutes say.
    """
    trigger = _t(lookup("integrity_log", "event_id", trigger_event)["received_utc"])
    run = lookup("forecast_runs", "run_id", withdrawn_run)
    replacement = run["fallback_run_id"]
    receipts = rows("receipts")
    affected = {r["endpoint_id"] for r in receipts if r["run_id"] == withdrawn_run}
    covered = {r["endpoint_id"] for r in receipts if r["run_id"] == replacement and r["endpoint_id"] in affected}
    last = _last_receipt(replacement, affected) if replacement else None
    if last is None:
        raise SystemExit(f"no national receipt yet for replacement {replacement or '(none)'} of {withdrawn_run}")
    analysis = _t(run["analysis_utc"])
    cycle = lookup("release_windows", "cycle_utc", analysis.strftime("%H:%M"))
    hh, mm = map(int, cycle["products_due_utc"].split(":"))
    deadline = analysis.replace(hour=hh, minute=mm)
    return {"trigger_utc": trigger.strftime(FMT), "fallback_receipt_utc": last.strftime(FMT),
            "minutes_trigger_to_fallback_receipt": int((last - trigger).total_seconds() // 60),
            "minutes_after_deadline": int((last - deadline).total_seconds() // 60),
            "fallback_missing_endpoints": sorted(affected - covered)}


def previous_release_restored(plan: dict) -> dict:
    """First run of the previous release after the trigger, timed to its last national receipt.

    The fallback (physics) product limits the damage; this is when the release we rolled back
    TO is actually serving the endpoints again (guide: "time restoration ... through delivery").
    """
    empty = {"run_id": "", "receipt_utc": "", "minutes_trigger_to_previous_release_receipt": ""}
    if not plan["to_release"]:
        return empty
    trigger = _t(plan["trigger_utc"])
    runs = sorted((r for r in rows("forecast_runs")
                   if r["release_id"] == plan["to_release"] and _t(r["analysis_utc"]) > trigger),
                  key=lambda r: _t(r["analysis_utc"]))
    for run in runs:
        last = _last_receipt(run["run_id"])
        if last is not None:
            return {"run_id": run["run_id"], "receipt_utc": last.strftime(FMT),
                    "minutes_trigger_to_previous_release_receipt": int((last - trigger).total_seconds() // 60)}
    return {**empty, "run_id": runs[0]["run_id"] if runs else ""}


def record_rollback(plan: dict, decided_by: str, out: Path = OUT / "rollback_log.csv") -> dict:
    kind = lookup("release_registry", "release_id", plan["from_release"])["kind"]
    ap = {a["approver_id"]: a for a in rows("approvers")}.get(decided_by)
    if not ap or ap["may_approve"] not in ROLLBACK_RIGHTS[kind]:
        right = ap["may_approve"] if ap else "not in approvers_Directorate_DEMO.csv"
        raise SystemExit(f"{decided_by} may not decide a rollback of a {kind} release ({right}); "
                         f"needs one of {sorted(ROLLBACK_RIGHTS[kind])}")
    first_run = plan["withdraw_runs"][0] if plan["withdraw_runs"] else None
    t = timing(plan["trigger_event"], first_run) if first_run else {}
    back = previous_release_restored(plan)
    existing = list(csv.DictReader(open(out, newline=""))) if out.exists() else []
    row = {"rollback_id": f"RB{len(existing) + 1:02d}", "from_release": plan["from_release"],
           "to_release": plan["to_release"] or f"fallback:{plan['fallback_model']}",
           "trigger_event": plan["trigger_event"], "decided_by": decided_by, "started_utc": plan["trigger_utc"],
           "fallback_delivered_utc": t.get("fallback_receipt_utc", ""), "ai_restored_run": back["run_id"],
           "withdrawn_runs": ";".join(plan["withdraw_runs"]),
           "minutes_trigger_to_fallback_receipt": t.get("minutes_trigger_to_fallback_receipt", ""),
           "fallback_missing_endpoints": ";".join(t.get("fallback_missing_endpoints", [])),
           "previous_release_receipt_utc": back["receipt_utc"],
           "minutes_trigger_to_previous_release_receipt": back["minutes_trigger_to_previous_release_receipt"]}
    with open(out, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=LOG_FIELDS)
        if not existing:
            w.writeheader()
        w.writerow(row)
    return row


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("from_release")
    ap.add_argument("trigger_event")
    ap.add_argument("--record", metavar="APPROVER_ID")
    ap.add_argument("--out", type=Path, default=OUT / "rollback_log.csv")
    a = ap.parse_args()
    p = plan_rollback(a.from_release, a.trigger_event)
    print(f"rollback {p['from_release']} -> {p['to_release'] or 'fallback model ' + p['fallback_model']} (trigger {p['trigger_event']} at {p['trigger_utc']})")
    print(f"withdraw: {p['withdraw_runs'] or 'nothing still valid'}")
    for ep, text in p["notices"].items():
        print(f"  notice to {ep}: {text}")
    for run in p["withdraw_runs"]:
        tm = timing(p["trigger_event"], run)
        print(f"  timing {run}: {tm}")
        for ep in tm["fallback_missing_endpoints"]:
            print(f"  WARNING {ep} received {run} but has NO receipt of its replacement: resend before closing the rollback")
    back = previous_release_restored(p)
    if back["run_id"]:
        print(f"  previous release {p['to_release']} back in operations: {back}")
    if a.record:
        print("recorded:", record_rollback(p, a.record, a.out))
