# Manifest - store-public-keys (D-143)

**Status:** checked-PASS
**Fix cycle:** 1
**Close-out:** dual PASS cycle 1 on ba083f10 (code 1901c25d): seat A qa/verdicts/store-public-keys.md, seat B qa/verdicts/store-public-keys.b.md; cycle-0 history qa/verdicts/store-public-keys.r0.md (A, FAIL, the label-collision finding fixed in 1901c25d) and qa/verdicts/store-public-keys.r0.b.md (B, PASS)
**Contract:** qa/contracts/mongo-store.md (M56 (a)-(k); M8 as amended 2026-11-23), qa/contracts/core-invariants.md (C5 as amended)
**Criteria:** M56(a), M56(b), M56(c), M56(d), M56(e), M56(f), M56(g), M56(h), M56(i), M56(j), M56(k), M8
**Goal task:** none (unit named by D-143)
**Date:** 2026-11-23
**Authority:** D-143 (Approved-by Umesh, "go with the  recommended way", chat 2026-11-23): in-place edits only in `store/mongo_routes.py`, `core/env.py`, `browser/secrets.py` (call the shared rule only), tests, this manifest; no new source file
**Dual check:** required
dual-trigger: security src/autotester/store/mongo_routes.py:195 (`repo_redactor` is the one list behind the store's document and blob secret gates; this unit removes a value from it)
**Persona walk:** skip (backend-only: one gate list, one shared rule, tests; no route, template, screen or flow changed)
**Issues addressed:** none
**Executor:** claude-fable-subagent
**Executor rationale:** one coupled change in three files plus one test file; the rule, its two callers and the gate list are one unit
**Base SHA:** 16f9d9f3 (branch wave/store-public-keys)
**Code SHA:** 1901c25d

## Criteria (quoted verbatim from the contract)
- **M8 — No secret value in a stored document, except through the secret door.** Every `put`/`append_row`/`upsert_row`/blob metadata write passes

- **M56 — The store's secret gate leaves out a value declared public in source, and nothing else (D-143).** `repo_redactor()` (`store/mongo_routes.py`),
  the one list behind the document gate (`MongoBackend._guard`) and the blob gate (`store/blobs.py` `_vet`), holds exactly what it held before
  **minus every declared-public value**, and the rest of this criterion is the definition and its limits. *LOCAL.* serves: O7 · CRITICAL · judges: `store-public-keys`.
  - **(a) Definition.** V is declared public only when ALL hold: (1) V is the non-blank value (`V.strip() != ""`) of an entry of the repo-root `.env` file, as
    `read_dotenv` reads it, whose key is in `core.env.PUBLIC_ENV_KEYS`; (2) no other source holds V: no `.env` entry whose key is not public, no stored
    credential (any project, any key name, including one stored under the public key's own name), no stored browser-session value on the list, not the Mongo URI,
    no `extra` value (a label that equals a public key's name gives `extra` no exemption). "Holds" is exact equality of the whole value. The list loses V and
    nothing else. **Falsifier (one test per source):** the same V is also held by that source; any gate accepts a document or blob containing V.
  - **(b) Both gates, one list.** With V declared public, the document gate accepts a document (`put`, `append_row`, `upsert_row` through the fake backend)
    and the blob gate accepts a blob body, key and content type, whose only listed text is V; neither gate builds its own list (both keep `repo_redactor` as their
    default). **Falsifier:** exempt V in one gate only, or in a gate-local filter; the other gate's test is red.
  - **(c) Stays refused, each planted in a document AND a blob (the existing error types and message text; neither names a key or a value, M9):**
    (1) every other `.env` value, including one under a key that looks public (a key ending `_URL`, a value shaped like a URL); (2) V when it also sits under a
    non-public `.env` key; (3) a stored credential value, including one whose value equals V and one stored under the public key's own name; (4) a stored
    session value (as today: 8 characters or more), including one equal to V; (5) the Mongo URI, including when it equals V; (6) an `extra` value, including one
    labelled with a public key's name or equal to V; (7) a blank or whitespace-only value under a public key (it stays in the list exactly as today).
    **Falsifiers:** exempt by key-name pattern or value shape; drop the sole-source test; compute "other sources" from `.env` only; filter by label after the
    merge; drop the `strip()` test. Each turns the test for its own item red.
  - **(d) Exact text, containment unchanged.** No trim, case-fold, URL parse or trailing-slash normalisation, in either direction. So: (1) a listed value S that is
    contained in V stays listed, and any text carrying V is refused (the exemption never drops S); (2) V contained in a longer listed value S: V is exempt, S is
    refused, a text with S is refused, a text with V alone is accepted; (3) a case or trailing-slash variant of V under a non-public key is a different value: V
    is exempt, the variant stays listed and the gate's own folded match refuses accordingly. **Falsifier:** drop from the list every value contained in V; or
    normalise before the equality test; either is red.
  - **(e) The `.env` file only.** The process environment is not read for a public key and adds no exemption: with `.env` holding V and the process holding a
    different value Q under the same key, V is exempt and Q is neither exempt nor newly refused (as before). No `.env` file: the list is as before. **Falsifier:**
    read `os.environ` for the public key; the Q test is red.
  - **(f) No other path loosens (C5, M34, M40).** With V in `.env` under a public key, `SecretStore.redactor().scrub`, `SecretStore.guard_prompt`, the redactors
    built for logs, traces and reports, and `ui/error_pages._repo_redactor().scrub` still mask or refuse V; `SecretStore.public_values`, the UI submission guard
    (`tests/test_ui_credential_exemption_scope.py`) and the model-prompt gate behave as before and their existing tests pass unmodified. No log, trace, prompt,
    evidence or report path takes its list from `repo_redactor` (checker's grep of `src/`: today only the two gates). **Falsifier:** exempt V inside
    `SecretStore.redactor()` or `core.redact`; the pinned scrub test is red.
  - **(g) One rule, one place.** The "declared public and held by no other source" test has one definition; `SecretStore.public_values` (`browser/secrets.py`)
    and `repo_redactor` both call it, and `public_values` behaves exactly as before. Where it sits is the maker's, inside the three files D-143 names. **Falsifier:**
    a second copy of the rule (the checker's diff read, and `autotester doctor` for a same-named copy).
  - **(h) The `PUBLIC_ENV_KEYS` docstring is true.** It names every code path that reads the set or the shared rule, by module and function (at least
    `SecretStore.public_values` and its caller `ui/credential_guard.py`, `providers/litellm_provider.py` `_env_secret_values`, and `store/mongo_routes.py`
    `repo_redactor` for the store's document and blob gates), and it no longer says only `public_values` reads it. A source-scan test: every module under `src/`
    other than `core/env.py` that names `PUBLIC_ENV_KEYS` or the shared rule is named in the docstring. **Falsifier:** add a reader and leave the docstring; red.
  - **(i) Scope.** The `PUBLIC_ENV_KEYS` literal is byte-identical to before (the checker reads the diff; no key is added by this unit). No new source file. In-place
    edits only in `store/mongo_routes.py`, `core/env.py`, `browser/secrets.py`, plus tests (the existing test files, or one new test file if they would pass 300
    lines, D-143). No change to `store/migrate_state.py`, `store/blobs.py`, `store/mongo_backend.py`, `.env`, any `projects/` document, `docs/` or `CLAUDE.md`. The
    first sentence of every module docstring is unchanged (`docs/MAP.md` is generated from it). The lazy import inside `repo_redactor` and the strict `xfail` TS6
    test (`tests/test_schedule_tick.py`, E9.3(b)) are untouched. Every file stays at 300 lines or fewer and every function at 50 or fewer (`autotester doctor`).
    **Falsifier:** any other file or key in the diff is a step 4c FAIL.
  - **(j) Not claimed.** This PASS does not claim that the re-run of D-142 What 1 succeeds or that any crawl runs. That re-run is a separate, gated step under
    D-143's own conditions (dry run with `--check-remote` first; `--apply` only if it shows exactly the three refused documents to insert, nothing else, 0
    conflicts), never run by a checker. A refusal still prints no cause; naming it is not this unit (see "Not criteria").
  - **(k) Check depth.** Dual check, tier L, two blind coordinators, both must PASS (M8 is judged the same way). The manifest cites
    `dual-trigger: security src/autotester/store/mongo_routes.py:<the line of repo_redactor's def after the edit; 189 before>`. The .10-7 small-security waiver does
    not apply. The pre-push check runs the full sharded suite (.13-2 (a)).

## What changed
- `src/autotester/core/env.py` (300 lines): new `public_env_values(values, held)`, the ONE "declared public" rule (non-blank under a `PUBLIC_ENV_KEYS` key, held by no other key of `values` and by nothing in `held`, exact text). The `PUBLIC_ENV_KEYS` docstring now names every reader (`browser/secrets.py` `SecretStore.public_values` and its caller `ui/credential_guard.py`, `providers/litellm_provider.py` `_env_secret_values`, `store/mongo_routes.py` `repo_redactor`) and no longer says only `public_values` reads it. The `PUBLIC_ENV_KEYS` literal is byte-identical. To stay at 300 lines, the docstrings of `load_repo_env`, `dollar_value_keys`, `TEST_MARKER`, the module docstring (after its first sentence) and the `PROVIDER_KEYS` tuple layout were re-wrapped; no code or meaning changed there.
- `src/autotester/store/mongo_routes.py` (300 lines): `repo_redactor` collects `sources` (stored credentials, stored session values, the Mongo URI, `extra`) as four separate dicts, builds the merged `held` label dict from them for the `Redactor`, and passes the values of EACH source (not of the merged dict) to `public_env_values`, so no label can hide a source's value (fix round 1, line 202-206); it drops the entries whose value is in the public set. The lazy `stored_session_values` import is untouched. `def repo_redactor` is at line 195 (189 before). Fix round 1 also moved the `mongo_uri()` call into the `sources` tuple (walrus) so the function keeps its line count.
- `src/autotester/browser/secrets.py` (294 lines): `SecretStore.public_values` calls `core.env.public_env_values(self._all_values())`; no other change. One consequence, stated: a whitespace-only value under a public key is no longer returned by `public_values` (the shared rule's `strip()` test, M56(a)(1)); previously only the empty string was excluded.
- `tests/test_store_public_keys.py` (new, 298 lines after fix round 1, one file because the existing store-gate files are at 247-256 lines): 34 tests, one or more per sub-point; each "passes the gate" and each of the seven "stays refused" cases runs through three document writes (`put`, `append_row`, `upsert_row` on the fake backend) and two blob writes (body, content type) on a temporary `.env`, the fake Mongo and made-up values.
- Fix round 1 (checker A, cycle 0, `54d3d326`; finding on M56(a), collision form of M56(c)(3) and (c)(5)): the merged `held` dict let a colliding `extra` label (`PL_PASS@store`, `PATHLYNKS_MONGO_URI`, a `session@...` label) replace a source's value, so V became exempt although a source held it. Commits: 6bcf4bc4 (red tests) then 1901c25d (the fix in `store/mongo_routes.py` 202-206, plus two cosmetic points in `core/env.py`: the trailing blank line gone and the `dollar_value_keys` docstring restored to say "no value leaves here"). Tests: `test_c8_*` (3 params, red before the fix) and `test_c9_*` (2 params: a gate built while V was exempt, then a credential or a session value equal to V stored, then `rearm`: V refused; green on both the old and the fixed code, a regression guard). To stay at 300 lines the six section-header comments were removed and `test_c4`/`test_c5` became one parametrised `test_c4_c5_*` over a new helper `hold_value`.
- Checker B (cycle 0) added no finding; its one manifest point (the retired `lane=` field in the Metrics line) is applied.
- unchanged: `store/mongo_backend.py`, `store/blobs.py`, `store/migrate_state.py`, `ui/credential_guard.py`, `providers/litellm_provider.py`, `qa/contracts/`, `docs/`, `.env`, `projects/`.

## Verification scope
Policy-Version: proportional-verification/2026-11-22.19
Tier: L (the store's secret gate is a security boundary and a value leaves its list; dual check)
Round: 4 files, 12 criteria, est 90 min - one shared rule, one gate list, one caller, one test file
Owners: OG-STORE
Base / checked state: 16f9d9f3 / 1901c25d, clean tree
Gate answers: D-143 (the exception and the three files); qa/gates/write-policy-tier.md untouched; C5, M34 and M40 (masking in logs, traces, prompts, reports) unchanged and pinned by the M56(f) tests.
Affected tests / full-suite trigger: the 23 files in Pre-check[covering] (the store-gate files, `test_schedule_tick.py`, the tests of `browser/secrets.py`, `ui/credential_guard.py`, `providers/litellm_provider.py`, `core/env.py`, `ui/error_pages.py` and the new file); the builder ran no full suite (the pre-push check runs it).
Sibling: src/autotester/ui/credential_guard.py:public_values caller - not affected because `SecretStore.public_values` keeps its contract (the existing exemption tests pass unmodified) | src/autotester/providers/litellm_provider.py:_env_secret_values - not affected because it skips the public keys by name and is not edited
Falsification[M56(a)] cycle 1: in its own copy of src/tests/scripts outside the repo (scratchpad `store-public-keys\mutA`), `repo_redactor` takes the "held" values from the merged label dict again (`public_env_values(values, held.values())`): `tests/test_store_public_keys.py` green 34 passed -> red 3 failed (`test_c8_a_colliding_extra_label_cannot_hide_the_source_holding_the_value[credential|uri|session]`) -> restored green 34 passed
Falsification[M56(c)] cycle 1: in its own copy (`store-public-keys\mutC`), the rule is not shown the Mongo URI source: green 34 passed -> red 2 failed (`test_c4_c5_a_stored_session_or_the_mongo_uri_equal_to_the_value_keeps_it_refused[uri]`, `test_c8_..._[uri]`) -> restored green 34 passed
Falsification[M56(a)] cycle 0 (at 85e7920c, still valid, test names unchanged except c4/c5 now one test): in-memory plugin mutant (scratchpad `spk_mut.py`, nothing in the worktree), same nodes before and after - the rule drops the sole-source test: green 29 passed -> red 9 failed (c2, c3 x3, c4, c5, c6 x2, f) -> restored green 29 passed; the rule reads "other sources" from `.env` only: red 7 failed (c3 x3, c4, c5, c6 x2) -> restored green
Falsification[M56(c)]: the rule drops the `strip()` test: red 2 failed (c7 whitespace, c7 blank-param) -> restored green
Falsification[M56(d)]: the rule normalises (casefold, trailing slash) before the equality test: red 1 failed (d3) -> restored green
Falsification[M56(e)]: the rule also reads the process environment for the public key: red 1 failed (e) -> restored green
Falsification[M56(f)]: not mutated by the builder; M56(f) tests are regression guards that pass before and after (no path they pin was changed); a checker should mutate `SecretStore.redactor()`
Falsification[M56(b)]: not mutated by the builder; the "exempt in one gate only" falsifier needs an edit of `blobs.py` or `mongo_backend.py`, which D-143 forbids; a checker should mutate in a copy
Pre-check[M56(a)]: 1901c25d uv run pytest tests/test_store_public_keys.py -k "test_a_declared or test_c2 or test_c3 or test_c4 or test_c5 or test_c6 or test_c8 or test_c9" -> 15 passed, 19 deselected, 1 warning in 3.07s
Pre-check[M56(b)]: 1901c25d uv run pytest tests/test_store_public_keys.py -k "test_a_declared or test_a_public_value_passes_in_a_blob_key" -> 2 passed, 32 deselected, 1 warning in 2.78s
Pre-check[M56(c)]: 1901c25d uv run pytest tests/test_store_public_keys.py -k "test_c1 or test_c2 or test_c3 or test_c4 or test_c5 or test_c6 or test_c7 or test_c8 or test_c9" -> 20 passed, 14 deselected, 1 warning in 2.71s
Pre-check[M56(d)]: 1901c25d uv run pytest tests/test_store_public_keys.py -k "test_d" -> 3 passed, 31 deselected, 1 warning in 2.60s
Pre-check[M56(e)]: 1901c25d uv run pytest tests/test_store_public_keys.py -k "test_e" -> 2 passed, 32 deselected, 1 warning in 1.83s
Pre-check[M56(f)]: 1901c25d uv run pytest tests/test_store_public_keys.py -k "test_f" -> 3 passed, 31 deselected, 2 warnings in 14.90s ; uv run pytest tests/test_ui_credential_exemption_scope.py tests/test_ui_credential_exemption.py tests/test_secrets.py tests/test_schedule_tick.py -> 61 passed, 1 xfailed, 9 warnings in 23.07s (unmodified; the xfail is the strict TS6 test)
Pre-check[M56(g)]: 1901c25d uv run pytest tests/test_store_public_keys.py -k "test_g" -> 1 passed, 33 deselected, 1 warning in 1.63s
Pre-check[M56(h)]: 1901c25d uv run pytest tests/test_store_public_keys.py -k "test_h" -> 2 passed, 32 deselected, 1 warning in 1.66s
Pre-check[M56(i)]: 1901c25d uv run pytest tests/test_store_public_keys.py -k "test_i" -> 1 passed, 33 deselected, 1 warning in 1.59s ; git diff --stat 16f9d9f3..1901c25d -> 3 source files + 1 new test file, nothing else; doctor: no size violation
Pre-check[M56(j)]: 1901c25d (not claimed; no test) -> n/a, the re-run of D-142 What 1 is a separate gated step and was not run; no `autotester store migrate` in any mode, no connection to any Mongo or live site
Pre-check[M56(k)]: 1901c25d node D:/ai_os/.claude/skills/maker/tools/tick.mjs --lint-manifest qa/manifests/store-public-keys.md -> exit 0, no ERROR; one WARN stage-log-missing (qa/stage-log.jsonl rows are the conductor's, not the builder's)
Pre-check[M8]: 1901c25d uv run pytest tests/test_credential_store_u11.py tests/test_mongo_backend_fence.py tests/test_blobs_mongo.py -> 57 passed, 1 warning in 10.65s
Pre-check[C5]: 1901c25d uv run pytest tests/test_store_public_keys.py -k "test_c1 or test_c2 or test_c3 or test_c4 or test_c5 or test_c6 or test_c7 or test_c8 or test_c9" -> 20 passed, 14 deselected, 1 warning in 2.71s (same run as M56(c); the unchanged-masking half is M56(f): 3 passed, 31 deselected, 2 warnings in 14.90s)
Tests[C5]: tests/test_store_public_keys.py::test_c3_*, ::test_c8_*, ::test_f_* - C5 as amended says the store gate leaves out only a declared-public value; every other value stays refused and every other masking path is unchanged
Pre-check[covering]: 1901c25d uv run pytest tests/test_mongo_backend_fence.py tests/test_credential_store_u11.py tests/test_credential_store_u11_routes.py tests/test_credential_store_u11f.py tests/test_blobs_mongo.py tests/test_blobs.py tests/test_session_store_u12.py tests/test_session_store_u12_redaction.py tests/test_session_store_u12f.py tests/test_schedule_tick.py tests/test_secrets.py tests/test_secrets_host_match.py tests/test_ui_credential_exemption.py tests/test_ui_credential_exemption_scope.py tests/test_ui_auth_envkeys.py tests/test_ui_auth_hardening.py tests/test_credential_guard_server_key.py tests/test_state_sweep_u3b.py tests/test_litellm_guard.py tests/test_litellm_provider.py tests/test_env_loading.py tests/test_env_dollar_warning.py tests/test_ui_error_pages.py tests/test_store_public_keys.py -> 504 passed, 1 xfailed, 15 warnings in 249.36s (0:04:09) (one process, no full suite)
Pre-check[ruff]: 1901c25d uv run --project <WT> ruff check src tests scripts -> All checks passed!
Pre-check[doctor]: 1901c25d uv run --project <WT> autotester doctor -> 2 violation(s); both violations are docs/SNAPSHOT.md (stale-generated and stale-committed; a generated file this unit does not touch, drifted on master); no size or duplicate-definition violation
Tests[M56(a)]: tests/test_store_public_keys.py::test_a_declared_public_value_passes_both_gates_and_nothing_else_does, ::test_c2_*, ::test_c3_* (a stored credential in any project, under any key name, including the public key's own), ::test_c4_c5_* (stored session value, Mongo URI), ::test_c6_*, ::test_c8_* (a colliding `extra` label over a credential, the Mongo URI, a session value), ::test_c9_* (gate built while exempt, then a credential or session equal to V stored, then rearm: refused)
Tests[M56(b)]: tests/test_store_public_keys.py::test_a_declared_public_value_passes_both_gates_and_nothing_else_does, ::test_a_public_value_passes_in_a_blob_key_too (document: put, append_row, upsert_row; blob: body, content type, key; both on the default `repo_redactor`)
Tests[M56(c)]: tests/test_store_public_keys.py::test_c1_* (three other `.env` values, URL-shaped and `_URL` keys), ::test_c2_*, ::test_c3_*, ::test_c4_c5_*, ::test_c6_*, ::test_c7_* (blank and whitespace-only under a public key), ::test_c8_* (collision form of items 3, 5 and the session value), ::test_c9_* (rearm after a credential or session equal to V is stored); items (1)-(7) each in a document write and a blob write
Tests[M56(d)]: tests/test_store_public_keys.py::test_d1_*, ::test_d2_*, ::test_d3_* (listed value inside V; V inside a longer listed value; case and trailing-slash variants)
Tests[M56(e)]: tests/test_store_public_keys.py::test_e_the_process_environment_adds_no_exemption_and_no_refusal, ::test_e_no_env_file_leaves_the_list_as_before
Tests[M56(f)]: tests/test_store_public_keys.py::test_f_* (SecretStore.redactor().scrub, guard_prompt, ui/error_pages._repo_redactor().scrub still hold V; public_values unchanged; only the two gates take their list from repo_redactor) and the unmodified tests/test_ui_credential_exemption_scope.py
Tests[M56(g)]: tests/test_store_public_keys.py::test_g_the_rule_is_defined_once_and_both_callers_call_it
Tests[M56(h)]: tests/test_store_public_keys.py::test_h_the_docstring_names_every_reader, ::test_h_every_module_naming_the_set_or_the_rule_is_in_the_docstring (source scan)
Tests[M56(i)]: tests/test_store_public_keys.py::test_i_the_public_key_literal_is_unchanged; the diff read and `autotester doctor` (sizes, one definition); tests/test_schedule_tick.py (strict xfail TS6 still xfails: the lazy import is untouched)
Tests[M56(j)]: none (not claimed)
Tests[M56(k)]: none (process criterion: dual check, tier L; the dual-trigger line above)
Tests[M8]: tests/test_store_public_keys.py::test_c3_* (a stored credential is refused in a document and a blob), tests/test_credential_store_u11.py
Note: the covering run and the per-criterion runs ran on the tree of 1901c25d; the manifest commit that follows touches only this file. Cycle 1 red tests: 6bcf4bc4 held `test_c8_*` red (3 failed, 31 passed) before the fix 1901c25d turned them green (34 passed). Cycle 0: the first commit d86775a5 holds the tests red (16 of 29 failed because the declared-public value was refused; the 13 that passed are the stays-refused and scope guards, which hold before and after). Memory rule: every run started at 1500 MB or more of free commit (some runs waited for it). The real `.env` was never read; test values are made up (`https://login.example.test/app`).
Note (readings): (1) M56(b) key carrier: a URL value cannot be a blob key (safe_key), so the key case uses a made-up key-safe public value (`login-example-test`) through the same default list. (2) M56(d)(3): `V` itself is asserted off the list (`repo_redactor().is_clean(V)`), and each variant text is refused through both gates; a text carrying `V` alone with a case-variant listed was not asserted through the gate, because the gate's folded match may refuse it through the variant. (3) M56(c)(5): the Mongo URI equal to `V` is shown to `repo_redactor` by replacing `mongo_routes.mongo_uri` (the fake store needs a valid mongodb:// URI to open). (4) M56(e) "Q neither exempt nor newly refused": Q is asserted accepted, as before, because Q is not on the list.
Note (label merge, outside this unit, NOT fixed, for the owner): the same label merge existed at base 16f9d9f3 (`Redactor({**redaction_values(values), **stored_session_values(), **{MONGO_URI_ENV: uri}, **extra})`) and still builds the `Redactor` input after this fix. A scratch probe in copies outside the repo (a stored credential Q under `PL_PASS`, made-up value, `.env` without a public key) shows Q refused by all five writes without `extra` and ACCEPTED by all five with `extra={"PL_PASS@store": "<other made-up value>"}`, on both the base `mongo_routes.py`/`env.py` and on the fixed code. So a colliding `extra` label drops a non-public secret from the gate's list entirely; no caller in `src/` passes `extra` today. Not widened here (scope: D-143).
Metrics: start=2026-11-23T12:30:00Z end=2026-11-23T13:45:00Z wall_min=75 agent_min=unavailable blocked_min=0 suite_runs=0 repeat_runs=0 mutations=5 cycle=1 resumes=0 tokens=unavailable policy=proportional-verification/2026-11-22.19 check_s=unavailable mutants=7 defects_unit=1 defects_6c=0

## How to verify (commands + expected)
- `uv run pytest tests/test_store_public_keys.py` -> expected: 34 passed.
- `uv run pytest tests/test_credential_store_u11.py tests/test_mongo_backend_fence.py tests/test_blobs_mongo.py tests/test_session_store_u12_redaction.py tests/test_schedule_tick.py tests/test_ui_credential_exemption_scope.py` -> expected: all passed (one strict xfail in test_schedule_tick.py).
- `uv run ruff check src tests scripts` -> expected: All checks passed.
- `uv run autotester doctor` -> expected: 2 violations, both on docs/SNAPSHOT.md (known on master).

## Actual outputs (from maker's own run)
- M56 all sub-points: 34 passed (per-criterion counts in the Pre-check lines).
- Affected set: 504 passed, 1 xfailed, 15 warnings in 249.36s (0:04:09).
- ruff: All checks passed! | doctor: 2 violation(s), both docs/SNAPSHOT.md.

## Capability coverage (each new claim -> its isolating falsification)
| Criterion | capability | the check that covers it | the falsifying edit | observed |
|---|---|---|---|---|
| M56(a) | a declared-public value held by no other source is off the gate list | tests/test_store_public_keys.py::test_c2_*, test_c3_*, test_c4_c5_*, test_c6_* | the rule drops the sole-source test (cycle 0, 29 tests) | before `29 passed`, after `9 failed`, restored `29 passed` |
| M56(a) | no label can hide a source's value (cycle 1) | tests/test_store_public_keys.py::test_c8_* | `repo_redactor` passes `held.values()` of the merged dict again (copy `mutA`) | before `34 passed`, after `3 failed`, restored `34 passed` |
| M56(c)(5) | the Mongo URI equal to V keeps it refused, also under a colliding label (cycle 1) | tests/test_store_public_keys.py::test_c4_c5_*, test_c8_*[uri] | the rule is not shown the URI source (copy `mutC`) | before `34 passed`, after `2 failed`, restored `34 passed` |
| M56(c) | a blank or whitespace-only public value stays on the list | tests/test_store_public_keys.py::test_c7_* | the rule drops `strip()` | before `29 passed`, after `2 failed`, restored `29 passed` |
| M56(d) | exact text, no normalisation | tests/test_store_public_keys.py::test_d3_* | the rule normalises before equality | before `29 passed`, after `1 failed`, restored `29 passed` |
| M56(e) | `.env` only, never the process environment | tests/test_store_public_keys.py::test_e_the_process_environment_adds_no_exemption_and_no_refusal | the rule reads the process environment | before `29 passed`, after `1 failed`, restored `29 passed` |

## Live browser evidence
Not UI-touching - no surface changed: `core/env.py`, `store/mongo_routes.py`, `browser/secrets.py` (a pure rule, a gate list and one call) and tests; no route, template or static asset.

## Status: checked-PASS
