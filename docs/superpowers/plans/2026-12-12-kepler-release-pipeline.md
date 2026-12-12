# Kepler Release Pipeline: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A release pipeline that builds a small model container, runs it through five gates (CI → input schema → integrity → science scores → named approval), promotes by digest, writes a release-linked product manifest, and rolls back without missing a run. It also traces any national receipt back to its build.

**Architecture:** Gate logic lives in plain Python (`kepler_devops/scripts/`), reading CSV/JSON hand-offs from teammates (`inputs/*_DEMO`) and Kepler's records (`kepler_outputs/`). GitHub Actions wraps the same scripts: a build job pushes an image by digest, a gate job calls `gate.py`, and a GitHub **Environment** `operations` with a required reviewer is the approval step. A separate `rollback` workflow re-points operations to `previous_release`. Azure (ACR + Azure ML registry) is optional; the default path runs locally or on GitHub-hosted CPU runners.

**Tech Stack:** Python 3.13 (stdlib + pytest), Docker, GitHub Actions (Environments), optional Azure Container Registry / Azure ML model registry, Mermaid for diagrams.

**Spec:** `TeamC_Danubia_Guided_EN.html` → Kepler role (game role `devops`, case role 11, guide `devops`). It is summarised in `TeamC_Danubia_Analysis.md` §6, and the data links are in `kepler_devops/README_LINKS.md`.

## Global Constraints

- Acceptance (verbatim): "No model reaches operations without passing the gates, and every forecast names its release."
- `release_gate.csv` columns exactly: `release_id,model_id,build_ref,test_pass,rain_mae_mm,limit_mm,approved,decision,previous_release`; planted row `R07,EMU,b07,true,8.2,7.0,false,hold,R06`.
- Ten release records spanning physics and AI builds.
- Deploy by digest only; a mutable `latest` tag is forbidden (guide step 3).
- Rollback is timed **through national delivery**, not to startup (guide step 4).
- Every product manifest carries `release_id`, `run_id` and input references (guide step 5) plus Sable's `valid_from_utc`/`valid_until_utc`.
- No promotion inside cutoff → delivery (06:00 cycle: 07:50–08:30 UTC); windows are in `release_windows.csv`.
- Demo: 5–8 min, synthetic data, Azure for Students with the EU region as a parameter, or local CPU with the scale stated.
- All times UTC; IDs follow the README convention (`R##`, `AI0601`, `EMU-3`).
- Report needs a section, the shared deck, an Azure Pricing Calculator export (EUR), an assumptions appendix, and an AI-prompts appendix (date + tool).

## Review Focus

1. A release missing from Lumi's `candidate_scores` must not pass the science gate (expect `parallel`, not `pass`).
2. A limit row with no matching score (for example a new lead time) must count as a failure, not be skipped.
3. A release whose `previous_release` is empty (the first release of a model) cannot be rolled back. The rollback workflow must refuse and name the fallback model from `run_spec` instead.
4. A promotion requested inside a cutoff→delivery window must be refused even when all gates pass.
5. A receipt whose `run_id` has no row in `forecast_runs` (a teammate typo) must produce a clear error from `trace.py`, not a `KeyError` stack trace.

---

### Task 1: Science gate rule and gate tests  *(user writes `score_gate`)*

**Files:**
- Modify: `kepler_devops/scripts/gate.py` (`score_gate`)
- Create: `kepler_devops/tests/test_gate.py`
- Create: `kepler_devops/tests/conftest.py` (inserts `kepler_devops/scripts` into `sys.path`)

**Interfaces:**
- Consumes: `common.rows(name) -> list[dict]`, `common.index(name, key) -> dict[str, dict]`
- Produces: `score_gate(limits: list[dict], scores: list[dict], min_days: int) -> tuple[str, list[str]]` returning `"pass" | "hold" | "parallel"`; `evaluate(release_id: str) -> tuple[str, list[str]]`

- [ ] **Step 1: Write the failing tests**

```python
from gate import evaluate, score_gate
LIM = [{"param_id": "RR24", "lead_h": "24", "limit": "7.0", "direction": "lower_is_better"}]
def s(score, hi, days=95): return [{"param_id": "RR24", "lead_h": "24", "score": str(score), "ci_low": "0", "ci_high": str(hi), "n_days_scored": str(days)}]

def test_r07_planted_rain_regression_is_held():   assert evaluate("R07")[0] == "hold"
def test_r05_too_few_days_stays_parallel():      assert evaluate("R05")[0] == "parallel"
def test_r08_schema_change_blocked():            assert evaluate("R08")[0] == "block_schema"
def test_r04_numerics_rejected():                assert evaluate("R04")[0] == "reject"
def test_missing_scores_is_parallel():           assert score_gate(LIM, [], 90)[0] == "parallel"          # Review Focus 1
def test_limit_without_score_fails():            assert score_gate(LIM + [{"param_id": "T2M", "lead_h": "24", "limit": "1.6", "direction": "lower_is_better"}], s(6.0, 6.5), 90)[0] == "hold"  # Review Focus 2
```

