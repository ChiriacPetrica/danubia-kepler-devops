"""Plan and record a rollback (guide step 4 + case note "Sensor revision and fallback").

A rollback must:
  - point operations back to previous_release (or, for a model's first release, to the
    fallback model in Vega's run_spec),
  - withdraw only the faulty release's products that are STILL VALID (Sable's validity window),
  - tell each national endpoint which run to discard and which run replaces it, so an older
    valid forecast is never confused with the withdrawn one,
  - be timed to the national receipt of the replacement, not to model start-up.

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
              "fallback_delivered_utc", "ai_restored_run", "withdrawn_runs", "minutes_trigger_to_fallback_receipt"]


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


def timing(trigger_event: str, withdrawn_run: str) -> dict:
    """Minutes from the trigger to the FIRST national receipt of the replacement product."""
    trigger = _t(lookup("integrity_log", "event_id", trigger_event)["received_utc"])
    run = lookup("forecast_runs", "run_id", withdrawn_run)
    replacement = run["fallback_run_id"]
    received = sorted(_t(r["received_at"]) for r in rows("receipts") if r["run_id"] == replacement)
    if not received:
        raise SystemExit(f"no national receipt yet for replacement {replacement or '(none)'} of {withdrawn_run}")
    first = received[0]
    analysis = _t(run["analysis_utc"])
    cycle = lookup("release_windows", "cycle_utc", analysis.strftime("%H:%M"))
    hh, mm = map(int, cycle["products_due_utc"].split(":"))
    deadline = analysis.replace(hour=hh, minute=mm)
    return {"trigger_utc": trigger.strftime(FMT), "fallback_receipt_utc": first.strftime(FMT),
            "minutes_trigger_to_fallback_receipt": int((first - trigger).total_seconds() // 60),
            "minutes_after_deadline": int((first - deadline).total_seconds() // 60)}


def record_rollback(plan: dict, decided_by: str, out: Path = OUT / "rollback_log.csv") -> dict:
    if decided_by not in {a["approver_id"] for a in rows("approvers")}:
        raise SystemExit(f"{decided_by} may not decide a rollback: not in approvers_Directorate_DEMO.csv")
    first_run = plan["withdraw_runs"][0] if plan["withdraw_runs"] else None
    t = timing(plan["trigger_event"], first_run) if first_run else {}
    restored = next((r["run_id"] for r in rows("forecast_runs")
                     if plan["to_release"] and r["release_id"] == plan["to_release"]
                     and _t(r["analysis_utc"]) > _t(plan["trigger_utc"])), "")
    existing = list(csv.DictReader(open(out, newline=""))) if out.exists() else []
    row = {"rollback_id": f"RB{len(existing) + 1:02d}", "from_release": plan["from_release"],
           "to_release": plan["to_release"] or f"fallback:{plan['fallback_model']}",
           "trigger_event": plan["trigger_event"], "decided_by": decided_by, "started_utc": plan["trigger_utc"],
           "fallback_delivered_utc": t.get("fallback_receipt_utc", ""), "ai_restored_run": restored,
           "withdrawn_runs": ";".join(plan["withdraw_runs"]),
           "minutes_trigger_to_fallback_receipt": t.get("minutes_trigger_to_fallback_receipt", "")}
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
        print(f"  timing {run}: {timing(p['trigger_event'], run)}")
    if a.record:
        print("recorded:", record_rollback(p, a.record, a.out))
