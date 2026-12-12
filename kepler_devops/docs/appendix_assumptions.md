# Appendix A: Assumptions (Kepler, DevOps)

Every number below was invented for the demo or estimated. None comes from a case file unless the file is named.

| # | Assumption | Value | Where used | Basis |
|---|---|---|---|---|
| A1 | Minimum scored days before promotion | 90 | `gate.py MIN_DAYS_SCORED` | Mirrors the physics three-month parallel suite (file *releases*) |
| A2 | Science gate compares the point score, not the upper confidence bound | `STRICT_PARAMS = set()` | `gate.py` | Team choice. Strict rain (`{"RR24"}`) would also hold R02 and R06 |
| A3 | Rain MAE limit 7.0 mm at 24 h | 7.0 | Lumi's gate limits | From the case's example row `R07,...,8.2,7.0` |
| A4 | Other limits (RR24@48 h 8.5 mm, T2M@24 h 1.6 °C, T2M@72 h 2.4 °C, WS10@24 h 2.0 m/s) | as listed | `gate_limits_Lumi_DEMO.csv` | Invented; Lumi to agree with forecasters |
| A5 | Product validity window | 12 h | `signing_policy_Sable_DEMO.json` | Invented; three cycles' overlap |
| A6 | Release windows (02:45–04:30, 08:45–10:30, 14:45–16:30, 20:45–22:30 UTC); promotions only in the 06 and 12 windows | as listed | `release_windows.csv` | Products due at T+150, plus 15 min margin; rollback any time |
| A7 | Physics numerics tolerance | 1e-6 relative | `ci_test_results.csv` | Invented |
| A8 | Toy EMU model = persistence + bias | bias T2M +0.4, RR24 −1.5, WS10 +0.2 | `model/weights_EMU-3.json` | Stands in for the real network; the science is not evaluated |
| A9 | All digests except EMU-3's weights and R06's image are placeholders | `sha256:c0ffee…`, `sha256:e1a…` | registries | Only EMU-3 has a real artefact in the demo |
| A10 | Release, run, candidate, event, approver IDs and dates in 2027 | R01–R10, AI0601…, EMU-1…5, EV04/05/11 | all `_DEMO` files | Synthetic; the AI0601 and EV04 rows are copied verbatim from the case |
| A11 | Monthly cost of the release tooling | ≈ €5.9 | `pricing_estimate.csv` | List-price estimates to confirm in the Azure Pricing Calculator |
| A12 | Who may decide a rollback | duty lead for any release; also whoever may promote that kind of release | `rollback.py ROLLBACK_RIGHTS` | Team choice; the Head of Computing cannot roll back an AI release |
| A13 | Self-review in the demo | allowed only with `allow_self_review`, recorded as `self_review=true` | `promote.py`, `release.yml` | One-person demo; production ticks *Prevent self-review* on the `operations` environment |