- [ ] **Step 2: Run `python -m pytest kepler_devops/tests/test_gate.py -v`.** Expected: FAIL with `NotImplementedError: score_gate`.
- [ ] **Step 3: Implement `score_gate`.** The rule choice (point score or `ci_high`) is documented in README §4; record the choice in the assumptions appendix.
- [ ] **Step 4: Rerun the tests** (all PASS), then run `python kepler_devops/scripts/gate.py` and check that R07 shows `hold`.
- [ ] **Step 5: Commit** `feat(gate): science gate rule + tests`.

### Task 2: Safe trace and link-check tests

**Files:**
- Modify: `kepler_devops/scripts/trace.py`
- Create: `kepler_devops/tests/test_links_trace.py`

**Interfaces:**
- Produces: `trace(endpoint: str, run_id: str) -> None`, which raises `SystemExit("unknown run_id <id> in forecast_runs")` on a dangling reference; `check_links.main() -> int` (0 = intact)

- [ ] **Step 1: Write the tests:** `test_links_intact` (`main() == 0`); `test_trace_ai0604_mentions_rollback` (capsys output contains `ROLLBACK RB01` and `EP-PL`); `test_trace_unknown_run_is_clean_error` (Review Focus 5: `pytest.raises(SystemExit)` with a message containing `unknown run_id`).
- [ ] **Step 2: Run them.** Expected: the last one FAILS with a `KeyError`.
- [ ] **Step 3: Make `trace()` look up each index with `.get()`** and raise `SystemExit` naming the missing ID and the owning teammate's file.
- [ ] **Step 4: Rerun the tests.** Expected: all PASS.
- [ ] **Step 5: Commit** `feat(trace): clear errors for broken hand-offs`.

### Task 3: Toy model container pinned by digest

**Files:**
- Create: `kepler_devops/model/Dockerfile`, `kepler_devops/model/predict.py`, `kepler_devops/model/weights_EMU-3.json`, `kepler_devops/tests/test_model.py`

**Interfaces:**
- Produces: image `danubia/emu:<build_ref>`; `predict.py --input <csv> --out <csv>` writes `run_id,param_id,valid_utc,forecast` and reads `WEIGHTS_DIGEST` from its environment, failing if the sha256 of the weights file differs.

