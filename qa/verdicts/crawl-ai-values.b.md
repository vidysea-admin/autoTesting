# Verdict: crawl-ai-values (coordinator B, blind dual check)

crawl-ai-values B PASS

Cycle checked: 0
Policy-Version: proportional-verification/2026-10-19.17
Tier: L (dual-trigger: security src/autotester/stages/explore_consent.py:171, verified: the production-typing refusal is at lines 169-171)
Unit: branch wave/crawl-ai-values--engine, head 95c307dc (adds only the manifest), code sha d96c737e, base 52f1d54e. Contract read from main (master 68e44899).
Checker B started 05:06:59 IST, finished about 05:25 IST (wall about 18 min, blocked 0).

## Evidence identity (reuse)
- All acceptance evidence below is my own: every test file ran in this session on this tree. No maker Pre-check was used as acceptance evidence.
- Maker Falsification lines were reused only where I ran no mutant, and only after identity checks: `git diff d96c737e HEAD` touches only qa/manifests/crawl-ai-values.md (code identical), and 25 of 25 `tests/*.py:<blob>` hashes recorded in the manifest equal `git rev-parse HEAD:<file>` (0 mismatches).

## My own acceptance runs (worktree .venv, `-o addopts= -p no:cacheprovider`, one slot, all green)
- R1 tests/test_explore_consent.py + test_explore_typing_consent.py -> 22 passed
- R2 tests/test_explore_saturated.py + test_crawl_stop_rules_review.py -> 25 passed
- R3 tests/test_explore_ai_values.py + test_explore_ai_values_hardening.py -> 24 passed
- R4 tests/test_synthetic_form_hardening.py + test_synthetic_form_guards.py -> 57 passed
- R5 tests/test_crawl_entry_values.py + test_ui_crawl_approval.py -> 20 passed
- R6 tests/test_explore_dead_browser_strict.py + test_explore_low_memory_status.py -> 16 passed
- R7 tests/test_explore_node_recovery.py + test_crawl_coverage_finish.py -> 13 passed
- R8 tests/test_synthetic_form_values.py + test_explore_ai_values_store.py -> 30 passed
- R9 tests/test_explore_typing_guards.py + test_explore_typing.py -> 34 passed
- R10 tests/test_crawl_status_surfaces.py + test_explore_bounds_last_node.py -> 23 passed
- R11 tests/test_crawl_real_cli.py + test_explore_typing_input_type.py -> 17 passed
- R12 tests/test_crawl_guidance_seam.py + test_enumerate_wrapper_name.py -> 22 passed
- R13 tests/test_approve_cli.py + test_approve_cli_bounds.py (helpers moved out of cli_crawl) -> 21 passed
- `ruff check src tests scripts` -> All checks passed.
- `autotester doctor` -> 2 violations, both `stale-generated` / `stale-committed` for docs/SNAPSHOT.md. SNAPSHOT is not in the diff (52f1d54e..HEAD), so it is baseline and date-driven, not attributable to this unit. The design rules (file and function size, one place, no _v2) pass.
- No full suite, no real browser, no persona_diff or completeness test run.

## Per criterion: acceptance evidence
- x4-bounds-amended: R2, R10 (min_free_memory_mb and stop_after_no_new default 0; a bound beats saturation); fixture baseline_crawl.json gains exactly those two default-off keys (R12).
- x5-typing-column: R1, R5 (crawl_policy carries `synthetic_typing=project.crawl_typing`; typing off by default).
- x10b-conditions: R1 (production approval + typing + no declaration is refused; a declared test account is allowed).
- x12-second-carveout: R3, R12 (the provider is only carried as a field on ExploreRuntime, never called there).
- x18e-saturated-not-a-bound: R2, R10 (saturated is a COMPLETED stop with no bound suffix, no surface calls it a bound, a login wall stays a login wall).
- x19a-optin, x19b-one-call, x19c-payload, x19d-redactor-gate, x19e-fallback, x19f-model-free: R3, R4, R5, R8, R11.
- x20a-email, x20b-phone, x20c-length, x20d-cache, x20e-per-edge-record, x20f-unchanged: R3, R4, R8, R9, R11.
- x21a-declaration, x21b-consent-rule, x21c-entry-points, x21d-nothing-else-widens, x21e-bounded: R1, R5, R9, R11, plus a code read of explore_consent.py:150-175 and of `.work/pathlynks-explore/deep_crawl.py` `build_policy` (`synthetic_typing=bool(getattr(project, "crawl_typing", False))`).
- x22a-bound-field to x22g-model-free: R2, R10 (counter `CrawlFrontier.actions_since_new`; fires at >= n; 0 never fires; a new screen resets; the seed counts as new; a bound beats saturation).
- x24-dead-browser-review-fixes: R6, R7 (a crashed renderer ends the crawl at once; a closed page needs a dead probe; the persistent-context case).
- x25-low-memory-review-fixes: R6, R7, R10 (the finish path never reads the host; the latched stop survives the replacement; free memory equal to the bound does not stop).

