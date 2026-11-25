# Verdict (coordinator B) - counsellor-label

Cycle checked: 0
Policy-Version: proportional-verification/2026-11-22.19
Checked: code bafdb4f9 (base a42eaf0e), manifests e6dc5403

VERDICT: BLOCKED-PROCESS
SCOREBOARD: 0/2 criteria fully evidenced (static evidence complete, no test run, no falsification), invariants hold by read
TIER: L (tick.mjs --route a42eaf0e..bafdb4f9 -> floor L, dual true, rule student-data, path projects/pathlynks-counsellor/project.json)

## Why blocked
The machine-wide suite lock was held by other checkers from 13:55 to 14:10 (15 min, the cap). The lock was held by wt-crawl-depth, then by another unit's run, which took it at 14:08:56. My waiter was stopped, so no lock waiter remains and no test process was started. No pytest ran and no falsification ran. Re-dispatch when the lock is free. Remaining: one green run, one falsification, one restore.

Prepared and left in place: a git-archive copy of bafdb4f9 at
`C:/Users/Lenovo/AppData/Local/Temp/claude/7726e3965b40a159/49d53413-507c-4ce4-a104-6d4d79c36a96/scratchpad/fz-cl-b-1/`.
The worktree `.venv` python with `PYTHONPATH=<copy>/src` was confirmed to import the copy's `autotester`.

## Dual trigger ruling
- `student-data` is a valid kind under policy .19-1 (Student-data dual trigger). `tick.mjs --route` fired it on `projects/pathlynks-counsellor/project.json` (the Pathlynks project config). The cited line `explore_consent.py:64` is a real path:line, but it is unchanged code and not in the diff.
- The change also carries a **security** substance: `production: true -> false` removes this project from the D-088 human-grant-only approval path (`explore_consent.py:64`, `core/consent.py:281`). A signed, human-granted row is no longer required, and an account-derived signed row (D-068) is accepted. So the dual check is justified on both grounds. I recommend the trigger line read `dual-trigger: student-data` with security named as the reason. The manifest is not wrong to cite student-data.
- No `dual-waiver` is cited.

## Criteria
### d137-i7-label - static evidence PASS, test run not done
- `git diff a42eaf0e bafdb4f9 -- projects/` is exactly two lines: `"production": true -> false` and the `description` string (no longer says PRODUCTION).
- `allowed_domains` (`dev-new.vidysea.com`), `write_policy` (`allow_writes`), `crawl_typing` (`true`), `secrets` (key names only), `login_case_id` and `ux_policy` are unchanged (read in full at bafdb4f9).
- `git diff --stat a42eaf0e bafdb4f9 -- src/autotester/core src/autotester/schema src/autotester/browser/secrets.py src/autotester/stages/explore_consent.py src/autotester/stages/schedule_wiring.py` shows only `core/host_memory.py`, which is the other unit (AT-1447) and not consent.
- The new test `test_dev_new_counsellor_project_is_labelled_pre_production` reads in the diff: it asserts `production False` for both projects, equal `base_url`, `ALLOW_WRITES`, `crawl_typing True` and no "PRODUCTION" in the description.
- Authority: D-137 item 7 ("dev is preprod", Approved-by Umesh, chat 2026-11-14). Changes-authorized names the project.json label.
- NOT DONE by me: the green run and my own falsification (`production` back to `true` should make that test red).
### d137-arch-line66 - PASS (static)
- The line-66 diff replaces "planned, T-208..T-220, not built" with "built, T-208..T-220; the live legs of T-212 (IMAP mailbox) and T-218 (CEO benchmark) wait on their credential and human gates". D-137 Changes-authorized names this line. No isolating falsification exists for prose.

