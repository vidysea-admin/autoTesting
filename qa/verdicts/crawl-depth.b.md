# Verdict: crawl-depth (coordinator B, blind dual check, fix cycle 1)

Verdict: PASS
Cycle checked: 1
Policy-Version: proportional-verification/2026-11-22.19 (Mode A, tier L, dual-trigger prod-write src/autotester/schema/crawl.py:285)
Bound: wave/crawl-depth 0c9747d3 (code fix 6a887c5a on top of cycle-0 7dd501f4). Checked in a private git-archive copy of 0c9747d3.
Independence: A's verdict and checkpoint were not read; none of A's evidence counted. Cycle-0 verdict (FAIL, D1) is in git at e118b008.

## Check plan
Re-check X28(c)/D1 and every criterion whose inputs include `src/autotester/browser/enumerate.js` (the only product file changed since cycle 0;
the other change is tests/test_explore_depth_live.py). All runs were ONE SuiteLock unit-mode run (lock wait 0 s), launched via Git Bash.

## Evidence
- Fix read by me: `enumerate.js` `isVeil` (l.241) is true for a node that is fixed or absolute, spans the viewport, and has a control outside it
  that is obscured and whose centre `elementFromPoint` lands in the node; `inVeil` walks ancestors up to body; `overlay:` is
  `closest([role=dialog],[role=alertdialog],[aria-modal=true]) || inVeil(el, elements)` (l.291-292). The three dialog paths are textually unchanged.
- Narrow reading ruled on: it meets X28(c)(1). The contract wording is "a full-page veil that covers the screen's own controls"; the code requires
  full-viewport span plus at least one covered control, so sticky, partial/corner modals and a veil covering nothing are not overlays, as the contract implies.
  A full-page app shell holds every control, so it covers none and is not flagged.
- Stub set + `test_enumerate_wrapper_name.py` (real enumerate.js consumer): 117 passed (cycle 0: 116 on 8 files; +1 file).
- Live Chromium, loopback fixtures: `test_explore_depth_live.py` + `test_explore_depth_live_review.py`: 13 passed (cycle 0: 12; +1 is the role-less veil parameter).
- Falsification, X28(c), in a private copy: removing `|| inVeil(el, elements)` from enumerate.js:291 (old string found once): node
  `test_explore_depth_live.py::test_an_overlay_met_on_return_is_closed_once_and_the_rest_is_tried` green before (2 passed: dialog + roleless-veil),
  red after (1 failed, 1 passed: the roleless-veil case fails with `'next' == 'skip'`, the dialog case stays green, so the dialog path is independent of the new code).
  Copy deleted, bound tree untouched.
- Cycle-0 probe tests/test_zz_probe_veil.py re-run: still `1 failed, 1 passed`. It uses the fake page, which never runs enumerate.js and has no overlay flag
  on its veil controls, so it cannot see the fix; it is superseded as evidence by the real-Chromium roleless-veil test above, not a defect.
- ruff clean; `autotester doctor`: 1 violation (docs/SNAPSHOT.md stale-generated), identical to the base baseline. enumerate.js is 296 lines (limit 300).

## Criteria
- X28(a) MET (stub set green, unchanged inputs)
- X28(b) MET (stub + live review set green; production-write ordering unchanged since cycle 0)
- X28(c) MET (D1 repaired: role-less veil closed once in real Chromium; dialog/alertdialog/aria-modal unchanged)
- X28(d) MET
- X28(e) MET (X27 clause n/a on this base)
- X28(f) MET (no chrome/form/overlay path unchanged; wrapper-name test green)

## PROPOSED-ISSUE
- P2 (low) replay of a submit edge re-POSTs, unbounded and uncounted: explore_return.py `_replay_discovery` -> explore_replay.py `perform`; pre-existing, disclosed in notes 12-13.
- P3 (low, process) dispatched `scripts/suite_lock.py run --slots 2` does not exist; the lock is usable via `suite_lock.py run --repo ...` or the `SuiteLock` class.
- P4 (low) the dual-trigger line cites schema/crawl.py:285, a counter field; the write path is `_press_submit` in explore_traversal.py.
- P5 (low) X28(e)(8) has no dedicated test; no `Sibling:` lines or haiku selection header; affected-set tool reports integration-required, a .13-2(d) trigger for step 6c.
- P6 (low) the veil rule is not covered by a fake-page unit test, only by the real-Chromium parameter; a veil that is `position:sticky` is not closed (accepted reading).

Metrics: start=2026-11-25T14:36 end=2026-11-25T14:47 wall_min=11 agent_min=unavailable blocked_min=0 suite_runs=0 repeat_runs=0 mutations=1 cycle=1 resumes=0 tokens=unavailable builder_min=unavailable check_min=11 maker_tokens=unavailable checker_tokens=unavailable policy=.19 check_s=434 mutants=1 defects_unit=0 defects_6c=0
