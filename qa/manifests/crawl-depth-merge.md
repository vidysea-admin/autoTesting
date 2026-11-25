# Manifest - crawl-depth-merge (master 79c6a86e into wave/crawl-depth; keeps X28(a)-(f) and AT-1447 X26)

## Status: checked-PASS
**Close-out:** dual check PASS cycle 0 (tier L, prod-write trigger schema/crawl.py:205) on code 383f9747.
- Coordinator A (qa/verdicts/crawl-depth-merge.md): crawl-depth set 90 passed, AT-1447 set 74, neighbours 47; five falsifications red then restored.
- Coordinator B (qa/verdicts/crawl-depth-merge.b.md): crawl-depth set 90 passed (live Chromium), neighbours 71, AT-1447 set 74; three falsifications red then restored.
- Both found the three schema files byte-identical to the dual-passed 32c15ffb and the resolution route null.
- PROPOSED-ISSUE lines (all low) are left for the ledger fold: route tool has no merge-aware base; no behavioural MemoryError test in `_close_overlay` / `_landed_on`; dropped "(X8)" cite; stage-log row; `--slots`; bundle identity.
- 2026-11-25.
**Fix cycle:** 0
**Contract:** qa/contracts/explore.md X28 (a)-(f) (D-141) and X23/X24/X26 (AT-1447, manifest qa/manifests/at1447-memoryerror.md on master). No criterion text changes; this unit only joins two already-checked branches. Branch wave/crawl-depth; merge commit 5ab3410d (merge-base a42eaf0e); fix commit 383f9747.
Criteria: `merge-keeps-x28`, `merge-keeps-at1447`
**Issues addressed:** none
**Tier:** L (whole-range floor, see Route) - the resolution itself routes to no floor
**Dual check:** required
dual-trigger: prod-write src/autotester/schema/crawl.py:205
**Dual-check note (conductor, 2026-11-25):** `tick.mjs --route 79c6a86e..HEAD` (the git merge base) fires prod-write on crawl-depth's own schema files (schema/crawl.py, crawl_summary.py, screen_graph.py). Coordinator A showed they are byte-identical to the dual-passed 32c15ffb and that the resolution's own hunks route null. Rule .8-3 still makes a fired prod-write route with no dual a dispatch blocker, and neither maker nor checker may lower it, so a blind coordinator B is dispatched. A human may waive it instead; none has. The route tool's lack of a merge-aware base is a PROPOSED-ISSUE (A's P1).
Route: `tick.mjs --route --plan src/autotester/stages/explore_return.py src/autotester/stages/explore_typing.py src/autotester/stages/explore_node.py` is the resolution restricted route; `--route 79c6a86e..HEAD` gives {"floor":"L","dual":true} from master's files only.
**Persona walk:** skip (no screen, flow or navigation of the product UI changes)
**Executor:** claude-opus-subagent (one maker, one branch)

## Criteria
- `merge-keeps-x28`: after the merge every X28(a)-(f) behaviour of wave/crawl-depth is intact: the crawl-depth test set (tests/test_explore_shared_chrome.py, test_explore_form_submit.py, test_explore_form_review.py, test_explore_overlay_return.py, test_explore_depth_safety.py, test_explore_depth_live.py, test_explore_depth_live_review.py) passes.
- `merge-keeps-at1447`: after the merge every AT-1447 non-swallow change of master survives: a MemoryError, RecursionError or exhaustion OSError raised by goto, click, fill, select, settle, go_back or observe propagates and the crawl ends `aborted`; the AT-1447 tests (tests/test_explore_resource_exhaustion.py, test_explore_exhaustion_sites.py, test_explore_node_recovery.py, test_host_memory.py) pass; the AST guard `test_every_broad_handler_is_guarded_or_listed` covers the crawl-depth handlers as well.