## Approval-path invariants (by read, no code in the path changed)
1. The signed payload is unchanged. `schema/approval.py::_bound_payload` binds project, run_kind, target, scope, max_actions, max_probes, wall_clock_s, production, granted_by, granted_at, expires_at (and standing when set), and it is not in the diff. `production` is part of what is signed, so a `production: false` row cannot be flipped to true without a signature failure.
2. No cross-project, cross-role or cross-host verification. `require_approval` still matches `project == slug`, `run_kind` and `target == base_url`. `prepare_account_grant` / `validate_account_scope` still bind the minted row to the project slug, `base_url`, `allowed_domains` and the declared key and domain scope. The slug and `base_url` did not change. The user-role project `pathlynks` stays `production: true`, so D-088 still applies to it. A `production: false` account row cannot cover it, because `require_project_approval` skips account-derived and `production: false` rows.
3. The seven existing signed rows in `approvals.jsonl` are untouched, and a `production: true` human row still covers a non-production project.
4. No secret or student value reaches a label or log. The diff adds only a description string and a boolean. Secrets stay key names in `SecretRef`, and `core.redact` and the `browser/secrets.py` exact-host match are untouched.
5. Intended loosening, correctly disclosed in the manifest: a crawl or scheduled live case on `pathlynks-counsellor` no longer needs a human-granted row. The D-068 credential path mints one.

## Findings (non-blocking)
PROPOSED-ISSUE: {"sev":"low","title":"adversarial and authz_probe now treat the dev-new counsellor host as non-production","detail":"adversarial.py:168 (`production = production or project.production`) and authz_probe.py:157 read project.production. With the flag false, a human-granted ADVERSARIAL row with production:false now covers dev-new.vidysea.com. ADVERSARIAL stays human-only (ACCOUNT_KINDS). This follows D-137 item 7, so it is not a defect, but the manifest's Consequences list does not name these two readers. Add them for the record.","files":"src/autotester/stages/adversarial.py:168; src/autotester/stages/authz_probe.py:157"}
PROPOSED-ISSUE: {"sev":"low","title":"manifest Tests line overstates test_multi_role_schema.py","detail":"Tests[d137-i7-label] says test_multi_role_schema.py asserts production false on the counsellor and prepod projects, the unchanged allow_writes and crawl_typing, and the same base_url. It has no production assertion (lines 205-230 only load project.json files). Only the new test in test_approval_prod_gate.py carries the label assertion. The new test also does not assert allowed_domains or secrets unchanged; the git diff is the evidence for that.","files":"qa/manifests/counsellor-label.md:45"}
PROPOSED-ISSUE: {"sev":"low","title":"ARCHITECTURE line 66 'IMAP mailbox' wording is already stale","detail":"The manifest itself says the 2026-11-25 decision defers T-218 and turns the T-212 live leg into a mail-sent check. The sentence still holds ('wait on their gates'). Fixing the wording needs its own authorization.","files":"docs/ARCHITECTURE.md:66"}

## Commands run
- `node D:/ai_os/.claude/skills/maker/tools/tick.mjs --route a42eaf0e..bafdb4f9 --root <wt>` -> floor L, dual true, student-data
- `node ... tick.mjs --lint-manifest qa/manifests/counsellor-label.md` -> only WARN stage-log-missing (not a blocker)
- `git diff a42eaf0e bafdb4f9 -- projects docs/ARCHITECTURE.md tests/test_approval_prod_gate.py`; the `--stat` over core, schema, consent and schedule_wiring; reads of explore_consent.py, core/consent.py, schema/approval.py, schedule_wiring.py and D-137
- `suite_lock.py run --repo <copy> --timeout 900 -- pytest tests/test_approval_prod_gate.py tests/test_approval_prod_gate_paths.py tests/test_multi_role_schema.py tests/test_schedule_wiring.py -o addopts=` -> never acquired the lock in 15 min; stopped

EXPLANATION: The static review of the diff and the approval path finds no defect and the dual trigger is valid. Neither the test run nor the falsification could run because the suite lock stayed held by other units for 15 minutes. This is BLOCKED-PROCESS, not a FAIL.

Metrics: wall_min=20 blocked_min=15 suite_runs=0 mutations=0 cycle=0 policy=proportional-verification/2026-11-22.19
