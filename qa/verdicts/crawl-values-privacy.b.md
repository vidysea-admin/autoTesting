# Verdict (coordinator B, dual check) - crawl-values-privacy

Date: 2026-11-14. Bound to D:/autoTesting (worktree .worktrees/crawl-ai-values--engine, branch wave/crawl-ai-values--engine).
Head 63773a4c (adds only the manifest over code sha 1ff34cc1). Base 62461002. Policy-Version: proportional-verification/2026-10-19.17.
Cycle checked: 0. Contract: qa/contracts/explore.md at master feb48d18 (X19(g)-(l), X20(e)).
Checkpoint: qa/checkpoints/crawl-values-privacy.b.md. Scratch evidence: C:/Users/Lenovo/AppData/Local/Temp/claude/7726e3965b40a159/5fd12ace-dd02-4a9b-bb6c-8c88ac130d59/scratchpad/chk7-b/

## Check plan
Logic changed in two stage modules, one security trigger (what leaves the machine toward a model; what is written to disk).
No UI, no live portal, no prompt text, no data artifact: no browser, no persona walk, no model call. Checks: (1) every criterion's own
tests re-run by me on the head, (2) reference-hit review of the test selection, (3) one named falsification per changed criterion in
an isolated copy with the copy proven green first and the mutated module path printed, (4) step 4c diff-scope read, (5) a security
read of the outbound payload builder, (6) the protected-test ruling. SERIAL: one pytest slot, runs one at a time.

## Evidence (own runs, on the unchanged code sha; `git diff 1ff34cc1 63773a4c` = manifest only)
- tests/test_crawl_values_privacy.py + tests/test_synthetic_form_hardening.py -> 73 passed (X19(g)-(l), X20(e)).
- tests/test_explore_ai_values_hardening.py + tests/test_explore_ai_values.py -> 24 passed (X20(e) phone marker, read back).
- tests/test_synthetic_form_values.py + tests/test_synthetic_form_guards.py -> 48 passed; tests/test_explore_ai_values_store.py + tests/test_explore_secret_scrubbing.py -> 10 passed.
- Reference hits I derived (shard_suite --candidates) that the manifest did not name: tests/test_explore_typing.py, tests/test_crawl_entry_values.py (terms `synthetic_value`, `values_provider`, a docstring): run by me -> 19 passed.
- ruff on the 4 changed files: pass. `tick.mjs --lint-manifest`: exit 0. synthetic_values.py 299 lines, explore_replay.py 253.
- Pre-check lines were not relied on: I re-ran every command above myself (they are short), so no reuse and no identity question.

## Criteria
| id | result | evidence |
|---|---|---|
| X19(g) | MET | contract fixture test green; falsification `g` (mask_pii made identity) -> red on `test_an_undeclared_email_name_phone_never_reach_the_prompt` (AssertionError: priya@gmail.com in prompt). Full-text-before-clip read at synthetic_values.py:111-115, 201, 206 |
| X19(h) | MET | `h` (changed title sent as scrub(title)) -> red `test_a_title_that_changes_is_sent_empty_and_the_call_still_happens` |
| X19(i) | MET | `i` (placeholder also drops the field in `_sendable`) -> red, `calls == 0` in `test_a_placeholder_that_changes_goes_empty_and_its_field_is_still_asked` |
| X19(j) | MET | `j` (name/label drop disabled) -> red `test_a_label_with_an_email_drops_that_field_alone` (a.b@gmail.com in prompt); whole-form fallback for a declared secret kept (hardening tests green) |
| X19(k) | MET | `ka` (MAX_OPTIONS 21) -> red 21-options test; `kb` (mask_name_value branch removed) -> red `[Full name]` only, 14 others pass |
| X19(l) | MET (pinned limit) | `l` (a two-word title blanked) -> red `test_a_name_with_no_email_phone_or_name_field_shape_is_sent_as_it_is` ('' != 'Edit Priya Sharma') |
| X20(e) | MET | `es` (record written without `scrubbed`) -> red (hunter2 on disk); `ep` (phone marker removed) -> red, `9123456789` recorded. Failure-to-record path read at explore_replay.py:84-95 and green in its two tests |

