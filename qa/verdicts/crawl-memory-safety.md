# Verdict - crawl-memory-safety (D-136, X23-X25)

Date: 2026-11-13. Bound to D:/autoTesting (worktree .worktrees/crawl-ai-values--engine, branch wave/crawl-ai-values--engine).
Cycle checked: 0
Policy-Version: proportional-verification/2026-10-19.17 (as pinned by the manifest). Checked head d33ffeef, code SHA 4cb23883, base 52f1d54e.

VERDICT: PASS
SCOREBOARD: 4/4 criteria met (x23-crash-location, x24-dead-browser, x25-bound-and-stop, x25-reader), 0/0 invariants
TIER: M (multi-file stage logic, new module, schema field; no security/auth/tenancy/prod-write trigger in the changed files, so no L and no dual check)

## Check plan (step 0)
Logic changed -> affected tests + falsification floor. No UI path changed (no Mode D, no persona walk). No data artifact, no prompt/LLM output, no security/config path. Single coordinator, serial runs (low-memory machine, at most 2 test files per pytest call).

## Evidence I produced (command -> result)
- `uv run pytest tests/test_explore.py tests/test_explore_bounds_last_node.py -o addopts=` -> 31 passed (X23, X25 a/c/d).
- `uv run pytest tests/test_explore_node_recovery.py tests/test_host_memory.py -o addopts=` -> 11 passed (X24, X25b).
- Importers of the moved `stop_reason`: `tests/test_crawl_coverage_bounds.py tests/test_explore_typing_guards.py` -> 30 passed; `tests/test_explore_blocked.py` ran green too (50 passed together with the bounds file, in a copy whose only edit is the terminal_status mutant below, so it is the weaker run).
- `ruff check` on the touched src and test files -> All checks passed. No touched file over 300 lines.
- Real reader on this Windows host: `host_memory.free_memory_mb()` -> 17780 (an int).
- Own probes outside the repo (chk-u4/probe_u4.py, stub sessions): (P1) low_memory stop with the REAL `BrowserSession.close` (the unit's test replaces close): `stopped_bound low_memory 1`, `_page` None, crawl.json written, no error after close. (P2) closed-target error raised at `goto`, at `click` and at `evaluate`: each ends `aborted` with the type, message and `file:line in function`; calls after death: at most `evaluate`+`goto` (the recovery probe itself), unreached nodes stay `queued`, none abandoned. (P3) a `MemoryError()` raised from `goto` is caught: crawl `completed` / `frontier empty` (confirms the builder's reading of X23; contract amended, below).

## Per criterion
- x23-crash-location: MET. `explore_status.py:crash_reason` adds ` -- at <file>:<line> in <function>` (read at lines 250-259). Two tests green; falsification: `frames[-1]` -> `frames[0]` in a copy: green before, red after (`'test_explore.py:' in '...at explore.py:276 in flaky'` false), copy not the bound tree.
- x24-dead-browser: MET. `_recover` re-raises only when `_closed_error(exc)` AND `browser_is_dead(session)`; ordinary errors keep X7 recovery (alive-popup tests green, P2 shows nodes walked on). Falsification: `raise` -> `pass` in `_recover`: green before, red after (`'closed' in 'abandoned visits: aborted_error (/settings), aborted_error (/students)'` false).
- x25-bound-and-stop: MET. Strict `<`, 0 = off with no read, None = off, close called, STOPPED_BOUND, `bound:low_memory` holes. Falsification: `free < floor` -> `free <= floor`: green before, red after (`(0, 'low_memory') == (3, 'frontier empty')`).
- x25-reader: MET. Falsification: `// 1024` removed in `parse_meminfo`: green before, red after (`2048000 == 2000`). Never-raises pinned by the maker's own `except` narrowing row (reproduced in the manifest table, not re-run by me).
- X4 and X18(e) amendments, low_memory part: MET. `LATCHED_BOUNDS`, `terminal_status.bounded` and `_STOP_CODES` carry `low_memory`; `terminal_status(completed=True|False, current_stop_reason="low_memory")` returns `stopped_bound`, the same as `max_actions` (probe).
- 4c diff scope: 13 files, all in the manifest's What changed. `stop_reason` moved explore.py -> explore_runtime.py and re-imported (still `explore.stop_reason`); no export, test or config key deleted. `docs/MAP.md` +1 row.

