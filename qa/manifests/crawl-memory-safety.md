# Manifest - crawl-memory-safety (D-136, X23-X25)

## Status: ready-for-check
**Fix cycle:** 0
**Contract:** qa/contracts/explore.md X23, X24, X25 (D-136, Umesh 2026-11-13; cause: crawl `crawl_01M7AATSQ41082NK2JXF8WK2KT` aborted when the Windows host ran out of commit). Unit brief: crawl-ai-values wave, unit 4.
Criteria: `x23-crash-location`, `x24-dead-browser`, `x25-bound-and-stop`, `x25-reader`
**Issues addressed:** none
**Dual check:** no (no security, auth, tenancy or production-write trigger: stage logic over stub-proven crawl bounds; no credential, no write path, no store schema touched)
**Persona walk:** skip (no UI change; `cli_crawl.py`, `ui/`, `schema/project.py`, `explore_consent.py` untouched, another builder owns them)
**Executor:** claude-sonnet-subagent
**Base SHA:** 52f1d54e (master, worktree .worktrees/crawl-ai-values--engine, branch wave/crawl-ai-values--engine)
**Code SHA:** 4cb23883

## Criteria (acceptance criteria, verbatim from qa/contracts/explore.md)

### X23 — A crash stop reason says where
(D-136.) `explore_status.crash_reason` returns the error type, its message and the last traceback
frame (file, line, function), not just the type's repr. **Falsifiable:** a stubbed `session.goto`
that raises `MemoryError()` (empty message) mid-walk ends the crawl `aborted` with a `stop_reason`
containing `MemoryError`, a file name, a line number and a function name; an exception with a
message carries the message too. A bare `"MemoryError"` stop reason fails this criterion. The
reason is persisted in `crawl.json` and reaches every surface X16 lists.

### X24 — A dead browser ends the crawl at once
(D-136.) When the page, context or browser is closed (Playwright `TargetClosedError` or its
"target page, context or browser has been closed" form), `explore_return._recover` re-raises
instead of marking nodes abandoned and moving on, and the crawl ends `aborted` at once.
- The screens it never reached are listed in the stop reason or summary (D-040's naming rule);
  they remain `queued` on disk and are not marked abandoned, explored or visited.
- **Falsifiable (stubbed session, call-counted):** a session that raises the closed error while
  visiting node 2 of 5 receives NO further navigation or action call for nodes 3 to 5 and the crawl
  returns without spending any recovery or wait time; the old behaviour (every remaining node marked
  abandoned in turn, ~15 minutes live) fails it.
- **The other direction:** an ordinary recoverable error (timeout, navigation failure, off-domain
  landing) still follows X7's recovery (back, the node's own URL, `base_url`) and the crawl continues;
  a closed-browser error raised by the recovery step itself ends the crawl as well.
- Everything written before the abort loads (X11).

### X25 — A low-memory host stops the crawl cleanly, as a bound
(D-136, Umesh 2026-11-13; cause: the crawl `crawl_01M7AATSQ41082NK2JXF8WK2KT` aborted when the
Windows host ran out of commit.) Judged with the free-memory reader stubbed; nothing here depends on
the real machine.
- **(a) The bound.** `CrawlBounds.min_free_memory_mb: int = 0` (CLI `--min-free-memory-mb`).
  `0` is off: with it at `0` the reader's value, even `0`, never stops a crawl and an existing
  caller is unchanged; a `crawl.json` written before the field loads with `0`.
- **(b) The reader.** `core/host_memory.py` reports the host's free memory in MB as an int, or
  `None` when it cannot be read: free commit on Windows, `MemAvailable` on Linux. It never raises;
  any failure to read returns `None`. **When it returns `None`, the guard is off** — the crawl runs
  as if the bound were `0`, with no stop and no error.
- **(c) When it is checked.** Before the first action and at every step (X4's cadence: before every
  node and every action). **Falsifiable:** a reader stubbed below the bound stops a crawl having
  performed 0 actions; a reader that drops below after k actions stops it with `actions_used == k`.
  The comparison is strict: free memory equal to the bound does not stop the crawl.