- [ ] **Step 1: Write the test:** run `predict.py` with a deliberately wrong `WEIGHTS_DIGEST`; expect a non-zero exit and `digest mismatch` (this mirrors Sable's EV11).
- [ ] **Step 2: Run it.** Expected: FAIL (the file does not exist yet).
- [ ] **Step 3: Implement** a persistence-plus-bias toy model in `predict.py` (stdlib only) and the Dockerfile (`python:3.13-slim`, copying the weights, `ENV WEIGHTS_DIGEST`).
- [ ] **Step 4: Run `docker build`**, then `docker inspect --format '{{index .RepoDigests 0}}'`. Record the digest in `release_registry.csv`. Pull it into a clean container and reproduce one test (guide step 3).
- [ ] **Step 5: Commit** `feat(model): toy EMU container with weights digest check`.

### Task 4: Product manifest writer

**Files:**
- Create: `kepler_devops/scripts/manifest.py`, `kepler_devops/tests/test_manifest.py`

**Interfaces:**
- Consumes: `signing_policy_Sable_DEMO.json["manifest_required_fields"]`, `validity_hours`
- Produces: `build_manifest(run_id: str) -> dict`; `sign(manifest: dict, key_path: Path) -> dict` (adds `signature`; HMAC-SHA256 with a local key file for the demo, with Key Vault named in the report); `verify(manifest: dict, key_path: Path, now_utc: str) -> bool`

- [ ] **Step 1: Write the tests:** `build_manifest("AI0604")` has every required field, with `release_id == "R09"` and `input_id == "IN06D"`; `verify` returns False after any field is edited; `verify` returns False when `now_utc` is past `valid_until_utc` (a stale product).
- [ ] **Step 2: Run them.** Expected: FAIL.
- [ ] **Step 3: Implement** using `hmac` and `hashlib` over the canonical JSON (`sort_keys=True`).
- [ ] **Step 4: Rerun.** Expected: all PASS.
- [ ] **Step 5: Commit** `feat(manifest): release-linked signed product manifest`.

### Task 5: GitHub Actions release workflow

**Files:**
- Create: `.github/workflows/release.yml`, `kepler_devops/scripts/window.py`, `kepler_devops/tests/test_window.py`

**Interfaces:**
- Consumes: `gate.evaluate`, `release_windows.csv`
- Produces: `in_release_window(now_utc: str) -> bool`; workflow jobs `build → test → gate → promote` (`promote` uses `environment: operations` with a required reviewer)

- [ ] **Step 1: Write the window tests:** `in_release_window("2027-04-02T08:00Z") is False` (Review Focus 4: inside 07:50–08:30); `in_release_window("2027-04-02T09:00Z") is True`; any 18:00-cycle window returns False for a promotion.
- [ ] **Step 2: Run them.** Expected: FAIL. Then implement `window.py` and rerun until they PASS.
- [ ] **Step 3: Write `release.yml`.** It triggers on `workflow_dispatch` with input `release_id`. The `gate` job runs `python kepler_devops/scripts/gate.py --release ${{ inputs.release_id }}` and must exit 1 unless the decision is `promote`. Add the `--release` flag to `gate.py`, exiting 0 only on `promote`. The `promote` job appends to `kepler_outputs/promotions.csv`, keyed by image digest.
- [ ] **Step 4: Run the workflow twice:** `R07` must be blocked at `gate` with `RR24@24h 8.2>7.0` in the log, and `R06` must reach `promote` after reviewer approval. Save both run URLs and screenshots for the demo.
- [ ] **Step 5: Commit** `feat(ci): gated release workflow with operations environment`.

### Task 6: Rollback workflow and timing

**Files:**
- Create: `.github/workflows/rollback.yml`, `kepler_devops/scripts/rollback.py`, `kepler_devops/tests/test_rollback.py`

**Interfaces:**
- Consumes: `release_gate.previous_release`, `run_spec.fallback_rule`, `integrity_log`, `receipts`
- Produces: `plan_rollback(from_release: str, trigger_event: str) -> dict` with keys `to_release`, `withdraw_runs: list[str]`, `notify_endpoints: list[str]`, `fallback_model: str`

- [ ] **Step 1: Write the tests:** `plan_rollback("R09", "EV11")` gives `to_release == "R06"`, `withdraw_runs == ["AI0604"]` and `notify_endpoints == ["EP-AT", "EP-PL"]`; `plan_rollback("R02", "EV11")` (no previous release) returns `to_release is None` and `fallback_model == "PHY"` (Review Focus 3).
- [ ] **Step 2: Run them.** Expected: FAIL. Then implement and rerun until they PASS.
- [ ] **Step 3: Write `rollback.yml`.** It is allowed at any hour, with `environment: operations-rollback` whose reviewer is the duty lead (APR-DUTY). It writes a `rollback_log.csv` row with `minutes_trigger_to_fallback_receipt` computed from the receipts.
- [ ] **Step 4: Rehearse:** fail the candidate and time restoration through delivery. Record the minutes (target: fallback receipt before T+150).
- [ ] **Step 5: Commit** `feat(rollback): storm-safe rollback with withdrawal list`.

### Task 7: Diagrams, pricing and write-up

**Files:**
- Create: `kepler_devops/docs/release_flow.mmd`, `kepler_devops/docs/environments_gates.mmd`, `kepler_devops/docs/report_section.md`

- [ ] **Step 1: Diagram 1:** commit → build → test → gate → approve → promote → manifest → national receipt, with every arrow labelled with the data or command it carries.
- [ ] **Step 2: Diagram 2:** dev → test → parallel → operations, with gate names and the teammate file each gate reads.
- [ ] **Step 3: Azure Pricing Calculator export (EUR)** for ACR Basic, a small Storage account (immutable blobs), and GitHub-hosted runners (free tier). Label the CPU-only baseline.
- [ ] **Step 4: Report section** covering options A/B/C. Under A, MPI and accelerator compatibility tests remain even inside containers. Under B, the release window depends on the EuroHPC allocation. Under C, Azure ML handles the registry and promotion. Include answers to both open questions, plus the assumptions and prompts appendices.
- [ ] **Step 5: Record the 5–8 min demo** (R07 blocked → R06 promoted → R09 rollback → `trace.py EP-AT AI0604`), then commit.

---

**Swap-in rule when real teammate files arrive:** replace the matching `_DEMO` file and run `python kepler_devops/scripts/check_links.py`. Any `FAIL` line names the broken hand-off and its owner.
