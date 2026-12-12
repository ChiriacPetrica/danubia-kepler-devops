# Team C "Danubia": analysis of `TeamC_Danubia_Guided_EN.html`

*Analysed 12 Dec 2026 (the case starts on 7 Dec 2026). Method: I decoded the file and split it into its parts. Thirteen subagents then analysed one role each, and I synthesised their reports and checked the numbers against the raw data.*

---

## 1. What the file is

It is a self-contained HTML page of 2.1 MB that works as an interactive case "game" for a cloud-computing course. It contains:

| Part | Content |
|---|---|
| Visible app (`window.GAME`) | Observatory, Briefing, Dossier, Crew, Council, Archive and Calendar pages; 30 member states; 7 stakeholder quotes; 13 role cards; 8 "rules"; 50 sources |
| `guide-content` JSON | Step-by-step guide for each role: CSV schemas, risk and budget notes, shared tables |
| `expanded-dossier` JSON | 6 chapters of extra case text |
| `case-archive` (base64, 674 KB) | A second, complete HTML page, the "Original dossier", holding 13 roles, 31 files and 50 sources, plus 2 PNG diagrams |
| `data-archive` (base64 ZIP) | 7 sample CSVs, plus `starter.py`, `generate.py` and `README.txt` |
| Satellite lab | Synthetic panels for FCI, LI, MWS, SAR and optical imagery; a cutoff slider with 9 reception files |

**The scenario:** the Danubia European Centre for Earth Systems in Bratislava has 30 member states (11 of them founding) and a budget of €52 M. It runs on the Kaskada supercomputer: 1,900 nodes, 1.4 MW, contract ending **31 Dec 2027**. On **17 Jun 2027** the Council (23 of 30 votes needed) chooses between three options:
- **A**: a new machine. It costs €61 M over 5 years and takes 11 + 7 months to tender and deliver.
- **B**: time on EuroHPC. It is free, but comes in 12-month allocations with no operational slot.
- **C**: AI on cloud GPUs (Azure) plus a small home cluster.

The taskforce (the 13 roles) prepares that decision.

**Key dates:** 7 Dec 2026 start → 12 Jan 2027 Data Act switching charges end → **29 Jan 2027 last day to request a Kaskada extension** → **1 Mar 2027 AI parallel suite starts** → 1 Apr 2027 finance committee → **17 Jun 2027 Council** → 30 Sep 2027 CDN contract ends → 31 Dec 2027 Kaskada contract ends.

---

## 2. Check for hidden AI prompt injection

**Verdict: no hidden prompt injection was found.**

| Check | Result |
|---|---|
| Phrases aimed at AI tools ("ignore previous", "system prompt", "you are", "if you are an AI", "assistant", "grader", and similar) across the HTML, every JSON block, the decoded inner HTML and the ZIP | None. The only "AI prompt" text is a legitimate course rule: *"Keep every prompt you give an AI tool, with its date and the tool's name, in a second appendix."* This is an instruction to students, not to a model. |
| Invisible Unicode (zero-width, bidi, tag characters U+E0000–E007F, private use) | None. The only hit is a UTF-8 BOM (`U+FEFF`) at the start of each CSV, which is normal for `utf-8-sig`. |
| HTML comments | None |
| Text hidden with CSS (`display:none`, `opacity:0`, `font-size:0`, off-screen, white-on-white) | All hits are UI or animation states (modals, confetti, reduced-motion). None of them hides text. |
| Long `title`, `alt`, `data-*` or `aria-label` attributes | None |
| Base64 payloads | All four decoded: (1) a second HTML dossier, (2) a ZIP of CSVs and Python, (3–4) two PNG diagrams (IT architecture and the observation ER model). I inspected all of them visually and textually, and they are clean. The PNGs carry no `tEXt`/`iTXt` metadata. |
| Script behaviour | No `fetch`, `XMLHttpRequest`, `sendBeacon`, `eval` or `new Function`. `localStorage` and `sessionStorage` only save game progress (`danubia-*` keys). `atob` only decodes the embedded ZIP and CSV for download. `window.open` is not used to open URLs. |
| External links | Only reputable domains: ecmwf.int, eumetsat.int, learn.microsoft.com, copernicus.eu, eurohpc-ju.europa.eu, wmo.int, eur-lex, cern, github.com/wmo-im |
| ZIP Python (`starter.py`, `generate.py`) | Benign pandas joins and synthetic-data generation. The only file write is one demo CSV next to the script. |

