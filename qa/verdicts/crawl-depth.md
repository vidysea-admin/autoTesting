# Verdict: crawl-depth (coordinator A of dual check)

Verdict: BLOCKED-PROCESS
Cycle checked: 0
Policy-Version: proportional-verification/2026-11-22.19
TIER: L (tick.mjs --route: floor L, dual true, rule prod-write at src/autotester/schema/crawl.py:285; manifest tier matches, no gap)
Bound: wave/crawl-depth HEAD 7dd501f4 (src identical to e77c3ee0), base a42eaf0e
Contract: qa/contracts/explore.md X28(a)-(f) (D-141)
EXECUTOR: coordinator A, own evidence only; B's verdict/checkpoint not read.

## Why BLOCKED-PROCESS
Every pytest run must go through the suite lock (%LOCALAPPDATA%/aios/suite.lock). The lock was held in
integration (exclusive) mode by other sessions for the whole wait: PID 38888 (repo
D:/autoTesting/.work/review-learned-workflows, started 13:03:55, a full-suite run_all.sh), then PID 3644
(a "fz2" run started 13:21:52). My `shard_suite.py --mode unit --lock-slots 2` (run 1 gave up at 297 s, run 2 from 13:16:07)
and the falsification runner (from 13:19:36) never got a slot. Wait began 13:10:37; the 15-minute cap
expired 13:25:37. I stopped only my own waiting processes (by PID). I did not touch the lock holders.
blocked_min ~15.

## Check plan (what was and was not done)
Done, own evidence:
- `tick.mjs --route`: floor L, dual true (prod-write). MATCHES manifest.
- `uv run ruff check src tests scripts`: All checks passed (exit 0).
- `uv run autotester doctor` at HEAD: exactly 2 violations, both on docs/SNAPSHOT.md (`stale-generated`, `stale-committed`). A fresh `git archive` of a42eaf0e shows the same `stale-generated`: baseline finding CONFIRMED, not introduced by this unit. No design-rule violation (file/function size, one-place, schema) from the diff.
- Static read of the full src diff a42eaf0e..HEAD against X28(a)-(f) text, and of the live and safety test files (server-record ground truth in tests/test_explore_depth_live.py; (d)(e)(f) in tests/test_explore_depth_safety.py).
NOT done (blocked on the lock): execution of the 7 test files (5 stub, 2 loopback-Chromium) and the 6 falsifications (one per changed criterion, private copies a42/base0 prepared). The maker's claimed runs (558 passed / 12 passed) carry no captured output identity, so they are not reused.

## X28 per criterion
No criterion is MET on my own executed evidence. Static read finds no defect against any of them.
- X28(a) shared chrome pressed once, no screen limit spent: NOT MET (not executed). Static: `chrome_key`, `rt.chrome_tried`, `shared_skip`, chrome-free `tried` in `_click_loop` match the text.
- X28(b) submit right after typing, one forms.jsonl row, closed reason set, `is_submit` edge: NOT MET (not executed). Static: `FormRun`/`finish_form`/`_press_submit`/`_submit_for`/`store.add_form` match; destructive submit deferral per (b)(5) respected.
- X28(c) overlay closed once on full signature match, failed returns named: NOT MET (not executed). Static: `_close_overlay`/`_dismiss_control`/`_landed`/`_landed_on` match.
- X28(d) counters in crawl.json and summary: NOT MET (not executed). Static: `depth_fields`, schema counters match.
- X28(e) every safety rule holds: NOT MET (not executed). Static: never-click, destructive list, payment, host re-check, typing gate, approval and bounds paths unchanged or only narrowed.
- X28(f) defaults on, no change without chrome/form/overlay, deterministic: NOT MET (not executed).

## Retry list (for the resumed check)
1. `shard_suite.py --mode unit --lock-slots 2 --files @files.txt` on the bound tree (7 files).
2. One falsification per criterion a-f in private copies, green-before, red-after, restored.
3. Judge MET/NOT MET on that evidence and write the final verdict. Estimate 15-20 min once a slot is free.

## PROPOSED-ISSUE lines (low, none blocks)
PROPOSED-ISSUE low: src/autotester/stages/explore_traversal.py `_press_submit` returns spent=0 for an errored submit although the action counts in coverage `_tried`; confirm intended budget accounting.
PROPOSED-ISSUE low: src/autotester/stages/explore_summary.py `_MINTED` lacks `pressed_on`; a short numeric secret inside a node id could be masked on disk.
PROPOSED-ISSUE low: `overlays_closed` also counts errored and off-domain close edges.
PROPOSED-ISSUE low: docs/MAP.md is touched (generated) but not listed in the manifest "What changed".
PROPOSED-ISSUE low: browser/enumerate.js `<select>` selector change alters stored selectors (declared in manifest).
PROPOSED-ISSUE low: manifest notes 12 and 14-16 known limits: replayed submits uncounted and unbounded; `first_option` skips an option with no `value` attribute.
PROPOSED-ISSUE low: tests outside the maker's 40-file family reference the changed symbols (crawl_live.py, state_signatures.json, approval, holes_scrub, values_privacy, permission_coverage, synthetic_guards_secret); left to the 6c pre-push check.

LIVE-BROWSER: not run (lock never granted); loopback fixtures only were planned.
No issue rows, goal edits, master commit, push or merge.

Metrics: unit=crawl-depth tier=L dual=A cycle=0 policy=proportional-verification/2026-11-22.19 start=2026-11-25T07:35:53Z wall_min=22 blocked_min=15 suite_runs=0 mutations=0 verdict=BLOCKED-PROCESS