- **(d) What stopping means.** The crawl closes the browser (the session's close is called, so no
  browser is left running) and ends with `stop_reason` naming `low_memory`. It is reported as a
  bound that fired and names what it left unreached (D-040), the same way `max_actions` does: status
  `STOPPED_BOUND`, never `COMPLETED`, `explore_summary._STOP_CODES` gains `low_memory`, `_STOP_TONE`
  does not colour it positive, and on a wall (X18(e)) it is a named bound. Nothing written before
  the stop is lost (X11).
- **(e) Model-free** (X19(f)), and no number is pinned by this contract: 3000 MB in the Pathlynks
  runs is provisional until a measured crawl names the process that grows (D-136).

## What changed
- `src/autotester/stages/explore_status.py:crash_reason` (X23): adds the last traceback frame, ` -- at <file>:<line> in <function>`, to the type and message. In place, 290 lines.
- `src/autotester/stages/explore_return.py` (X24): new `_closed_error`, `_probe`, `browser_is_dead` (page `is_closed()`, browser `is_connected()`, a missing page, a failing probe); `_recover` re-raises when the error looks closed AND the session is really dead, so `run_crawl` ends the crawl `aborted` through the existing crash guard. A dead popup with the main page alive stays recorded and walked past. 220 lines.
- `src/autotester/schema/crawl.py:CrawlBounds` (X25a): `min_free_memory_mb: int = 0`, one line, 298 lines.
- `src/autotester/core/host_memory.py` (new, approved in D-136; X25b): `free_memory_mb() -> int | None` (Windows free commit via `GlobalMemoryStatusEx`, Linux `MemAvailable` via the factored `parse_meminfo`, else None, never raises). 56 lines, stdlib only.
- `src/autotester/stages/explore_runtime.py` (X25c, X25d): `stop_reason` MOVED here from `explore.py` (which was at the 300-line cap) plus the `low_memory` rule (`_low_memory`: bound above 0, reading not None, strictly below); `LATCHED_BOUNDS` gains `low_memory`; `close_on_low_memory` closes the session on that stop. 158 lines.
- `src/autotester/stages/explore.py`: imports `stop_reason` back (so `explore.stop_reason` stays importable for `crawl_coverage`, `explore_node`, `explore_typing`, `explore_traversal` and tests that monkeypatch it) and calls `close_on_low_memory(rt)` after `_bfs`. 300 -> 287 lines.
- `src/autotester/stages/explore_status.py:terminal_status` (X25d): `low_memory` joins the bounds that make `STOPPED_BOUND`. `src/autotester/stages/explore_summary.py:_STOP_CODES`: `low_memory`.
- `docs/MAP.md` regenerated by `autotester map` (one row for `core/host_memory.py`).
- Tests: `tests/test_explore.py` (+2, 300 lines), `tests/test_explore_node_recovery.py` (+3, 219), `tests/test_explore_bounds_last_node.py` (+6, 153), `tests/test_host_memory.py` (new, 6 tests incl. parametrized, 35).
- Not touched: `cli_crawl.py`, `ui/`, `schema/project.py`, `explore_consent.py`, `qa/contracts/`, `.env`. No CLI flag (`--min-free-memory-mb` in X25a is the other builder's).
- Reading of the contract that differs from the brief's wording: X23 names a stubbed `session.goto` raising `MemoryError()` mid-walk. Every `goto` inside the walk is caught (`try_action` records an errored edge, `return_to` and `_recover` record and move on), so such a stub never reaches `crash_reason`; the test raises from the first post-action `observe` (the one session call that is not caught), which is the real way a `MemoryError` aborts a crawl mid-walk. The criterion's assertions (type, file, line, function; message when there is one) are all pinned.
- Low-memory close: `run_crawl` itself never closed the session (callers close it with `with BrowserSession(...)`). X25(d) says the crawl closes it, so `close_on_low_memory` calls `session.close()` at the stop (idempotent: the caller's later close is a no-op), and the stub-session test counts the call.
- SNAPSHOT.md is NOT regenerated here: `autotester doctor` flags it stale (it lacks D-136, from master's own commit 52f1d54e, before this unit) and the main checkout carries an uncommitted SNAPSHOT.md change, so committing one here would collide at merge. Same pre-existing drift earlier manifests record.

## Tests
`tests/test_explore.py`, `tests/test_explore_node_recovery.py`, `tests/test_explore_bounds_last_node.py`, `tests/test_host_memory.py`. Stub sessions only (`crawl_fake.FakeSitePage`), no live browser; the free-memory reader is monkeypatched in every X25 test.

## Verification scope
Policy-Version: proportional-verification/2026-10-19.17
Tier: M (stage logic across 6 source files plus one new module and one schema field; no security, auth, tenancy or production-write trigger, so not L)
Round: 12 files, 4 criteria, est 70 min - diff of 6 src edits + 1 new module + MAP + 4 test files, four test runs, falsification copy, one checker
slow-plan: one builder owns all files (shared stage state, no independent group to split off); the machine is low on memory, so tests run at most 2 files per call, one call at a time, and `tests/test_explore.py` alone takes about 60 s
mutant-cap-raise: four criteria, and X25 alone makes four separate claims (strict comparison, closing the browser, the off guard that never reads, the MB conversion/never-raises reader); each mutant runs one test file of at most 13 s, so the extra mutants cost seconds, not minutes
Owners: crawl-memory-safety (one builder, all files in this unit; no parallel group)
SERIAL: falsification waits on the committed code SHA; the checker waits on the manifest
Base / checked state: 52f1d54e / 4cb23883
Gate answers: none applicable (no gate file names these paths); Lab Protocol: no ARCHITECTURE.md or contracts edit, no enforcement path touched.
Affected tests / full-suite trigger: `tests/test_explore_blocked.py`, `tests/test_crawl_coverage_bounds.py`, `tests/test_explore_typing_guards.py`, `tests/test_crawl_status_surfaces.py`, `tests/test_crawl_liveness.py`, `tests/test_crawl_guidance_schema.py` (every file that calls `explore.stop_reason`, the bounds set or the crawl status surfaces); no shared helper signature changed; no full suite run (machine low on memory).
Tests[x23-crash-location]: tests/test_explore.py::test_a_memory_error_crash_reason_names_the_type_the_file_the_line_and_the_function, tests/test_explore.py::test_a_crash_reason_with_a_message_carries_the_message_too — an empty-message MemoryError raised mid-walk ends the crawl `aborted` with a reason holding type, file, line, function; a message-bearing error keeps its message.
Pre-check[x23-crash-location]: 4cb23883 uv run pytest tests/test_explore.py -o addopts= -> 21 passed t=61 blobs=tests/test_explore.py:63df319
Tests[x24-dead-browser]: tests/test_explore_node_recovery.py::test_a_closed_browser_ends_the_crawl_at_once_and_visits_nothing_after_it, tests/test_explore_node_recovery.py::test_recover_re_raises_only_when_the_main_page_is_really_closed, tests/test_explore_node_recovery.py::test_a_closed_error_while_the_main_page_is_alive_is_still_recoverable — node 2 of 5 raises the closed error: no navigation after it, no wait, unreached screens stay queued and listed in the summary, nothing abandoned; a closed popup with the main page alive follows today's recovery.
Pre-check[x24-dead-browser]: 4cb23883 uv run pytest tests/test_explore_node_recovery.py tests/test_host_memory.py -o addopts= -> 11 passed t=16 blobs=tests/test_explore_node_recovery.py:3366fb8
Tests[x25-bound-and-stop]: tests/test_explore_bounds_last_node.py::test_low_memory_before_the_first_action_stops_with_zero_actions_and_closes_the_browser, tests/test_explore_bounds_last_node.py::test_low_memory_after_k_actions_stops_with_k_actions_and_names_what_it_left, tests/test_explore_bounds_last_node.py::test_free_memory_equal_to_the_bound_does_not_stop_the_crawl, tests/test_explore_bounds_last_node.py::test_a_bound_of_zero_is_off_whatever_the_reader_says, tests/test_explore_bounds_last_node.py::test_an_unreadable_host_never_stops_the_crawl, tests/test_explore_bounds_last_node.py::test_a_crawl_written_before_the_field_loads_with_the_guard_off — X25 a, c, d: 0 actions below the bound, k actions when it drops after k, strict comparison, 0 off (reader never called), None off, STOPPED_BOUND (never COMPLETED), `bound:low_memory` coverage holes name what was left, session close called once.
Pre-check[x25-bound-and-stop]: 4cb23883 uv run pytest tests/test_explore_bounds_last_node.py -o addopts= -> 10 passed t=3 blobs=tests/test_explore_bounds_last_node.py:78be925
Tests[x25-reader]: tests/test_host_memory.py — X25b: an int or None on this host, the Linux parser on a fake `/proc/meminfo` (MB, missing, malformed), any read failure is None. X25e (model-free) has no behaviour to test: the stop rule reads only the host reading and the bound (`explore_runtime._low_memory`, no provider import).
Pre-check[x25-reader]: 4cb23883 uv run pytest tests/test_explore_node_recovery.py tests/test_host_memory.py -o addopts= -> 11 passed t=16 blobs=tests/test_host_memory.py:a684f69
Falsification[x23-crash-location]: in a throwaway copy of the tree (.work/falsify, never the bound tree) `crash_reason` returned without the `{where}` suffix: `test_a_memory_error_crash_reason_names_the_type_the_file_the_line_and_the_function` and `test_a_crash_reason_with_a_message_carries_the_message_too` red; restored, green.
Falsification[x24-dead-browser]: same copy, (a) the `raise` in `_recover` replaced by nothing: `test_a_closed_browser_ends_the_crawl_at_once_and_visits_nothing_after_it` red (`'closed' in 'abandoned visits: aborted_error (/settings), aborted_error (/students)'` false); (b) `and browser_is_dead(rt.session)` dropped: `test_recover_re_raises_only_when_the_main_page_is_really_closed` red (`TargetClosedError` raised for an alive page). Restored, green.
Falsification[x25-bound-and-stop]: same copy, (a) `free < floor` to `free <= floor`: `test_free_memory_equal_to_the_bound_does_not_stop_the_crawl` red (`(0, 'low_memory') == (3, 'frontier empty')`); (b) `close_on_low_memory` made a no-op: the two stop tests red (`assert [] == ['close']`); (c) the `floor > 0` read guard removed: `test_a_bound_of_zero_is_off_whatever_the_reader_says` red (`[1, 1, 1, 1, 1] == []`). Restored, green.
Falsification[x25-reader]: same copy, (a) `int(parts[1]) // 1024` to `int(parts[1])`: `test_meminfo_mem_available_is_reported_in_mb` red (`2048000 == 2000`); (b) the `except Exception` in `free_memory_mb` narrowed to `ZeroDivisionError`: `test_any_failure_to_read_is_none_never_an_exception` red (`OSError: no such counter`). Restored, green.
Affected-run: 4cb23883 uv run pytest tests/test_explore_blocked.py tests/test_crawl_coverage_bounds.py -> 51 passed; tests/test_explore_typing_guards.py tests/test_crawl_status_surfaces.py -> 32 passed; tests/test_crawl_liveness.py tests/test_crawl_guidance_schema.py -> 15 passed.
Lint: 4cb23883 `uv run ruff check src tests scripts` -> All checks passed!; `uv run autotester doctor > .work/doctor-u4.txt` -> 2 violations, both docs/SNAPSHOT.md stale-generated/stale-committed (pre-existing: SNAPSHOT lacks D-136 from master 52f1d54e; left to the maker's close-out, see What changed); no line-cap, docstring, duplicate or MAP finding; decision-citation advisories only.
Live browser evidence: none (stub-proven; the live proof is the measured crawl the maker runs after merge)
Metrics: start=2026-11-13T19:20:00Z end=2026-11-13T20:35:00Z wall_min=75 agent_min=unavailable blocked_min=0 suite_runs=0 repeat_runs=0 mutations=8 cycle=0 resumes=0 tokens=unavailable policy=proportional-verification/2026-10-19.17 check_s=unavailable mutants=8 defects_unit=0 defects_6c=0 tests=17 tests_min=2

## Capability coverage (each new claim -> its isolating falsification)

| Criterion | capability | the check that covers it | the falsifying edit | observed (runner output, same node id) |
|---|---|---|---|---|
| x23-crash-location | a crash stop reason names type, message and last frame | `tests/test_explore.py::test_a_memory_error_crash_reason_names_the_type_the_file_the_line_and_the_function` | `explore_status.py:crash_reason` drops the `{where}` suffix | before `2 passed, 19 deselected`; after `2 failed` (`assert ('MemoryError' in 'crawl error -- MemoryError: ' and ...)`); restored `2 passed` |
| x24-dead-browser | a really closed browser re-raises out of `_recover` and ends the crawl | `tests/test_explore_node_recovery.py::test_a_closed_browser_ends_the_crawl_at_once_and_visits_nothing_after_it` | `explore_return.py:_recover` loses its `raise` | before `5 passed`; after `2 failed` (`'closed' in 'abandoned visits: aborted_error (/settings), aborted_error (/students)'`); restored `5 passed` |
| x24-dead-browser | a dead popup with a live main page stays recoverable | `tests/test_explore_node_recovery.py::test_recover_re_raises_only_when_the_main_page_is_really_closed` | `browser_is_dead` check dropped from the condition | before `5 passed`; after `1 failed` (`TargetClosedError: Page.goto: Target page, context or browser has been closed`); restored `5 passed` |
| x25-bound-and-stop | strictly below the bound stops, equal does not | `tests/test_explore_bounds_last_node.py::test_free_memory_equal_to_the_bound_does_not_stop_the_crawl` | `free < floor` becomes `free <= floor` in `explore_runtime._low_memory` | before `10 passed`; after `1 failed` (`(0, 'low_memory') == (3, 'frontier empty')`); restored `10 passed` |
| x25-bound-and-stop | the stop closes the browser | `tests/test_explore_bounds_last_node.py::test_low_memory_before_the_first_action_stops_with_zero_actions_and_closes_the_browser` | `close_on_low_memory` made a no-op | before `10 passed`; after `2 failed` (`assert [] == ['close']`); restored `10 passed` |
| x25-bound-and-stop | bound 0 is off and costs no read | `tests/test_explore_bounds_last_node.py::test_a_bound_of_zero_is_off_whatever_the_reader_says` | the `floor > 0` guard removed | before `10 passed`; after `1 failed` (`assert [1, 1, 1, 1, 1] == []`); restored `10 passed` |
| x25-reader | `MemAvailable` is reported in MB | `tests/test_host_memory.py::test_meminfo_mem_available_is_reported_in_mb` | `// 1024` removed in `parse_meminfo` | before `6 passed`; after `1 failed` (`assert 2048000 == 2000`); restored `6 passed` |
| x25-reader | the reader never raises | `tests/test_host_memory.py::test_any_failure_to_read_is_none_never_an_exception` | `except Exception` narrowed to `ZeroDivisionError` | before `6 passed`; after `1 failed` (`OSError: no such counter`); restored `6 passed` |

## Live browser evidence
None (stub-proven; the live proof is the measured crawl the maker runs after merge). Changed paths are stage and schema code only.

## How to verify (commands + expected)
- `uv run pytest tests/test_explore.py -o addopts=` -> 21 passed (X23).
- `uv run pytest tests/test_explore_node_recovery.py tests/test_host_memory.py -o addopts=` -> 11 passed (X24, X25b).
- `uv run pytest tests/test_explore_bounds_last_node.py -o addopts=` -> 10 passed (X25).
- `uv run ruff check src tests scripts` -> All checks passed!
- `uv run autotester doctor > .work/doctor-u4.txt 2>&1` -> only the SNAPSHOT.md drift and advisories.
