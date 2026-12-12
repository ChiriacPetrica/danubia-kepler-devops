"""Toy EMU model: forecast = last good observation + learned bias, 24 h ahead.

The science is deliberately trivial. What matters for Kepler is the deployment rule:
the container refuses to run unless the weights file matches WEIGHTS_DIGEST, the
fingerprint pinned at release time (Sable's EV11 case: weights swapped, no new hash).

Usage: WEIGHTS_DIGEST=sha256:<hex> python predict.py --input obs.csv --out fc.csv --weights w.json --run-id AI0602
"""
import argparse
import csv
import hashlib
import json
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path

USABLE_QC = {"pass"}  # late / rejected observations never enter model inputs (leakage rule)


def check_digest(weights: Path) -> None:
    pinned = os.environ.get("WEIGHTS_DIGEST")
    if not pinned:
        sys.exit("refusing to run: WEIGHTS_DIGEST is not set (unpinned deployment)")
    actual = "sha256:" + hashlib.sha256(weights.read_bytes()).hexdigest()
    if actual != pinned:
        sys.exit(f"digest mismatch: weights {actual} != pinned {pinned}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--weights", default=Path(__file__).with_name("weights_EMU-3.json"), type=Path)
    ap.add_argument("--run-id", required=True)
    a = ap.parse_args()

    check_digest(a.weights)
    w = json.loads(a.weights.read_text(encoding="utf-8"))
    lead = int(w["lead_h"])

    with open(a.input, encoding="utf-8-sig", newline="") as f:
        obs = [r for r in csv.DictReader(f) if r["qc_flag"] in USABLE_QC and r["param_id"] in w["bias"]]

    with open(a.out, "w", newline="") as f:
        out = csv.writer(f)
        out.writerow(["run_id", "wigos_id", "param_id", "valid_utc", "lead_h", "forecast"])
        for r in obs:
            valid = datetime.strptime(r["obs_time"], "%Y-%m-%dT%H:%MZ") + timedelta(hours=lead)
            value = round(float(r["value"]) + float(w["bias"][r["param_id"]]), 2)
            out.writerow([a.run_id, r["wigos_id"], r["param_id"], valid.strftime("%Y-%m-%dT%H:%MZ"), lead, value])


if __name__ == "__main__":
    main()
