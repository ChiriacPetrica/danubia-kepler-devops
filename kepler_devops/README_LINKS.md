# Kepler (DevOps): how the teammates' files link up

Files that end in **`_DEMO`** stand in for what **another team member** must hand to Kepler. Each one uses the schema that role's guide gives in the case document, so when the real file arrives you can swap it in.
Files in `kepler_outputs/` (no suffix) are **Kepler's own** records.

```
kepler_devops/
├── inputs/                       ← produced by OTHER roles (_DEMO stand-ins)
│   ├── Sol_DataEngineer/         station, parameter, grid (week-1 shared IDs), input_manifest, observations, sensor_schema v1/v2
│   ├── Lumi_DataAnalyst1/        gate_limits, candidate_scores, verification_pairs
│   ├── Vega_AIML1/               forecast_runs, run_spec
│   ├── Orion_AIML2/              training_runs, model_registry
│   ├── Sable_Security/           approved_sources, model_store_hashes, integrity_log, signing_policy
│   ├── Theo_CouncilRegistry/     members_endpoints  (data_contract "member" object)
│   ├── Directorate/              approvers          (answers "who approves?")
│   └── Operations_Delivery/      delivery_receipts  (data_contract "delivery_receipt")
├── kepler_outputs/               ← Kepler OWNS these
│   ├── release_gate.csv          the case's exact schema; 10 releases, R07 planted
│   ├── release_registry.csv      digests, candidate, schema, approver per release
│   ├── ci_test_results.csv       unit + numerics (bit-for-bit / tolerance)
│   ├── release_windows.csv       when promotions are allowed
│   └── rollback_log.csv          the R09 → R06 rollback
└── scripts/
    ├── check_links.py            every hand-off as a foreign-key check
    ├── trace.py                  receipt → run → release → build (guide step 5)
    └── gate.py                   recomputes every gate decision
```

## 1. The ID chain (join keys)

```mermaid
graph LR
  R[delivery_receipts<br/>Operations] -- run_id --> F[forecast_runs<br/>Vega]
  R -- endpoint_id --> M[members_endpoints<br/>Theo]
  F -- input_id --> I[input_manifest<br/>Sol]
  F -- grid_id --> G[grid<br/>Sol]
  F -- release_id --> RR[release_registry<br/>KEPLER]
  RR -- release_id --> RG[release_gate<br/>KEPLER]
  RR -- candidate_ref --> MR[model_registry<br/>Orion]
  MR -- train_id --> T[training_runs<br/>Orion]
  MR -- candidate_id --> H[model_store_hashes<br/>Sable]
  RR -- approver_id --> A[approvers<br/>Directorate]
  CS[candidate_scores<br/>Lumi] -- release_id --> RR
  GL[gate_limits<br/>Lumi] -- param_id --> P[parameter<br/>Sol]
  VP[verification_pairs<br/>Lumi] -- run_id --> F
  IL[integrity_log<br/>Sable] -- run_id --> F
  RB[rollback_log<br/>KEPLER] -- trigger_event --> IL
```