Falsification table: 9 isolated copies (floor 7, 2 extra: kb, ep). Each copy first ran GREEN before the edit (23 passed in the seed copy,
printed `__file__` is the copy's own path under scratch/chk7-b/mut/<name>/src), then the mutated copy ran the named node(s) RED on an
assertion (not an import error). Files: scratch chk7-b/mut_<name>.txt and mut_<name>_out.txt. The worktree was never edited.

## Step 4c diff scope
Files: 2 src, 2 tests (+ manifest at head), all named in "What changed". Removed: private `_texts` (no other user, grep clean), `_payload` return
type tuple -> str (only caller `_ask` updated); comment banners and docstrings shortened to stay under 300 lines. No exported name, route,
test or config key removed. Nothing outside the declared scope.

## Protected test change: RULED JUSTIFIED
`tests/test_synthetic_form_hardening.py::test_a_title_with_a_name_and_email_is_masked_and_the_call_still_happens`: `"Welcome back" in prompt` became
`'"screen_title": ""' in prompt`. The title holds two declared secrets, so it changes under X19(g) and X19(h) says the WHOLE title is sent empty:
the old assertion contradicts the contract text. The other assertions (call happens, output, name and address absent) are unchanged, nothing is
skipped or weakened beyond what the criterion changed, and mutant `h` turns this test red too. No skip/xfail, no qa/contracts edit.

## Security read of the changed lines
Outbound text passes `mask_pii(scrub(t))` before any clip; `_sendable` fails closed (exception -> field not asked); title, placeholder, name,
label, options, type and role are all judged; `assert_clean` still gates the final prompt. No unmasked path found for fields the crawler can
actually type (explore_safety.typing_target_allowed admits only roles textbox/combobox/search; options exist only for `<select>`, enumerate.js:199-201).

PROPOSED-ISSUE: {"severity":"low","feature":"explore","title":"Select discipline of X19(g)/(k) keys on role==\"combobox\" only: a FormField with options and any other role is asked with its option texts unmasked and uncapped","evidence":"synthetic_values.py:113 (`f.role != \"combobox\" or ...`) and :203-204 send f.options for any role; probe (scratch chk7-b/probe1.py): role=listbox and role=menu with options ['Priya Sharma 9876543210','priya@gmail.com'] -> both strings in the prompt, role=combobox -> not. Reach in production is only a `<select role=search|textbox>` (roleOf returns an explicit role attribute first, enumerate.js:42; typing_target_allowed admits those two), so no FAIL","fix_direction":"treat any field with options as a select in `_sendable` (`if f.options or f.role == 'combobox'`)"}
PROPOSED-ISSUE: {"severity":"low","feature":"explore","title":"Test selection of crawl-values-privacy names no Dropped/Sibling lines for reference-hit tests test_explore_typing.py and test_crawl_entry_values.py","evidence":"shard_suite --candidates lists them (terms synthetic_value, values_provider); the changed behaviour does not touch those terms and both pass on this head (19 passed), so not a FAIL of a criterion","fix_direction":"process note only"}
PROPOSED-AMENDMENT: none.
INBOX-RULING: "Maker note on item 1(c) ... a placeholder that shows an example email or phone number ... Two narrower readings that send no more than (c) does" (feedback-inbox 2026-11-14 wave 6) -> the code implements the narrower reading exactly as folded into X19(i)/(j); nothing to change.
INBOX-RULING: "Findings not built (mask_pii spelling gaps; a person-select's first option written to typed_values.jsonl without mask_pii; more person words; camelCase labels)" (manifest, not an inbox line) -> beyond X19(g)'s definition `mask_pii(scrub(t))` and X20(e)'s `scrubbed`; candidates for Umesh, not defects of this unit.

## Result
VERDICT: PASS
SCOREBOARD: 7/7 criteria met, invariants of the criteria text hold (X19(l) pinned as stated)
TIER: L (security trigger: synthetic_values.py:206 builds the outbound model payload; cited in the manifest's dual-trigger line, read by me)
FAILURES: none
CAPABILITY-COVERAGE: 9/9 rows reproduced (7 criteria, 2 extra mutants)
LIVE-BROWSER: not-applicable (no UI path changed: two stage modules, no page markup)
ISSUES-WRITTEN: none (dual coordinator: PROPOSED-ISSUE lines above)
EXECUTOR: claude-sonnet-subagent builder; checker claude-sonnet-subagent (different session, fresh)
EXPLANATION: Every criterion is evidenced by my own run on an unchanged code sha and each has a red falsification in an isolated, proven copy. The one gap found (options of a non-combobox field are not masked) is unreachable through the typing-target filter and goes in as a low PROPOSED-ISSUE.
Metrics: start=2026-11-14T06:07:54 end=2026-11-14T06:17:00 wall_min=9 agent_min=unavailable blocked_min=0 suite_runs=0 repeat_runs=0 mutations=9 cycle=0 resumes=0 tokens=unavailable policy=proportional-verification/2026-10-19.17 check_s=546 mutants=2 defects_unit=0 defects_6c=0
