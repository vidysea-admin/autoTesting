# PLAN gate — Group 12 "Report parity" (T-221..T-228), maker plan gate

**Asked:** 2026-11-14 · **Owner:** Umesh · Artifacts: `docs/intent.md` (O22-O27), `docs/spec.md` (R90-R105), `docs/plan.md` ("Group 12 build units"). Built on D-137 item 6 and D-155 (2026-11-25, priority 2). The approved text is lines 165-240 of `C:/Users/Lenovo/.claude/plans/check-like-what-all-glittery-moth.md`. Contract `qa/contracts/report-parity.md` is written by `/checker` after this gate.

## What Group 12 will build (plain language)
One report row per real problem, in the shape of the team's own reports: role, screen, numbered steps, the exact words on screen (300 characters at most, scrubbed), what should have happened, a suggestion, a severity, evidence and a count. The report page shows the P0 banner first and then every P1 and P2 row, filterable by role, with xlsx and CSV exports in the team's column order. A model may write the title, suggestion and proposed severity on the test demo accounts only. The team's dated issue list is compared one to one (still open, not seen, not checked) and never counted as fixed without a re-check. A button and a command start the cross-role checks that already exist. A scheduled run's report reaches "My reports", and one real report email is sent.

## Not built here
The CEO benchmark (T-218), blind human comparison (T-136), further role accounts and the new checks of waves 2c and 2d: deferred by D-155 (owner direction, 25 Nov). Error capture is Group 13 (`plan-approved-g13.md`); its error list feeds T-222.

## User types
`dev` (run view to failing row, 3 steps), `tester` (report to filter by role to export), `lead` (banner and P1/P2 counts in 2 steps). Persona walks cover 1-2 types per unit (`internal-tool`).

## Assumptions the docs builder made (the owner's approved text does not state them)
- Task ids T-221..T-228 and the split of the approved text into eight units are the builder's; the approved text names the parts, not the units.
- The new files are only those the approved text lists (prompt file, one wording module, one CLI module, one loader); every other change is in place.
- The "Further Studies" project (decision 5 of the approved text) is a separate onboarding and is not planned here.

## Answer
Approved -- Umesh, 2026-11-14 (chat), recorded as D-137 item 6; re-scoped into the current build by D-155 on 2026-11-25.

Answered: 2026-11-14 — intent APPROVED (O22-O27, the six outcomes of the report-build plan) — Umesh, chat; D-137 item 6 (`docs/DECISIONS.md`, `Approved-by: Umesh (chat 2026-11-14, verbatim quotes above)`): "yes for all", the plan section "Report build" approved with all six of its decisions
Answered: 2026-11-14 — spec APPROVED (R90-R105, the rows of the approved report standard; the new files the spec lists are approved by the same "yes for all", D-137 item 6) — Umesh, chat; D-137 item 6: "yes for all"
Answered: 2026-11-25 — plan APPROVED (units T-221..T-228 in dependency order, built now, priority 2) — Umesh, chat; D-155 (`Approved-by: Umesh (chat 2026-11-25, plan approved; verbatim quotes above)`): "build plan keeping all these along with the priority"; What 2 of D-155: "Proper reporting. The Group 12 report plan approved in D-137 item 6, built now."
