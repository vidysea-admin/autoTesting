# Verdict: crawl-depth (coordinator A of dual check, fix cycle 1)

Verdict: PASS
Cycle checked: 1
Policy-Version: proportional-verification/2026-11-22.19
TIER: L (route: floor L, dual true, rule prod-write at src/autotester/schema/crawl.py:285; unchanged from cycle 0)
Bound: wave/crawl-depth code 6a887c5a (HEAD 0c9747d3 differs from it only in the manifest); base a42eaf0e
Contract: qa/contracts/explore.md X28(a)-(f) (D-141)
EXECUTOR: coordinator A, own evidence only. B's verdict and checkpoint not read. My cycle-0 verdict was BLOCKED-PROCESS and executed nothing, so every criterion below is evidenced fresh.

## Check plan (stated before running)
Cycle-1 delta (git diff e77c3ee0..6a887c5a, src and tests): only `src/autotester/browser/enumerate.js` (isVeil l.241, inVeil l.254, OR-ed into `overlay:` l.292) and `tests/test_explore_depth_live.py` (a `roleless-veil` param). Plan: ONE suite-lock hold, one Git Bash script: (1) 5 stub test files, (2) falsifications in a private copy of a `git archive` of 6a887c5a, (3) a behavioural probe of the veil reading in headless Chromium on about:blank pages (no network), (4) 6 live Chromium files (127.0.0.1 loopback fixtures only). Plus ruff and doctor.

## Ruling on the maker's narrow reading of "veil" (X28(c)(1))
ACCEPTED. The contract text is "a full-page veil that covers the screen's own controls, the state `_report_overlay` already reports as AT-227"; (c)(2) presses "one control inside the overlay". AT-227 is defined by `isObscured` (elementFromPoint), and `isVeil` is built on that same probe: the element, or an ancestor of the control, is fixed/absolute, spans the viewport, and sits over a control that is not inside it. Probe evidence on the bound enumerate.js (viewport 1000x700):
- role-less full-page veil holding Skip: Skip `overlay` true.
- full-page fixed app shell holding every control: Skip `overlay` false (a shell covers nothing; correct).
- `role=dialog` modal: Skip `overlay` true (old path intact).
- corner role-less modal without backdrop: false (named limit in the manifest).
- role-less modal as a SIBLING of a full-page backdrop: Skip `overlay` false. NOT named in the manifest's ambiguity list. Read literally, the Skip is not inside the veil element, so the narrow reading holds, and the fallback is today's safe path (the screen is abandoned, no extra press). Recorded as a PROPOSED-ISSUE, not a defect.
The reading errs toward fewer overlay flags, never an extra press, and widens no safety rule of (e).

