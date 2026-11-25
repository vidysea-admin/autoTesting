# Baseline reds (.8-5)

Recorded 2026-10-19 by the 6c r3 checker. Baseline sha: `fcedc9f4` (= origin/master). Each row was shown red on a real
detached worktree of the baseline (`.worktrees/base-6c-r3`), not on a `git archive`. Hash = first 12 hex of sha256 over the
first three `E` lines of the failure section, with temp-dir ids, hex addresses, durations and absolute paths removed.
A record is reusable only while baseline sha, node id and message hash all match and the test file is unchanged.
Environment of the run: Windows, `TMP`/`TEMP=D:/autoTesting/.work/tmp` (inside the repo tree), no usable WSL bash,
`pytest-timeout` added with `uv run --with pytest-timeout`, `--timeout=240`, `-p no:cacheprovider`.

| Baseline | Node id | Msg hash | Cause (one line) | Ticket |
|---|---|---|---|---|
| fcedc9f4 | tests/test_cli_advice_resolves.py::test_the_collector_reports_what_it_could_not_resolve | 64117fe5c1cf | collector reports unresolved route at routes_crawl_approval.py:184 | AT-1024 |
| fcedc9f4 | tests/test_goal_contract_registration.py::test_revised_goal_contract_is_registered | 3016cce7b43d | `assert 92 == 106` | AT-743 |
| fcedc9f4 | tests/test_infra_trio.py::test_verify_gates_keeps_exit_code[0] | 7da89c6efab4 | WSL has no /bin/bash, exit 1 | env |
| fcedc9f4 | tests/test_infra_trio.py::test_verify_gates_keeps_exit_code[3] | 898a8dd1f0cc | WSL has no /bin/bash, exit 1 | env |
| fcedc9f4 | tests/test_mutation_check.py::test_a_real_mutation_is_killed_and_attributed | c9949b2c7ed4 | node ids come back prefixed `.work/tmp/mutation-check-*/repo/` when TMP is inside the repo | env (TMP) |
| fcedc9f4 | tests/test_mutation_check.py::test_it_refuses_when_the_named_test_survives_but_another_fails | 479320731850 | same TMP-prefix cause | env (TMP) |
| fcedc9f4 | tests/test_mutation_check.py::test_a_suite_split_across_files_is_still_one_suite | 7a861f4c48a1 | same TMP-prefix cause | env (TMP) |
| fcedc9f4 | tests/test_mutation_check.py::test_a_kills_entry_may_be_the_full_nodeid_the_guard_asks_for | 9fd4ab372872 | `MutationError ... names test(s) that are not collected` | env (TMP) |
| fcedc9f4 | tests/test_mutation_check.py::test_a_passing_sibling_is_never_credited_with_another_tests_failure | 4d89d797e5fd | same | env (TMP) |
| fcedc9f4 | tests/test_mutation_check.py::test_a_failing_test_that_prints_a_summary_line_cannot_fake_a_kill | e9b139a84ac1 | same | env (TMP) |
| fcedc9f4 | tests/test_mutation_check.py::test_a_named_test_that_did_not_run_under_the_mutation_is_never_killed | f75de8e4c02d | same | env (TMP) |
| fcedc9f4 | tests/test_mutation_check.py::test_a_named_test_that_errors_in_setup_is_not_a_kill | b6b5e7f314b7 | same | env (TMP) |
| fcedc9f4 | tests/test_mutation_check.py::test_a_mutation_is_attributed_to_a_parametrized_test_with_spaces_in_its_id | 441725533781 | `MutationError ... names test(s) that are not collected: [tests/test_spaced.py::test_small[one small value]]` (same TMP cause; shown red on `.worktrees/base-6c-fcedc9f4` by the r5 checker) | env (TMP) |
| fcedc9f4 | tests/test_mutation_check_judgement.py::test_an_interrupted_run_with_real_failures_is_not_a_kill | 194d6ac656d7 | `an interrupted run still reports the tests that really failed` (TMP-prefix cause) | env (TMP) |

