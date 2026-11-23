# Verdict A - store-public-keys (blind coordinator A)
VERDICT: FAIL
Cycle checked: 0
Sha: 54d3d326 (code 85e7920c, base 16f9d9f3)
Policy: proportional-verification/2026-11-22.19 (pinned by manifest)
TIER: L (security gate list; dual-trigger src/autotester/store/mongo_routes.py:195)

## Check plan
Logic/security: diff read (16f9d9f3..54d3d326), own run of tests/test_store_public_keys.py (29 passed), own M8/scope/secrets affected files (158 passed, 1 xfailed), ruff, doctor, own adversarial probes (F\probe\tests\test_probe_a.py), 1 falsification per changed criterion in own copies. No UI, no live, no persona.

## FAILURES
- [M56(a), M56(c)(3), M56(c)(5)] sev: medium (low reachability) - src/autotester/store/mongo_routes.py:202-206. `held` is a merged DICT
  (`{**redaction_values({}), **stored_session_values(), **{MONGO_URI_ENV: uri}, **extra}`); a later entry with the same label silently drops the
  earlier source's VALUE from `held.values()`, so `public_env_values(values, held.values())` no longer sees that source holding V and V becomes exempt.
  Reproduced (probe copy, made-up values; .env PUB=V):
  P1: stored credential PL_PASS=V (put_credentials) + `repo_redactor(extra={"PL_PASS@store": "Qv7-zzzzzz-1"})` -> V accepted by put/append_row/upsert_row/blob body/blob ctype (all five True); without the extra it is refused.
  P2: mongo_uri()==V + `extra={"PATHLYNKS_MONGO_URI": "Qv7-yyyyyy-2"}` -> V accepted by all five; without the extra refused.
  Before this unit V stayed listed under its own .env key in these cases, so this is a regression of a refusal. M56(a) requires "no other source holds V ... any gate accepts a document or blob containing V" as the falsifier.
  Reachability: no caller in src passes `extra` today (grep: mongo_backend.py:63 and the blob default call `repo_redactor()`); a test/caller-supplied label is needed. Fix direction: collect the held VALUES from each source before merging into the label dict (a list of values), not from the merged dict.

## Criteria (all other evidence MET)
M56(a) NOT MET (above; the five per-source tests pass, the label-collision hole is outside them) | (b) MET | (c) MET (items 1-7 pass; (3),(5) see above for the collision form) | (d) MET | (e) MET | (f) MET (grep: only mongo_routes/mongo_backend/blobs take repo_redactor; error_pages has its own) | (g) MET | (h) MET | (i) MET (PUBLIC_ENV_KEYS literal unchanged, 3 src files, no new src file, env.py and mongo_routes.py 300 lines, doctor 2 violations both docs/SNAPSHOT.md, ruff clean) | (j) n/a not claimed | (k) MET (dual, cited trigger line 195 correct) | M8 MET.

## Falsification (each in its own copy of src/tests/scripts; named node green in the copy before, red after)
a drop sole-source test (env.py): green -> red test_c2_the_value_also_under_a_non_public_env_key_stays_refused
b document gate default built without the exemption (mongo_backend.py): red test_a_declared_public_value_passes_both_gates_and_nothing_else_does
c drop strip(): red test_c7_a_whitespace_only_public_value_is_never_declared_public
d normalise casefold/rstrip('/') before equality: red test_d3_case_and_trailing_slash_variants_are_different_values
e read os.environ for public key: red test_e_the_process_environment_adds_no_exemption_and_no_refusal
f exempt V inside SecretStore.redactor(): red test_f_masking_and_the_prompt_gate_still_hold_the_value
g second `def public_env_values` in secrets.py: red test_g_the_rule_is_defined_once_and_both_callers_call_it
h add a reader, docstring untouched: red test_h_every_module_naming_the_set_or_the_rule_is_in_the_docstring
i add a key to PUBLIC_ENV_KEYS: red test_i_the_public_key_literal_is_unchanged
M8 drop stored credentials from `held`: red test_c3_..._keeps_it_refused[where0..2]
Bound tree F\wt never edited (git status clean). Copies removed; probe copy F\probe kept (not a mutant).

## PROPOSED-ISSUE
PROPOSED-ISSUE: {"severity":"low","title":"test_f_only_the_two_gates... pins users by AST; test_c6 covers only a PUB-named label, not the held-source label collision (P1/P2)","evidence":"tests/test_store_public_keys.py:152-157"}

Memory (free commit MB): before first mutant 1593 (first reading 2687); lowest 1593; no stop.
Metrics: start=2026-11-23T07:53:15Z end=2026-11-23T08:09:00Z wall_min=16 agent_min=16 blocked_min=0 suite_runs=0 repeat_runs=0 mutations=10 cycle=0 resumes=0 tokens=unavailable builder_min=unavailable check_min=16 maker_tokens=unavailable checker_tokens=unavailable policy=proportional-verification/2026-11-22.19 check_s=960 mutants=0 defects_unit=1 defects_6c=0