**Things that look like traps but are not injections:** the case deliberately plants data anomalies (see §4) and contradictions (see §5). These are teaching devices for students, not instructions to an AI.

---

## 3. The 13 roles

| # | Name | Role | Department | Owns | One-line mission |
|---|---|---|---|---|---|
| 1 | Iris | Cloud Architect | Computing | workloads | Design options A/B/C: where every workload runs, and fallback |
| 2 | Theo | Cloud Digital Leader | Council | budget | The Council case: what each member gets and pays, and a recommendation |
| 3 | Lumi | Data Analyst #1 | Science | verification | Score physics, AI and ECMWF forecasts against observations |
| 4 | Mira | Data Analyst #2 | Science | usage | Who downloads the 1.2 PB a month of open data, and why |
| 5 | Niko | Data Analyst #3 | Science | boris | Storm Boris replay: which model would have warned, and when |
| 6 | Vega | AI/ML Engineer #1 | Science | models | Run the AI parallel suite: initial states, monitoring, fallback |
| 7 | Orion | AI/ML Engineer #2 | Computing | training | Retrain the AI models on GPUs: data, compute, cost, reproducibility |
| 8 | Sable | Cloud Security Engineer | Computing | integrity | Integrity from orbit to forecast: digests, signatures, incidents |
| 9 | Ada | FinOps #1 | Council | compute | Five-year cost of A/B/C and the cost per forecast |
| 10 | Pico | FinOps #2 | Council | delivery | Cost of open-data egress: an owner and a ceiling |
| 11 | **Kepler** | **DevOps Engineer** | Computing | releases | **Model release pipeline: gate, score, rollback** |
| 12 | Sol | Data Engineer | Computing | observations | Ingest observations before the cutoff; publish the shared IDs |
| 13 | Lyra | Cloud Transformation Manager | Council | survey | People side: forecaster trust, training, support |

### 3.1 Role summaries (from the subagents)

**Iris (Cloud Architect).** Places every workload under A, B and C, designs option C in Azure (GPU inference, storage, link to home), plans the archive migration (38 PB at about 2 GB/s is about 220 days), designs forecast fallback, and compares DAN-REG, DAN-CONT-10 and DAN-CONT-2.5. *Output:* `workloads.csv` (job_id, option, cycle_utc, nodes, runtime_min, receipt_due_utc, site, status), three ADRs and a Council comparison table. *Flags:* node demand of 300 + 1,200 + "rest" + 30% climate overlaps on 1,900 nodes; the 19 new endpoints are missing from the legacy diagram.

**Theo (Cloud Digital Leader).** Writes member benefits per option (founding vs new members), funding shares (common cost × units / **1,207**, which I verified), three risk scenarios (late machine, cloud outage on a storm day, loss of EuroHPC time), and a reply to the claim "AI is 1,000× cheaper". Also writes the January decision list and a Council paper of at most 8 slides. *Flag:* one vote per state means small states hold the 23-vote threshold.

