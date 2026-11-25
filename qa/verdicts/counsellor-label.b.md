# Verdict (coordinator B) - counsellor-label

Cycle checked: 0
Policy-Version: proportional-verification/2026-11-22.19
Checked: code bafdb4f9 (base a42eaf0e), manifests e6dc5403
Earlier same-cycle verdict (BLOCKED-PROCESS, suite lock wait) renamed to `counsellor-label.b.r0-1.md`.

VERDICT: PASS
SCOREBOARD: 2/2 criteria met, 5/5 approval-path invariants hold
TIER: L (tick.mjs --route a42eaf0e..bafdb4f9 -> floor L, dual true, rule student-data on projects/pathlynks-counsellor/project.json)
FAILURES: none
CAPABILITY-COVERAGE: not-applicable (no screen or flow)
LIVE-BROWSER: not-applicable (changed paths: project.json, ARCHITECTURE.md, one test)
ISSUES-WRITTEN: none (dual coordinator: findings are PROPOSED-ISSUE lines below)
EXECUTOR: claude-sonnet-subagent (checker: claude-sonnet-subagent)

## Dual trigger ruling
`student-data` is a valid kind under policy .19-1, and `tick.mjs --route` fires it on the Pathlynks project config. The change also has a security substance: `production: true -> false` takes the project off the D-088 human-grant-only approval path (`explore_consent.py:64`, `core/consent.py:281`). So the dual check is justified on both grounds, and no waiver is cited.

## Criteria
### d137-i7-label - PASS
- Diff: `git diff a42eaf0e bafdb4f9 -- projects/` is exactly two lines (`production` true to false; `description` no longer says PRODUCTION). `allowed_domains`, `write_policy` (allow_writes), `crawl_typing` (true), `secrets` (key names only), `login_case_id` and `ux_policy` are unchanged.
- Tests (green, in a git-archive copy of bafdb4f9, through the suite lock): `tests/test_approval_prod_gate.py tests/test_approval_prod_gate_paths.py tests/test_multi_role_schema.py tests/test_schedule_wiring.py` -> 139 passed, 1 warning in 42.37s.
- Falsification (1 of 1): in the copy, `"production": false` set to `true` at project.json:11. The label test `test_dev_new_counsellor_project_is_labelled_pre_production` went 1 failed. The file was then restored: `cmp` is identical to the pre-flip copy, and content is identical to `git show bafdb4f9:` modulo CR. The label test is green again (1 passed). Green -> red -> restored.
- Authority: D-137 item 7 (Approved-by Umesh, chat 2026-11-14), and Changes-authorized names the project.json label.
### d137-arch-line66 - PASS
The line-66 diff replaces "planned, T-208..T-220, not built" with "built, T-208..T-220; ..."; D-137 Changes-authorized names this line. It is a prose line, so there is no isolating falsification. The git diff is the evidence.

## Approval-path invariants (read; no consent, schema or approval code is in the unit diff)
1. The signed payload is unchanged. `schema/approval.py::_bound_payload` binds project, run_kind, target, scope, max_actions, max_probes, wall_clock_s, production, granted_by, granted_at, expires_at (and standing). `production` is signed, so a `production: false` row cannot be flipped to true.
2. No cross-project, cross-role or cross-host verification. `require_approval` matches project slug, run_kind and target (`base_url`). `validate_account_scope` binds a minted row to the project, `base_url`, `allowed_domains` and the declared key and domain scope. The slug and `base_url` did not change. `pathlynks` (user role) stays `production: true`, and `require_project_approval` refuses account-derived and `production: false` rows for it.
3. The seven existing signed rows in `approvals.jsonl` are untouched. A `production: true` human row still covers a non-production project.
4. No secret or student value enters a label or log. The diff adds a description string and a boolean. `core.redact` and the `browser/secrets.py` exact-host match are untouched.
5. Intended and disclosed loosening: a crawl or scheduled live case on `pathlynks-counsellor` no longer needs a human-granted row, and the D-068 credential path mints one. ADVERSARIAL stays human-only (ACCOUNT_KINDS).

## PROPOSED-ISSUE (all low, non-blocking)
PROPOSED-ISSUE: {"sev":"low","title":"adversarial and authz_probe now treat the dev-new counsellor host as non-production","detail":"adversarial.py:168 (`production = production or project.production`) and authz_probe.py:157 read project.production. A human-granted ADVERSARIAL row with production:false now covers dev-new.vidysea.com. This follows D-137 item 7, so it is not a defect, but the manifest Consequences list does not name these two readers. Add them for the record.","files":"src/autotester/stages/adversarial.py:168; src/autotester/stages/authz_probe.py:157"}
PROPOSED-ISSUE: {"sev":"low","title":"manifest Tests line overstates test_multi_role_schema.py","detail":"Tests[d137-i7-label] says test_multi_role_schema.py asserts production false on the counsellor and prepod projects, the unchanged allow_writes and crawl_typing, and the same base_url. It has no production assertion (lines 205-230 only load project.json files). Only the new test in test_approval_prod_gate.py carries the label assertion, and it does not assert allowed_domains or secrets unchanged; the git diff is the evidence for those.","files":"qa/manifests/counsellor-label.md:45"}
PROPOSED-ISSUE: {"sev":"low","title":"ARCHITECTURE line 66 'IMAP mailbox' wording is already stale","detail":"The manifest itself says the 2026-11-25 decision defers T-218 and turns the T-212 live leg into a mail-sent check. The sentence still holds ('wait on their gates'). Fixing the wording needs its own authorization.","files":"docs/ARCHITECTURE.md:66"}

## Commands
- `node D:/ai_os/.claude/skills/maker/tools/tick.mjs --route a42eaf0e..bafdb4f9 --root <wt>` -> floor L, dual true, student-data
- `node ... tick.mjs --lint-manifest qa/manifests/counsellor-label.md` -> only WARN stage-log-missing
- `suite_lock.py run --repo <copy> --timeout 900 -- "C:/Program Files/Git/bin/bash.exe" <scratchpad>/fz-cl-b-run.sh` (lock acquired after 268s). The script ran the 4-file green run, the flip and the 1-test red run, the restore with cmp, and the label test green again. Output: `<scratchpad>/fz-cl-b-out.txt`. The `PYTHONPATH=<copy>/src` and the worktree `.venv` python were used. The first attempt acquired the lock but did not run because `bash` resolved to the WSL launcher; it produced no test output.
- Reads: explore_consent.py, core/consent.py, schema/approval.py, schedule_wiring.py, adversarial.py, DECISIONS.md D-137, git diffs.

EXPLANATION: Both criteria are evidenced. The label test is green on bafdb4f9 and goes red when `production` is flipped back to true. The signed approval payload and its project, target and role binding are untouched, and the only loosening is the one D-137 item 7 decides. No finding blocks.

Metrics: wall_min=45 blocked_min=19.5 (lock waits 4.5 + 4.5 + the earlier 15 cap) suite_runs=1 repeat_runs=0 mutations=1 cycle=0 resumes=1 tests=139 policy=proportional-verification/2026-11-22.19
