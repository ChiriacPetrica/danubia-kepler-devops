"""Record a promotion to operations, keyed by image digest.

Refuses unless: the gate says promote, the time is inside a release window, the image is
named by an immutable digest (never a tag like :latest), and the person who REVIEWED the
promotion is not the person who SUBMITTED it (Sable's signing policy: submitter != promoter).

Two different approvals are recorded side by side:
  approver_id  the Directorate approver in release_registry.csv (who may approve, by role)
  reviewed_by  the GitHub user who approved the `operations` environment (who actually clicked)
A one-person student demo can only self-review: pass --allow-self-review and the row says so.

Run:  python scripts/promote.py R06 sha256:<image digest> <utc> --submitted-by <user> --reviewed-by <user> [--allow-self-review] [--out file]
"""
import argparse
import csv
from pathlib import Path

from common import OUT, lookup
from gate import evaluate
from window import in_release_window

FIELDS = ["release_id", "image_digest", "weights_digest", "previous_release", "approver_id",
          "submitted_by", "reviewed_by", "self_review", "promoted_utc"]


def record_promotion(release_id: str, image_digest: str, submitted_by: str, reviewed_by: str, now_utc: str,
                     out: Path = OUT / "promotions.csv", allow_self_review: bool = False) -> dict:
    if not reviewed_by:
        raise SystemExit("refused: no reviewer approved this promotion")
    self_review = submitted_by == reviewed_by
    if self_review and not allow_self_review:
        raise SystemExit(f"refused: self-review ({reviewed_by} submitted and approved); "
                         "the signing policy requires submitter != promoter")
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
        "approver_id": lookup("release_registry", "release_id", release_id)["approver_id"],
        "submitted_by": submitted_by,
        "reviewed_by": reviewed_by,
        "self_review": "true" if self_review else "false",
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
    ap.add_argument("now_utc")
    ap.add_argument("--submitted-by", required=True, help="who started the release run")
    ap.add_argument("--reviewed-by", default="", help="who approved the operations environment")
    ap.add_argument("--allow-self-review", action="store_true", help="one-person demo only; recorded in the row")
    ap.add_argument("--out", type=Path, default=OUT / "promotions.csv")
    a = ap.parse_args()
    print(record_promotion(a.release_id, a.image_digest, a.submitted_by, a.reviewed_by, a.now_utc, a.out,
                           allow_self_review=a.allow_self_review))