## Evidence
- Stub files (5): tests/test_explore_shared_chrome.py, test_explore_form_submit.py, test_explore_form_review.py, test_explore_overlay_return.py, test_explore_depth_safety.py: 77 passed, 256.7 s (own run on 6a887c5a).
- Live Chromium on 127.0.0.1 (6 files): tests/test_explore_depth_live.py, test_explore_depth_live_review.py, test_explore_modal.py, test_explore_live.py, test_explore_login_spa_live.py, test_unauth_menu_live.py: 35 passed, 750.0 s. Includes `[dialog]` and `[roleless-veil]` of the (c)(5) tour test, and the AT-227 obscured tests of test_explore_modal.py (the veil change touches every enumerated element).
- `uv run ruff check src tests scripts`: All checks passed.
- `uv run autotester doctor`: 2 violations, both docs/SNAPSHOT.md (`stale-generated`, `stale-committed`), the known baseline (confirmed in cycle 0 on a42eaf0e); nothing else. enumerate.js is 296 lines (cap 300).
- Bound tree untouched by my runs (git status shows only B's files).

## Falsification (private copy outside the repo of src, tests, scripts, pyproject.toml, uv.lock; one mutant at a time; green before, red after, restored byte-identical)
- X28(c) veil, the criterion changed this cycle: `enumerate.js` `inVeil(el, elements),` -> `false,` => tests/test_explore_depth_live.py tour test: green 2 passed, RED (`[roleless-veil]` failed, `[dialog]` passed; 1 failed, 1 passed), restored, copy identical.
- X28(c) stub: `explore_return.py` `if any(e.overlay ...)` -> `if True or ...` => test_explore_overlay_return.py green 1 passed, RED 1 failed, restored.
- X28(b): `explore_typing.py` `_close_form` returns `typed` before `finish_form` => test_explore_form_submit.py green 2 passed, RED 2 failed, restored.
- X28(d): `explore_summary.py` `"forms_submitted": submitted` -> `0` => test_explore_depth_safety.py green 3 passed, RED 1 failed (`[forms]`), restored.
- X28(e): `explore_traversal.py` destructive-submit hold `if is_destructive(...)` -> `if False and ...` => test_explore_form_submit.py::test_a_submit_the_destructive_list_names_is_held_back green 4 passed, RED 4 failed, restored.
- X28(a) and X28(f): no valid result of my own. My (a) mutant did not apply (a multi-line match failed on CRLF line endings, site count 0, nothing run). My (f) mutant (`if el.chrome else None` -> `if True else None`) survived: it is equivalent on the no-chrome fixture because `chrome_tried` is empty, so it proves nothing. Their falsification stands on the maker's record, identity validated: (a) and (f) were recorded on e77c3ee0, and the mutated file src/autotester/stages/explore_traversal.py and the tests tests/test_explore_shared_chrome.py and tests/test_explore_depth_safety.py are unchanged since (the e77c3ee0..6a887c5a diff touches only enumerate.js and test_explore_depth_live.py, and both criteria are exercised by stub tests that do not run enumerate.js).
- Informational mutant: `veils.set(node, full && all.some(` -> `full || all.some(` (any full-viewport fixed node is a veil) survived: the tour test (2) and test_explore_modal.py (6), 8 passed in both runs. No test pins "a full-page shell is not a veil"; the probe above shows the real code handles it.

## X28 per criterion
- X28(a) MET: shared chrome pressed once, no screen limit spent. test_explore_shared_chrome.py and the live (a) tests passed; falsification by validated identity.
- X28(b) MET: form submit pressed right after typing, one forms.jsonl row, closed reason set, `is_submit` edge. test_explore_form_submit.py, test_explore_form_review.py and the live form tests passed; own falsification RED.
- X28(c) MET: overlay closed once on a full signature match, failed returns named; the role-less full-page veil of (c)(1) now counts. Both tour params and test_explore_overlay_return.py passed; two own falsifications RED.
- X28(d) MET: counters in crawl.json and the summary equal counts made from the graph. test_explore_depth_safety.py passed; own falsification RED.
- X28(e) MET: every safety rule holds (never-click, destructive list, payment, host re-check, typing gate, approval, bounds). Safety tests and the 6 live files passed; own falsification of the destructive-submit hold RED.
- X28(f) MET: defaults on, no change without chrome, form or overlay, deterministic. test_no_chrome_no_form_no_overlay_changes_nothing passed; falsification by validated identity.

## PROPOSED-ISSUE lines (all low; none blocks; cycle-0 lines carried over because the code is unchanged)
PROPOSED-ISSUE low: src/autotester/browser/enumerate.js `isVeil` (l.241): a role-less modal that is a sibling of a full-page backdrop is not flagged `overlay` (probe: Skip false), so a return onto that tour is abandoned as before; name it in the manifest's ambiguity list or widen after a ruling.
PROPOSED-ISSUE low: no test pins the negative of the veil reading (a full-page app shell is not a veil, and the "covers a control" condition); the `full || all.some(` mutant survives 8 tests.
PROPOSED-ISSUE low: src/autotester/stages/explore_traversal.py `_press_submit` returns spent=0 for an errored submit although the action counts in coverage `_tried`.
PROPOSED-ISSUE low: src/autotester/stages/explore_summary.py `_MINTED` lacks `pressed_on`; a short numeric secret inside a node id could be masked on disk.
PROPOSED-ISSUE low: `overlays_closed` also counts errored and off-domain close edges.
PROPOSED-ISSUE low: replayed submit edges re-POST, unbounded and uncounted (manifest notes 12-13); `first_option` skips an option with no `value` attribute (notes 14-16).
PROPOSED-ISSUE low: the manifest dual-trigger cites src/autotester/schema/crawl.py:285, a counter field, not a write path; and the dispatched `suite_lock.py run --slots 2` does not exist (the form is `run --repo <dir> -- <cmd>`).
PROPOSED-ISSUE low: X28(e)(8) has no dedicated test.
PROPOSED-ISSUE low: docs/MAP.md is touched (generated) but not listed in the manifest "What changed"; the enumerate.js `<select>` selector change alters stored selectors (declared).
PROPOSED-ISSUE low: tests outside the checked families reference the changed symbols (crawl_live.py, state_signatures.json, approval, holes_scrub, values_privacy, permission_coverage, synthetic_guards_secret); left to the 6c pre-push check, not run here.

LIVE-BROWSER: run, headless Chromium, 127.0.0.1 loopback fixtures and about:blank probe pages only; no real site. 35 passed.
No issue rows, goal edits, master commit, push or merge. Not committed. Every process I started has exited.

Metrics: unit=crawl-depth tier=L dual=A cycle=1 policy=proportional-verification/2026-11-22.19 start=2026-11-25T09:06:00Z wall_min=34 blocked_min=12 suite_runs=1 tests_stub=77 tests_live=35 mutations=7 mutations_valid=5 verdict=PASS
