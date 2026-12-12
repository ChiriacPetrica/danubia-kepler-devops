"""Record a promotion to operations, keyed by image digest.

Refuses unless: the gate says promote, the time is inside a release window, and the
image is named by an immutable digest (never a tag like :latest).

Run:  python scripts/promote.py R06 sha256:<image digest> <approver> <utc> [--out file]
"""
import argparse
import csv
from pathlib import Path

from common import OUT, lookup
from gate import evaluate
from window import in_release_window

FIELDS = ["release_id", "image_digest", "weights_digest", "previous_release", "approver", "promoted_utc"]


def record_promotion(release_id: str, image_digest: str, approver: str, now_utc: str,
                     out: Path = OUT / "promotions.csv") -> dict:
    if not image_digest.startswith("sha256:"):
        raise SystemExit(f"refused: '{image_digest}' is not an image digest (deploy by sha256 digest, never a tag)")
    decision, reasons = evaluate(release_id)
    if decision != "promote":
        raise SystemExit(f"refused: gate decision is {decision} ({'; '.join(reasons)})")
    if not in_release_window(now_utc):
        raise SystemExit(f"refused: {now_utc} is outside a release window")
    row = {
        "release_id": release_id,
        "image_digest": image_digest,
        "weights_digest": lookup("release_registry", "release_id", release_id)["weights_digest"],
        "previous_release": lookup("release_gate", "release_id", release_id)["previous_release"],
        "approver": approver,
        "promoted_utc": now_utc,
    }
    new = not out.exists()
    with open(out, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new:
            w.writeheader()
        w.writerow(row)
    return row


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("release_id")
    ap.add_argument("image_digest")
    ap.add_argument("approver")
    ap.add_argument("now_utc")
    ap.add_argument("--out", type=Path, default=OUT / "promotions.csv")
    a = ap.parse_args()
    print(record_promotion(a.release_id, a.image_digest, a.approver, a.now_utc, a.out))
