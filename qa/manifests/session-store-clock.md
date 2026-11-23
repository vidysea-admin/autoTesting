# Manifest - session-store-clock (test-only repair of a clock time bomb in the session-store test rig)

Contract: none new. The unit keeps `qa/contracts/mongo-store.md` (session store, M38-M40) tests green in a long serial run; criterion `clock-shift` is stated below. `qa/contracts/` is not touched.
Issues: none new. Found by a clock-shift run (9 failed, 37 passed on 4b33b425); the 9 tests pass alone and fail in a full serial run longer than 3600 s after collection.
Authority: no D-entry needed; test-only edit in one existing test helper; no contract, product, conftest, fixture or assertion touched.
Status: merged-no-check (test-lane)
Fix cycle: 0
Policy-Version: proportional-verification/2026-11-22.19
Tier: S
Dual check: no - test-only change (one constant added, one default changed in one test helper); no security, auth, tenancy or prod-write product code is edited, so no dual-trigger applies
Persona walk: skip (backend-only test helper; no route, template, screen or flow)
Criteria: clock-shift
Base: 4b33b425 (branch wave/session-store-clock, worktree outside the repo)
Test commit: b14b1153 (the manifest cannot name its own commit; the pre-checks below ran on the identical content of that test change)
Executor: claude-sonnet-subagent (maker builder), 2026-11-23.
Test-only: no product code changed (`src/autotester/browser/profiles.py` is correct and untouched; `git diff --stat 4b33b425..b14b1153` shows only `tests/session_store_support.py`).

## Criterion
- **clock-shift:** the three session-store test files (`tests/test_session_store_u12.py`, `tests/test_session_store_u12f.py`, `tests/test_session_store_u12_redaction.py`) pass even when `time.time()` runs more than 3600 s past collection. No assertion about product behaviour changes, none is weakened, deleted or skipped.

## What broke and why
`tests/session_store_support.py:26` set `NOW = time.time()` at import; line 37 gave the default cookie `expires=NOW + 3600`, bound when `def cookie` ran; `sample()` (lines 42-44 at 4b33b425) used that default for all four of its cookies (`sid` and `lang` are the in-scope ones the tests read back; `e` and `par` are scoped out anyway). `src/autotester/browser/profiles.py` `_expired` (`0 < expires <= now`, lines 104-106) drops expired cookies in `save_session` (line 123, `now=None` -> `time.time()`) and in `load_session` (line 167). In a serial run longer than an hour after collection, every default-expiry cookie was therefore dropped on save, so the fake context's `cookies` stayed `[]`. The 9 tests asserted on those cookies:
- tests/test_session_store_u12.py::test_an_exported_state_is_stored_plain_scoped_and_nowhere_else
- tests/test_session_store_u12.py::test_a_restore_re_scopes_what_the_store_holds
- tests/test_session_store_u12.py::test_a_restore_adds_cookies_and_a_scoped_local_storage_script
- tests/test_session_store_u12f.py::test_a_manual_login_is_saved_under_the_project_account
- tests/test_session_store_u12f.py::test_a_normal_run_restores_the_project_account_login
- tests/test_session_store_u12f.py::test_a_failed_login_never_replaces_a_good_stored_session
- tests/test_session_store_u12f.py::test_a_proven_login_is_saved
- tests/test_session_store_u12_redaction.py::test_a_captured_session_joins_the_redactor_and_the_prompt_gate
- tests/test_session_store_u12_redaction.py::test_role_sessions_save_after_sign_in_and_restore_per_account

## Test diff (the whole change)
```
tests/session_store_support.py
-NOW = time.time()  # cookies live an hour past import; the real clock runs a few seconds
+NOW = time.time()  # the `now=` the tests pass explicitly; never a default cookie expiry
+FAR_FUTURE = 4102444800  # 2100-01-01 UTC: a default cookie must outlive any run, whatever the clock
-           expires: float = NOW + 3600) -> dict:
+           expires: float = FAR_FUTURE) -> dict:
```
Files changed: `tests/session_store_support.py` only (3 insertions, 2 deletions; 109 lines, still under the 300-line cap). No new file. Plus this manifest.