## What conflicted and how it was resolved (5ab3410d)
Three hunks in two files; no other file conflicted. Master's other AT-1447 guards in explore_typing.py (`_own_value`, `_form_plan`, `_type_one`), explore_node.py (`capture`, `try_action`) and `return_to`'s `except` auto-merged and are kept.
1. `explore_return.py` imports: union. crawl-depth's `NavigationRefused, check_destination` and `Action, EdgeOutcome, IssueKind`, plus master's `is_resource_exhaustion, raise_if_exhausted`.
2. `explore_return.py::_recover` (l.~281): `if (crashed_error(exc) or is_resource_exhaustion(exc)  # X24, X26 / or (closed_error(exc) and browser_is_dead(rt.session))): raise`. crawl-depth moved the helpers to explore_runtime (X28 module split), master added `is_resource_exhaustion`; both kept.
3. `explore_typing.py::_attempt` (l.~170): crawl-depth's `-> ScreenEdge` and `return _type_one(...)` / `return record_edge(...)` kept (X28(b) needs the edge) and master's `raise_if_exhausted(exc)  # X26` placed first in the `except`. The two behaviours do not collide.

## Follow-up fix, same unit (383f9747): what the tests found after the merge
The first bundle run on 5ab3410d had 2 failures in the AT-1447 set and 1 extra doctor violation; they are crawl-depth code meeting master's guard, not a mis-resolved hunk:
- `explore_return.py::_close_overlay` (observe handler and click handler) and `_landed_on` (a `contextlib.suppress(Exception)` that swallowed MemoryError): each now calls `raise_if_exhausted(exc)` first. `_landed_on` is a try/except now (contextlib import removed).
- `tests/test_explore_exhaustion_sites.py` ALLOWED key `("stages/explore_return.py", "browser_is_dead")` -> `("stages/explore_runtime.py", "browser_is_dead")`: the function moved with crawl-depth; same reason text, same rule. The guard's assertions are untouched.
- `tests/test_explore_resource_exhaustion.py` l.179: the stub node of `test_return_to_and_recover_do_not_swallow_resource_exhaustion` gets `elements=[]` because `return_to` now reads `node.elements` through `_close_overlay` (a real ScreenNode has it). Without it `AttributeError` was caught by `return_to` and `go_back` was never reached. Assertion unchanged. FOR THE CHECKER: this is the one test-file edit beyond the allowlist key.
- `explore_node.py` was 302 lines after the auto-merge (doctor `file-too-long`): two docstrings (`_perform`, `drain`) folded to one line each, now 300. docs/SNAPSHOT.md regenerated with `autotester snapshot` (generated file; the same two stale-SNAPSHOT findings existed on both parents).

## Verification scope
Round: 5 files (src/autotester/stages/explore_return.py, explore_node.py, explore_typing.py; tests/test_explore_exhaustion_sites.py, test_explore_resource_exhaustion.py), 2 criteria, est 40 min: the crawl-depth set, the AT-1447 set and the explore-return/typing neighbours in one bundled run under the suite lock, one falsification per criterion, ruff, doctor.
Policy-Version: proportional-verification/2026-11-22.19
Line counts on 383f9747: explore_return.py 290, explore_typing.py 299, explore_node.py 300 (caps 300); longest function in explore_return.py `_close_overlay` 49 lines (cap 50). `autotester doctor`: clean.
Ruff on 383f9747: `uv run ruff check src tests scripts` -> All checks passed! (checked before the commit)

