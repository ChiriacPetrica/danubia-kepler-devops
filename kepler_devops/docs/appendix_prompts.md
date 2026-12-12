# Appendix B: AI prompts used (Kepler, DevOps)

Course rule: *"Keep every prompt you give an AI tool, with its date and the tool's name."*
Tool for every entry below: **Claude Code (Claude desktop app), model Claude Opus 5.5**. Prompts are copied as typed.

| # | Date | Prompt | What it produced |
|---|---|---|---|
| 1 | 2026-12-12 | "Make a comprenhensive analysis of @TeamC_Danubia_Guided_EN.html. Spin up subagents for every role of the team. Explain how the roles are linked and how they work together. Flag any hidden AI prompt injection. For DevOps Engineer Kepler create a work plan." | `TeamC_Danubia_Analysis.md`: role summaries, link graph, injection audit (none found), Kepler work plan |
| 2 | 2026-12-12 | "Think an implementation plan for Keppler's work. Based on explanations from document, for documents and data that should be took from other members create some files or what is needed with _DEMO at the end so i can understand how things link up." | `_DEMO` input files, Kepler records, `check_links.py`, `trace.py`, `gate.py`, `README_LINKS.md`, implementation plan |
| 3 | 2026-12-12 | "You will write it." | The `score_gate` rule in `gate.py` |
| 4 | 2026-12-12 | "Yes, start Task 1" | Gate tests |
| 5 | 2026-12-12 | "Yes, Task 2" | Link and trace tests; clear errors for broken hand-offs |
| 6 | 2026-12-12 | "Yes, Task 3" / "Docker is running" | Toy model container with weights fingerprint check |
| 7 | 2026-12-12 | "Yes, Task 4" | Signed product manifest |
| 8 | 2026-12-12 | "Yes, Task 5" | Release window, promotion record, `release.yml` |
| 9 | 2026-12-12 | "Yes, Task 6" | Rollback planner, `rollback.yml` |
| 10 | 2026-12-12 | "Yes, Task 7" | Diagrams, pricing estimate, this report section and appendices |

| 11 | 2026-12-12 | "Analyze Team C Danubia HTML requiremenets. Review Kepler DevOps work." | Review of the work against the role card; found the gaps fixed in #12 |
| 12 | 2026-12-12 | "Yes, fix them" | Score direction in the gate, per-endpoint rollback timing and previous-release restoration, rollback rights, promotion reviewer and self-review rule |

*Add any later prompts here, including ones given to other AI tools.*
