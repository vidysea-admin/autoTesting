# Verdict - store-public-keys - blind coordinator B

VERDICT: PASS
Cycle checked: 0
SHA: 54d3d326 (code 85e7920c, base 16f9d9f3)
Policy: proportional-verification/2026-11-22.19
TIER: L (dual-trigger security mongo_routes.py:195; tick --route 16f9d9f3..54d3d326 -> floor L, dual true, rule auth-secrets on browser/secrets.py; manifest Tier L, Dual check required: no gap)
SCOREBOARD: M56(a)-(i) MET, M56(j) not claimed (no check), M56(k) MET (process), M8 MET, C5 MET

## Check plan
Logic/security change in the store secret gate: diff read (4c), own copy-mutants (1 per changed criterion), manifest commands and affected tests, own probes aimed at making a real secret pass or the public value get refused. No UI, no live, no browser, no portal. No full suite (pre-push owns it).

## Criteria
- M56(a): MET. `uv run pytest tests/test_store_public_keys.py` -> 29 passed (wt) and 29 passed in own copy; own probes (test_probe_b, 7 tests, in a copy, not in the repo) all passed: rule direct ({PUB:V,A:V}->empty; held V->empty; non-public key never exempt; whitespace-only -> empty; " V" is a different value).
- M56(b): MET. Both gates keep repo_redactor as default (blobs.py:143,201, mongo_backend.py:63 unchanged); put/append_row/upsert_row and blob body/content type/key accept V.
- M56(c): MET. Items 1-7 pass in test_c1..c7, each doc and blob. Own probes: V plus a real secret in one text refused; stored credential that CONTAINS V refused, V alone accepted; prefix secret listed -> V refused.
- M56(d): MET. test_d1..d3 pass; exact equality, no normalisation (diff read: `v not in others`, `v not in public`).
- M56(e): MET. test_e x2; `.env` only (public_env_values never reads os.environ).
- M56(f): MET. test_f x3 plus unmodified tests (test_ui_credential_exemption_scope, test_ui_credential_exemption, test_secrets, test_schedule_tick): in the 343 passed, 1 xfailed run. Grep src/: repo_redactor defined/imported only in store/mongo_routes.py, store/mongo_backend.py, store/blobs.py.
- M56(g): MET. One def `public_env_values` (core/env.py:295); called by browser/secrets.py:269 and store/mongo_routes.py:205; diff read shows no second copy; doctor: no duplicate-definition violation.
- M56(h): MET. Docstring (env.py:283-291) names SecretStore.public_values, ui/credential_guard.py, providers/litellm_provider.py _env_secret_values, store/mongo_routes.py repo_redactor; test_h x2 pass.
- M56(i): MET. Diff 16f9d9f3..54d3d326: 3 source files modified + tests/test_store_public_keys.py + the manifest; no new source file; PUBLIC_ENV_KEYS literal and key set unchanged (the PROVIDER_KEYS tuple only re-wrapped, same 7 names, verified); first sentence of the 3 module docstrings identical; no def/class/route removed; env.py 300, mongo_routes.py 300, secrets.py 294, new test 292 lines; ruff: All checks passed!; doctor: 2 violations, both docs/SNAPSHOT.md (known); test_schedule_tick untouched (xfail still xfails).
- M56(j): not claimed; nothing run toward D-142 What 1; no migrate, no Mongo/live connection.
- M56(k): MET (process). Dual-trigger line cites mongo_routes.py:195 = `def repo_redactor` after the edit (verified); .10-7 waiver not used.
- M8: MET. tests/test_credential_store_u11.py + test_mongo_backend_fence.py + test_blobs_mongo.py inside the 343 passed run; stored credential refused in doc and blob (test_c3).
- C5: MET (same as M56(f), and (c)(3)).

