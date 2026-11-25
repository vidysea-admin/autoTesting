# Verdict - review-learned-workflows (fix cycle 1)

**VERDICT: BLOCKED-PROCESS**
Cycle checked: 1
Retry: 1
Checker: claude-sonnet-5-5, fresh context, bound to `d:/autoTesting` worktree `.work/review-learned-workflows` (branch fix/review-learned-workflows, HEAD af031f46, code SHA 3e2a0617)
Policy-Version: proportional-verification/2026-11-22.19 (pinned by the manifest)
Date: 2026-11-25
TIER: M (multi-file display change on an owner-visible gated page; `tick.mjs --route 2343417c..HEAD` -> `{"floor":null,"dual":false,"rules_fired":[]}`)

Earlier files: the retry-0 BLOCKED-PROCESS verdict is `qa/verdicts/review-learned-workflows.r1-1.md`; the cycle-0 FAIL verdict is in git (610d5d9e).

## Cited cause (BLOCKED-PROCESS, retry 1)
Two lock runs this retry. Run A (11:00:36Z) acquired the lock after 81 s (holder wt-intake) and ran the test legs below. Run B (probe legs, 11:16:22Z to 11:31:34Z) hit the 15-minute cap: `suite_lock.py run --timeout 900` printed `BLOCKED: suite lock busy after 900s`. Holder per `suite_lock.py status` at 11:31:40Z: pid 36124, repo `.../scratchpad/chk-merge`, mode `integration` (exclusive full-suite run), started 2026-11-25T16:39:17 local, not ours, not killed. I did not start Chromium and a server beside that full-suite run, because a 1 GB browser under another unit's integration run risks load flakes in it. Burns no fix cycle.

## Evidence obtained this retry (own runs, in `git archive af031f46` copies outside the repo, scratchpad `rlw/`)
| Check | Command | Result |
|---|---|---|
| green (C1-C6 test legs + sibling) | `pytest -o addopts= -p no:cacheprovider tests/test_ui_learn.py tests/test_ui_learn_guard.py tests/test_ui_product_map.py` in copy `green`, `PYTHONPATH=<copy>/src` (import path confirmed to be the copy) | **19 passed**, exit 0, 18.23 s |
| C6 falsification (one criterion, one edit) | copy `c6`: `review_text` returns `escape(mask_pii(clean))` (single-hunk diff confirmed); same two review files | green before (above), **3 failed, 14 passed**, exit 1: `test_the_flowspec_page_shows_what_the_system_thinks_it_learned`, `test_private_legacy_review_with_missing_or_restored_credentials`, `test_labels_show_names_emails_and_phones_but_never_a_secret`; the assertion that fired is the label (`role=link[name="University Selection"] >> nth=0` missing), not an import error |
| C4b falsification (secret scrub still protects) | copy `c4b`: `clean = value` in `review_text` and `_pattern` (two lines, single file) | green before, **3 failed, 14 passed**, exit 1: `test_private_ids_and_step_evidence_on_a_reconciled_draft`, the guard test, the new labels test; the declared secret `Hunter2-Zebra-4411` reached the page (`Password Hunter2-Zebra-4411` inside a `<code>`), so the scrub tests do bind |
| archive probe, green copy | `archive_probe.py` | NOT VALID: IndexError. Cause found: the master merge added a host guard, the probe's TestClient got 403 (confirmed by `dbg.py`: status 403, 0 details). `AUTOTESTER_ALLOWED_HOSTS=testserver` (as `tests/conftest.py:139` sets) is needed. The corrected run (`rlw/run2.sh`) is the one that hit the lock cap |

Read-only checks from the retry-0 file still stand (diff scope 5 files in scope, `core/redact.py` and `core/redact_pii_forms.py` untouched, helpers `mask_pii_keep_labels` and `mask_labels` gone from src/tests/scripts, D-159 Changes-authorized respected, both protected test changes exactly as D-159 authorizes, test data made up, maker run identity incomplete so rerun was required).

## Remaining (copy to the next dispatch `Remaining:`)
1. Archive probe on `green` (expect exit 0, all asserts) and on `c6` (expect red) with `AUTOTESTER_ALLOWED_HOSTS=testserver`: `rlw/run2.sh`, one lock run.
2. Mode D visible-browser check of the 17-flow archive (`rlw/serve.py`, set `AUTOTESTER_ALLOWED_HOSTS` to `127.0.0.1:8765,127.0.0.1,localhost` or the host the browser sends): 17 distinct collapsed summaries; `flow_1d01473fcd20` step 2 shows University Selection, Acted on /dashboard, Expected URL /career-quest/university-selection, `edge_1b4c161d0f61`; step 3 "No expected result recorded"; console error count. Run it after the lock holder has finished, not beside a full suite.
3. Then the PASS decision. No finding so far; C4 and C6 are evidenced by items above and the falsifications are red for the right reason.

## PROPOSED-ISSUE
- P1 (low, wording): manifest "How to verify" says `16 passed` and Metrics `tests=16` while the Pre-check says 17 passed.
- P2 (low, process): Pre-check[C6] and C6 acceptance depend on uncommitted scratch (`.work/plan-d155/archive_probe.py`, `.work/archive-flowspec.json`); the probe also predates the master host guard and is red without `AUTOTESTER_ALLOWED_HOSTS=testserver`, so it is not reproducible from the branch alone.
- P3 (low, process disclosure): early in cycle 1 I grepped the headings of the cycle-0 verdict, which a repair checker should not read; every judgement above comes from the diff, the criteria and D-159.

LIVE-BROWSER: not run (BLOCKED-PROCESS: lock holder is a full-suite run; planned after it)
ISSUES-WRITTEN: none
EXECUTOR: claude-opus-main (manifest); checker claude-sonnet-subagent, `self != executor`

Metrics: start=2026-11-25T11:00:36Z end=2026-11-25T11:33:00Z wall_min=4 agent_min=unavailable blocked_min=30 suite_runs=0 repeat_runs=0 mutations=2 cycle=1 resumes=0 tokens=unavailable builder_min=unavailable check_min=unavailable maker_tokens=unavailable checker_tokens=unavailable policy=proportional-verification/2026-11-22.19 check_s=240 mutants=0 defects_unit=0 defects_6c=0
