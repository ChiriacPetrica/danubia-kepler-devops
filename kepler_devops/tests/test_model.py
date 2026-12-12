"""Task 3: the toy EMU model runs only with the weights it was approved with."""
import csv
import hashlib
import os
import subprocess
import sys
from pathlib import Path

MODEL = Path(__file__).resolve().parent.parent / "model"
PREDICT = MODEL / "predict.py"
WEIGHTS = MODEL / "weights_EMU-3.json"
OBS = Path(__file__).resolve().parent.parent / "inputs/Sol_DataEngineer/observations_Sol_DEMO.csv"


def real_digest() -> str:
    return "sha256:" + hashlib.sha256(WEIGHTS.read_bytes()).hexdigest()


def run(tmp_path, digest):
    env = {**os.environ, "WEIGHTS_DIGEST": digest} if digest is not None else {
        k: v for k, v in os.environ.items() if k != "WEIGHTS_DIGEST"}
    out = tmp_path / "fc.csv"
    p = subprocess.run([sys.executable, str(PREDICT), "--input", str(OBS), "--out", str(out),
                        "--weights", str(WEIGHTS), "--run-id", "AI0602"],
                       env=env, capture_output=True, text=True)
    return p, out


def test_wrong_digest_refuses_to_run(tmp_path):
    p, out = run(tmp_path, "sha256:e1a5000000ff")  # like Sable's EV11 swapped weights
    assert p.returncode != 0
    assert "digest mismatch" in p.stderr
    assert not out.exists()


def test_missing_digest_refuses_to_run(tmp_path):
    p, _ = run(tmp_path, None)  # an unpinned deployment is not allowed either
    assert p.returncode != 0
    assert "WEIGHTS_DIGEST" in p.stderr


def test_correct_digest_writes_forecasts(tmp_path):
    p, out = run(tmp_path, real_digest())
    assert p.returncode == 0, p.stderr
    with open(out, newline="") as f:
        rows = list(csv.DictReader(f))
    assert list(rows[0]) == ["run_id", "wigos_id", "param_id", "valid_utc", "lead_h", "forecast"]
    assert {r["run_id"] for r in rows} == {"AI0602"}
    # late observation (qc_flag=late, received 07:55) must not be used as input
    assert all(r["wigos_id"] != "TEST-02" for r in rows)
    t2m = next(r for r in rows if r["param_id"] == "T2M")
    assert t2m["valid_utc"] == "2027-03-03T06:00Z"   # obs 2027-03-02T06:00Z + 24 h


def test_registry_pins_the_real_weights_digest():
    import common
    assert common.index("model_registry", "candidate_id")["EMU-3"]["weights_digest"] == real_digest()
    assert common.index("model_store_hashes", "artifact_ref")["EMU-3"]["expected_digest"] == real_digest()
    assert common.index("release_registry", "release_id")["R06"]["weights_digest"] == real_digest()
