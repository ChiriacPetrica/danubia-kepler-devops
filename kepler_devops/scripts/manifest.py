"""Signed product manifest (guide step 5 + Sable's signing policy).

Every package sent to a national service carries a manifest naming the release,
run and inputs behind it, with a validity window, signed so the endpoint can check it.

Demo signing uses HMAC-SHA256 with a local key file. Sable's policy names ES256 with
a Key Vault key: in production the endpoints get only the PUBLIC key (see README).

Run:  python scripts/manifest.py AI0604                  build, sign, print
      python scripts/manifest.py AI0604 --now 2027-04-04T08:00Z   also verify at a time
"""
import argparse
import hashlib
import hmac
import json
import secrets
from datetime import datetime, timedelta
from pathlib import Path

from common import ROOT, doc, lookup

FMT = "%Y-%m-%dT%H:%MZ"
DEMO_KEY = ROOT / "keys/demo_signing.key"


def build_manifest(run_id: str) -> dict:
    """Join Vega's run -> Kepler's release -> Sol's inputs into one manifest."""
    run = lookup("forecast_runs", "run_id", run_id)
    rel = lookup("release_registry", "release_id", run["release_id"])
    inp = lookup("input_manifest", "input_id", run["input_id"])
    hours = doc("signing_policy")["validity_hours"]
    start = datetime.strptime(run["analysis_utc"], FMT)
    return {
        "run_id": run_id,
        "model_id": run["model_id"],
        "release_id": rel["release_id"],
        "image_digest": rel["image_digest"],
        "weights_digest": rel["weights_digest"],
        "input_id": inp["input_id"],
        "input_manifest_digest": inp["manifest_digest"],
        "valid_from_utc": start.strftime(FMT),
        "valid_until_utc": (start + timedelta(hours=hours)).strftime(FMT),
    }


def make_key(path: Path) -> Path:
    """Create a random 32-byte key file if it does not exist yet."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_text(secrets.token_hex(32))
    return path


def _mac(manifest: dict, key_path: Path) -> str:
    body = {k: v for k, v in manifest.items() if k != "signature"}
    canonical = json.dumps(body, sort_keys=True, separators=(",", ":")).encode()
    return "hmac-sha256:" + hmac.new(bytes.fromhex(key_path.read_text().strip()), canonical, hashlib.sha256).hexdigest()


def sign(manifest: dict, key_path: Path) -> dict:
    return {**manifest, "signature": _mac(manifest, key_path)}


def verify(manifest: dict, key_path: Path, now_utc: str) -> bool:
    """True only if the signature matches AND the product is inside its validity window."""
    sig = manifest.get("signature")
    if not sig or not hmac.compare_digest(sig, _mac(manifest, key_path)):
        return False
    now = datetime.strptime(now_utc, FMT)
    return datetime.strptime(manifest["valid_from_utc"], FMT) <= now <= datetime.strptime(manifest["valid_until_utc"], FMT)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("run_id")
    ap.add_argument("--key", type=Path, default=DEMO_KEY)
    ap.add_argument("--now", help="verify at this UTC time, e.g. 2027-04-03T08:12Z")
    a = ap.parse_args()
    signed = sign(build_manifest(a.run_id), make_key(a.key))
    print(json.dumps(signed, indent=2))
    if a.now:
        print(f"verify at {a.now}: {'VALID' if verify(signed, a.key, a.now) else 'REJECTED'}")
