# Demo script: 5–8 minutes (Kepler, DevOps)

Case brief: *"Show a blocked and a promoted version in the pipeline log, then the release behind one forecast."*
Run the commands from the `kepler_devops` folder. Have the GitHub Actions pages open in browser tabs.

| Time | Show | Say |
|---|---|---|
| 0:00–0:45 | Diagram 2 (`environments_gates.mmd`) | "Today a model is approved by e-mail and AI weights are copied with scp. One path for physics and AI: five gates, each reading a teammate's file." |
| 0:45–2:00 | GitHub Actions run **R07** stopped at *2. Release gate*, log line `R07: hold - RR24@24h score 8.2>7.0` | "Its unit tests pass. It got worse on rain. One average score would have promoted it. Nothing was built." |
| 2:00–3:15 | Run **R06**: waiting for approval on `operations` → approve → promoted; job summary with the image digest | "A named reviewer replaces the e-mail. We record the image digest, never a tag." |
| 3:15–4:00 | Terminal: `python scripts/window.py 2027-03-08T08:00Z` (refused), then `09:00Z` (allowed) | "No promotion while the 06:00 products are going out." |
| 4:00–5:00 | Terminal: run the image with tampered weights (command below) → `digest mismatch` | "The container checks its own weights at start-up. This is the swap Security planted." |
| 5:00–6:15 | Terminal: `python scripts/rollback.py R09 EV11` | "Back to R06. Only still-valid products are withdrawn, and each endpoint is told what replaces them. 28 minutes to Austria, but Poland never got the replacement (the warning line), and R06 itself was back after 330 minutes, but detection was after delivery, which is why the start-up check matters." |
| 6:15–7:15 | Terminal: `python scripts/trace.py EP-AT AI0604` and `python scripts/manifest.py AI0604 --now 2027-04-03T08:12Z` | "Any national receipt traces back to the build, the training run and the inputs. The manifest is signed and expires." |
| 7:15–7:45 | `python -m pytest tests -q` | "All gates are covered by tests that run on every release." |

Tampered-weights command (Git Bash, from `kepler_devops`; the image digest is in `kepler_outputs/release_registry.csv`, row R06):

```bash
sed 's/"T2M": 0.4/"T2M": 9.9/' model/weights_EMU-3.json > /tmp/tampered.json
MSYS_NO_PATHCONV=1 docker run --rm -v "$(pwd -W)/inputs/Sol_DataEngineer:/in:ro" \
  -v "$(cygpath -w /tmp/tampered.json):/app/weights_EMU-3.json:ro" danubia/emu:b06 \
  --input /in/observations_Sol_DEMO.csv --out /tmp/x.csv --run-id DEMO
```

## Recorded GitHub Actions runs (open these tabs before the demo)

| Run | Outcome | Link |
|---|---|---|
| Release R07 | Blocked at the gate: `R07: hold - RR24@24h score 8.2>7.0`; build and promote skipped | https://github.com/ChiriacPetrica/danubia-kepler-devops/actions/runs/48963455215 |
| Release R06 | Tests → gate → build + reproduced run → promote after reviewer approval (simulated 2027-03-08T09:00Z). Recorded before the reviewer fix: re-run with `allow_self_review` ticked so the summary shows submitter, reviewer and self-review | https://github.com/ChiriacPetrica/danubia-kepler-devops/actions/runs/48963854232 |
| Rollback R09 → R06 | Plan → execute after duty-lead approval; log row RB01, 28 min to replacement receipt (recorded before the per-endpoint fix: re-run to show the EP-PL warning) | https://github.com/ChiriacPetrica/danubia-kepler-devops/actions/runs/48963626354 |
