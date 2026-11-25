# Verdict (coordinator B, blind) - crawl-depth-merge

Date: 2026-11-25. Bound to the worktree `wt-crawl-depth`, branch `wave/crawl-depth`, head `aa62c0ef` (code identical to `383f9747`; `git diff 383f9747 HEAD -- src tests scripts pyproject.toml` is empty). Policy pin `proportional-verification/2026-11-22.19`. Cycle checked: 0. Verdict path `qa/verdicts/crawl-depth-merge.b.md`. Coordinator A's files were not opened.

## Check plan (step 0)
Signals: logic changed (merge of two checked branches plus a fix of 4 handlers), no UI/persona walk (the manifest says skip; no screen or flow changes), no data artifact, no prompt change. Security/prod-write only by the route's path rule (see Dual ruling). Checks:
1. Floor recompute (.19-2) on the unit range from git, never from the manifest.
2. Step 4c diff-scope read of the merge resolution, the fix, and both sides' retention.
3. Criteria commands re-run (no identity fields on the maker's evidence, so RERUN) in ONE lock run.
4. Falsification: 1 per criterion plus 1 fix-specific, each in its own `git archive 383f9747` copy.
5. ruff, doctor, `--lint-manifest`.

## Floor and dual ruling
- Base from git: `git merge-base HEAD master` = `79c6a86e`; crawl-depth side base `a42eaf0e`; first parent of merge `32c15ffb` (dual-passed).
- `tick.mjs --route 79c6a86e..HEAD` -> floor L, dual true, three prod-write hits, all on `schema/crawl.py`, `schema/crawl_summary.py`, `schema/screen_graph.py`. Floor L equals the manifest `Tier: L`: no raise.
- I checked those three files myself: `git diff --stat 32c15ffb HEAD` on them is empty, and the blob ids are equal (`crawl.py` d938db0e, `crawl_summary.py` 1c4769db, `screen_graph.py` aa6f9631 at both `32c15ffb` and `383f9747`). They are byte-identical to the dual-passed crawl-depth state; the merge and the fix add no write path. They are pydantic models (the cited `crawl.py:205` is the `shared_skips` field), no Mongo write.
- `tick.mjs --route --plan` on the three resolution files -> floor null, dual false.
- `tick.mjs --route 32c15ffb..HEAD` fires auth/prod-write/student-data on master's own files (auth/*, video_share, project data), none of which the merge or fix edited.
- Ruling: the dual trigger is the route tool's path rule firing on already dual-passed schema files, not a new prod-write behaviour. Rule .8-3 makes a fired route without a dual a dispatch blocker and I do not lower it; the dual check stands (both coordinators must PASS); a human may waive it. Tier stays L.

## Scope read (step 4c)
- `git diff-tree --cc 5ab3410d` over the whole merge shows exactly two files with conflict-resolution hunks: `explore_return.py` (`_recover` condition, import union) and `explore_typing.py` (`_attempt`). Every other file is a clean auto-merge of one side.
- `explore_return.py` imports (hunk 1): union of crawl-depth's `NavigationRefused, check_destination`, `Action, EdgeOutcome, IssueKind`, `crawl_coverage, explore_runtime`, `OVERLAY_CLOSED`, `explore_runtime` helpers, `explore_safety` names, and master's `is_resource_exhaustion, raise_if_exhausted`. Nothing dropped.
- `_recover` (hunk 2): `crashed_error(exc) or is_resource_exhaustion(exc) or (closed_error(exc) and browser_is_dead(...))` then `raise`. Both sides intact (explore_return.py:285).
- `_attempt` (hunk 3, explore_typing.py:168-178): `-> ScreenEdge`, `return _type_one(...)`, `raise_if_exhausted(exc)` first in the `except`, then `return record_edge(...)`. Both sides intact; `_after_typing` consumes the edge (X28(b)).
- `explore_node.py` (no conflict): master's `capture` and `try_action` guards and crawl-depth's `shared_skip`, `note_tried`, `is_submit` all present (`git diff 79c6a86e HEAD` shows only crawl-depth hunks; `git diff 32c15ffb HEAD` shows only master's hunks and the fix's two docstring folds).
- Dropped lines, whole range: `git diff 32c15ffb HEAD -- src/autotester/stages` shows no removal of a crawl-depth line except what the fix replaced; `git diff 79c6a86e HEAD` shows no master line removed except the helper moves (`_closed_error/_crashed_error/browser_is_dead` to `explore_runtime`, same bodies, renamed without underscore) and crawl-depth's own docstring edits. Nothing else dropped.
- Fix `383f9747` (`git diff 5ab3410d 383f9747 -- src tests`): `_landed_on` `contextlib.suppress(Exception)` -> try/except with `raise_if_exhausted(exc)` first, same two return strings; `_close_overlay` observe handler `except Exception:` -> `except Exception as exc:` + `raise_if_exhausted(exc)`, same `return False`; `_close_overlay` click handler gets `raise_if_exhausted(exc)` first, rest unchanged; `import contextlib` removed (no remaining use). Removed lines: those handlers, the import, and two docstrings (`drain`, `_perform`) folded to one line (drops the "(X8)" cite and "for this node"; wording only, P3). No function, class, route, export, config key or test deleted. Every other `except Exception` in the crawl-depth code (`explore_typing` 58/111/146/173, `explore_node` 43/162, `explore_runtime` 229 `browser_is_dead` allow-listed) already calls `raise_if_exhausted` or is listed; `explore_traversal.py`, `explore_summary.py` hold no handler.

## Test edits ruled on (protected-class check)
1. `test_explore_exhaustion_sites.py` ALLOWED key `explore_return.py/browser_is_dead` -> `explore_runtime.py/browser_is_dead`. It is an edit of a guard allowlist (protected class, hence L), but not a weakening: same function, same reason text, same count of entries; the guard code and `GUARDED_FILES` are untouched; the function really moved (explore_runtime.py:223); the guard's own `stale = set(ALLOWED) - found` assertion would fail on the old key, so the edit is forced. Proof the guard still bites: my mutants at1 and at2 (below) turned `test_every_broad_handler_is_guarded_or_listed` red naming `return_to` and `_landed_on`.
2. `test_explore_resource_exhaustion.py:179` stub node gets `elements=[]`. Not a weakening: assertion `pytest.raises(MemoryError)` unchanged for go_back/settle/goto; a real `ScreenNode` has `elements`, and `_close_overlay` now reads it. The stub `observe` raises an ordinary error that `_close_overlay` swallows as `False`, so `return_to` still reaches `go_back/settle/goto`. My mutant at1 (guard removed from `return_to`) still turned the `[go_back]` case red.
Also on the crawl-depth side (already dual-passed): `elements=[]`/`chrome`/`form_ix` stubs in two other tests, `shared_skips=[]` in `_runtime`.

## Criteria
- `merge-keeps-x28` PASS. X28(a)-(f) set (7 files, incl. live Chromium on 127.0.0.1): 90 passed in 883 s. Neighbours (return_determinism, typing, typing_guards, traversal, crawl_coverage_bounds, crawl_coverage): 71 passed in 238 s.
- `merge-keeps-at1447` PASS. Resource-exhaustion, exhaustion-sites (incl. the AST guard), node_recovery, host_memory: 74 passed in 80 s. The guard covers `_close_overlay` and `_landed_on` (mutant at2).

## Falsification (copies of `git archive 383f9747` with src, tests, scripts, pyproject, projects; the copy's own `autotester` imported, restored and `cmp`-identical)
- F-x28 (`explore_typing.py::_after_typing`: `edge.outcome is EdgeOutcome.SAME_SCREEN` -> `is not`): form_submit + form_review green 37 passed -> RED 27 failed, 10 passed -> restored.
- F-at1 (`explore_return.py::return_to`: `raise_if_exhausted(exc)` removed from the outer `except`, merge-resolved region): named tests green 4 passed -> RED 2 failed (`...exhaustion[go_back]`, the AST guard naming `return_to`) -> restored. (The settle/goto cases stay green: `_recover` re-raises there, hunk 2.)
- F-at2 (fix-specific, `_landed_on` guard removed): guard green 1 passed -> RED 1 failed naming `stages/explore_return.py::_landed_on` -> restored.
Evidence: `chk-merge-B/logs/*` in the scratchpad (green/red text per mutant, `summary.txt`).

## Gates
- `uv run ruff check src tests scripts` -> All checks passed. `uv run autotester doctor` -> clean (one non-blocking known-disputed decision note).
- `tick.mjs --lint-manifest` -> only `WARN stage-log-missing` (P4).

CAPABILITY-COVERAGE: 3/3 rows reproduced (2 criteria floor + 1 fix-specific)
LIVE-BROWSER: not-applicable (no product UI path changed; the X28 live set ran headless Chromium against the local fixture site, not a product screen)
ISSUES-WRITTEN: none (dual coordinator)

PROPOSED-ISSUE: {"id":"P1","severity":"low","type":"process","text":"tick.mjs --route has no merge-aware base: route 79c6a86e..HEAD fires prod-write on crawl-depth's pydantic schema files (schema/crawl.py:205 is a Field), which are byte-identical to the dual-passed 32c15ffb, so a clean merge of two checked branches forces a blind dual. Teach --route to diff against the first parent / skip files identical to a dual-passed parent, or classify schema/*.py without a store call as non-prod-write."}
PROPOSED-ISSUE: {"id":"P2","severity":"low","type":"test-gap","text":"No behavioural test raises MemoryError inside explore_return._close_overlay (observe and click handlers) or _landed_on; only the AST guard test_every_broad_handler_is_guarded_or_listed proves raise_if_exhausted is called there (mutant at2 shows the guard catches removal). Add a stubbed-session test per handler (X26(b))."}
PROPOSED-ISSUE: {"id":"P3","severity":"low","type":"wording","text":"Fix 383f9747 folded the explore_node.py drain/_perform docstrings to one line, dropping the '(X8)' contract cite and 'so the edge records it truthfully'; harmless, done to meet the 300-line cap."}
PROPOSED-ISSUE: {"id":"P4","severity":"low","type":"process","text":"WARN stage-log-missing: qa/stage-log.jsonl has no row with slug crawl-depth-merge (policy .18)."}

VERDICT: PASS
SCOREBOARD: 2/2 criteria met, 0/0 invariants judged (no new invariant; X23/X24/X26 hold on the AT-1447 set)
TIER: L (route floor L from three prod-write path hits on byte-identical crawl-depth schema files; protected-class guard allowlist edit; no concurrency, no new write path)
FAILURES: none
EXECUTOR: claude-opus-subagent (checker: claude-sonnet-subagent)
EXPLANATION: The merge keeps both sides: only two files needed conflict resolution and both keep crawl-depth's typing/submit edge and master's re-raise; the fix adds the guard to the four crawl-depth handlers that swallowed resource exhaustion and removes nothing of behaviour. Both test edits are fidelity moves, not weakenings, and the mutants show the guards still bite. Dual stays required by rule .8-3 although the fired schema files are byte-identical to the dual-passed branch state.
Metrics: start=2026-11-25T17:33:39+05:30 end=2026-11-25T18:12:00+05:30 wall_min=38 agent_min=unavailable blocked_min=1 suite_runs=0 repeat_runs=0 mutations=3 cycle=0 resumes=0 tokens=unavailable policy=proportional-verification/2026-11-22.19 check_s=2300 mutants=1 defects_unit=0 defects_6c=0 slow=live Chromium X28 set 14.7 min inside the single lock run (L deadline 45 min)
