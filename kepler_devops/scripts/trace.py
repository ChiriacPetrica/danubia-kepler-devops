"""Trace one national receipt back to the build (guide step 5).

"Select a national receipt and trace it back to the build."
  receipt -> run (Vega) -> release (Kepler) -> candidate (Orion) -> training run (Orion)
          -> input manifest (Sol) -> integrity events (Sable) -> rollback (Kepler)

Run:  python scripts/trace.py EP-AT AI0604
      python scripts/trace.py            (lists receipts to choose from)
"""
import sys

from common import lookup, rows


def trace(endpoint: str, run_id: str) -> None:
    receipt = next((r for r in rows("receipts") if r["endpoint_id"] == endpoint and r["run_id"] == run_id), None)
    if not receipt:
        raise SystemExit(f"no receipt for {endpoint} / {run_id}")
    run = lookup("forecast_runs", "run_id", run_id)
    rel = lookup("release_registry", "release_id", run["release_id"])
    gate = lookup("release_gate", "release_id", run["release_id"])
    member = lookup("members", "endpoint_id", endpoint)
    inp = lookup("input_manifest", "input_id", run["input_id"])

    print(f"[Operations] {endpoint} ({member['country_code']}) received {receipt['package_digest']} at {receipt['received_at']}"
          + (f"  fallback: {receipt['fallback_reason']}" if receipt["fallback_reason"] else ""))
    print(f"[Vega]       run {run_id}: model {run['model_id']} release {run['release_id']} status={run['status']}"
          f" analysis {run['analysis_utc']} grid {run['grid_id']}")
    print(f"[Sol]        input {inp['input_id']}: cutoff {inp['cutoff_utc']} schema {inp['schema_version']}"
          f" digest {inp['manifest_digest']} ({inp['note']})")
    print(f"[Kepler]     release {rel['release_id']}: build {rel['build_ref']} image {rel['image_digest']}"
          f" weights {rel['weights_digest']} approved by {rel['approver_id'] or '-'} gate={gate['decision']}")
    if rel["kind"] == "ai":
        cand = lookup("model_registry", "candidate_id", rel["candidate_ref"])
        tr = lookup("training_runs", "train_id", cand["train_id"])
        print(f"[Orion]      candidate {cand['candidate_id']} <- {tr['train_id']} data {tr['data_version']}"
              f" code {tr['code_ref']} seed {tr['seed']} mlflow {cand['mlflow_run_id']}")
    else:
        print(f"[Kepler]     physics source {rel['candidate_ref']} (signed git tag)")
    for ev in rows("integrity_log"):
        if ev["run_id"] == run_id:
            print(f"[Sable]      {ev['event_id']} {ev['kind']} {ev['asset_id']}: {ev['qc_flag']} -> {ev['action']}")
    for rb in rows("rollback_log"):
        if run_id in rb["withdrawn_runs"].split(";"):
            print(f"[Kepler]     ROLLBACK {rb['rollback_id']}: {rb['from_release']} -> {rb['to_release']} by {rb['decided_by']},"
                  f" fallback received {rb['minutes_trigger_to_fallback_receipt']} min after trigger;"
                  f" {rb['to_release']} back in {rb['ai_restored_run']} after {rb['minutes_trigger_to_previous_release_receipt'] or '?'} min")
            if rb["fallback_missing_endpoints"]:
                print(f"             !! no replacement receipt at: {rb['fallback_missing_endpoints'].replace(';', ', ')}")
            others = [r["endpoint_id"] for r in rows("receipts") if r["run_id"] == run_id]
            print(f"             -> send withdrawal notice for {run_id} to: {', '.join(others)}")


if __name__ == "__main__":
    if len(sys.argv) == 3:
        trace(sys.argv[1], sys.argv[2])
    else:
        for r in rows("receipts"):
            print(r["endpoint_id"], r["run_id"])
