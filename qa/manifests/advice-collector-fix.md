# Manifest - advice-collector-fix

**Status:** checked-PASS
**Fix cycle:** 0
**Close-out:** 2026-11-23, single check PASS cycle 0 on 721578db (code 875b3c03), tier S: qa/verdicts/advice-collector-fix.md
**Contract:** qa/contracts/e2e-fixes.md (E9.2)
**Criteria:** E9.2
**Goal task:** none (repair of a red the pre-push full suite found on master after the synthetic-guards merge, d0745c92)
**Date:** 2026-11-23
**Dual check:** no (route output below: no hard-boundary rule fired; the diff changes how a module constant is imported, not what any value is)
**Persona walk:** skip (backend-only: one constant import in a generator module; no route, template, screen or flow)
**Issues addressed:** none
**Executor:** claude-fable-subagent
**Executor rationale:** one import and six name uses in one file
**Base SHA:** 03eb6a99 (branch wave/advice-collector-fix)
**Code SHA:** 875b3c03

## Criteria (quoted verbatim from the contract)
- **E9.2 The one unresolved advice site is resolved at its source.**
  `tests/test_cli_advice_resolves.py::test_the_collector_reports_what_it_could_not_resolve` (`:151`) fails with
  `[(store/mongo_backend.py, 73)]`: `raise routes.StoreDocTooLarge(f"{key!r} is {size} bytes; the limit is
  {MAX_DOC_BYTES}")` in the backend's `_guard`. The fix is in `store/mongo_backend.py` (edit in place), as the
  test's own docstring says ("resolve the name, not widen the filter"): the interpolation the collector cannot
  resolve is rewritten so the site resolves, while the message still tells the operator the key, the size and the
  limit. `tests/advice_scan.py` and `tests/test_cli_advice_resolves.py` are not modified; the other hole-report
  self-tests (`:129-143`) still pass.
  *Test seam:* run the file: green; `git diff --stat` shows no change in `tests/advice_scan.py` or
  `tests/test_cli_advice_resolves.py`; the existing `StoreDocTooLarge` tests pass unmodified.
  *Mutation hint:* reintroduce an unresolvable interpolation at any `raise` -> the same test fails (that is its
  job).
  *serves:* intent#O3. *judges:* E9.

Reading note: E9.2 names its own earlier site (`store/mongo_backend.py:73`, fixed before this unit). This unit applies the same rule ("resolve the name, not widen the filter"; the hole-report test as the oracle, "any `raise`" or any f-string) to a new offender. The X19/X20 typed-value contract (`qa/contracts/explore.md`) is not changed: the typed strings are byte-identical (shown below).

## Defect and diagnosis
Unresolved list on master (03eb6a99) from `unresolved_in_source(SRC)`: exactly 4 sites, all in `src/autotester/stages/synthetic_values.py`: lines 55 (`f"autotester-{n}@{_FAKE_DOMAIN}"`), 64 (`f"https://{_FAKE_DOMAIN}/{n % 1000}"`), 127 (`f"{m.group(1)}@{_FAKE_DOMAIN}"` in `_rewrite_emails`) and 151 (`f"{local}@{_FAKE_DOMAIN}"` in `_guard_email`). pytest said "Left contains 4 more items" (the 4 are the whole list, the first one displayed plus 3 hidden).
The collector (`tests/advice_scan.py` `unresolved_in`) reports every f-string that interpolates a SCREAMING_CASE `Name` it cannot put a value to: it knows a module's string-literal constants and names imported from another module in the tree. At 33a27f8a `synthetic_values.py` had `_FAKE_DOMAIN = "autotester.invalid"`, a literal, so it resolved. The synthetic-guards merge (d0745c92) replaced it with `_FAKE_DOMAIN = guards.FAKE_DOMAIN`, an attribute alias the collector cannot render, so every f-string using it became a hole.

## What changed
- `src/autotester/stages/synthetic_values.py` (297 lines, was 297): the alias line `_FAKE_DOMAIN = guards.FAKE_DOMAIN` is gone; `FAKE_DOMAIN` is imported by name (`from autotester.stages.synthetic_guards import FAKE_DOMAIN`, the shape the collector resolves across modules, AT-192) and its 6 uses read `FAKE_DOMAIN`. One definition of the domain remains (`synthetic_guards.FAKE_DOMAIN`); nothing was duplicated. Product-side fix, in place, as E9.2 prescribes.
- Not changed: `tests/advice_scan.py`, `tests/test_cli_advice_resolves.py` (no protected test change; no guard filter, allow-list or `EXPECTED_SITE_COUNT` touched), `qa/contracts/`, `docs/DECISIONS.md`, `synthetic_guards.py`. No new file in `src/`.
- Typed strings byte-identical: a probe script (scratchpad, not in the repo) called `synthetic_value` for 6 element shapes, `_rewrite_emails`, `_cut_foreign_address` and `_guard_email` over 12 inputs on 03eb6a99 and on 875b3c03; the two JSON dumps are `cmp`-identical (861 bytes). The five `test_synthetic_guards_*.py` files and the synthetic-form tests pass (546 passed below).
- After the fix `unresolved_in_source(SRC)` is `[]` and `advice_in_source(SRC)` still has 32 sites (the `EXPECTED_SITE_COUNT`).