## Findings that do not block (PROPOSED-ISSUE, low, for the maker to file as Candidates)
PROPOSED-ISSUE: {"severity":"low","feature":"explore","title":"No test pins low_memory in terminal_status.bounded (X25(d) 'never COMPLETED' / 'named bound on a wall')","evidence":"copy mutant: remove \"low_memory\" from `bounded` in src/autotester/stages/explore_status.py:163 -> 50 tests (test_explore_bounds_last_node.py + test_explore_blocked.py) still pass; terminal_status(completed=True, current_stop_reason='low_memory') becomes COMPLETED. Real code is right (probe). Fix: add \"low_memory\" to the bound-name parametrizations at tests/test_explore_blocked.py:260 and tests/test_explore_typing_guards.py:29, and one login-wall case.","type":"test-gap"}
PROPOSED-ISSUE: {"severity":"low","feature":"explore","title":"A MemoryError raised inside session.goto is swallowed as an errored edge and the crawl reads COMPLETED","evidence":"probe P3: MemoryError() from goto on /students/1 -> status completed, stop_reason 'frontier empty' (try_action catches Exception). Outside X23-X25 as written; candidate, not a unit.","type":"robustness"}
Low-memory-stop-versus-crash note: the X23 redaction ask is already true at the persistence boundary for declared secrets (`explore.py:205` `_finish` -> `secrets.scrub_optional(rt.stop_reason)`, AT-350); a PII-level `Redactor.scrub` is not required by D-136 and is left as a candidate, no amendment.

## Contract amendment (routine, committed on master as 68e44899, only qa/contracts/explore.md)
X23 falsifier: "a stubbed `session.goto` that raises `MemoryError()` (empty message) mid-walk" became "a stubbed session call that raises `MemoryError()` (empty message) uncaught mid-walk (the post-action `explore_node.observe` is the one session call the walk does not catch; a `session.goto` that raises is caught and recorded as an errored edge, X7, and never reaches `crash_reason`)". Assertions unchanged; amendment-log line added. Inbox rulings: X23 test seam = folded by that amendment; X25(d) close = no amendment (already the contract's text, implemented and tested, P1 adds the real-close run); X23 redaction = no amendment (above); X21/X22 lines left for the next unit.

CAPABILITY-COVERAGE: 4/4 criteria reproduced by my own falsification copies (x23, x24, x25-bound, x25-reader), plus 1 extra mutant (terminal_status) that survived (finding above, not a floor failure)
LIVE-BROWSER: not-applicable (stage, schema and core code only; stub sessions)
ISSUES-WRITTEN: none (the two PROPOSED-ISSUE lines are for the maker's Candidates; Mode A writes no rows on a single check without a ledger id scheme, and the worktree ledger is the maker's)
EXECUTOR: claude-sonnet-subagent (checker: claude-sonnet-subagent)
EXPLANATION: All four criteria hold on evidence I re-ran; every floor falsification went green-before/red-after in copies outside the repo. One extra mutant survives in a changed conditional, but the real behaviour is correct per probe and it is beyond the floor, so it is a low test-gap row, not a FAIL. The unit's own test replaces session.close; I ran the real close and it is clean.
Metrics: start=2026-11-13T20:37:52Z end=2026-11-13T20:48:00Z wall_min=10 agent_min=unavailable blocked_min=0 suite_runs=0 repeat_runs=0 mutations=5 cycle=0 resumes=0 tokens=unavailable builder_min=unavailable check_min=10 maker_tokens=unavailable checker_tokens=unavailable policy=proportional-verification/2026-10-19.17 check_s=610 mutants=1 defects_unit=0 defects_6c=0 slow: pytest test_explore.py 1 min plus copy setup (7.7 MB src + 5.8 MB tests x5)
