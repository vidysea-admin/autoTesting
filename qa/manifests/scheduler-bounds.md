# Manifest — scheduler-bounds
**Contract:** qa/contracts/team-schedule.md TS8 (a) one computation across the manual launcher, the pre-enqueue gate and the dry-run preview; (b) a limits shortfall refuses naming the limit, boundary tests both sides; (c) growth past the signed limits refuses, shrinking back proceeds with the signed row's bytes unchanged; (d) the worker rechecks at start. TS8(e) and TS8(f) are proposed, not in the contract yet (see CONTRACT-NOTE lines).
**Goal task:** none (D-162 / D-155 plan Lane 4 item 2; no `.goal/goal.json` row names it)
**Dual check:** required
**Date:** 2026-11-25
**Fix cycle:** 0
**Persona walk:** skip (backend-only: no screen touched)
**Issues addressed:** none searched into the ledger beyond D-162; AT-1354 and AT-1421 deliberately not folded in (brief).
**Executor:** claude-sonnet-subagent (maker-side builder; never PASSes)
**Executor rationale:** a bounded in-place change to three scheduler-side stages plus one shared helper in `run_gates`, built test-first.

## What changed
Base 61f6402b, code HEAD b6ac0399 (manifest commit follows). 9 files, +584 -45.
- src/autotester/stages/run_gates.py:71-76 — `live_case_request(cases)`: the ONE request (`CrawlBounds(max_actions=sum(action_cost), wall_clock_s=wall_clock_request_s)`, `probe_request`) a live-case run makes. `require_live_case_approval` (the manual launcher's check) now calls it. The last lines of the file bind the launcher's own functions into the scheduler gate (see TS6 note).
- src/autotester/stages/schedule_gate.py:80-160 — `request_refusal(project, store, secrets, read_only=False)`: same `planned_cases`, same `require_declared_values` account keys, same `require_live_case_approval` (real gate) or the read-only twin `_preview_cover` (dry-run preview, production projects, `require_project_approval` over the same request). No fixed 200/600, no `CrawlBounds()` default, no implicit 0. `limits_refusal` turns the consent shortfall text into `limits_short: ... actions needs N, approved M (short by K); ...` taking the widest approved row per limit. `NO_CASES` = zero runnable cases, refused before any queue entry. `credential_gate` = `refusal_for(...) or request_refusal(...)`.
- src/autotester/stages/schedule_wiring.py — `real_preview` asks `refusal_for or request_refusal(read_only=True) or owner refusal`; the old `_production_refusal` (fixed bounds) and its imports are deleted.
- src/autotester/stages/scheduler.py:53,164 — only the outcome lines: `REFUSED_STATES = ("limits_short:", "no_cases:")`; a gate string with that prefix is recorded `SlotOutcome.REFUSED`, every other gate string keeps `blocked_no_credentials`. The closed `SlotOutcome` set is unchanged; no schema file touched.
- tests: new `tests/test_schedule_bounds.py`, `tests/test_schedule_bounds_worker.py`, `tests/schedule_bounds_support.py`; edited `tests/test_schedule_gate.py` (cases added, `_refuse` patches `run_gates.covering_approval`) and `tests/test_schedule_gaps.py` (two preview tests get one case: a no-case project now reads `no_cases`, TS8(f)).

## Why the bind (TS6 import guard)
`tests/test_schedule_tick.py::scheduler_side_violations` forbids the scheduler-side modules from reaching `execute` / `browser.session`, lazy imports included. `run_gates` reaches both, so `schedule_gate` cannot import it. `schedule_gate` therefore holds a `LiveCaseChecks` bundle (`bind_live_case_checks`), filled at import time by the last lines of `run_gates.py`. Unbound it fails CLOSED with `approval_required: the run launcher is not loaded ...` (test `test_an_unbound_gate_fails_closed_instead_of_inventing_a_request`). Measured: importing `autotester.cli_schedule`, `schedule_wiring`, `ui.routes_schedule` or `autotester.cli` each already loads `run_gates` in the same process, so the real tick, the server and the CLI dry run are bound. TS6 guard result unchanged: the only violation stays `store.mongo_routes -> browser.profiles`. The typed request is `tuple[Any, int]` because the AST grep test forbids the name `CrawlBounds` in the scheduler files.

## Verification scope
Policy-Version: proportional-verification/2026-11-22.19
Tier: M (route output below says floor null, dual false; the brief requires a dual check: consent-gate change, security).
dual-trigger: security src/autotester/stages/schedule_gate.py:128
slow-plan: the round cannot be smaller: one consent computation shared by three paths with six criteria, a TS6 import-guard conflict solved by a bind, and the suite lock held 95 min by other units' runs
mutant-cap-raise: six criteria (TS8 a-f) each need an isolating mutation; e2 is the second half of TS8(e) (probes and keys)
Round: 9 files, 4 criteria + 2 proposed (a, b, c, d, e, f), est 4 h
Base / checked state: 61f6402b / HEAD b6ac0399 (code; manifest commit follows)
Route: `node C:/Users/Lenovo/.claude/skills/maker/tools/tick.mjs --route 61f6402b..HEAD --root <wt>` -> `{"floor":null,"dual":false,"rules_fired":[]}` (run before the manifest commit; the brief's dual requirement stands regardless)
Gate answers: none; Umesh's D-161/D-162 answers cover the unit.
Affected tests / full-suite trigger: `shard_suite.py --affected` went integration-required (broad imports), so a hand-built behaviour-scoped set of 31 files: all `test_schedule_*`, `test_cli_schedule`, the run-launcher and approval tests, approve CLI, consent, probe-floor, credential-run, live-case approval and acceptance ta08 (command in How to verify). The builder ran no whole-`tests/` run; the checker's tier covers the rest.
Tests[TS8a]: tests/test_schedule_bounds.py::test_manual_preview_and_real_check_ask_for_the_same_request[one|mixed|large], tests/test_schedule_bounds.py::test_a_row_that_fits_the_large_set_lets_the_real_check_through, tests/test_schedule_bounds.py::test_a_small_set_under_a_small_row_is_not_refused_by_a_fixed_200, tests/test_schedule_bounds.py::test_the_scheduler_files_hold_no_literal_or_default_request — a spy records `(actions, probes, wall_clock_s, keys)` on the manual launcher (`prepare_run`), the preview and the real gate over three case shapes; all three equal `request_of` (computed from the launcher's own functions); `large` is asserted above 200 actions and 600 s; an AST grep over `schedule_gate.py` and `schedule_wiring.py` finds no `CrawlBounds`, 200/600 literal or literal request keyword (with self-checks that it catches each)
Tests[TS8b]: tests/test_schedule_bounds.py::test_limits_equal_to_the_request_pass_and_one_short_refuses_naming_the_limit[None|actions|probes|wall clock] — a human-granted production row equal to the request enqueues; one short on each limit records `refused`, names that limit and "short by 1", names no other limit, leaves no queue entry, run directory, browser or connect, and no secret in the detail; test_a_missing_credential_value_keeps_its_own_outcome pins `blocked_no_credentials`
Tests[TS8c]: tests/test_schedule_bounds.py::test_growth_past_the_signed_limits_refuses_and_shrinking_back_proceeds — 10 cases enqueue; 30 more cases refuse (`actions`); retiring the 30 proceeds; `approvals.jsonl` bytes identical before and after
Tests[TS8d]: tests/test_schedule_bounds_worker.py::test_the_worker_rechecks_and_rewrites_the_slot_to_refused[revoke|expire|grow] — an enqueued slot, then the approval is revoked / expires (patched clock) / the case set grows; `routes_runs.tick_runner` refuses at start and `record_worker_end` rewrites the slot to `refused`. The recheck already existed (`routes_runs._run_queued` -> `prepare_run`); this proves it.
Tests[TS8e]: tests/test_schedule_bounds.py::test_limits_equal_to_...[probes] (a row one probe short refuses naming `probes`), tests/test_schedule_bounds_worker.py::test_the_gate_asks_for_the_same_account_keys_the_manual_launcher_passes (non-production, spy equality of keys), and the probes column of the (a) table
Tests[TS8f]: tests/test_schedule_bounds_worker.py::test_a_project_with_no_runnable_case_is_refused_before_any_entry — zero non-retired cases: `refused`, "no cases to run; add or restore a case first", zero consent requests, no queue entry; the preview says the same; `prepare_run` raises `LaunchRefused` "no cases to run"
Tests[extra]: tests/test_schedule_bounds_worker.py dry-run shortfall test (preview names the short limit, read-only: the approvals file is untouched); tests/test_schedule_bounds.py::test_an_unbound_gate_fails_closed_instead_of_inventing_a_request
Sibling: manual launcher src/autotester/stages/run_launcher.py:144 (`prepare_run`) — unchanged, its request now comes from `run_gates.live_case_request`, asserted equal in the (a) table; dry-run preview src/autotester/stages/schedule_wiring.py `real_preview` — changed, same request read-only; pre-enqueue gate `schedule_wiring.real_gate` -> `schedule_gate.credential_gate` — changed; worker recheck src/autotester/ui/routes_runs.py:113-138 (`_run_queued`, `tick_runner`) + `schedule_wiring.record_worker_end` — unchanged, proved by TS8(d)
Pre-check[TS8a]: b6ac0399 `uv run pytest tests/test_schedule_bounds.py` (13 tests incl. unbound test, inside the 31-file set) -> 492 passed, 1 xfailed in the set t=257s
Pre-check[TS8b]: b6ac0399 same set -> 492 passed, 1 xfailed
Pre-check[TS8c]: b6ac0399 same set -> 492 passed, 1 xfailed
Pre-check[TS8d]: b6ac0399 `tests/test_schedule_bounds_worker.py` (6 tests) in the same set -> 492 passed, 1 xfailed
Pre-check[TS8e]: b6ac0399 same set -> 492 passed, 1 xfailed
Pre-check[TS8f]: b6ac0399 same set -> 492 passed, 1 xfailed
Falsification[TS8a]: copy fals/a (git archive of b6ac0399 incl. scripts/, outside the repo) mutation: preview request overridden to `max_actions=200, wall_clock_s=600.0` in schedule_gate.py `_preview_cover`; green 19 passed -> RED 4 failed (the 3 `ask_for_the_same_request` cases, `test_the_scheduler_files_hold_no_literal_or_default_request`) -> restored 19 passed
Falsification[TS8b]: copy fals/b, mutation: `REFUSED_STATES = ("never:",)` in scheduler.py (shortfall recorded `blocked_no_credentials` again); green 19 passed -> RED 5 failed (the actions, probes, wall clock boundary cases, the growth test, the no-case test) -> restored 19 passed
Falsification[TS8c]: copy fals/c, mutation: `planned_cases(store)[:10]` in `request_refusal` (growth never seen by the gate); green 19 passed -> RED 2 failed (the `large` table row, the growth test) -> restored 19 passed
Falsification[TS8d]: copy fals/d, mutation: `record_worker_end` always records `FAILED` (not `refused`); green 19 passed -> RED 3 failed (revoke, expire, grow) -> restored 19 passed
Falsification[TS8e]: copy fals/e, mutation: `live_case_request` returns 0 probes; green 19 passed -> RED 5 failed (the 3 table rows, the probes-short case, the account-keys test); copy fals/e2, mutation: `keys = set()` in `request_refusal` -> RED 1 failed (the account-keys test); both restored 19 passed
Falsification[TS8f]: copy fals/f, mutation: `if False:` in place of `if not cases:`; green 19 passed -> RED 1 failed (the no-runnable-case test) -> restored 19 passed
CONTRACT-NOTE: TS8(e) The scheduler request carries `probe_request(cases)` and the same account keys as the manual launcher. Falsifiable: the spy records `(actions, probes, wall_clock_s)`; three paths equal; a human row with probes one short refuses at the gate naming `probes`. Verify: `uv run pytest tests/test_schedule_bounds.py`.
CONTRACT-NOTE: TS8(f) A schedule over a project with zero non-retired cases records `refused` ("has no cases to run"), zero requests, no queue entry. Verify: same file (the test is in `tests/test_schedule_bounds_worker.py`, see below).
CORE-REQUEST: none
Metrics: start=2026-11-25T14:50:00 end=2026-11-25T19:00:00 wall_min=250 agent_min=unavailable blocked_min=95 suite_runs=0 repeat_runs=1 mutations=7 cycle=0 resumes=1 tokens=unavailable policy=2026-11-22.19

## How to verify (commands + expected)
- `uv run pytest tests/test_schedule_bounds.py tests/test_schedule_bounds_worker.py tests/test_schedule_gate.py tests/test_schedule_gaps.py tests/test_schedule_wiring.py tests/test_schedule_tick.py tests/test_schedule_failures.py tests/test_schedule_catchup.py tests/test_schedule_due.py tests/test_schedule_overlap.py tests/test_schedule_marker.py tests/test_schedule_owner_guard.py tests/test_schedule_routes.py tests/test_schedule_inbox.py tests/test_schedule_advisories.py tests/test_cli_schedule.py tests/test_run_launcher.py tests/test_run_launcher_approval.py tests/test_run_launcher_priorities_approval.py tests/test_run_launcher_retired.py tests/test_team_run_launcher.py tests/test_run_approval_grant_budget.py tests/test_auto_size_budget.py tests/test_approve_cli.py tests/test_approve_cli_bounds.py tests/test_approval_prod_gate_paths.py tests/test_consent_followups.py tests/test_probe_floor_matches_runtime.py tests/test_credential_run_approval.py tests/test_ui_runs_live_case_approval.py tests/acceptance/test_ta08_schedule_to_report.py` (no CLI `-q`) -> 492 passed, 1 xfailed
- `uv run ruff check src tests scripts` -> All checks passed
- `uv run autotester doctor` -> 2 violations, both `docs/SNAPSHOT.md` stale (stale-generated, stale-committed); the same two at base 61f6402b, so not caused by this unit; no file-too-long (largest edited source 297 lines)

## Actual outputs (from maker's own run)
- Affected set at b6ac0399 (suite lock, old CLI, exclusive): `492 passed, 1 xfailed, 11 warnings in 257.64s`. TS6 guard `test_the_only_scheduler_side_violation_is_the_known_redactor_edge` passes (`['autotester.store.mongo_routes -> autotester.browser.profiles']`).
- Falsification, one `unit_run.py` hold, copies of `git archive b6ac0399` under scratchpad/fals/{a,b,c,d,e,e2,f} (module path asserted to be the copy's own `src`): pasted green/RED/restored counts are in the Falsification lines above; each test file run is `tests/test_schedule_bounds.py tests/test_schedule_bounds_worker.py` (19 tests).
- Line counts: schedule_gate.py 161, schedule_wiring.py 217, scheduler.py 297, run_gates.py 148; tests: test_schedule_bounds.py 170, test_schedule_bounds_worker.py 115, schedule_bounds_support.py 159.

## Capability coverage (each new claim -> its isolating falsification)
| Criterion | capability | the check that covers it | the falsifying edit | observed |
|---|---|---|---|---|
| TS8(a) | gate, preview and manual launcher ask the same request | spy table over 3 shapes + AST grep | preview forced to 200/600 | red 4 failed / green 19 passed |
| TS8(b) | a shortfall is `refused` naming the limit | boundary tests, 4 cases | `REFUSED_STATES` emptied | red 5 failed / green 19 passed |
| TS8(c) | growth refuses, shrink proceeds, row bytes unchanged | growth test | gate sees only the first 10 cases | red 2 failed / green 19 passed |
| TS8(d) | worker recheck rewrites the slot to `refused` | 3 late-change tests | `record_worker_end` records `failed` | red 3 failed / green 19 passed |
| TS8(e) | probes and account keys equal the launcher's | table probes column, probes-short case, keys test | probes 0 / keys empty | red 5 and 1 failed / green 19 passed |
| TS8(f) | zero cases refused before any entry | no-runnable-case test | zero-case guard removed | red 1 failed / green 19 passed |

## Live browser evidence
Not UI-touching: no surface changed; no live run, crawl or real credential used (made-up `DEMO_USER` value in a temp `.env`, test signing key, socket connects blocked and asserted zero).

## Things the checker should look at
1. The bind (`bind_live_case_checks`, called at the bottom of `run_gates.py`) is the TS6-compatible way for the scheduler gate to reach the launcher's own request. A process that never imports `run_gates` fails closed; measured: every real entry (CLI, server, `schedule_wiring`) imports it. If the checker prefers an explicit parameter instead, that is a larger signature change across `real_gate` callers.
2. Refusal kind is a string-prefix signal (`REFUSED_STATES` in scheduler.py) rather than a typed carrier, to avoid touching `schema/`. Any new gate string must start with `limits_short:` / `no_cases:` to be recorded `refused`.
3. Non-production projects with credentials mint their own row sized to the request (`_credential_approval`), so a shortfall cannot occur there; (b) and (c) are tested on production projects with human-granted rows. The account-keys test is non-production.
4. The new tests are split over three files because `autotester doctor` caps a file at 300 lines; the contract names only `tests/test_schedule_bounds.py`. TS8(d)-(f) live in `tests/test_schedule_bounds_worker.py`, the shared world in `tests/schedule_bounds_support.py` (not a test module).
5. `tests/test_schedule_gate.py` and `tests/test_schedule_gaps.py` were edited: they relied on a project with no case passing the gate, which TS8(f) now refuses.
6. `docs/SNAPSHOT.md` doctor staleness is pre-existing at base; not regenerated here.
7. `tick --route` reported tier null and dual false for this diff; the brief asked for `Dual check: required` with a security trigger on `schedule_gate.py:128`, kept as instructed.

## Status: ready-for-check
