# Verdict A - store-public-keys (blind coordinator A), repair check
VERDICT: PASS
Cycle checked: 1
Sha: ba083f10 (code 1901c25d, base 16f9d9f3, repair base 54d3d326)
Policy: proportional-verification/2026-11-22.19 (pinned by manifest)
TIER: L (security gate list; dual-trigger src/autotester/store/mongo_routes.py:195 verified: def repo_redactor)

## Check plan
Repair check. Closed finding re-proved by own run. Diff 54d3d326..ba083f10 read in full (env.py cosmetic, mongo_routes.py 202-206, test file restructure). Own affected run (11 files, one process), own adversarial probes Q1-Q11, 1 falsification per changed criterion (M56(a), M56(c)) in own copies, ruff, doctor, size, scope. No UI, no live.

## Cycle-0 finding (M56(a)/(c)(3)/(c)(5) label collision): CLOSED
sources are collected per source and the values of EACH source go to public_env_values (mongo_routes.py:202-206). Own probes in a fresh copy: Q1 (stored credential + extra "PL_PASS@store"), Q2 (mongo_uri==V + extra "PATHLYNKS_MONGO_URI"), Q6 (session label), Q3/Q4 (extra labelled with the public key's name), Q5 (two collisions at once), Q7 (lowercase public name holds V), Q8 (credential under the public name in another project, plus its @store label): all five writes refused where a source holds V; Q4 shows the declared value still passes when nothing else holds it.

## Criteria
M56(a) MET (test_a, c2, c3, c4_c5, c6, c8, c9 + Q1-Q8) | (b) MET (reused: file untouched by repair; test_a/test_a_..blob_key green in the 34) | (c) MET (items 1-7, plus collision forms c8/c9) | (d) MET, (e) MET, (f) MET, (g) MET, (h) MET, (i) MET, (k) MET: inputs unchanged except cosmetic docstring/blank line in env.py and 5 lines in mongo_routes.py; all in the 34 passed of the fresh copy (and the 2 earlier cycle-0 runs are the same tests) | (j) n/a not claimed | M8 MET (stored credential refused in doc and blob; test_credential_store_u11, mongo_backend_fence, blobs_mongo green).
Own run: 11 test files (store_public_keys, credential_store_u11, mongo_backend_fence, blobs_mongo, session_store_u12_redaction, schedule_tick, ui_credential_exemption_scope, ui_credential_exemption, secrets, ui_error_pages, litellm_guard): 192 passed, 1 xfailed (strict TS6) in 74.99s.
Scope: git diff 16f9d9f3..ba083f10 --stat = 3 src files (secrets.py, env.py, mongo_routes.py), tests/test_store_public_keys.py, the manifest; no new source file; PUBLIC_ENV_KEYS literal unchanged (test_i green, diff has only the docstring lines changed); env.py 300, mongo_routes.py 300, secrets.py 294, test file 298 lines; ruff All checks passed; doctor 2 violations, both docs/SNAPSHOT.md (stale-generated, stale-committed).
Test restructure: no assertion lost. c4/c5 became one parametrised test over session|uri with the same assertions (the standalone `V in stored_session_values()` check is now `next(...)` in hold_value, which raises if absent); only section-header comments were removed; c8 (3) and c9 (2) added.

## Falsification (own copies, outside repo, one mutant each; named file green before, red after; the unmutated tree is the restoration, 34 passed)
A  M56(a): `public_env_values(values, held.values())` (merged dict): green 34 passed -> red 3 failed, first red test_c8_..._[credential]
C  M56(c): rule not shown the session source: green 34 passed -> red 3 failed, first red test_c4_c5_..._[session] (also c8[session], c9[session])
Bound tree wt: git status clean. Mutant and run copies removed.

## Point 4 (manifest note, behaviour that existed before)
Q10/Q9 (copies): an `extra` entry whose label equals a NON-PUBLIC `.env` key name replaces that key's value in the merged label dict, so the replaced secret leaves the list; same result on the base mongo_routes.py/env.py (reproduced). Ruling: OUTSIDE this unit. M56(a) defines the loss as "The list loses V and nothing else" and the unit head line says the list "holds exactly what it held before minus every declared-public value"; the label-collision drop of a non-public value is what it held before, and V is never exempted by it (V under a non-public key stays held through that key unless BOTH labels are overwritten, which is the same pre-existing drop). No caller in src passes `extra` (mongo_backend.py default and blobs use repo_redactor()). The in-scope collision (a source's value hiding V from the rule) is fixed. Not a FAIL.

## PROPOSED-ISSUE
PROPOSED-ISSUE: {"severity":"low","title":"repo_redactor: a same-label `extra` entry drops a non-public .env or stored value from the gate list (pre-existing, reproduced at base 16f9d9f3); no src caller passes extra; fix = keep list entries per source, not per label","evidence":"src/autotester/store/mongo_routes.py:205,207 (held label merge, {**values, **held}); probes Q9/Q10"}
PROPOSED-ISSUE: {"severity":"low","title":"stale gate: a gate built while V is exempt is not rearmed when .env is edited by hand or by set_env_values (file credential mode); a second non-public key set to V after the build leaves V accepted until the next rearm/restart (Q11). Staleness of newly added .env values is pre-existing; only rearm on store/session/credential writes exists","evidence":"src/autotester/ui/env_editor.py:210 (set_env_values never calls _rearm), probe Q11"}

Memory (free commit MB): readings 3050, 3247, 3291, 2910, 3023, 3492, 3408; lowest 2910; no stop.
Metrics: start=2026-11-23T08:31:21Z end=2026-11-23T08:41:00Z wall_min=10 agent_min=10 blocked_min=0 suite_runs=0 repeat_runs=0 mutations=2 cycle=1 resumes=0 tokens=unavailable builder_min=unavailable check_min=10 maker_tokens=unavailable checker_tokens=unavailable policy=proportional-verification/2026-11-22.19 check_s=600 mutants=0 defects_unit=0 defects_6c=0