Dependency check (grep of `tests/` for `session_store_support`): four importers: `tests/test_session_store_u12.py:14`, `tests/test_session_store_u12f.py:17`, `tests/test_session_store_u12_redaction.py:12`, `tests/test_store_public_keys.py:17`. `NOW` is still used, unchanged, by every `save_session(..., now=NOW)` / `load_session(..., now=NOW)` call (u12.py:86,95-97,135-156; u12f.py:69-73,126-127,149,174-229,264-276; redaction.py:76; test_store_public_keys.py:92) and by explicit expiries (`expires=NOW - 1` u12.py:84, `NOW + 60` :84/:88, `NOW + 9e9` :89, `NOW + MAX_AGE_S` :91, u12f.py:204, 214, 226, 238). Each means what it meant: those are explicit values, not the default. The expired-cookie case (`NOW - 1`) is explicit and still expires at `now=NOW`. No test asserts the value of the default expiry (grep of `expires` in the four files: every hit is an explicit value or `-1`). A saved document built from the default cookies now has `expires_at = NOW + MAX_AGE_S` (24 h, from `min([at + MAX_AGE_S, *live])`) instead of `NOW + 3600`; no test reads that value for a default-cookie document, and the age-cap tests (u12.py:136 `now=NOW + MAX_AGE_S + 1` is `None`; u12f.py:205-206) are driven by `MAX_AGE_S` and explicit overrides, not by the default cookie.

## Verification scope
Round: 1 files, 1 criteria, est 15 min - one constant and one default in one helper; one pytest process at a time
Sibling: tests/test_store_public_keys.py:17,92 (imports `NOW`, `cookie`) - checked, green shifted and unshifted
Pre-check[clock-shift]: b14b1153 uv run python -c "import time,sys,pytest;r=time.time;P=type('P',(),{'pytest_collection_finish':lambda s,session:setattr(time,'time',lambda:r()+3700)});sys.exit(pytest.main(['tests/test_session_store_u12.py','tests/test_session_store_u12f.py','tests/test_session_store_u12_redaction.py'],plugins=[P()]))" -> 46 passed, 2 warnings in 23.56s (the clock runs 3700 s past collection; the same run on 4b33b425 gave 9 failed, 37 passed)
Pre-check[clock-shift]: b14b1153 uv run pytest tests/test_session_store_u12.py tests/test_session_store_u12f.py tests/test_session_store_u12_redaction.py -> 46 passed, 2 warnings in 9.89s (control, unshifted clock)
Pre-check[clock-shift]: b14b1153 uv run pytest tests/test_store_public_keys.py -> 34 passed, 3 warnings in 9.99s (the fourth importer of the rig, unshifted)
Pre-check[clock-shift]: b14b1153 uv run python -c "import time,sys,pytest;r=time.time;P=type('P',(),{'pytest_collection_finish':lambda s,session:setattr(time,'time',lambda:r()+3700)});sys.exit(pytest.main(['tests/test_store_public_keys.py'],plugins=[P()]))" -> 34 passed, 3 warnings in 45.45s (the fourth importer, clock shifted +3700 s)
Pre-check[ruff]: b14b1153 uv run ruff check tests/session_store_support.py -> green: All checks passed!
Tests[clock-shift]: tests/test_session_store_u12.py, tests/test_session_store_u12f.py, tests/test_session_store_u12_redaction.py, tests/test_store_public_keys.py - the four files that import `session_store_support`; the nine listed above are the ones that went red under the shifted clock, the rest pin that nothing else moved
Falsify[clock-shift]: red@4b33b425 green@b14b1153 - throwaway copy of src, tests, scripts, pyproject.toml, uv.lock, README.md under the scratchpad (`mut-ssclock`, outside the repo and the VS Code workspace; its own `.venv`; `autotester.__file__` printed inside the copy). In the copy only `tests/session_store_support.py` line 38 was set back to `expires: float = NOW + 3600` (the behaviour of the base file; `FAR_FUTURE` left defined and unused). The same shifted runner on the copy: 9 failed, 37 passed in 95.87s, and the 9 FAILED ids are exactly the nine listed above (AssertionError on the empty `cookies`, not an import or setup error). The worktree (`wt-ssclock`) was not touched by the mutant: line 38 there still reads `expires: float = FAR_FUTURE`, `git status` clean, and the shifted run there gave 46 passed. One mutant per tree.
Note: protected test change: none. No assertion was weakened, deleted or skipped; no `skip`/`xfail`/`importorskip` added; no `conftest.py`, fixture or contract touched. The only edit changes the default cookie's expiry from "import time + 1 h" to a fixed far-future epoch, which is what the fake context always meant ("a live cookie"); tests that need an expired or short-lived cookie already pass `expires=` explicitly.
Note: memory rule kept: each pytest started at 2500 MB or more of free commit (4000 MB or more for the last two); one pytest process of mine at a time; no Chromium, no live site, no full suite, no `store migrate`.
Note: run on the unfixed tree not repeated; its result (9 failed, 37 passed, the nine ids above) is the brief's measurement and is reproduced by the falsification copy.

