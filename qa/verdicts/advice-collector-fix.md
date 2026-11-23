# Verdict - advice-collector-fix

VERDICT: PASS
Cycle checked: 0
Head: 721578db (code 875b3c03, base 03eb6a99), branch wave/advice-collector-fix
Policy-Version: proportional-verification/2026-11-22.19
TIER: S (one product file, one import and six name uses; --route 03eb6a99..721578db -> {"floor":null,"dual":false,"rules_fired":[]}, exit 0; no raise)
Dispatch: Dual check no; one coordinator.

## Check plan
Logic changed -> criterion test + typed-value tests + 1 falsification (floor). No UI, data, prompt or security signal. Floor recompute run by me; matches manifest tier.

## Evidence (own runs, worktree F\wt at 721578db, package confirmed from F\wt\src)
- E9.2 MET: `uv run --directory F\wt pytest tests/test_cli_advice_resolves.py` -> 41 passed, 21 warnings in 40.64s. The red node is in it. (A first run from the wrong cwd resolved `tests/` to the main tree on the base and showed the old red; discarded, my error.)
- Right reason: the unresolved list is empty because the name resolves (`from autotester.stages.synthetic_guards import FAKE_DOMAIN`, collector `_imported_constants`, tests/advice_scan.py:72-94 resolves it from the literal at synthetic_guards.py:20). `git diff --name-only 03eb6a99..721578db` = qa/manifests/advice-collector-fix.md + src/autotester/stages/synthetic_values.py only; tests/advice_scan.py, tests/test_cli_advice_resolves.py, qa/contracts/, docs/DECISIONS.md untouched.
- Downstream: (a) differential probe, same script on base (alias form) and head: synthetic_value over 10 element shapes, _rewrite_emails and _cut_foreign_address over 10 texts, _guard_email over 10 texts x 6 caps; output JSON byte-identical (2084 bytes, same SHA256). (b) typed-value set (5 synthetic_guards files, 3 synthetic_form files, crawl_values_privacy, crawl_entry_values, explore_ai_values x2, explore_typing): 505 passed in 161.84s; with the advice file = the builder's 546. (c) `git grep _FAKE_DOMAIN src tests scripts` -> none; `FAKE_DOMAIN =` defined once (synthetic_guards.py:20); synthetic_values importers (cli_crawl, explore_replay, explore_typing, routes_crawls, tests/test_explore_typing) import other names only.
- Scope/design: only the 2 files; no new file; synthetic_values.py 297 lines (<=300); `ruff check src tests scripts` -> All checks passed!; `autotester doctor` -> 2 violations, both docs/SNAPSHOT.md (stale-generated, stale-committed), the known ones.
- Builder Pre-check not reused (src identical at 875b3c03 vs head, but I reran the set myself).

## Falsification[E9.2] (own copy F\mut of src, tests, scripts, pyproject; PYTHONPATH=copy src, autotester.__file__ in copy)
Named test test_the_collector_reports_what_it_could_not_resolve: green before (1 passed, 17.16s) -> base alias form `_FAKE_DOMAIN = guards.FAKE_DOMAIN` swapped in -> red (AssertionError at test_cli_advice_resolves.py:151, "Left contains 4 more items, first extra (stages/synthetic_values.py, 55)", the right assertion) -> restored head file, green (1 passed, 14.02s), file hash equal to the worktree file. Copy removed.

## NOT MET
none.

PROPOSED-ISSUE: {"severity":"low","type":"contract-wording","feature":"e2e-fixes","title":"E9.2 names store/mongo_backend.py:73 as the unresolved site; the site this unit fixed is stages/synthetic_values.py (4 f-strings via the alias _FAKE_DOMAIN). The test seam is the real oracle and is met; contract text is stale for this offender.","evidence":"qa/contracts/e2e-fixes.md:724-727"}
PROPOSED-ISSUE: {"severity":"low","type":"process","feature":"advice-collector-fix","title":"My wall was about 15 min: 3 pytest runs (40s, 2m42s, plus a discarded 2m wrong-cwd run) and 1 falsification; passed the 10-min S checkpoint because the affected set was rerun rather than reused. The manifest's 546-test pre-check took 226s alone.","evidence":"Metrics below"}
PROPOSED-ISSUE: {"severity":"low","type":"test-fragility","feature":"synthetic_values","title":"The collector resolves only a literal bound in the defining module; an attribute alias (X = mod.NAME) silently re-opens the hole. Fixed here by import by name; a comment at the import would stop a re-alias. Wording only.","evidence":"tests/advice_scan.py:59-69"}

EXECUTOR: claude-fable-subagent (checker: claude-sonnet-subagent)
Memory free commit before each pytest start: 3055, 1920, 2168, 1778, 2050, 2154, 2490 MB (min 1778; never under 1500).
Not verified: nothing mandatory outstanding; no live site, no browser, no full suite (by policy).
Metrics: start=2026-11-23T09:12:46Z end=2026-11-23T09:28:30Z wall_min=15 agent_min=unavailable blocked_min=0 suite_runs=0 repeat_runs=0 mutations=1 cycle=0 resumes=0 tokens=unavailable policy=proportional-verification/2026-11-22.19 check_s=944 mutants=0 defects_unit=0 defects_6c=0 slow: affected-set rerun and tests 7 min