## Falsification (mine: 10 mutants, each in its own copy outside D:/autoTesting, green before, red after, copy discarded; the worktree was never edited)
- m1 explore_consent.py:170 `and not project.crawl_typing` -> `and False`: before 22 passed; after 1 failed (test_explore_consent::test_typing_is_refused_against_a_production_approval). Covers x21b, x10b.
- m2 explore_consent.py:152 `synthetic_typing=project.crawl_typing` -> `=False`: before 21 passed; after 6 failed (test_explore_typing_consent: deny-list, password, max_actions tests). Covers x5, x21c.
- m3 explore_runtime.py:171 `actions_since_new >= n` -> `> n`: before 25 passed; after 7 failed (test_explore_saturated: n actions, new screen, seed, zero). Covers x22b, x22c, x22d.
- m5 explore_status.py:163 `completed = completed or ... == "saturated"` -> `completed = completed`: before 29 passed; after 3 failed (saturated is completed, terminal_status, login wall). Covers x18e, x22e.
- m6 explore_runtime.py:146 `free < floor` -> `free <= floor`: before 25 passed; after 1 failed (test_free_memory_equal_to_the_bound_does_not_stop_the_crawl). Covers the x25 boundary.
- m7 synthetic_values.py:241 `red.assert_clean(prompt)` -> `pass`: before 48 passed; after 2 failed (test_redactor_gate_runs_before_the_call_and_falls_back, test_redactor_assert_clean_sees_the_full_prompt). Covers x19d.
- m8 synthetic_values.py:122 `_rewrite_emails` returns the text unchanged: before 48 passed; after 1 failed (test_every_address_inside_free_text_is_rewritten). Covers x20a.
- m9 synthetic_values.py:161 the phone keeps its own value -> always zeros: before 48 passed; after 2 failed (test_phone_field_keeps_its_own_existing_value, test_phone_existing_value_is_not_sent_to_the_model). Covers x20b.
- m10 explore_return.py:216 drop `_crashed_error(exc) or`: before 18 passed; after 3 failed (a crashed renderer ends the crawl at once, twice; recover re-raises a crash). Covers x24.
- m11 explore_runtime.py:178 the `latched_stop` shortcut -> `if False`: with the R6 and R7 files it SURVIVED (18 passed), which sent me to the right file. Re-run in a fresh copy with tests/test_explore_blocked.py + test_crawl_stop_rules_review.py: before 50 passed; after 2 failed (test_a_saturated_login_wall_reads_its_untried_controls_saturated, test_a_low_memory_login_wall_reads_its_untried_controls_low_memory). Covers the x25 latch and x18e. Not a gap: the killing test exists and my first selection was too narrow.
- Reused maker falsification (identity validated above) for the criteria where I ran no mutant: x4, x12, x19a, x19b, x19c, x19e, x20c, x20d, x20e, x21a, x21c, x21e, x22a, x22f (manifest Falsification lines 493-535). Lines marked "none run" (x19f, x20f, x21d, x22g, part of x21e) are structural or unchanged-input criteria, accepted under .8-4 and listed in PROPOSED-ISSUE 4.

## Code review and security read
- explore_consent.require_consent: a production approval with typing on and no `crawl_typing` declaration raises ApprovalRequired; other policies are unchanged. `_is_under` and `target_mismatch_note` moved out of cli_crawl intact (R13).
- Typed values pass through guard_value on every path (email to autotester.invalid, phone own value or zeros, maxlength cap, password and secret fields never typed). The model prompt goes through the redactor gate (`assert_clean`) and `attempt_budget(2, wall_clock_s=...)`; any failure falls back to the rule table; branching is model-free.
- 4c diff scope: only the files named in the manifest; no `*_v2` or `*_new`; no secrets; no edit to qa/contracts.
- No correctness or security defect found. No tier change.

## Protected-test ruling
`tests/test_crawl_guidance_seam.py`: JUSTIFIED, not a weakening. The old assertion `holders == ["explore_guidance.py"]` is broadened to also allow explore_runtime.py, which X19(a) requires (an optional field on ExploreRuntime), and is tightened at the same time with new pins: the only Provider lines in explore_runtime.py must be the import and `values_provider: Provider | None = None`, and the module may contain no `.act(` and no `values_provider(` call. No assertion is deleted or loosened elsewhere and no skip or xfail is added. The companion fixture `tests/fixtures/crawl_guidance/baseline_crawl.json` gains only `min_free_memory_mb: 0` and `stop_after_no_new: 0`, the new default-off bounds, so the byte-identity baseline stays honest. The test passes (R12).