## Test runs (own)
- new file: 29 passed (6.2 s). Affected set (14 files: u11, fence, blobs_mongo, blobs, u12_redaction, schedule_tick, exemption_scope, exemption, secrets, litellm_guard, env_loading, error_pages, credential_guard_server_key, new file): 343 passed, 1 xfailed in 256 s. Second set (u12f, u11f, u11_routes, litellm_provider, secrets_host_match): 83 passed. Candidate re-derivation (shard_suite --candidates): src-term reference hits on repo_redactor are test_blobs_mongo, u11, fence, schedule_tick, u12_redaction, u12f, all run; siblings unchanged (litellm `_env_secret_values` skips public keys by name, not edited).
- Builder's 499-test run not reused (no execution identity record); not needed for any criterion.

## Falsification (each mutant in its own copy of src+tests+scripts; green before, red after, restored)
| mutant | criterion | before | after (first red) | restored |
|---|---|---|---|---|
| a rule ignores `held` | M56(a) | 29 passed | 7 failed (test_c3 stored credential equal to V [where0]) | 29 passed |
| b blob gate builds its own list (blobs.py, in copy) | M56(b) | 29 passed | 11 failed (test_a_declared_public_value_passes_both_gates...) | 29 passed |
| c exempt any `_URL` key value | M56(c) | 29 passed | 12 failed (test_c1 pair0) | 29 passed |
| d drop every listed value contained in V | M56(d) | 29 passed | 1 failed (test_d1) | 29 passed |
| e rule overlays os.environ for public key | M56(e) | 29 passed | 1 failed (test_e_the_process_environment...) | 29 passed |
| f SecretStore.redactor() exempts V | M56(f)/C5 | 29 passed | 1 failed (test_f_masking_and_the_prompt_gate...) | 29 passed |
| g second `def public_env_values` in core/safe_names.py | M56(g) | 29 passed | 2 failed (test_g_the_rule_is_defined_once..) | 29 passed |
| h extra reader of PUBLIC_ENV_KEYS, docstring untouched | M56(h) | 29 passed | 1 failed (test_h_every_module_naming...) | 29 passed |
| i add a key to PUBLIC_ENV_KEYS | M56(i) | 29 passed | 2 failed (test_c1 pair1; test_i_the_public_key_literal_is_unchanged) | 29 passed |
| M8 stored credentials dropped from held | M8 | 51 passed | 7 failed (test_c3 [where0]) | 51 passed |
No import/setup failures (greens come from the copies). mutants=10 (cap 10).

## PROPOSED-ISSUE
PROPOSED-ISSUE: {"severity":"low","type":"test-gap","title":"test_g catches a same-named second rule or a missing call, not a differently named copy of the declared-public rule; the checker diff read is the only guard for that (M56(g) falsifier says so)","evidence":"tests/test_store_public_keys.py:263-268"}
PROPOSED-ISSUE: {"severity":"low","type":"process","title":"env.py and mongo_routes.py now sit at exactly 300 lines; the unit re-wrapped unrelated docstrings and the PROVIDER_KEYS layout to fit, so the next edit to either file must split it first","evidence":"src/autotester/core/env.py, src/autotester/store/mongo_routes.py"}
PROPOSED-ISSUE: {"severity":"low","type":"wording","title":"Manifest Metrics carries the retired lane= field (.16-1) and no builder_min/check_min; stage-log row missing (WARN)","evidence":"qa/manifests/store-public-keys.md Metrics line"}

## Not verified
Live behaviour against the real `.env`/Mongo (never opened, by design); D-142 What 1 re-run (not claimed); pre-push full sharded suite (.13-2 (a), owned by the pre-push step).

Memory (free commit MB): before first pytest 2680 (start) / 3128; before first mutant batch 3414; lowest 1294 (another process on the box; the first batch's c,d,e,f,g runs were skipped by the script at <1500 and re-run after waiting for >=1500; no start below 1500); never below 800.
Metrics: start=2026-11-23T07:53:19Z end=2026-11-23T08:30:00Z wall_min=37 agent_min=unavailable blocked_min=0 suite_runs=0 repeat_runs=0 mutations=10 cycle=0 resumes=0 tokens=unavailable builder_min=unavailable check_min=37 maker_tokens=unavailable checker_tokens=unavailable policy=proportional-verification/2026-11-22.19 check_s=2220 mutants=10 defects_unit=0 defects_6c=0
EXECUTOR: claude-fable-subagent (checker: claude-sonnet-subagent)
