# Model releases and rollback (Kepler, DevOps Engineer)

## 1. Problem

The centre's release process today (file *releases*, Nov 2026): the physics model is Fortran in Git, with two releases a year after a three-month parallel suite. The AI emulator is retrained "when a researcher has time" and its weights are copied by `scp`. Physics has bit-for-bit tests; the AI model has none. Approval is an e-mail from the Head of Research. Under any of the Council's options, AI models will run beside the physics model from **1 March 2027**, and they cannot be released this way.

**Acceptance criterion:** *No model reaches operations without passing the gates, and every forecast names its release.*

## 2. Design: one release path for physics and AI

Five gates run in order, cheapest first (Diagram 2). Each gate reads a file owned by a teammate:

| Gate | Checks | Input (owner) | Planted case it catches |
|---|---|---|---|
| 1 CI | unit tests; physics numerics bit-for-bit or within tolerance | CI results (Kepler) | R04: physics rc1 outside tolerance → **reject** |
| 2 Input schema | the build was tested against the input format operations will feed it | sensor schema (Sol), run spec (Vega) | R08: built for the new MWS processing `obs-v2` → **block** until a replay |
| 3 Integrity | weights fingerprint in the registry = Sable's immutable record | model registry (Orion), hash store (Sable) | a swapped weights file → **block** |
| 4 Science | **every** variable × lead time meets its limit in the direction Lumi gives (lower-is-better errors, higher-is-better skill scores); at least 90 scored days | gate limits + scores (Lumi) | **R07: unit tests pass, rain MAE 8.2 > 7.0 mm → hold**; R05: 12 days → stays in parallel |
| 5 Approval | named approver allowed for this build type; inside a release window | approvers (Directorate), release windows (Kepler) | promotion at 08:00, during the 06:00 cycle's delivery → refused |

Diagram 1 shows the flow implemented in GitHub Actions (`release.yml`): tests → gate → build → promote. The gate runs **before** the build, so a held release never consumes build time and never gets an image. Promotion waits for a reviewer on the `operations` environment, which replaces the e-mail approval. The promotion record names three people separately: the Directorate approver for this kind of build (`APR-RES` / `APR-COMP`), the person who started the run, and the GitHub user who approved the environment. A self-review is refused (Security's rule *submitter ≠ promoter*). In this one-person demo I approve my own runs, so the run must be started with `allow_self_review`, and the row records `self_review=true`.

### Traceability
- Models are packaged as containers and deployed **by image digest, never by a tag**. The container re-checks its weights fingerprint at start-up and refuses to run if it differs. I tested this: the same image with a tampered weights file exits with `digest mismatch`.
- Every product carries a **signed manifest** containing `release_id`, `run_id`, input manifest digest, image and weights digests, and a 12-hour validity window. A national service rejects a manifest whose release was edited, whose signature is missing or wrong, or which is past its validity window.
- `trace.py` follows any national receipt back to the training run: receipt → run (Vega) → release (Kepler) → candidate and training run (Orion) → inputs (Sol) → integrity events (Sable).

### Rollback
`rollback.yml` is allowed **at any hour** and is approved by the duty lead on a separate environment. Only the duty lead, or someone allowed to promote that kind of release, may decide it: the Head of Computing cannot roll back an AI release. It returns operations to `previous_release`. A model's first release has no previous release, so it falls back to the physics model. It withdraws only the faulty release's products that are still valid, and sends each endpoint a notice naming the withdrawn run and its replacement, so an older valid forecast is never confused with the new one.

**Rehearsal (R09 → R06, trigger EV11, weights replaced without a new hash):** detection came at 08:41, after the faulty product AI0604 had been delivered at 08:12. The rollback is timed per endpoint, not at the first receipt:

| Measure | Result |
|---|---|
| Replacement PH0604 at Austria | **28 min** after detection, 39 min after the 08:30 deadline |
| Replacement at Poland, which also received AI0604 | **no receipt**: the rollback is not complete until it is resent |
| Previous release R06 back in operations, through delivery (AI1201) | **330 min** after detection (next AI cycle, 12:00) | **Lesson: rollback limits the damage, but prevention has to come earlier.** The start-up weights check (gate 3 at run time) would have stopped AI0604 before it ran.

## 3. Under the three Council options

| | A: new machine | B: EuroHPC allocation | C: cloud GPUs + home cluster |
|---|---|---|---|
| Where gates run | On-site CI; physics test runs on a reserved partition | Gates run on-site; heavy test runs must wait for allocation queues | GitHub Actions / Azure ML; physics on the home cluster |
| Packaging | Containers still need **MPI, interconnect and accelerator compatibility tests** for the 2.5 km physics model | Site-specific modules; containers must match the host MPI stack | Containers natural for AI inference; physics stays on the home cluster |
| Release window | Between cycles, fully under our control | **Depends on the allocation**: no operational slot, so promotions cannot be guaranteed | Between cycles; the region and GPU quota must be confirmed (Architect) |
| Main risk | Release capacity lost if the machine arrives after Kaskada's contract ends | An allocation ending mid-parallel-suite resets the 90-day clock | Provider outage on a storm day: rollback to physics must not depend on the cloud |

## 4. Answers to the role's open questions

1. **How long must a new AI version run in parallel before release?** At least **90 scored days** (matching the physics practice), with every variable × lead-time limit met, rain included. A version that only matches on average does not pass.
2. **Who approves a release on the eve of a storm?** Nobody promotes. The duty lead declares a **release freeze**: only rollbacks are allowed, decided by the duty lead (approver `APR-DUTY`, rollback rights only) through the rollback workflow. Promotions resume after the event.

## 5. Findings for the team

- **ID collision in the shared sample data:** `model_run.csv` uses `run_id = R06`, which clashes with release IDs `R##`. Agreed convention: releases `R##`, runs `AI0601` / `PH0601`, candidates `EMU-3`.
- **The 06:00 timeline does not fit:** cutoff 07:50 + 25 + 55 + 20 min = 09:30, past the 08:30 deadline (with the Architect and the Data Engineer). Release windows avoid 06:50–08:30 whichever cutoff is chosen.
- **A rollback can look finished when it is not.** Measured at the first receipt, the rehearsal took 28 minutes. Measured at every endpoint that had the faulty run, Poland never received the replacement. The rollback log now lists the endpoints that were not reached (`fallback_missing_endpoints`).
- **Builds are not reproducible, and a local tag is not storage.** Rebuilding the same code and weights gave a different image digest. During testing, the rebuild also reused the tag `b06`, so Docker moved the tag and discarded the approved image, and R06's recorded digest pointed at nothing. Approved and fallback images must be pushed to a registry with a retention policy and promoted by digest, never rebuilt.
- **The demo signing uses a shared secret (HMAC).** Every endpoint able to verify could also forge. Production needs ES256 with a Key Vault private key, and only the public key at the endpoints (Security).

## 6. Cost

A CPU-only baseline for the release tooling is about **€6 per month** (registry, immutable storage, signing key; GitHub-hosted runners within the free tier). It excludes model compute (AI/ML Engineers, Architect) and egress (FinOps #2). See `pricing_estimate.csv`. All figures are assumptions until exported from the Azure Pricing Calculator.

---

### Appendix A: Assumptions
See `appendix_assumptions.md`.

### Appendix B: AI prompts
See `appendix_prompts.md`.