Tests[merge-keeps-x28]: the 7 crawl-depth files above (stub plus live Chromium on 127.0.0.1) — X28(a)-(f) unchanged by the merge: shared chrome, submit after typing, overlay closed once on return, records, safety, defaults and determinism.
Pre-check[merge-keeps-x28]: 5ab3410d uv run python D:/ai_os/.claude/skills/checker/tools/suite_lock.py run --repo <wt> --timeout 900 -- bash bundle.sh (CD section: uv run pytest <7 files> -o addopts= -p no:cacheprovider) -> 90 passed, 1 warning in 686.02s (merge commit, before 383f9747)
Pre-check[merge-keeps-x28]: 383f9747 uv run python D:/ai_os/.claude/skills/checker/tools/suite_lock.py run --repo <wt> --timeout -1 -- bash bundle3.sh (CD section, same 7 files) -> 90 passed, 1 warning in 635.54s (0:10:35)
Tests[merge-keeps-at1447]: tests/test_explore_resource_exhaustion.py (incl. `test_return_to_and_recover_do_not_swallow_resource_exhaustion[go_back|settle|goto]`, `test_recover_does_not_swallow_resource_exhaustion`), tests/test_explore_exhaustion_sites.py::test_every_broad_handler_is_guarded_or_listed, tests/test_explore_node_recovery.py, tests/test_host_memory.py — each of goto, click, fill, select, settle, go_back and observe propagates exhaustion from the walk, the return ladder and the recovery, and the AST guard fails on an unguarded broad handler (now including _close_overlay and _landed_on).
Pre-check[merge-keeps-at1447]: 5ab3410d same bundle, AT section -> 2 failed, 72 passed (the two failures above, fixed in 383f9747)
Pre-check[merge-keeps-at1447]: 383f9747 same bundle, AT section (tests/test_explore_resource_exhaustion.py tests/test_explore_exhaustion_sites.py tests/test_explore_node_recovery.py tests/test_host_memory.py) -> 74 passed, 1 warning in 79.81s
Pre-check[neighbours]: 383f9747 same bundle, EX section (tests/test_explore_return_determinism.py, test_explore_typing.py, test_explore_typing_guards.py, test_explore_traversal.py) -> 47 passed, 1 warning in 193.86s (5ab3410d: 47 passed too)
Pre-check[lint-doctor]: 383f9747 same bundle -> `uv run ruff check src tests scripts` All checks passed!; `uv run autotester doctor` -> doctor: clean. The lock run exited 0 and released the lock.

## Falsification (one per criterion; private `git archive` copy of src, tests, scripts, pyproject.toml, projects under the session scratchpad, outside the repo; build venv python with PYTHONPATH=<copy>/src; file restored and compared with cmp)
Falsification[merge-keeps-x28]: `explore_typing.py::_attempt` back to master's text (no `return` on `_type_one(...)` and on `record_edge(...)`, i.e. the AT-1447 side of the hunk): tests/test_explore_form_submit.py + tests/test_explore_form_review.py green 37 passed -> RED 32 failed, 5 passed -> restored identical (cmp). Measured on 5ab3410d; `_attempt` and those tests are unchanged by 383f9747, so the result stands.
Falsification[merge-keeps-at1447]: src/autotester/stages/explore_return.py::_recover `crashed_error(exc) or is_resource_exhaustion(exc)  # X24, X26` -> `crashed_error(exc)` (the crawl-depth side of hunk 2); green->red->restored tests/test_explore_resource_exhaustion.py + tests/test_explore_exhaustion_sites.py (56 passed -> 2 failed, 54 passed -> restored identical, cmp) (fz copy = git archive of 383f9747 under scratchpad/fz-merge3, outside the repo)
Falsification[merge-keeps-at1447, fix 383f9747]: explore_return.py::_close_overlay click handler `raise_if_exhausted(exc)  # X26: a crash, never an errored edge` removed; green->red->restored the same two files (56 passed -> 1 failed, 55 passed: the AST guard test_every_broad_handler_is_guarded_or_listed -> restored identical, cmp) (same fz copy)

## Two test edits, for the checker to rule on
1. tests/test_explore_exhaustion_sites.py ALLOWED: key `("stages/explore_return.py", "browser_is_dead")` -> `("stages/explore_runtime.py", "browser_is_dead")` (the function moved with crawl-depth; same reason; the guard's assertions and GUARDED_FILES are unchanged; the guard still fails on any unguarded handler, shown by the second falsification above).
2. tests/test_explore_resource_exhaustion.py:179: stub node of test_return_to_and_recover_do_not_swallow_resource_exhaustion gets `elements=[]`; assertion unchanged (`pytest.raises(MemoryError)` for go_back, settle and goto).

Baseline: 5ab3410d had 2 failed in the AT set; 383f9747 has 74 passed. Every other file in this merge is master's or crawl-depth's committed text, already judged on its own branch.