## Verification scope
Policy-Version: proportional-verification/2026-11-22.19
Tier: S
Route: `node D:/ai_os/.claude/skills/maker/tools/tick.mjs --route 03eb6a99..875b3c03 --root <wt>` -> `{"floor":null,"dual":false,"rules_fired":[]}` (exit 0). Tier S by judgement: one file, no hard boundary.
Round: 1 files, 1 criteria, est 20 min - one import line and six name uses; one test process
Owners: OG-SYNTHETIC
Base / checked state: 03eb6a99 / 875b3c03, clean tree
Affected set: `shard_suite.py --affected 03eb6a99..875b3c03 --mode unit --with-goldens --list` returned `integration-required` (exit 2: 446 entries, `conftest` / dynamic-glob reasons and the `cli.py` import closure of 672 tests); per rule .13-1 the full suite is not the fallback, so the set below is the `--candidates` reference hits (10 test files naming `synthetic_value`) plus the advice test, `test_crawl_entry_values.py` and `test_synthetic_form_guards.py` (both import `synthetic_values`).
Sibling: src/autotester/stages/explore_typing.py:44,134 (call sites of `synthetic_value`) - not affected because `synthetic_value`'s signature and results are unchanged | src/autotester/stages/synthetic_guards.py:20 (`FAKE_DOMAIN`, the one definition) - not affected, not edited
Falsification[E9.2]: in its own copy of src/tests/scripts/pyproject (scratchpad `advice-fix\fals`, `PYTHONPATH` set to the copy's `src`, confirmed `autotester.__file__` points into the copy), `synthetic_values.py` restored to its 03eb6a99 form (`_FAKE_DOMAIN = guards.FAKE_DOMAIN` alias): `tests/test_cli_advice_resolves.py::test_the_collector_reports_what_it_could_not_resolve` green (546-test run on the fixed tree, and 1 passed in the copy before the edit) -> red (1 failed, AssertionError on the unresolved list) -> restored the fixed file, green (1 passed), `cmp` identical to the worktree file
Pre-check[E9.2]: 875b3c03 uv run --project <wt> pytest tests/test_cli_advice_resolves.py tests/test_synthetic_guards_mask.py tests/test_synthetic_guards_route.py tests/test_synthetic_guards_secret.py tests/test_synthetic_guards_values.py tests/test_synthetic_guards_wire.py tests/test_synthetic_form_guards.py tests/test_synthetic_form_hardening.py tests/test_synthetic_form_values.py tests/test_crawl_values_privacy.py tests/test_crawl_entry_values.py tests/test_explore_ai_values.py tests/test_explore_ai_values_hardening.py tests/test_explore_typing.py -> 546 passed, 20 warnings in 226.30s (0:03:46)
Pre-check[ruff]: 875b3c03 uv run --project <wt> ruff check src tests scripts -> green: All checks passed!
Pre-check[doctor]: 875b3c03 uv run --project <wt> autotester doctor -> ok: only the 2 known docs/SNAPSHOT.md items (stale-generated, stale-committed; known on master), no size or duplicate-definition item
Tests[E9.2]: tests/test_cli_advice_resolves.py::test_the_collector_reports_what_it_could_not_resolve (the criterion's own test; red before, green after), the rest of tests/test_cli_advice_resolves.py (the hole-report self-tests and the 32-site count still pass unmodified); tests/test_synthetic_guards_mask.py, test_synthetic_guards_route.py, test_synthetic_guards_secret.py, test_synthetic_guards_values.py, test_synthetic_guards_wire.py, test_synthetic_form_guards.py, test_synthetic_form_hardening.py, test_synthetic_form_values.py, test_crawl_values_privacy.py, test_crawl_entry_values.py, test_explore_ai_values.py, test_explore_ai_values_hardening.py, test_explore_typing.py - they pin what the crawler types and call `synthetic_value`, so they show the typed strings did not change
Note: Pre-check[E9.2] is one process with no -q and no -x; the red test and its whole file are in it. Before the fix the same file gave 1 failed, 40 passed, 21 warnings in 70.52s (the red this unit repairs).
Note: protected test change: none. This is a product-side fix, so there is no weakened guard to justify and no new "real unresolved advice is still reported" test is needed: the existing hole-report self-tests in `tests/test_cli_advice_resolves.py` (`:129-143`, `unresolved_in(hole) == [3]`) still pass and still prove the collector reports a real unresolved name, and the falsification above shows the guard goes red on an unresolvable interpolation.
Note: memory rule kept: each pytest started at 3400 MB or more of free commit (ruff and doctor at 2100 MB or more); one process of mine at a time; no real `.env`, no live site, no browser, no `store migrate`.
Metrics: start=2026-11-23T14:20:00Z end=2026-11-23T15:10:00Z wall_min=50 agent_min=unavailable blocked_min=0 suite_runs=0 repeat_runs=0 mutations=1 cycle=0 resumes=0 tokens=unavailable policy=proportional-verification/2026-11-22.19 check_s=unavailable mutants=0 defects_unit=0 defects_6c=0

## How to verify (commands + expected)
- `uv run pytest tests/test_cli_advice_resolves.py` -> expected: 41 passed.
- `uv run pytest tests/test_synthetic_guards_mask.py tests/test_synthetic_guards_route.py tests/test_synthetic_guards_secret.py tests/test_synthetic_guards_values.py tests/test_synthetic_guards_wire.py tests/test_synthetic_form_guards.py tests/test_synthetic_form_hardening.py tests/test_synthetic_form_values.py` -> expected: all passed.
- `uv run ruff check src tests scripts` -> expected: All checks passed.
- `uv run autotester doctor` -> expected: 2 violations, both on docs/SNAPSHOT.md (known on master).
