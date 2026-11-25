# Verdict: crawl-depth (coordinator B, blind dual check)

Verdict: FAIL
Cycle checked: 0
Policy-Version: proportional-verification/2026-11-22.19 (Mode A, tier L, dual-trigger prod-write src/autotester/schema/crawl.py:285)
Bound: worktree wave/crawl-depth HEAD 7dd501f4 (base a42eaf0e). Checked in private git-archive copies, never the bound tree.
Independence: A's verdict and checkpoint were not read; none of A's evidence counted.

## Check plan
Tier floor recomputed via `tick.mjs --route`: L, dual true (matches manifest). Maker execution evidence NOT reused:
`Pre-check[]` lines carry the placeholder "<the 40 stub files>", so the input identity is invalid -> RERUN everything below.
ruff: clean. `autotester doctor`: 1 violation at head (docs/SNAPSHOT.md stale-generated), the same single violation at base
a42eaf0e, so the staleness baseline is confirmed and this unit adds none.

## Evidence
- Unit stub set (8 test files incl. depth_safety, shared_chrome, form_submit, form_review, overlay_return, coverage_bounds,
  return_determinism, typing_guards): 116 passed (325 s), under SuiteLock unit mode, 2 slots.
- Live Chromium (loopback fixtures only): tests/test_explore_depth_live.py + test_explore_depth_live_review.py: 12 passed (382 s).
- Falsification floor, 1 per changed criterion, each in its own copy, green before / red after (restoration = fresh copy per mutant):
  | id | mutation | node | before/after |
  | a | mutant a-link-target (chrome key) | test_explore_shared_chrome::test_a_chrome_link_with_another_target_is_still_pressed | 0 / 1 |
  | b | mutant b-cancel-like (submit choice) | test_explore_form_review::test_a_cancel_like_button_before_the_save_is_not_the_submit | 0 / 1 |
  | b | mutant b-bound (bound check) | test_explore_form_submit::test_a_bound_that_latched_stops_the_submit_and_says_so | 0 / 1 |
  | c | mutant c-host-recheck (host recheck) | test_explore_depth_safety::test_the_host_is_rechecked_after_the_close_press | 0 / 1 |
  | d | mutant d-submitted (submitted counter) | test_explore_depth_safety::test_each_counter_equals_a_count_made_from_the_graph | 0 / 1 |
  | e | mutant e-refusal (refusal path) | test_explore_depth_safety::test_never_click_names_stay_refused_in_all_three_places | 0 / 1 |
  | f | mutant f-defaults (default behaviour) | test_explore_depth_safety::test_no_chrome_no_form_no_overlay_changes_nothing | 0 / 1 |
- Production-write path read by me: `_press_submit` order is `_submit_for`, `deny_reason`, destructive-and-(not refused or deny-list) ->
  `deferred_destructive`, other refusal -> `refused:<rule>`, bound, per-node cap, `spend_action`/`try_action`, `note_tried`, `return_to`.
  Pay/Delete/Logout/Submit/Send/Approve/Publish stay parked under ALLOW_WRITES and refused under TEST_ACCOUNT and READ_ONLY.

## Criteria
- X28(a) shared chrome pressed once, no screen limit spent, SharedSkip rows: MET
- X28(b) typed form submitted with values in place, forms.jsonl reason, `is_submit`, destructive deferral: MET
- X28(c) overlay closed once on a same-page return: NOT MET for the veil trigger of (c)(1) (see D1). The dialog / aria-modal case is MET.
- X28(d) counters equal graph counts: MET
- X28(e) safety rules, both directions, one test each: MET (X27 clause n/a, X27 not built on this base)
- X28(f) defaults, determinism, no change without chrome/form/overlay: MET

## Defect
D1 (blocking, evidence-to-block met): contract (c)(1) lists "a full-page veil that covers the screen's own controls" as an overlay, but
`src/autotester/browser/enumerate.js:265` flags `overlay` only for an ancestor `[role=dialog]`, `[role=alertdialog]` or `[aria-modal=true]`,
so a roleless veil is never closed and the screen is abandoned as before. Reproduce: private probe tests/test_zz_probe_veil.py
(same page as `tour_page`, controls without the overlay flag): `1 failed, 1 passed`; the control tour page passes. The maker disclosed this as
manifest note 2 ("a veil with no dialog role is not an overlay"), which contradicts the contract text. Fix in place:
`enumerate.js` overlay flag plus `explore_return.py:_dismiss_control` (~l.166), or obtain a contract amendment from the checker.

## PROPOSED-ISSUE
- P1 (medium) D1 above, X28(c)(1) veil clause unimplemented.
- P2 (low) replay of a submit edge re-POSTs, unbounded and uncounted: explore_return.py `_replay_discovery` (~l.196) -> explore_replay.py `perform` (~l.213); pre-existing, disclosed in notes 12-13.
- P3 (low, process) the dispatched `scripts/suite_lock.py run --slots 2` does not exist; the lock is reachable only as the `SuiteLock` class.
- P4 (low) the dual-trigger line cites schema/crawl.py:285, a counter field, not a write path (the real write is the submit press in explore_traversal.py `_press_submit`).
- P5 (low) X28(e)(8) has no dedicated test; manifest has no `Sibling:` lines or haiku selection header; affected-set tool reports integration-required (446), a .13-2(d) uncertainty trigger for step 6c.

Metrics: start=2026-11-25T13:06 end=2026-11-25T13:42 wall_min=29 agent_min=unavailable blocked_min=7 suite_runs=0 repeat_runs=0 mutations=7 cycle=0 resumes=0 tokens=unavailable builder_min=unavailable check_min=29 maker_tokens=unavailable checker_tokens=unavailable policy=.19 check_s=1750 mutants=7 defects_unit=1 defects_6c=0
