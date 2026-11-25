# Checkpoint (coordinator A) - counsellor-label

Cycle 0, retry 0, state BLOCKED-PROCESS at 2026-11-25T14:15 (cause: suite lock busy > 900 s, holders pids 34436, 43884, 36652, none ours). Policy .19.
Identity common to all rows: repo = git archive of code SHA bafdb4f9 (HEAD e6dc5403, manifests only on top), base a42eaf0e; python = worktree `.venv` with `PYTHONPATH=<copy>/src`; dependency lock = `uv.lock` at bafdb4f9; no config or fixture changes in the unit diff.

| Check | Command / scope | Inputs | Result |
|---|---|---|---|
| floor recompute | `node D:/ai_os/.claude/skills/maker/tools/tick.mjs --route a42eaf0e..bafdb4f9` | git range | floor L, dual true, student-data on projects/pathlynks-counsellor/project.json |
| lint | `tick.mjs --lint-manifest qa/manifests/counsellor-label.md` | manifest at e6dc5403 | exit 0, WARN stage-log-missing only |
| project.json diff | `git diff a42eaf0e..bafdb4f9 -- projects/` plus JSON key diff | project.json blob at bafdb4f9 | only `production` and `description` differ |
| line 66 criterion + falsification | `sed -n 66p docs/ARCHITECTURE.md \| grep -c "planned, T-208..T-220, not built"` in copy `scratchpad/fz-cl-a-2` | docs/ARCHITECTURE.md at bafdb4f9 | green 0 -> edit (base line 66) red 1 -> restored, `cmp` identical, 0. DONE, reusable |
| approval-path probe | `python scratchpad/probe_cl_a.py <copy>` (no pytest, synthetic temp .env, throwaway key) | consent.py, approval.py, explore_consent.py, project.json at bafdb4f9 | all invariants held (output `scratchpad/probe_cl_a.out`). DONE, reusable |
| affected tests | pytest 7 files, see verdict "Remaining 1" | - | NOT RUN (lock) |
| label falsification | `scratchpad/fz3.sh` in copy `scratchpad/fz-cl-a-3` | - | NOT RUN (lock); the one WSL-bash launch acquired the lock and exited without running |

Leftover: copies `scratchpad/fz-cl-a-1`, `-2`, `-3` (scratch only), no processes of mine.

## Retry 1 (2026-11-25T14:37), PASS
Identity: copy `scratchpad/fz-cl-a-1` = git archive of bafdb4f9; python = worktree `.venv`, `PYTHONPATH=<copy>/src` (import verified to resolve to the copy); one `suite_lock.py run` hold (lock wait 565 s = blocked).
| Check | Command / scope | Result |
|---|---|---|
| affected tests | pytest `tests/test_approval_prod_gate.py tests/test_approval_prod_gate_paths.py tests/test_multi_role_schema.py tests/test_credential_run_approval.py tests/test_consent.py tests/test_run_approval_grant_budget.py tests/test_schedule_wiring.py -o addopts= -p no:cacheprovider` | 212 passed, 1 warning, 70.8 s. DONE, reusable |
| label falsification | node `tests/test_approval_prod_gate.py::test_dev_new_counsellor_project_is_labelled_pre_production`, project.json `"production": false` -> `true` | green 1 passed -> red 1 failed (`assert counsellor.production is False`) -> restored, `cmp` identical, 1 passed. DONE |
Earlier rows (route, lint, line-66 falsification, approval probe) unchanged and reusable. Leftover: scratch copies only, no processes of mine; the BLOCKED verdict is archived at `qa/verdicts/counsellor-label.r0-1.md`.
