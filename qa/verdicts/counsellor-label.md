# Verdict (coordinator A) - counsellor-label

Date: 2026-11-25. Cycle checked: 0. Retry: 1 (the first attempt, BLOCKED-PROCESS on a 15-minute lock wait, is archived at `qa/verdicts/counsellor-label.r0-1.md`; its floor, line-66 and probe evidence is reused below under the checkpoint identities, unchanged inputs).
Policy-Version: proportional-verification/2026-11-22.19. Checked state: code bafdb4f9 (HEAD e6dc5403 adds only manifests). Base a42eaf0e, an ancestor of HEAD and the merge-base with master.

VERDICT: PASS
SCOREBOARD: 2/2 criteria met, 3/3 approval-path invariants hold
TIER: L (floor recompute `tick.mjs --route a42eaf0e..bafdb4f9` = floor L, dual true, rule student-data on projects/pathlynks-counsellor/project.json; same as the manifest, no raise)

## Check plan
Config + docs + one test changed; security read of the signed-approval gate; no UI, no persona walk, no external data, no LLM output. Routed checks: affected tests, one falsification per changed criterion, security read of `explore_consent.py`, `core/consent.py`, `schema/approval.py` and every consumer of `project.production`.

## Dual trigger ruling
`student-data` is valid under the pinned .19 block (.19-1: fifth `dual-trigger` kind; the lint accepts it at every pin, .19-9), and `tick.mjs --route` fires it on this exact file. The cited line `src/autotester/stages/explore_consent.py:64` is `if project.production:` (I read it). `security` also applies in substance: the unit lowers the signed-approval gate for one project. No waiver cited. The dual check stands.

## Criteria
- d137-i7-label: MET. `git diff a42eaf0e..bafdb4f9 -- projects/` is `"production": true -> false` and the description "PRODUCTION" -> "pre-production (dev-new.vidysea.com)" only; a JSON key diff shows no other key moved (`allowed_domains` dev-new.vidysea.com, `write_policy` allow_writes, `crawl_typing` true, secrets, base_url). D-137 item 7 ("dev is preprod", Approved-by Umesh 2026-11-14) names the file. Test evidence in a copy at bafdb4f9 (import verified to resolve to the copy): `tests/test_approval_prod_gate.py tests/test_approval_prod_gate_paths.py tests/test_multi_role_schema.py tests/test_credential_run_approval.py tests/test_consent.py tests/test_run_approval_grant_budget.py tests/test_schedule_wiring.py -o addopts= -p no:cacheprovider` -> 212 passed, 1 warning, 70.8 s, under `suite_lock.py run`. That set includes the new label test, every committed project.json load, the D-088 production gate, the D-068 account-derived path and the production refusal of scheduled live cases.
  - Falsification (1, copy `scratchpad/fz-cl-a-1`): node `tests/test_approval_prod_gate.py::test_dev_new_counsellor_project_is_labelled_pre_production` green-before (1 passed); `"production": false` set to `true` in `projects/pathlynks-counsellor/project.json`; red-after (1 failed, the assertion that fired is `assert counsellor.production is False`, `E assert True is False`, so the label assertion, not a load failure); restored from the saved copy, `cmp` identical, 1 passed. Note: the `sed -i` edit also rewrote line endings, so the printed diff showed every line; the red is still the named assertion.
- d137-arch-line66: MET. Line 66 of bafdb4f9 says "built, T-208..T-220" with the live legs of T-212 and T-218 gated; true to the code (all listed files exist), goal.json (T-212, T-218 pending with "live leg waits") and `docs/plan.md:106`. Falsification (1, copy `scratchpad/fz-cl-a-2`): old-text grep on line 66 green 0 -> base line restored red 1 -> restored, `cmp` identical, 0.

## Approval-path invariants (probe `scratchpad/probe_cl_a.py`, output `probe_cl_a.out`; synthetic secrets, temp .env)
1. Same bound payload: `_bound_payload` keys unchanged; the diff touches no file under `core/`, `schema/`, `browser/secrets.py`, `explore_consent.py`, `schedule_wiring.py` or `ui/`. HOLDS.
2. No cover for another project, role or host: the minted account-derived row (production False, slug pathlynks-counsellor, target dev-new.vidysea.com/login, signature verifies) is refused for slug `pathlynks-prepod` (same host), for the user-role host `pathlynks.vidysea.com/signin`, and for ADVERSARIAL; a copy re-pointed at the production user-role project is refused by D-088; a flipped `production` flag breaks id and signature. HOLDS.
3. No secret or student value in a label, log or screenshot: the minted row JSON holds key names and domains only; the unit adds no log or screenshot path and its only new strings are two JSON lines (no `core.redact` path touched). HOLDS.
The change is the declared one: for this project the human-only grant is replaced by the D-068 account-derived signed row (consequence 1 of the manifest, decided by D-137 item 7). Not a defect.

## Hard rules
Step 4c diff read: label hunks only (project.json 2 lines, ARCHITECTURE.md line 66, MAP.md 1 generated line that belongs to the AT-1447 docstring, test +1 and an import); nothing deleted or renamed except line 66's text and the import line; no assertion weakened. No new file or function (research check n/a). Floor: 2 falsifications for 2 changed criteria. No full suite. No mutants beyond the floor.

## PROPOSED-ISSUE (low, no side effects)
PROPOSED-ISSUE: {"type":"docs","severity":"low","criterion":"d137-i7-label","title":"Manifest consequences omit two more readers of project.production: stages/authz_probe.py:157 and stages/adversarial.py:168. With production:false an ADVERSARIAL/authz approval no longer needs `production: true`; a signed human row is still required (ADVERSARIAL is outside ACCOUNT_KINDS; probe refused an account-derived row)","fix":"record in the unit notes or decision log"}
PROPOSED-ISSUE: {"type":"docs","severity":"low","criterion":"d137-arch-line66","title":"Line 66 names the T-212 live leg as 'IMAP mailbox'; the 2026-11-25 planning decision changes it to a mail-sent check and defers T-218. Wording true today, stale soon; needs its own authorization","fix":"amend after the decision lands"}
PROPOSED-ISSUE: {"type":"process","severity":"low","title":"Suite lock waits of about 15 min and 9.4 min behind other sessions' live runs; `suite_lock.py run` needs the Git bash path, bare `bash` resolves to WSL","fix":"note in brief"}

CAPABILITY-COVERAGE: 2/2 rows reproduced
LIVE-BROWSER: not-applicable (project.json, docs/ARCHITECTURE.md, tests only)
ISSUES-WRITTEN: none (dual coordinator)
EXECUTOR: claude-sonnet-subagent (checker: claude-sonnet-subagent)
EXPLANATION: Both criteria are evidenced independently, each with one green-before, red-after, restored falsification in a copy, and the 212-test approval-path set is green at bafdb4f9. The signed payload, the project, role and host binding, and secret redaction are unchanged, and the one loosening (account-derived rows now cover this project) is the decision D-137 item 7 records.
Resume: none. Retry: 1.
Metrics: start=2026-11-25T13:53 end=2026-11-25T14:38 wall_min=20 agent_min=unavailable blocked_min=25 suite_runs=0 repeat_runs=0 mutations=2 cycle=0 resumes=0 tokens=unavailable policy=proportional-verification/2026-11-22.19 check_s=1200 mutants=2 defects_unit=0 defects_6c=0
