# Verdict - crawl-values-privacy (coordinator A of a dual check)

Date: 2026-11-14. Cycle checked: 0. Policy-Version: proportional-verification/2026-10-19.17. Bound to d:/autoTesting (worktree .worktrees/crawl-ai-values--engine, head 63773a4c, code 1ff34cc1, base 62461002).
Evidence (outside the repo): C:/Users/Lenovo/AppData/Local/Temp/claude/7726e3965b40a159/5fd12ace-dd02-4a9b-bb6c-8c88ac130d59/scratchpad/chk7-a/ (run1.log, run2.log, run3.log, logs/*.log, mutate.py, probe/p1.py, cand.json).

VERDICT: PASS
SCOREBOARD: 7/7 criteria met (X19(g), (h), (i), (j), (k), (l), X20(e)), invariants of the named criteria hold (no separate [I*] named by the manifest)
TIER: L (security trigger cited and read: `src/autotester/stages/synthetic_values.py:206` builds the outbound body; dual-trigger line is valid)

## Check plan
Logic changed in two stage modules, one security trigger (what leaves the machine), on-disk record. No UI, no live portal, no data artifact, no prompt text: no Mode D, no persona walk (manifest: skip, true: no page, flow or route changed), no rubric grading. Checks: re-run the criterion tests, one falsification per criterion in isolated copies, diff-scope read (4c), selection review (.13), protected-test ruling, security read of the outbound payload.

## Criteria, evidence I produced (command -> result)
- X19(g)(h)(i)(j)(k)(l): `uv run --directory <worktree> pytest tests/test_crawl_values_privacy.py tests/test_synthetic_form_hardening.py -o addopts= -p no:cacheprovider --basetemp <scratch>/pt` -> 73 passed (run1.log). The manifest's Pre-checks for these ids carry the same command, sha 1ff34cc1 and the same blobs (ffbc96a, c587328); I re-ran rather than reuse.
- X20(e): `... pytest tests/test_explore_ai_values_hardening.py tests/test_explore_ai_values.py ...` -> 24 passed (run2.log); phone marker, post-guard value and store read-back are in that file; scrub path and the failure-to-record path are in the first run.
- Reference-hit tests the manifest did not list (candidates tool, src terms): `tests/test_explore_typing.py tests/test_crawl_entry_values.py` -> 19 passed (run3.log).
- Contract fixtures read against the code: (g) title/placeholder/option fixture, (j) `Reach me at a.b@gmail.com` + `Course interest` (one call, only index 1 named, same form twice one call), (k) 20 in / 21 out, `Grade` positive control: each is a named test and each is green. Code read: `_sendable` (lines 105-117), `_payload` (189-207), `_scrubber`, `_persist` (76-92); the mask is judged on the full text before `_clip` in every path.

## Falsification (green before, red after, restored; each in its own copy of `git archive 1ff34cc1` under scratch; copy identity printed: `synthetic_values.py` and `explore_replay.py` load from `chk7-a\mut\<name>\src`, and the red tracebacks cite that path)
| id | criterion | edit (one hunk) | named node | before / after / restored | red reason |
|---|---|---|---|---|---|
| g | X19(g) | option mask `mask_pii(scrub(o))` -> `scrub(o)` in `_sendable` | test_an_undeclared_email_name_phone_never_reach_the_prompt | 1 pass / 1 fail / 1 pass | `AssertionError: 9876543210` in prompt |
| h | X19(h) | title judged by `scrub` only | test_a_title_that_changes_is_sent_empty_... | pass / fail / pass | title sent, not `""` |
| i | X19(i) | placeholder always sent | test_a_placeholder_that_changes_goes_empty_... | pass / fail / pass | `you@example.com` in prompt |
| j | X19(j) | name/label drop replaced by `False` | test_a_label_with_an_email_drops_that_field_alone | pass / fail / pass | `a.b@gmail.com` sent, indices `[0,1]` |
| k1 | X19(k)(2) | `<= MAX_OPTIONS` -> `<= MAX_OPTIONS + 1` | test_a_select_with_twenty_one_options_... | pass / fail / pass | 21 options asked (`[0,1]` vs `[0]`) |
| k2 | X19(k)(3) | `mask_name_value` clause removed | test_a_select_labelled_for_a_person_is_not_asked (15 params) | 15 pass / 1 fail / 15 pass | `Full name` select asked |
| l | X19(l) | options screened as names (limit narrowed) | test_a_name_with_no_email_phone_or_name_field_shape_is_sent_as_it_is | pass / fail / pass | select dropped, `[0]` vs `[0,1]` |
| e1 | X20(e) | `scrubbed` removed from `_persist` | test_a_selector_with_a_declared_secret_is_masked_on_disk_... | pass / fail / pass | `hunter2` on disk |
| e2 | X20(e) | phone marker removed | test_the_per_edge_record_is_on_disk_post_guard_and_reads_back | pass / fail / pass | `9123456789` recorded |
Nine mutants (cap 10). Every red is the assertion the node is named for, not an import or setup failure.

## 4c diff scope
4 files, all in the manifest's "What changed". Removed: private helper `_texts` (inlined in `_is_secretive`; no reference left in src, tests, scripts) and the `kept` half of `_payload`'s return (private; only `_ask` calls it). Module docstring and section comments reworded, no behaviour. No public name, route or config key removed. Head 63773a4c adds only the manifest.

## Protected test change, ruled: JUSTIFIED
`tests/test_synthetic_form_hardening.py::test_a_title_with_a_name_and_email_is_masked_and_the_call_still_happens`: `"Welcome back" in p.prompts[0]` became `'"screen_title": ""' in p.prompts[0]`. The title holds a declared secret and an address, so X19(h) requires the whole title to go empty; the old assertion contradicts the contract text, and the new one pins the contract-required value (stricter, not weaker). The call-happens, output and name/address-absent assertions are unchanged, no skip or xfail, no qa/contracts edit.

## Selection review (.13)
Manifest has `Tests[<id>]` lines and a matching Pre-check per id (every named file in the command): met. It has no `## Test selection (haiku)` section and no `Sibling:` lines (see P2). Candidate tool: the src-term reference hits are tests/test_crawl_entry_values.py, test_crawl_guidance_seam.py, test_explore_typing.py, test_explore_ai_values*.py, test_crawl_values_privacy.py; the first and third I ran green, the seam test keys on the unchanged `values_provider` and the unchanged `explore_runtime.py`. Sibling outbound path (`explore_guidance_payload`) is a separate model call under its own contract and not touched.

PROPOSED-ISSUE: {"severity":"low","feature":"explore","title":"Option screening in synthetic_values is gated on role == combobox, but _payload sends options for any role","evidence":"src/autotester/stages/synthetic_values.py:113 (`f.role != 'combobox' or (...)`) vs :203-204 (`if f.options: row['options'] = ...`); probe/p1.py with FormField(role='listbox', options=['priya@gmail.com','Priya Sharma', +30]) and no declared secrets: the prompt holds the address and all 32 options, the 'Select student' label is not applied; the same field with role combobox sends none. Not reachable from the crawler today: explore_safety.typing_target_allowed admits only textbox, combobox, search, and enumerate.js gives options only to a select element, so only a select carrying an explicit role attribute of textbox/search could hit it. Fix direction: apply the option, count and person checks whenever f.options is non-empty.","found_by":"checker-unit"}
PROPOSED-ISSUE: {"severity":"low","feature":"explore","title":"Manifest records no Test selection section or Sibling lines (.13-7/.13-8)","evidence":"qa/manifests/crawl-values-privacy.md has Tests[] and Pre-check[] per criterion but no '## Test selection (haiku)' and no 'Sibling:'; process finding, not a criterion failure; the two reference-hit files it omitted pass (run3.log).","found_by":"checker-unit"}
No PROPOSED-AMENDMENT.
INBOX-RULING: "(a) every text that would be sent ... passes the run redactor's scrub and then the pattern mask" (wave 6 item 1, qa/feedback-inbox.md ~6331) -> folded as X19(g)-(l) and implemented as written; judged on the full text before any clip, verified by mutant g and test_the_mask_is_judged_on_the_full_text_before_any_clip.
INBOX-RULING: "the record written to typed_values.jsonl passes the same scrub path as every other crawl record; a failed write leaves an EVIDENCE issue and the typed action stands" (wave 6 item 2, ~6345) -> met by X20(e) as restated (`_persist` writes `explore_summary.scrubbed(rt, record)`; mutant e1 red).
INBOX-RULING: "Not asked to be built now; candidates for Umesh" (wave 6 item 3, ~6347-6353) -> stays a candidate; this unit builds none of it, correctly.

CAPABILITY-COVERAGE: 7/7 criteria reproduced (9 falsifications; maker's table not reused)
LIVE-BROWSER: not-applicable (changed paths: two stage modules and tests; no UI, no browser, no model call)
ISSUES-WRITTEN: none (dual coordinator: PROPOSED-ISSUE lines only)
EXECUTOR: claude-sonnet-subagent (checker: claude-sonnet-subagent)
EXPLANATION: The outbound payload masks every sent text, the whole-form fallback for declared secrets is kept, and each of the seven criteria is evidenced by my own runs and one red-after falsification. The only gap I found (options screened only for role combobox) is not reachable through the crawler's role filter, so it is a low issue, not a FAIL. Build and 4c are in scope, protected test change justified.
Metrics: start=2026-11-14T00:37:52Z end=2026-11-14T00:49:00Z wall_min=11 agent_min=unavailable blocked_min=0 suite_runs=0 repeat_runs=0 mutations=9 cycle=0 resumes=0 tokens=unavailable builder_min=unavailable check_min=11 maker_tokens=unavailable checker_tokens=unavailable policy=proportional-verification/2026-10-19.17 check_s=670 mutants=9 defects_unit=0 defects_6c=0