**Lumi (Data Analyst #1).** Builds the verification scorecard: 3 models × 120 stations × 365 days, with block-bootstrap uncertainty, three Power BI views and release thresholds for DevOps. *Planted anomaly:* a broken thermometer for 2 weeks. *Flag:* grids of 2.5, 10 and 28–31 km against point stations need a common support for a fair comparison.

**Mira (Data Analyst #2).** Builds the usage model from 90 days of logs (9,800 users plus anonymous traffic), user groups (three AI companies account for 61%), peaks and access tiers. *Planted anomalies:* a user who downloads the archive twice, and an app that polls every minute. *Flags:* the 38 PB archive vs 1.2 PB a month is not plausible as real traffic, so it must be treated as a replay; GDPR for IP addresses is not addressed.

**Niko (Data Analyst #3).** Reconstructs Storm Boris (8–17 Sep 2024, up to 442 mm in 3 days). Separates the central European rain from the Romanian flash floods, gives the first day each model would have supported a warning (with thresholds fixed *before* the replay), plans event freezing, and maps floods with Sentinel-1. *Planted anomaly:* a station reporting zero rain during the peak. *Flag:* hindcast leakage, because AI models may have been trained on 2024 data.

**Vega (AI/ML Engineer #1).** Chooses initial states (own or ECMWF), runs the parallel suite from 1 Mar 2027, sets up monitoring and fallback products, and versions everything (run_id → release_id, digest). *Planted anomaly:* a missing input file at 06:00. *Flag:* AIFS needs ECMWF's IFS initial state. Its arrival time is not stated, and if it comes after 07:50 the 08:30 deadline is impossible.

**Orion (AI/ML Engineer #2).** Plans retraining (fine-tune first), sizes compute (GPU-h, memory, bytes read), compares local A100s vs Azure ND vs EuroHPC, tracks runs in MLflow, and plans tape staging (1.1 PB is about 6.4 days at 2 GB/s). *Planted anomaly:* a missing month in year 2 of ERA5. *Flag:* the 32 local A100s are already 90% busy.

**Sable (Cloud Security Engineer).** Lists threats from observation to warning, separates source authentication from scientific QC, secures the model supply chain (hashes, signed weights, submission separate from promotion), signs products with validity times, and writes the incident plan for a poisoned feed. *Planted anomalies:* a slowly drifting feed, and a model file swapped without a new hash. *Flags:* Key Vault may not be available on the student subscription; key rotation is not mentioned.

**Ada (FinOps #1).** Five-year cost (2028–2032) by category, Azure Pricing Calculator export, cost and energy per forecast, sensitivity (electricity, GPUs), member split with Theo. *Flag:* it is unclear whether 1.4 MW is IT load or facility load. As IT load × PUE 1.4 it is about 17,170 MWh, or €2.4 M; as facility load it is about 12,264 MWh, or €1.72 M.

**Pico (FinOps #2).** Delivery options (Azure egress, CDN, sponsored open-data programmes, bulk copies, ECMWF-style fees), cost per user group, a **ceiling plus trigger rule**, and what the Data Act end of switching charges (12 Jan) does and does not change. *Flag:* the €1.1 M is an annual figure while 1.2 PB is a monthly one, so the conversion must state its traffic assumption.

**Sol (Data Engineer).** Publishes station, parameter and grid tables in **week 1** (every other role depends on these). Designs WIS2, satellite and radar ingestion, QC with a rejection log, arrival timing per source, and a STAC-like asset catalogue. *Planted anomalies:* a station repeating the same value every hour, and a late or missing satellite asset.

**Lyra (Cloud Transformation Manager).** Maps stakeholders, plans training from March 2027 using Niko's Boris material, sets up 24/7 support ownership, plans the impact on the 40 computing staff under each option, and defines adoption KPIs. Baselines: 19% trust AI for heavy rain, 23% know whom to call. *Planted anomaly:* a country where every survey answer is neutral. *Flag:* the survey covers only the 11 founding services.

**Kepler (DevOps).** See §6.

---

## 4. How the roles are linked and work together

### 4.1 Collaboration graph (each role's declared `crew`)

```mermaid
graph LR
  subgraph Council
    Theo[Theo · Digital Leader]
    Ada[Ada · FinOps #1]
    Pico[Pico · FinOps #2]
    Lyra[Lyra · Transformation]
  end
  subgraph Computing
    Iris[Iris · Architect]
    Orion[Orion · AI/ML #2]
    Sable[Sable · Security]
    Kepler[Kepler · DevOps]
    Sol[Sol · Data Engineer]
  end
  subgraph Science
    Lumi[Lumi · DA #1]
    Mira[Mira · DA #2]
    Niko[Niko · DA #3]
    Vega[Vega · AI/ML #1]
  end
  Sol -->|shared IDs wk1, observations| Lumi & Vega & Iris & Sable
  Lumi -->|score gates| Kepler
  Lumi -->|daily scores| Vega
  Niko -->|Boris event| Lumi & Vega & Lyra
  Vega -->|run spec, fallback| Kepler
  Orion -->|candidate models| Vega & Kepler
  Sable -->|signing, digests| Kepler & Sol
  Kepler -->|release_id, rollback| Vega & Sable
  Iris -->|workload register| Ada
  Orion -->|GPU-h| Ada
  Mira -->|bytes by group| Pico
  Pico -->|egress cost| Ada
  Ada -->|5-yr costs| Theo
  Iris -->|ADRs| Theo
  Lyra -->|adoption, staff impact| Theo
```

**Graph facts (computed from the data):**
- **Vega is the hub**, with 8 incoming links. The AI forecast is what almost everyone produces for or consumes from.
- **Iris has 6 incoming links**. The architecture is the second hub.
- There are 21 mutual pairs, among them Lumi↔Kepler, Vega↔Kepler, Sable↔Kepler, Iris↔Ada, Mira↔Pico and Theo↔Lyra.
- Mira and Lyra have the fewest links (2 incoming each). They sit at the edges, on open data and on people.

### 4.2 Four value chains

1. **Data → forecast → trust (the operational chain)**
   Sol (observations, IDs) → Vega (AI runs) and Orion (training) → **Kepler (gate and release)** ← Lumi (scores) → Niko (event proof) → Lyra (forecaster adoption).
   *This chain delivers success criterion 3: "AI scored daily from 1 Mar 2027".*

2. **Integrity and provenance**
   Sol (digests, receipts) → Sable (verification, signing) → Kepler (release_id in every manifest) → national services (signed products).
   *This chain delivers success criterion 4: "no observation or model enters operations without a record of where it came from".*

3. **Cost → decision**
   Iris (workload register) + Orion (GPU-h) + Pico (egress) → Ada (five-year TCO, cost per forecast) → Theo (shares per member, recommendation) → Council on 17 Jun.
   *This chain delivers success criteria 1 and 2.*

4. **Open data**
   Mira (usage by group) ↔ Pico (cost per TB, ceiling) → Sable (access tiers) → Theo (the bill has an owner).

### 4.3 Critical-path dependencies

| When | Hand-off | Blocks |
|---|---|---|
| **Week 1 (by about 11 Dec)** | Sol publishes the station, parameter and grid tables | Every dataset and join in all roles |
| Before 29 Jan 2027 | Iris and Ada: extension sizing and price; Theo: the January decision list | The extension request |
| Before 1 Mar 2027 | Lumi gate thresholds → Kepler pipeline; Vega run spec; Sable signing; Niko Boris material → Lyra training | The AI parallel suite going live |
| Before 1 Apr 2027 | Ada five-year costs on shared assumptions (inputs from Iris, Orion, Pico) | Finance committee |
| Before 17 Jun 2027 | Theo's Council paper, which gathers everything | The decision |

---

## 5. Cross-cutting findings (issues several subagents raised on their own)

1. **The 06:00 timing does not fit, and the case is built that way.** A cutoff at 07:50, then 25 + 55 + 20 minutes of processing, ends at **09:30**, which is 60 minutes past the 08:30 deadline. The latest cutoff that works for sequential processing is **06:50**. The satellite lab's slider is built to make students discover this ("contested cutoff"). Iris, Sol, Vega, Sable and Kepler each raised it independently.
2. **1.4 MW is ambiguous.** It could be IT load or facility load, and the PUE might be applied twice (Ada).
3. **No option can bridge 2028 on its own.** A arrives after Kaskada's contract ends, B has no operational slot, and C's Azure quota is not confirmed. That makes **29 Jan** (the extension request) the real first deadline.
4. **Founding vs new members.** The budget, survey, delivery volumes and grids are all baselined on the 11 founding states. Costs for the 19 newer members must be added explicitly.
5. **ID consistency is a single point of failure.** `release_id`, `run_id` and `model_id` must match across Kepler, Vega, Lumi and Sable, or traceability breaks.
6. **Synthetic results could be mistaken for real ones.** Every role mixes public and synthetic data, so labelling and an assumptions appendix are mandatory.
7. **Planted anomalies to find (one per data role):** broken thermometer (Lumi), archive downloaded twice and polling app (Mira), zero rain at the peak (Niko), missing 06:00 input (Vega), missing ERA5 month (Orion), drifting feed and swapped weights (Sable), repeated hourly values and late satellite asset (Sol), all-neutral country (Lyra), **a release that passed its tests but got worse on rain (Kepler)**. The ZIP README adds a flat segment for one station.

---

## 6. Kepler (DevOps Engineer): work plan

### 6.1 Brief recap
- **Owns:** how a physics or AI model version moves from code to operations: build, test, parallel suite, approval, promotion, rollback.
- **Today (Nov 2026):** Fortran in Git with 2 releases a year after a 3-month parallel suite. The AI emulator is retrained "when a researcher has time" and its weights are copied with `scp`. There are no AI tests, and approval is an e-mail.
- **Acceptance:** *"No model reaches operations without passing the gates, and every forecast names its release."*
- **Owned files:** releases, timing, models, data_contract, satpass. **Crew:** Vega, Orion, Lumi, Sable.
- **Open questions to answer:** How long must a new AI version run in parallel before release? Who approves a release on the eve of a storm?

### 6.2 Deliverables checklist
- [ ] `release_gate.csv`: 10 versions mixing physics and AI. Columns: `release_id, model_id, build_ref, test_pass, rain_mae_mm, limit_mm, approved, decision, previous_release`. Planted row: `R07,EMU,b07,true,8.2,7.0,false,hold,R06`. Add `kind` (physics/AI), `image_digest`, `weights_digest`, `numerics_check` (bit-for-bit/tolerance), `approver` and `approved_utc`.
- [ ] Diagram 1: release flow from commit to operations, with every arrow labelled.
- [ ] Diagram 2: environments (dev → test → parallel → ops) and their gates.
- [ ] Demo, 5–8 min: a GitHub Actions run that builds a container, tests it, **blocks R07 on the rain gate**, blocks a sensor-schema change, promotes a passing version, performs **one rollback**, and traces a national product back to its build.
- [ ] Report section, plus slides in the shared deck.
- [ ] Azure Pricing Calculator export (EUR): ACR, Azure ML registry, storage and runners, with a CPU-only baseline.
- [ ] Appendices: assumptions, and AI prompts with date and tool name.

### 6.3 Timeline (today is Sat 12 Dec 2026)

| Phase | Dates | Work | Depends on → hands to |
|---|---|---|---|
| **0. Align** | 14–18 Dec | • Read releases, timing, models, data_contract, satpass. • Agree the ID convention (`release_id` R##, `run_id`, `model_id`) with **Vega, Sable and Lumi**, and write it into data_contract. • Ask Lumi for a *stub* limit table now (rain MAE 7.0 mm, T2M, wind) so work is not blocked. • Name the approver roles (Head of Research, duty lead, Ana Petrović). | ← Sol shared tables (week 1) · → ID convention to everyone |
| **1. Dataset and design** | 4–15 Jan | • Generate `release_gate.csv` (10 rows: about 4 physics, 6 AI; R07 planted). • Draft both diagrams in Mermaid or draw.io. • Write the release policy: environments; gates (unit, numerics tolerance, scores per variable and lead time, sensor-schema replay); **protected reference periods** that may not be used for tuning; submission separate from promotion (with Sable). | ← Lumi limits · ← Sable signing rules · ← Vega `forecast_runs.csv` format |
| **2. Release window and rollback design** | 11–22 Jan | • Choose the **release window** between cycles, for example after the 06:00 products land (≥08:30) and before the 12:00 cutoff. • Design rollback with the previous release kept warm, immutable digests (no `:latest`), and timing measured **through to national delivery**, not just to startup. • Define how an older valid forecast is told apart from a new one after rollback (`release_id` plus issue time in the manifest). • Answer: **storm-eve approval** = a freeze, plus a named duty approver with authority for rollback only. | → Theo and Iris: the release section of the January decision list (before **29 Jan**) |
| **3. Build the pipeline** | 25 Jan – 12 Feb | • GitHub Actions: build → unit test → score gate (reads Lumi's limits and the candidate's scores) → sensor-schema check (with Sol's replay sample) → push to ACR by digest → register in Azure ML or MLflow → **environment approval** (GitHub Environments, required reviewer) → promote. • Rollback workflow: re-point "ops" to `previous_release` by digest. • Write `release_id`, `run_id` and input digests into a product manifest that Sable signs. | ← Orion registered candidates (MLflow) · ← Sable manifest and signing tool |
| **4. Dry run before the parallel suite** | 15–26 Feb | • Run all 10 releases through the pipeline: R07 should be **held**; one sensor-schema change should be **blocked**; one should be **promoted**; one **rollback** should be timed. • Reproduce one test from a clean pull (proves the digest pins everything). • Trace one national receipt back to its build. | → Vega: go-live checklist · → Lumi: gate feedback |
| **5. Live parallel suite** | **1 Mar** – 31 Mar | • Every AI run in the parallel suite goes through the pipeline and carries a `release_id`. • Daily: Lumi's scores are joined by `release_id`; drift alerts go to Vega. • Proposed rule: **AI parallel period ≥ 1 season (about 3 months) and ≥ N heavy-rain events** before promotion to ops, mirroring physics. Shorter for patch releases with bit-identical outputs. | ↔ Vega, Lumi daily |
| **6. Options and costs** | 1–19 Mar | • Describe the release process under **A** (HPC with MPI and accelerator compatibility tests; a container does not remove these), **B** (EuroHPC: no operational slot, so the release window depends on the allocation), and **C** (Azure ML plus home cluster). • Pricing export (EUR): ACR, storage for retained images (approved and fallback kept, disposable builds expired), runners. | → Ada costs (before **1 Apr**) · → Iris ADRs |
| **7. Write-up and rehearsal** | Apr – May | • Report section, slides, appendices. • Record the 5–8 min demo: blocked R07 → promoted version → rollback → forecast traced to its release. • Peer review with Sable (supply chain) and Lumi (gate correctness). | → Theo Council paper |
| **Buffer** | 1–16 Jun | Fixes, plus support for the Council presentation on **17 Jun**. | |

### 6.4 Interfaces Kepler must lock in early

| With | Kepler receives | Kepler gives |
|---|---|---|
| **Lumi** (DA #1) | Limits per variable and lead time, score direction, uncertainty, one passing case and one failing rain case | Gate results with `release_id` in the score tables |
| **Vega** (AI/ML #1) | `forecast_runs.csv` format, schedule, fallback design | Release and digest per model, promotion and rollback procedure, substitute release |
| **Orion** (AI/ML #2) | Registered candidates (MLflow run, data version, `code_ref`, weights) | Container template, the gate candidates must pass, registry path |
| **Sable** (Security) | Approved sources, signing and hashing requirements, signed-manifest tool | Release records, digests, promotion audit log, manifest fields |
| **Sol** (Data Eng.) | Shared IDs (week 1), sensor and schema change samples for the replay | Schema-change gate results |

### 6.5 Risks and mitigations

| Risk | Mitigation |
|---|---|
| Lumi's limits arrive late | Agree a stub limit table in week 0 and version it (`limits_v1.csv`) |
| ID mismatch with Vega, Sable and Lumi | One ID convention in `data_contract`, plus a CI check that rejects unknown IDs |
| A single average threshold promotes a storm-missing model (R07) | Gate per variable, with the rain gate protected; never use one average score |
| Mutable tags change the deployed model | Deploy only by digest; image and weights digest pairs in the registry |
| A rollback test that stops at startup | Time rollback through to national receipt (T+150) |
| Physics (MPI/HPC) cannot be shown in a small container | Cover it in the report; demo with an AI or toy model and state the scale |
| No Azure quota or Key Vault on the student subscription | Run locally or on GitHub-hosted CPU runners; use a local signature as fallback (with Sable); keep the EU region as a parameter |
| Contested 07:50 cutoff vs the 08:30 deadline | Release windows never overlap 06:50–08:30, or the equivalent for each cycle; flag the timing conflict to Iris and Sol |

### 6.6 Answers to Kepler's open questions (draft positions)
- **AI parallel duration:** at least one full season (about 3 months, matching physics), **and** a minimum number of heavy-rain events scored within the uncertainty bounds. Patch releases with no change in outputs can be fast-tracked.
- **Storm-eve approval:** a release freeze when a severe-weather alert is active. Only a **rollback** to the last approved release is allowed, decided by the named duty approver (the duty lead with the Head of Research as backup). It is logged in the pipeline as an environment approval, not an e-mail.

---

*Source parts were decoded into a scratch folder; no files in the project were modified other than creating this report.*