## Other time-bomb candidates (listed only, NOT fixed here)
Scan: module-level clock captures in `tests/` (`NAME = ... time.time() / time.monotonic() / datetime.now() / date.today()` at column 0, plus any `= time.time()` anywhere, plus clock calls in `def` defaults and `scope="session"|"module"` fixtures).
- `tests/session_store_support.py:26` `NOW = time.time()` - the defect above; fixed here. `NOW` is now only used as an explicit `now=`, which cannot expire.
- `tests/test_approval_signing.py:36`, `tests/test_approve_cli.py:26`, `tests/test_approve_cli_bounds.py:21`, `tests/test_approve_target_match.py:30`, `tests/test_cli_orchestrate_resume.py:42`, `tests/test_crawl_real_cli.py:33`, `tests/test_standing_approval_grant.py:30`: `TOMORROW = (date.today() + timedelta(days=1)).isoformat()`. Date granularity, one day ahead: cannot expire in a 2-hour run. A run that crosses local midnight turns it into "today", which `cli_crawl._validate_grant` still accepts (`expiry < today` is false; src/autotester/cli_crawl.py:169, end-of-day semantics CN4); it would take a run longer than a day to bite. Not analysed beyond that check.
- `tests/test_auto_size_budget.py:43`, `tests/test_grant_clamp_notes.py:37`: `SOON = (date.today() + timedelta(days=5))`: 5 days, inside the 30-day cap; cannot expire in a 2-hour run.
- `tests/test_ui_production_approval.py:23`: `_SOON = (datetime.now() + timedelta(days=10))`: 10 days; cannot expire in a 2-hour run.
- Not candidates (function-local, read where they are set): `tests/acceptance/test_ta03_real_server.py:57`, `test_ta04_intake_to_knowledge.py:58`, `test_ta14_journeys_and_dead_ends.py:75`, `tests/test_windows_host.py:116` (`deadline = time.time() + N` inside a function), `tests/conftest.py:50` (`cutoff`, inside a function), `tests/state_backends.py:51` (a stamp, inside a method).
- No other module-level clock-derived cookie, token, lease or TTL expiry found in `tests/`. UNVERIFIED: tests that pass a literal epoch or build an expiry from `time.time()` inside a fixture body (scope=module/session fixtures were listed, not each read).

## How to verify
- Shifted: run the Pre-check[clock-shift] first command from the worktree root -> expected `46 passed`.
- Control: `uv run pytest tests/test_session_store_u12.py tests/test_session_store_u12f.py tests/test_session_store_u12_redaction.py` -> expected `46 passed` (no `-q`: pyproject's addopts already sets it).
- Lint: `uv run ruff check tests/session_store_support.py` -> expected `All checks passed!`.
- Falsify: set `expires: float = FAR_FUTURE` back to `NOW + 3600` in a copy outside the repo and rerun the shifted command -> expected 9 failed, 37 passed.

Metrics: start=unavailable end=unavailable wall_min=unavailable agent_min=unavailable blocked_min=0 suite_runs=0 repeat_runs=0 mutations=1 cycle=0 resumes=0 tokens=unavailable policy=proportional-verification/2026-11-22.19 check_s=unavailable mutants=0 defects_unit=0 defects_6c=0