## Findings
PROPOSED-ISSUE 1 (low, data hygiene): form_values.json stores raw pre-guard model values per form_key in plain JSON (manifest disagreement 6: a model-written non-fake email can sit on disk). Guards re-run at every type time, so nothing unsafe is typed, and the redactor gate runs before the call. Candidate: cache post-guard values, or guard before the store.
PROPOSED-ISSUE 2 (low, wording): contract names that do not exist in the tree: `_STOP_TONE` (X22(e), X25(d)), the call-site wording of X18(e) ("the single production call site must set `completed` true"), and the `Frontier` class name versus `CrawlFrontier`. Behaviour is pinned by tests; see the PROPOSED-AMENDMENT lines. Wording, never a FAIL.
PROPOSED-ISSUE 3 (low, provability): `.work/pathlynks-explore/deep_crawl.py` (X21(c)) is gitignored scratch, so it cannot be proven in CI. I read it once; `build_policy` matches the contract.
PROPOSED-ISSUE 4 (low, process): (a) the maker recorded mutations=33, above the .9-4 cap of 10 at tier L; (b) the brief capped my mutants at 10 against 31 criteria, so about 14 criteria rest on reused maker falsification (identity validated); (c) five Falsification lines say "none run" for structural criteria. None blocks the PASS; Umesh or the maker may want a floor decision for structural criteria.
PROPOSED-ISSUE 5 (low, unverified, from inbox line 6264): whether `/proc/meminfo` MemAvailable reflects the container limit on Cloud Run is unchecked. If the reader is blind there, the low_memory guard (default off) would not trip on a container OOM. It needs a probe on the deployment, not a change in this diff.

PROPOSED-AMENDMENT x22e-completed: replace "`_STOP_TONE` reads it positive like `frontier_exhausted`" with "`explore_summary` reads it as a success (`is_success(crawl)`) and `explore_summary._STOP_CODES` carries `saturated` and `low_memory`".
PROPOSED-AMENDMENT x18e-saturated-not-a-bound: replace "The single production call site must set `completed` true for `saturated`" with "`explore_status.terminal_status` derives completion from the stop reason, so `saturated` reads COMPLETED exactly as a drained frontier does, with no bound suffix".
PROPOSED-AMENDMENT x21c-entry-points: replace "the scratch launcher `deep_crawl.py::build_policy`" with "the CLI crawl command and the UI route (the untracked scratch launcher `.work/pathlynks-explore/deep_crawl.py::build_policy` must pass `crawl_typing` the same way but is outside the tracked source)".

INBOX-RULING (line 6255, X21(d)(2) payment stop): "Nothing proves a crawler-side gateway stop for ALLOW_WRITES accounts." Ruling: no new crawler code. A payment path stops at the gateway through X7 (an off-domain gateway is refused, pinned in test_explore_typing_consent). A same-origin "Pay" control is within the supplied account's own rights (D-053, `qa/gates/write-policy-tier.md`, not to be re-litigated). The oracle path (F-108, test_oracle_payment) is separate. Criterion x21d is met as written.
INBOX-RULING (line 6257, X22 queued count): "the summary of a saturated crawl still states how many screens were left queued". Ruling: not required by the contract as written. The unreached controls of a saturated crawl are named `saturated` in coverage (test_a_saturated_login_wall_reads_its_untried_controls_saturated), so a completed-looking crawl does not hide them. A queued-count line in the summary is a candidate for Umesh, not a gap.
INBOX-RULING (line 6258, X23 redaction): "Ask: require the scrub on the message part of `crash_reason`." Ruling: no amendment, consistent with the earlier checker ruling at line 6261 (declared secrets are scrubbed at the persistence boundary; a PII-level scrub is a candidate).
INBOX-RULING (line 6293, X19(e) breaker): "A breaker needs a contract amendment". Ruling: no amendment. X19(e) keeps "later forms still try the provider"; the wall-clock cap (`attempt_budget(..., wall_clock_s=budget_s)`) is the built bound. A breaker is a candidate for Umesh.
INBOX-RULING (line 6297, X19(c) maxlength hint): "Either send `maxlength` ... or accept the cap as advisory." Ruling: the prompt need not send maxlength; the cap is enforced after the reply by the X20(c) guards, so the 80-character wording is advisory. No amendment.
INBOX-RULING (line 6301-6304, X20(e) on disk): "X20(e) per-edge record, 'readable and replayable from disk' | WEAK". Ruling: the intended reading is on disk, one guarded record per typed edge with a phone field's own value left out (explore_replay `_persist`, `PHONE_MARKER`). It is built and pinned by the x20e tests (R3, R8), so disagreement 3 is resolved by the build and needs no HUMAN_GATE.
INBOX-RULING (line 6268-6269, value-builder choices): "For a combobox I was lenient" and "I type `0000000000` capped to `maxlength` instead of cutting a real number". Ruling: both are accepted readings of X19(b) and X20(b).
INBOX-RULING (lines 6264, 6266): outside this diff; recorded as PROPOSED-ISSUE 5 and the existing swallowed-MemoryError candidate. No ruling needed for this PASS.

Metrics: start=2026-11-14T05:06:59+05:30 end=2026-11-14T05:25:00+05:30 wall_min=18 agent_min=18 blocked_min=0 suite_runs=0 repeat_runs=0 mutants=10 mutations=10 cycle=0 resumes=0 tokens=unavailable policy=proportional-verification/2026-10-19.17 check_s=unavailable tests=317 side_effects=none