**Convention adopted.** `release_id = R##` (Kepler/Vega guides), `run_id = <AI|PH><cycle><seq>` (Vega's `AI0601`), `candidate_id = <MODEL>-<n>` (Orion).
⚠ **This resolves a conflict in the document:** the shared ZIP's `model_run.csv` uses `run_id = R06` with `release_id = V1`, which collides with Kepler's `R##` release IDs. Agree the convention with Vega, Sable and Lumi in week 0.

## 2. What each teammate gives, and which gate uses it

| From | File | Kepler uses it for | Gate |
|---|---|---|---|
| **Sol** | `station/parameter/grid_DEMO` | Shared IDs every file joins on | link check |
| **Sol** | `sensor_schema_v1/v2_DEMO.json` | Input contract; v2 = a provider's new processing version | **2 – schema** (blocks R08) |
| **Sol** | `input_manifest_Sol_DEMO` | Which inputs a run used (digest, cutoff, late files) | trace |
| **Lumi** | `gate_limits_Lumi_DEMO` | Limit per variable × lead time, *protected reference period* | **4 – science** |
| **Lumi** | `candidate_scores_Lumi_DEMO` | Each release's scores with confidence interval and days scored | **4 – science** (holds R07, R05 still in parallel) |
| **Vega** | `run_spec_Vega_DEMO.json` | Expected input schema per model, fallback rule, cycles | gate 2, rollback |
| **Vega** | `forecast_runs_Vega_DEMO` | Which release produced which run (doc row `AI0601` kept verbatim) | trace |
| **Orion** | `model_registry_Orion_DEMO` | Candidate → weights digest → training run | **3 – integrity** |
| **Sable** | `model_store_hashes_Sable_DEMO` | Immutable expected digests | **3 – integrity** |
| **Sable** | `integrity_log_Sable_DEMO` | `EV11`: weights replaced without a new hash → rollback trigger | rollback |
| **Sable** | `signing_policy_Sable_DEMO.json` | Fields each product manifest must carry; submitter ≠ promoter | manifest |
| **Directorate** | `approvers_Directorate_DEMO` | Named approvers; the duty lead may only roll back (storm-eve rule) | **5 – approval** |
| **Theo** | `members_endpoints_Theo_DEMO` | Endpoint → country, used to send withdrawal notices | trace |
| **Operations** | `delivery_receipts_DEMO` | What each national service actually received | trace |

## 3. The story the demo data tells

| Release | What happens | Which teammate's data decides it |
|---|---|---|
| R01, R10 | Physics builds promoted (bit-for-bit / within tolerance) | Kepler CI + Ana Petrović |
| R04 | Physics rc1 **rejected**: numerics outside tolerance | Kepler CI |
| R02 → R03 → R06 | EMU AI versions promoted in sequence | Lumi scores + Orion + Munteanu |
| R05 | Aurora fine-tune: only 12 days scored, so **stays in parallel** | Lumi `n_days_scored` |
| **R07** | **Unit tests pass, rain MAE 8.2 > 7.0, so HOLD** (the case's planted version). Orion's note: it was also tuned on the protected period. | **Lumi** |
| R08 | Code fine, but built for `obs-v2` sensor schema, so **blocked** until a replay | **Sol** + Vega run_spec |
| **R09** | Promoted 31 Mar. On 3 Apr Sable detects swapped weights (EV11), so **rollback to R06**: AI0604 withdrawn, PH0604 delivered as fallback to Austria 28 min after the trigger but **never to Poland**, R06 restored at 12Z (AI1201), 330 min after the trigger | **Sable** → Kepler → Vega → Operations |

Run it yourself:

```powershell
python scripts/check_links.py
```
```powershell
python scripts/trace.py EP-AT AI0604
```
```powershell
python scripts/gate.py
```

## 4. The science gate: `score_gate()` in `scripts/gate.py`

Gate 4 is the decision the case asks Kepler to defend: *"A single average threshold can promote a model that misses storms."* The implemented rule:

- `"parallel"` if the candidate has no scores, or fewer than `MIN_DAYS_SCORED` (90) scored days.
- `"hold"` if **any** variable × lead time misses its limit. It never uses one average across variables. A limit with no score also counts as a miss.
- Otherwise `"pass"`.
- Each limit is compared in Lumi's `direction`: `lower_is_better` (errors such as MAE) fails above the limit, `higher_is_better` (skill such as ETS) fails below it. Any other value stops the gate.
- `STRICT_PARAMS` switches chosen variables to the pessimistic confidence bound (`ci_high` for errors, `ci_low` for skill scores). The default is empty (point score everywhere); set `{"RR24"}` for a strict rain gate.

**The trade-off behind `STRICT_PARAMS`:** compare Lumi's **point score** or the **upper confidence bound (`ci_high`)** to the limit?

| Rule | R02 | R06 | R07 | R09 | Meaning |
|---|---|---|---|---|---|
| point `score` | promote | promote | hold | promote | Every computed decision matches the recorded log. Lenient: a model that is only *probably* within the limit gets through. |
| `ci_high` | hold | hold | hold | hold (WS10 2.01) | Strict: only promote when you are confident. Fewer storm misses, but the AI suite may never reach operations before the Council. |

There is a middle option: strict on rain, the protected gate, and point score elsewhere. Whichever you choose is your answer to the open question *"How long must a new AI version run in parallel before release?"*, together with `MIN_DAYS_SCORED`.