## Not recorded as baseline (load-dependent, one-offs)

- `tests/test_mutation_check_judgement.py::test_a_hung_baseline_is_refused_even_when_a_child_holds_the_output_open`
  (hash 490062c349d2) was red on base once and green on the head in the same serial pass: a timing flake, not a record.
- `tests/test_crawl_inventory_live.py`, `test_video_parallel_sweep.py`, `test_viewport_locale_enact.py`,
  `test_video_review_redaction.py` failed or timed out only under 5-way parallel load and pass serially on head and base.
- `tests/test_hosting_deploy.py::test_no_secret_value_anywhere_under_docker_or_in_the_dockerfile` reads
  `docker/__pycache__/supervise.cpython-311.pyc` when an earlier test has imported `docker/supervise.py`; it passes on a clean tree.
  Order-dependent artifact, not a defect of a merged unit (candidate issue: make the test skip `__pycache__`).

## NOT baseline (new on int/1017, see qa/verdicts/integration-6c-int1017-r3.md)

- `tests/test_hosting_deploy.py::test_env_example_documents_every_key_the_code_reads` (hash a9a7ccacc7a4): green on fcedc9f4,
  red on d9a70882. `AUTOTESTER_TESSERACT` is read at `src/autotester/core/image_privacy.py:36` (commit d6ab9e30,
  image-privacy-mask) and is missing from `.env.example`.

## r7 note (2026-10-19, base d25227c3)

All 14 baseline reds above were re-shown red on a real detached worktree of d25227c3 (`.worktrees/int-6c-base-d25227c3`) and on head 5223173b.
`test_revised_goal_contract_is_registered` now fails at `assert all(value in dashboard for value in facts)` (goal.json progress counts vs
`.goal/dashboard.html`, AT-743) rather than `92 == 106`; the message drifts as goal.json changes, the cause is unchanged.

## r8 note (2026-10-20, base ec151a35)

New pre-existing red, also red on origin/master ec151a35 (shown by the 6c run, qa/verdicts/integration-6c-int1019-redact.md):
`tests/test_role_port_mail.py::test_w2_a_mail_that_arrived_is_observed_through_the_read_only_reader` (not caused by crawl-redact or env-input-mask; neither touches role mail).

## Env note r9 (2026-10-21, 6c on int/1019 1b526bd6): WSL bash
- When `bash` resolves to `C:\Windows\system32\bash.exe` (the WSL launcher, no /bin/bash), tests/test_backup_restore.py,
  test_container_ci_workflow.py, test_container_entrypoint_behaviour.py, test_container_redaction.py,
  test_container_writable_root.py and test_browser_use_pin_telemetry.py go red (66 failed, 57 errors). Environmental, not a defect.
  Run 6c from a shell where `bash` is Git Bash (/usr/bin/bash): the seven files gave 141 passed, 3 skipped, 0 failed.

## r10 note (2026-10-21, 6c-1021f on int/1019 3c328be3)

