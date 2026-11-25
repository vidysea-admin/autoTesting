# Manifest - review-learned-workflows (T-206 supporting repair: the FlowSpec review page shows each learned workflow)

Status: ready-for-check
**Fix cycle:** 0
**Contract:** Contract: none covers this yet; criteria from the approved revised plan (D-153). Related and kept intact: the ui contract U10 (the page, its cold state and the two-way gate) and U5 (every project-derived string escaped); the review-gate contract R1-R3. `/checker` folds the new rows.
**Goal task:** T-206 (evidence-only acceptance; this repair supports its review step)
**Dual check:** no (display only; no signing, grant, schema, run or write path changes)
**Persona walk:** skip (the checker re-opens the 17-flow archive in visible Chrome under the plan's step 5; no new navigation path)
**Issues addressed:** none
**Executor:** claude-opus-main (maker built and fixed in place; fresh checker judges)
**Base SHA:** 33a27f8a (serving commit; branch `fix/review-learned-workflows`, worktree `.work/review-learned-workflows`; master merged in at 58e5a1bf)
**Code SHA:** beec50e4 (code); manifest commit follows it
Plan of record: `.work/review-learned-workflows/.work/review-plan-revised.md` (prior REVISE: `review-plan-prior-verdict.md`), decisions D-152, D-153, D-154.

## Criteria (from the approved revised plan)
- **C1 - one disclosure per flow, each distinguishable when collapsed.** Native `details/summary` inside the existing review card; the collapsed summary carries the one-based flow position, name, step count, a safe flow id and the ordered route sequence, plus the flow exit when recorded. Same names, same lengths and same end routes stay individually identifiable; where the id must be withheld, the position still separates them.
- **C2 - each step binds its own screen, expectation and source.** The screen acted on comes from `Step.screen_id` and its `Screen.url_pattern`; a navigation step uses its recorded target, never the pre-action screen. The expected URL/text/DOM/visual/network categories and the source id with its locator (including the exact crawl edge) and timestamps (including zero) shown for a step are that step's own.
- **C3 - absence is stated, never invented.** A step with no expectation says "No expected result recorded", one with no source says "No source recorded", a missing screen reference says "Unknown screen"; nothing is guessed.
- **C4 - privacy.** Project-scoped secrets, userinfo, query values, fragments, fill values, notes, narration and raw HTML never reach the page; text is escaped; no navigable link or image inside a disclosure; a withheld id or route is labelled as withheld, and two private ids that mask identically stay distinct by position.
- **C5 - the page stays read-only and keeps its states.** GET writes nothing to the stored FlowSpec and creates no run or signature; the cold page (no FlowSpec), the unknown-project 404, the approve and request-edit gate, the Generate button rule and the refusal pages behave as before.
- **C6 - the real 17-flow archive renders faithfully.** 17 summaries all distinct, 43 steps in stored order; in `flow_1d01473fcd20`, step 2 shows the University Selection click, acted on /dashboard, expected /career-quest/university-selection and the crawl source with `edge_1b4c161d0f61` together, and step 3 says no expected result was recorded.

## What changed
- `src/autotester/ui/routes_learn.py` (299 lines) `flowspec_page` / `_learned_card`: replaces the two-column flow table with one disclosure per flow; builds the screen lookup once (`Counter` marks a duplicated screen id "Ambiguous screen" instead of guessing) and shares one project-scoped `SecretStore` redactor; unavailable credentials return the 503 "Workflow review unavailable" page (fail closed, no unscrubbed fallback); screens table, review note and reviewer name go through the same scrub.
- `src/autotester/ui/routes_product_map.py` (210 lines): the pure markup beside `_journey_html`: `learned_flow_html`, `_step_html`, `_expectations`, `_source_html`, `review_text`, `review_route`, `_identifier`, `_pattern`. Reuses `core.urls.screen_url_pattern`, `core.path_pii.safe_path`, `core.redact.mask_pii`.
- `src/autotester/ui/theme.py` (201 lines) `page` / `_sidebar_html`: optional keyword `active_label` so the sidebar shows the page's already-scrubbed project name.
- `tests/test_ui_learn.py` (300 lines, existing review test group extended in place) and `tests/test_ui_learn_guard.py` (86 lines): see Tests below. The pre-existing generate and gate cases are kept (the three gate and refusal cases are parametrised into two).
- No new module, no schema change, no contract-file edit. Function bodies are all under 50 lines; no `*_v2`/`*_new` file.

## Verification scope
Policy-Version: proportional-verification/2026-11-22.19
Tier: M (a presentation repair on an owner-visible gated page that handles scrubbing; no run, signing, schema or release path). `tick.mjs --route master..HEAD` -> `{"floor":null,"dual":false,"rules_fired":[]}` (computed after master was merged in; no floor applies).
Round: 5 files, 6 criteria, est 15 min - one display module, two test files, one theme keyword
SERIAL: tests and probe wait on the one display change they all judge (single builder, one shared route and page)
mutant-cap-raise: the brief requires one falsification per testable criterion (C1-C5); C6 is the probe
Owners: ui-review-page (routes_learn.py, routes_product_map.py, theme.py, the two test files), one builder
Base / checked state: 33a27f8a / beec50e4, clean tree
Gate answers: none apply (no crawl, case generation, provider call, signing, grant, release or project-data mutation).
Affected tests / full-suite trigger: `shard_suite.py --affected master..HEAD --with-goldens --list` returns `integration-required` (a changed `theme.py` is imported through `cli` by `tests/conftest.py`: 654 files at full depth). The unit run was therefore scoped with `--affected-depth 2` (117 files; list at `.work/plan-d155/files-d2.txt` in the main tree) and run by named files under `suite_lock`: **1608 passed, 3 skipped, 1 failed** in 876 s. The one red is `tests/test_ui_auth_groups.py::test_au14_every_route_has_a_policy_row` (6 `/novnc` routes lacking a policy row); it is already recorded red on `c1621bc1` in `qa/checkpoints/baseline-reds.md:92` and no file of this unit adds a route. No full suite was run by the builder.
Tests[C1]: tests/test_ui_learn.py::test_the_flowspec_page_shows_what_the_system_thinks_it_learned, tests/test_ui_learn.py::test_private_ids_and_step_evidence_on_a_reconciled_draft - two same-name same-length flows with the same exit route are told apart by position, id and route sequence; two private ids that mask alike stay distinct by position
Tests[C2]: tests/test_ui_learn.py::test_the_flowspec_page_shows_what_the_system_thinks_it_learned - step 2 of the selected flow carries click, "Acted on /dashboard", "Expected URL /career-quest/university-selection", crawl_demo and edge_1b4c161d0f61, and the other flow's edge_112233445566 is absent from it
Tests[C3]: tests/test_ui_learn.py::test_the_flowspec_page_shows_what_the_system_thinks_it_learned, tests/test_ui_learn.py::test_private_ids_and_step_evidence_on_a_reconciled_draft - "No expected result recorded", "No source recorded", "Unknown screen", t_start=0 shown as 0s
Tests[C4]: tests/test_ui_learn.py::test_private_ids_and_step_evidence_on_a_reconciled_draft, tests/test_ui_learn_guard.py::test_private_legacy_review_with_missing_or_restored_credentials - a declared fake secret, userinfo, query, fragment, fill value, note, narration and an HTML-sensitive name are absent or escaped; no `a`/`img` in a disclosure; missing credentials give the 503 page
Tests[C5]: tests/test_ui_learn.py::test_the_flowspec_page_shows_what_the_system_thinks_it_learned (stored FlowSpec equals the seeded one after GET; draft without classified flows shows no Generate), tests/test_ui_learn.py::test_the_flowspec_page_of_a_project_with_no_flowspec_says_so_without_erroring, tests/test_ui_learn.py::test_the_flowspec_page_404s_an_unknown_project, tests/test_ui_learn.py::test_the_gate_records_each_signed_review, tests/test_ui_learn.py::test_refused_reviews_preserve_the_draft
Tests[C6]: `.work/plan-d155/archive_probe.py` (main tree, scratch, not committed) renders the stored archive `.work/review-learned-workflows/.work/archive-flowspec.json` through the real authenticated-off GET and compares it with the stored artifact; result pasted below. The visible-Chrome reopening of the same archive is the checker's (plan step 5).
Sibling: src/autotester/ui/routes_product_map.py `_journey_html` (the product-map journey, unchanged) - not affected: `tests/test_ui_product_map.py` passed in the 117-file run
Pre-check[C1]: 58e5a1bf uv run pytest tests/test_ui_learn.py tests/test_ui_learn_guard.py -> 16 passed, 1 warning t=13 blobs=tests/test_ui_learn.py:6f4305a,tests/test_ui_learn_guard.py:1eb9cc6
Pre-check[C2]: 58e5a1bf uv run pytest tests/test_ui_learn.py tests/test_ui_learn_guard.py -> 16 passed, 1 warning t=13 blobs=tests/test_ui_learn.py:6f4305a,tests/test_ui_learn_guard.py:1eb9cc6
Pre-check[C3]: 58e5a1bf uv run pytest tests/test_ui_learn.py tests/test_ui_learn_guard.py -> 16 passed, 1 warning t=13 blobs=tests/test_ui_learn.py:6f4305a,tests/test_ui_learn_guard.py:1eb9cc6
Pre-check[C4]: 58e5a1bf uv run pytest tests/test_ui_learn.py tests/test_ui_learn_guard.py -> 16 passed, 1 warning t=13 blobs=tests/test_ui_learn.py:6f4305a,tests/test_ui_learn_guard.py:1eb9cc6
Pre-check[C5]: 58e5a1bf uv run pytest tests/test_ui_learn.py tests/test_ui_learn_guard.py -> 16 passed, 1 warning t=13 blobs=tests/test_ui_learn.py:6f4305a,tests/test_ui_learn_guard.py:1eb9cc6
Pre-check[C6]: 58e5a1bf python .work/plan-d155/archive_probe.py <worktree> <archive-flowspec.json> -> green: 17 flows, 17 distinct summaries, 43 steps, orders match, step 2/3 as required, file unchanged, no run dir (output below) t=8 blobs=tests/test_ui_learn.py:6f4305a
Falsification[C1]: copy outside the repo (scratchpad `mut-run`, outside the VS Code workspace on purpose: bulk .py copies inside it spawn hundreds of rg.exe). Edit: the "Flow {position} ·" label removed from the summary. Baseline 16 passed; after the edit `test_private_ids_and_step_evidence_on_a_reconciled_draft` red on `assert ('Flow 1' in ...)`; restored 16 passed.
Falsification[C2]: edit: "Acted on" prints the step target instead of its screen. Red: `assert 'Acted on /dashboard' in 'click role=link[name="<name>"] >> nth=0 Acted on role=link[name="<name>"] ...'` in `test_the_flowspec_page_shows_what_the_system_thinks_it_learned` (3 failed, 13 passed).
Falsification[C3]: edit: the "No expected result recorded." paragraph emptied. Red: `assert 'No expected result recorded' in 'click Filters Acted on /career-quest/university-selection No source recorded.'` (1 failed, 15 passed).
Falsification[C4]: edit: the `_identifier` withhold guard removed. Red: `assert 'one@example.test' not in '<!doctype h...'` in `test_private_ids_and_step_evidence_on_a_reconciled_draft` (1 failed, 15 passed).
Falsification[C5]: edit: `flowspec_page` saves a changed FlowSpec on GET. Red: `assert FlowSpec(...) == FlowSpec(...)` in `test_the_flowspec_page_shows_what_the_system_thinks_it_learned` (1 failed, 15 passed).
Falsification[C6]: the probe is the check; run against the C2 mutant it reports `acted_dashboard: false` (not re-run for this manifest; C2's pytest falsification covers the same line).
Lint: `uv run ruff check src tests scripts` in the worktree (PYTHONPATH to its src) -> All checks passed!. File and function sizes: 299, 210, 201, 300, 86 lines; no function over 50 lines (AST count). `uv run autotester doctor` on master after the merges reports only the three repo-root clutter items (`at113-fixture-*`, `HANDOFF.md`, `pytest-of-unknown`), none from this unit.
Metrics: start=2026-11-25T11:50:00Z end=2026-11-25T15:30:00Z wall_min=220 agent_min=unavailable blocked_min=170 suite_runs=0 repeat_runs=0 mutations=5 cycle=0 resumes=0 tokens=unavailable policy=proportional-verification/2026-11-22.19 check_s=unavailable mutants=5 defects_unit=0 defects_6c=0 tests=16 tests_min=1

## How to verify (commands + expected)
- `uv run pytest tests/test_ui_learn.py tests/test_ui_learn_guard.py` -> 16 passed.
- `uv run ruff check src tests scripts` -> All checks passed!
- Archive: open `/projects/<slug>/flowspec` for the 17-flow archive in visible Chrome; 17 collapsed summaries, all different; open `flow_1d01473fcd20`: step 2 click University Selection, acted on /dashboard, expected /career-quest/university-selection, source with `edge_1b4c161d0f61`; step 3 "No expected result recorded".

## Actual outputs (from maker's own run)
Mutation run (one edit at a time, 2 files, outside the repo): see Falsification lines above; the log is `.work/plan-d155/mutants.log` in the main tree. Affected-set run: `.work/plan-d155/run-d2.log` (1 failed = baseline red, 1608 passed, 3 skipped).
Archive probe, trimmed: status 200; flows 17; distinct_summaries 17; steps 43; orders_match true; all_collapsed true; file_unchanged true; runs_created []; selected_step2 {click, acted_dashboard, expected, edge, crawl_src all true}; selected_step3_no_expected true; no_links_in_flows true; per_flow_edge_unique 17 (full JSON: `.work/plan-d155/archive-result.json` in the main tree). The two-file pytest ran directly because the shared suite lock stayed held by another session past the 900 s wait; 16 tests, 13 s, no heavy load.

## Capability coverage (each new claim -> its isolating falsification)
| Criterion | capability | the check that covers it | the falsifying edit | observed |
|---|---|---|---|---|
| C1 | one distinguishable disclosure per flow | tests/test_ui_learn.py::test_private_ids_and_step_evidence_on_a_reconciled_draft (`Flow {position}` in the summary) | drop the position label | 16 passed before; red on `assert ('Flow 1' in ...)` after |
| C2 | the step's own screen is shown | tests/test_ui_learn.py::test_the_flowspec_page_shows_what_the_system_thinks_it_learned | "Acted on" shows the target | red on `assert 'Acted on /dashboard' in ...` |
| C3 | an absent expectation is stated | same test, `No expected result recorded` | empty the statement | red on `assert 'No expected result recorded' in ...` |
| C4 | a private id never reaches the page | tests/test_ui_learn.py::test_private_ids_and_step_evidence_on_a_reconciled_draft | remove the id withhold guard | red on `assert 'one@example.test' not in ...` |
| C5 | GET leaves the stored FlowSpec untouched | same test as C2 (`store.load_flowspec() == spec`) | save a changed spec on GET | red on `assert FlowSpec(...) == FlowSpec(...)` |
| C6 | the real archive renders faithfully | `.work/plan-d155/archive_probe.py` | the C2 edit | probe reports `acted_dashboard: false` (see Falsification[C6]) |

## Live browser evidence
SKIP - the visible-Chrome reopening of the 17-flow archive (plan step 5) is left to the checker; the maker did not drive a browser. Server-side render of the same archive through the real GET is C6 above. Changed paths that make this UI-touching: `src/autotester/ui/routes_learn.py`, `src/autotester/ui/routes_product_map.py`, `src/autotester/ui/theme.py`. Deployed behaviour is tracked separately from this local acceptance (plan step 5).

## Status: ready-for-check
