"""Shared helpers: where every file lives and how to load it.

Each constant names the teammate who OWNS the file. Kepler only reads the
inputs/ folder and writes kepler_outputs/.
"""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IN = ROOT / "inputs"
OUT = ROOT / "kepler_outputs"

FILES = {
    # Sol (Data Engineer)
    "station": IN / "Sol_DataEngineer/station_DEMO.csv",
    "parameter": IN / "Sol_DataEngineer/parameter_DEMO.csv",
    "grid": IN / "Sol_DataEngineer/grid_DEMO.csv",
    "input_manifest": IN / "Sol_DataEngineer/input_manifest_Sol_DEMO.csv",
    "observations": IN / "Sol_DataEngineer/observations_Sol_DEMO.csv",
    "schema_v1": IN / "Sol_DataEngineer/sensor_schema_v1_DEMO.json",
    "schema_v2": IN / "Sol_DataEngineer/sensor_schema_v2_DEMO.json",
    # Lumi (Data Analyst #1)
    "gate_limits": IN / "Lumi_DataAnalyst1/gate_limits_Lumi_DEMO.csv",
    "candidate_scores": IN / "Lumi_DataAnalyst1/candidate_scores_Lumi_DEMO.csv",
    "verification_pairs": IN / "Lumi_DataAnalyst1/verification_pairs_Lumi_DEMO.csv",
    # Vega (AI/ML #1)
    "forecast_runs": IN / "Vega_AIML1/forecast_runs_Vega_DEMO.csv",
    "run_spec": IN / "Vega_AIML1/run_spec_Vega_DEMO.json",
    # Orion (AI/ML #2)
    "training_runs": IN / "Orion_AIML2/training_runs_Orion_DEMO.csv",
    "model_registry": IN / "Orion_AIML2/model_registry_Orion_DEMO.csv",
    # Sable (Cloud Security)
    "approved_sources": IN / "Sable_Security/approved_sources_Sable_DEMO.csv",
    "model_store_hashes": IN / "Sable_Security/model_store_hashes_Sable_DEMO.csv",
    "integrity_log": IN / "Sable_Security/integrity_log_Sable_DEMO.csv",
    "signing_policy": IN / "Sable_Security/signing_policy_Sable_DEMO.json",
    # Theo (Council registry) / Directorate / Operations
    "members": IN / "Theo_CouncilRegistry/members_endpoints_Theo_DEMO.csv",
    "approvers": IN / "Directorate/approvers_Directorate_DEMO.csv",
    "receipts": IN / "Operations_Delivery/delivery_receipts_DEMO.csv",
    # Kepler's own records
    "release_gate": OUT / "release_gate.csv",
    "release_registry": OUT / "release_registry.csv",
    "ci_tests": OUT / "ci_test_results.csv",
    "release_windows": OUT / "release_windows.csv",
    "rollback_log": OUT / "rollback_log.csv",
}


def rows(name: str) -> list[dict]:
    """Load a CSV as a list of dicts. utf-8-sig tolerates the BOM the case files use."""
    with open(FILES[name], encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def doc(name: str) -> dict:
    with open(FILES[name], encoding="utf-8") as f:
        return json.load(f)


def index(name: str, key: str) -> dict[str, dict]:
    return {r[key]: r for r in rows(name)}


def lookup(name: str, key: str, value: str) -> dict:
    """Find one row, or stop with a message naming the broken hand-off and its owner."""
    row = index(name, key).get(value)
    if row is None:
        path = FILES[name]
        owner = path.parent.name  # e.g. Vega_AIML1, or kepler_outputs for Kepler's own files
        raise SystemExit(f"unknown {key} {value} in {name} ({owner}/{path.name}): ask its owner or fix the reference")
    return row