Full sharded run: 14 of the baseline rows above red in the real worktree (9 test_mutation_check, 1 judgement, cli_advice, role_port_mail, infra_trio x2).
Flaky under 8-way load, each green alone in the real worktree (files untouched by the batch): `tests/test_tracker_page.py::test_re_export_gives_identical_bytes`,
`tests/test_mutation_check.py::test_it_refuses_an_anchor_that_matches_nothing`, `...::test_a_test_that_touches_the_report_variable_cannot_hide_a_kill[removed]`,
`tests/test_hosting_config.py::test_healthz_source_root_is_the_package_even_when_the_data_root_is_elsewhere`, `tests/test_mc_sessionstart_loop_status.py::test_hook_prints_the_report_and_exits_zero_on_a_healthy_log`.
Shard-copy artifact (AT-1405): 26 tests/acceptance/* errors, green in the real tree.

## r11 note (2026-10-29, 6c-1028-batch2): master-red, previously unlisted
Each was run alone (file group, `uv run pytest <files> -o addopts=`) on a detached worktree of master `e74664f8` and is red there too, with the same failure as on integrate/1028 head `0d2b1688`
(evidence: `qa/verdicts/6c-1028-batch2.md`; first seen as "master-red candidates" in `qa/verdicts/6c-1028-batch.md`). None is caused by a merged unit.

| Baseline | Node id | Cause (one line) | Ticket |
|---|---|---|---|
| e74664f8 | tests/test_role_port_authz.py::test_w3_the_tenant_oracle_finds_the_planted_cross_tenant_row | `getaddrinfo ENOTFOUND a.localhost` from Playwright `APIRequestContext.get`: `*.localhost` does not resolve on this host | env (DNS) |
| e74664f8 | tests/test_role_port_authz.py::test_w3_the_privilege_oracle_finds_the_read_the_lower_role_should_not_have | same | env (DNS) |
| e74664f8 | tests/test_role_port_authz.py::test_w3_every_probe_stays_inside_the_planned_count | same | env (DNS) |
| e74664f8 | tests/test_role_port_authz.py::test_w3_a_url_off_the_platform_is_never_requested | same (`GET http://a.localhost:<port>/go-away`) | env (DNS) |
| e74664f8 | tests/test_role_port_authz.py::test_w3_a_logged_out_role_reads_as_401_never_as_the_login_page_200 | same | env (DNS) |
| e74664f8 | tests/test_role_port_escalation.py::test_w4_below_allow_writes_the_control_is_listed_unprobed_and_never_pressed | `assertions[0].verdict` is `failed`, expected `passed` (same multi-host `*.localhost` rig) | env (DNS), unconfirmed |
| e74664f8 | tests/test_platform_links.py::test_mp12_fixture_links_redirect_sso_control_off_platform_chain_404_and_unreached | link outcome FAILED, `goto: net::ERR_FAILED`, hops `['a.localhost:<port>']` | env (DNS) |
| e74664f8 | tests/test_platform_links.py::test_mp12_containment_first_hop_never_reaches_the_stray_host_later_hop_is_parked | same | env (DNS) |

Also confirmed red alone on master (already listed above): `test_cli_advice_resolves.py::test_the_collector_reports_what_it_could_not_resolve`, `test_role_port_mail.py::test_w2_*`, `test_infra_trio.py::test_verify_gates_keeps_exit_code[0]`/`[3]`.
Shard-copy artifacts re-confirmed on `0d2b1688`: 51 `tests/acceptance/*` errors (66 passed run directly in the worktree); `test_hosting_deploy.py::test_no_secret_value_anywhere_*` (reads `docker/__pycache__/supervise.cpython-311.pyc`, see above; green alone) and `test_hosting_config.py::test_healthz_source_root_*` (subprocess resolves the worktree install, not the shard copy; green alone).

## r12 note (2026-11-14, 6c-w10 on master 0da6f62e, batch crawl-memory-safety + crawl-ai-values + crawl-values-privacy)

Four reds not caused by the batch, each shown red ALONE on a `git archive` of origin/master `c1621bc1` (a copy outside the repo with `PYTHONPATH=<copy>/src`, `autotester.__file__` confirmed to resolve into the copy) and red alone on head with identical failure text (`-vv` `E` lines diffed: identical for au14 and tp4; ta11 differs only in run ids and timestamps). The tests files are unchanged by the batch.

| Baseline | Node id | Cause (one line) | Ticket |
|---|---|---|---|
| c1621bc1 | tests/test_ui_auth_groups.py::test_au14_every_route_has_a_policy_row | `assert [('GET', '/no...{rest:path}')] == []`, 6 more unlisted routes starting with `/novnc` | none yet |
| c1621bc1 | tests/test_portal_access.py::test_tp4_every_portal_route_is_declared_and_served | same route-table drift as au14 (undeclared `/novnc` family) | none yet |
| c1621bc1 | tests/test_safe_names_windows.py::test_ordinary_names_still_pass[lpt0] | `UnsafeName: unsafe name 'lpt0': a reserved Windows device name` | none yet |
| c1621bc1 | tests/acceptance/test_ta11_restart_exactly_once.py::test_the_world_survives_a_restart_and_nothing_is_repeated | `assert dump(world) == before`, world dump differs after restart (test_ta11 line 61) | none yet |

Shard-copy artifacts re-confirmed on 0da6f62e (red in the 4-shard copies, green alone in the real tree): `test_approval_prod_gate_paths.py` (1), `test_approval_prod_gate.py` (3), `test_hosting_deploy.py::test_no_secret_value_anywhere_*`, `test_hosting_config.py::test_healthz_source_root_*`, `test_mc_sessionstart_loop_status.py::test_hook_prints_the_report_and_exits_zero_on_a_healthy_log`, and 45 `tests/acceptance/*` errors (AT-1405; alone: 65 passed, ta11 above red).
The 11 e74664f8 rows above (role_port_authz x5, role_port_escalation, platform_links x2, role_port_mail, infra_trio x2) were red alone on head 0da6f62e with the same causes (`getaddrinfo ENOTFOUND a.localhost`, `net::ERR_FAILED`, WSL `/bin/bash` missing).

## r13 note (2026-11-23, 6c on master 28966e6a, batch synthetic-guards + store-public-keys)

Red on a real detached worktree of origin/master `33a27f8a` (run alone, Git Bash ahead of WSL bash on PATH, `-p no:cacheprovider`) and red on head `28966e6a` with the same failure. The test file is unchanged by the batch. Hash = first 12 hex of sha256 over the single `E` line of the failure section (`AttributeError: 'NoneType' object has no attribute 'strip'`, `E` marker and leading spaces removed); the section has no second or third `E` line.

| Baseline | Node id | Msg hash | Cause (one line) | Ticket |
|---|---|---|---|---|
| 33a27f8a | tests/test_browser_use_pin_telemetry.py::test_f2_no_telemetry_client_or_cloud_sync_is_constructed_by_an_agent | 45fab50719d7 | `AttributeError: 'NoneType' object has no attribute 'strip'` at test line 58 (a subprocess output is None); red with Git Bash on PATH too, so not the WSL-bash cause of the r9 note | none yet |

## r14 note (2026-11-23, 6c on master 070e3f55, scoped basis D-144): inventory-crawl bound test, load/pace-sensitive

Red on origin master `33a27f8a` with the same failure (crawl STOPPED_BOUND at 240.6 s with 75 of about 78 actions; log `scratchpad/inv-tmp/a.log`). On head `070e3f55` it passed once (crawl 238.1 s, 78 actions) and failed once (242.1 s, 74 actions) at the same per-action pace (about 3.05-3.27 s/action on both commits). It is also red in the one full run on `4b33b425` (free commit 459 MB), and passes alone when the box is quiet. Load/pace-sensitive, NOT a code defect: the bound is `240 * timing_scale()` (tests/test_crawl_inventory_live.py:52) and the crawl needs about 238 s here, so about 5% pace jitter flips it. Hash = first 12 hex of sha256 over the first assertion line `AssertionError: wall_clock_s` only (the following `E` lines carry a timestamp and a repr, so they are left out).

| Baseline | Node id | Msg hash | Cause (one line) | Ticket |
|---|---|---|---|---|
| 33a27f8a | tests/test_crawl_inventory_live.py::test_a_logged_in_crawl_maps_every_route_and_names_the_one_it_refused | ee2c92109884 | thin wall-clock bound (240 s * timing_scale) vs a crawl of about 238 s; fails on origin master too; evidence scratchpad/inv-tmp/a.log; load/pace-sensitive, not a code defect | none yet |
