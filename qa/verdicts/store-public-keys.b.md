# Verdict - store-public-keys - blind coordinator B - cycle 1 (repair check)

VERDICT: PASS
Cycle checked: 1
SHA: ba083f10 (code 1901c25d; repair range 54d3d326..ba083f10; base 16f9d9f3)
Policy: proportional-verification/2026-11-22.19
TIER: L (dual-trigger security mongo_routes.py:195; tick --route 16f9d9f3..ba083f10 -> floor L, dual true, rule auth-secrets on browser/secrets.py)

## Cycle-0 findings of seat B
None (cycle-0 PASS, 3 PROPOSED-ISSUE lows). Retired `lane=` Metrics field is gone from the manifest Metrics line.

## Criteria
- M56(a) MET: 34 passed own run (wt, ba083f10); test_c8 x3 and test_c9 x2 green; mutant A red (below).
- M56(b) MET: inputs changed (mongo_routes.py), re-run: test_a x2 in the 34 passed; gates keep repo_redactor default (blobs/mongo_backend unchanged).
- M56(c) MET: c1..c9 in 34 passed; own probes (copy, 7 passed): extra labelled with public key name and equal to V refused; extra colliding with credential label and value V refused; all four sources populated with other values -> V passes, each other value refused; quoted/CRLF/export/comment .env forms of a second key holding V -> V refused; label collision across session source -> refused; V inside a longer stored secret -> V exempt, longer refused; stored secret contained in V -> V refused.
- M56(d) MET, (e) MET, (f) MET, (g) MET, (h) MET, (i) MET: same 34 passed; wider run 179 passed 1 xfailed (fence, u11, u11_routes, u11f, blobs_mongo, u12_redaction, u12f, schedule_tick, exemption_scope, exemption, env_loading, error_pages); schedule_tick strict xfail still xfails.
- M56(i) scope: diff 16f9d9f3..ba083f10 = 3 src files + tests/test_store_public_keys.py + manifest; no new src file; PUBLIC_ENV_KEYS literal unchanged (one key); env.py 300, mongo_routes.py 300, secrets.py 294, test 298 lines; ruff clean; doctor 2 violations, both docs/SNAPSHOT.md.
- M56(j) not claimed. M56(k) MET (dual-trigger cites mongo_routes.py:195 = def repo_redactor).
- M8, C5 MET (u11, fence, blobs_mongo, test_c3, test_f).
- Evidence reuse: none from cycle 0 beyond the unchanged diff reads of secrets.py (untouched in 54d3d326..ba083f10).
- Test-file diff 54d3d326..ba083f10 read: no assertion lost. c4 and c5 became one parametrised test over a new `hold_value` helper (same session and URI set-up, same refused() assertions); c8, c9 new; comment lines removed only.

## Falsification (own copies of src+tests+scripts+pyproject outside the repo; green before, red after, restored)
| mutant | criterion | before | after (first red) | restored |
| A: public rule fed held.values() of the merged dict (fix reverted) | M56(a) | 34 passed | 3 failed (test_c8 [credential]) | 34 passed |
| C1: rule not shown the extra source (sources[:3]) | M56(c)(6) | 34 passed | 2 failed (test_c6 [PATHLYNKS_USER_LOGIN_URL]) | 34 passed |
| C2: rule not shown the stored-credential source (sources[1:]) | M56(c)(3) | 34 passed | 5 failed (test_c3 [where0]) | 34 passed |
mutants=3. No import/setup failures.

## Point 4 ruling (label merge left unfixed)
Outside this unit's criteria. M56(a) requires the list to hold "exactly what it held before minus every declared-public value"; base 16f9d9f3 already merged `{**values, **stored, **session, **uri, **extra}`, so a colliding label overwriting a non-public secret is the baseline list, not a loosening by this unit. M56(c)(6) concerns an `extra` value that stays refused, which holds. My probe p7 reproduced it (extra labelled with a non-public .env key name makes that key's value pass); no src caller passes `extra`. The V-specific forms (label hiding a source's V) ARE inside the criteria and are fixed.

## PROPOSED-ISSUE
PROPOSED-ISSUE: {"severity":"low","type":"security-hardening","title":"repo_redactor label merge lets an extra entry with a colliding label drop a non-public secret from the list (pre-existing at 16f9d9f3; no src caller passes extra)","evidence":"src/autotester/store/mongo_routes.py:205-207"}
PROPOSED-ISSUE: {"severity":"low","type":"process","title":"env.py and mongo_routes.py at exactly 300 lines; test file 298; next edit must split first","evidence":"src/autotester/core/env.py, src/autotester/store/mongo_routes.py"}
PROPOSED-ISSUE: {"severity":"low","type":"wording","title":"Doc gate is cached: a hand-edited .env key equal to V does not refuse V until rearm (pre-existing for every .env change); credential and session writes rearm","evidence":"src/autotester/store/mongo_backend.py:63,246"}

## Not verified
Real .env/Mongo (never opened), D-142 What 1, pre-push full sharded suite (.13-2 (a)).

Memory (free commit MB): 3416 before first pytest; 3361 before probes; 2554/2916/2982 at mutant batch; 3376 before affected set; never below 800, no start below 1500.
Metrics: start=2026-11-23T08:31:00Z end=2026-11-23T08:42:10Z wall_min=11 agent_min=unavailable blocked_min=0 suite_runs=0 repeat_runs=0 mutations=3 cycle=1 resumes=0 tokens=unavailable builder_min=unavailable check_min=11 maker_tokens=unavailable checker_tokens=unavailable policy=proportional-verification/2026-11-22.19 check_s=670 mutants=3 defects_unit=0 defects_6c=0
EXECUTOR: claude-fable-subagent (checker: claude-sonnet-subagent)
