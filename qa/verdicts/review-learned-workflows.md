# Verdict - review-learned-workflows (fix cycle 1)

**VERDICT: PASS**
Cycle checked: 1
Retry: 3 (rewritten brief: probe outside the suite lock)
Checker: claude-sonnet-5-5, fresh context, bound to `d:/autoTesting` worktree `.work/review-learned-workflows` (branch fix/review-learned-workflows, HEAD af031f46, code SHA 3e2a0617)
Policy-Version: proportional-verification/2026-11-22.19 (pinned by the manifest)
Date: 2026-11-25
SCOREBOARD: 6/6 criteria met (C1-C3 and C5 unchanged this cycle and green in the test run; C4 and C6 independently evidenced), invariants: no contract invariant in scope changed
TIER: L (raised from M by citation: protected test changes, `tests/test_ui_learn_guard.py` absence assertion for the click label flipped to presence, `tests/test_ui_learn.py:139` pin changed; both justified below by D-159). `tick.mjs --route 2343417c..HEAD` -> `{"floor":null,"dual":false,"rules_fired":[]}`: no dual trigger, one checker.

Earlier same-cycle files: `review-learned-workflows.r1-1.md` (retry 0), `.r1-2.md` (retry 1), `.r1-3.md` (retry 2), all BLOCKED-PROCESS on the suite lock. Cycle-0 FAIL: git 610d5d9e.

## Check plan
Logic changed (`review_text`) -> affected tests + falsification floor; UI surface -> Mode D in own browser; privacy -> secret-scrub falsification; protected test changes -> written justification; public-repo data scan. No persona walk (no new navigation path, manifest says skip), no a11y change, no perf claim.

## Per criterion
| Criterion | Result | Evidence |
|---|---|---|
| C6 real 17-flow archive renders faithfully (the failed one) | PASS | Browser (own, below) and probe (below): 17 distinct summaries, 43 steps, step order matches stored, step 2 of `flow_1d01473fcd20` shows University Selection click, Acted on /dashboard, Expected URL /career-quest/university-selection, `edge_1b4c161d0f61`; step 3 "No expected result recorded"; file unchanged, no run created. Falsification C6 red. |
| C4 privacy (input file `routes_product_map.py` touched) | PASS | Secret scrub and withhold of userinfo/query/fragment still in `review_text` (read lines 36-42 in this check). Falsification C4b (scrub dropped) red 3 failed: the declared secret reached the page. Test `test_labels_show_names_emails_and_phones_but_never_a_secret` asserts `Password [REDACTED]` and the secret absent. 0 `a`/`img` inside disclosures in the browser. |
| C1, C2, C3, C5 | PASS (unchanged inputs, rerun anyway) | 19 passed, exit 0: `tests/test_ui_learn.py`, `tests/test_ui_learn_guard.py`, `tests/test_ui_product_map.py` in a copy of af031f46. |

## Runs (own, in `git archive af031f46` copies outside the repo; import path confirmed to be the copy)
- Green: `pytest -o addopts= -p no:cacheprovider` on the three files -> **19 passed**, exit 0 (lock run, retry 1, 11:02Z, acquired after 81 s).
- **Falsification C6** (copy `c6`, `review_text` returns `escape(mask_pii(clean))`, single hunk): tests **3 failed, 14 passed**, exit 1, firing on the missing `role=link[name="University Selection"] >> nth=0`; probe leg exit 1 with `AssertionError: step 2 of flow_1d01473fcd20 lacks the label University Selection` (`label_university_selection: false`, `no_name_mask: false`, all else equal). Right reason, not an import or setup failure; green-before is the green copy.
- **Falsification C4b** (copy `c4b`, `clean = value` in `review_text` and `_pattern`): **3 failed, 14 passed**, exit 1 (`test_private_ids_and_step_evidence_on_a_reconciled_draft`, the guard test, the labels test); `Hunter2-Zebra-4411` reached the page.
- **Archive probe** `.work/plan-d155/archive_probe.py` (no pytest, no lock, per the retry-3 brief), `AUTOTESTER_ALLOWED_HOSTS=testserver AUTOTESTER_AUTH_DISABLED=1` (the two env vars the master merge's host guard and login gate need; without the second the page is 401 and the probe raises IndexError, shown in my first two runs and `dbg.py`): green copy **exit 0**, status 200, flows 17, distinct 17, steps 43, orders_match true, all_collapsed true, file_unchanged true, runs_created [], step 2 all true (click, acted_dashboard, expected, edge, crawl_src, label_university_selection, no_name_mask), step 3 no-expected true, no links, per-flow edge unique 17. C6 copy: **exit 1**, assertion above.
- **Mode D** (own Playwright browser, server on the green copy, 127.0.0.1:8765): status 200, 17 `details` closed at load, 17 distinct summaries, 43 steps, 0 `a`/`img` inside, no `<name>`/`<email>`/`<phone>` in the page HTML. Clicked the `flow_1d01473fcd20` summary (Flow 8): step 2 `click role=link[name="University Selection"] >> nth=0 Acted on /dashboard Expected URL /career-quest/university-selection Source crawl_01M3S0K5CZCKYR4M1J3BPNPHMX · Locator edge_1b4c161d0f61`; step 3 `click [aria-label="Take a tour"] Acted on /career-quest/university-selection No expected result recorded.` Console 0 errors, 0 warnings. Server and browser stopped.

## Diff scope (4c), D-159, protected tests, data
- Unit diff vs merge-base 2343417c: 5 files, all in the manifest; repair range 610d5d9e..3e2a0617 touches only `routes_product_map.py` (`review_text`), one line in `test_ui_learn.py`, `test_ui_learn_guard.py`. `core/redact.py` and `core/redact_pii_forms.py` unchanged; `mask_pii_keep_labels` and `mask_labels` have no hits in src/tests/scripts; no new file; nothing removed that a criterion needs. `mask_pii` stays used by `_identifier` (not authorized to change, untouched).
- D-159 Changes-authorized respected exactly (`review_text`; removal-only in the two core files, which net to no diff; the two test files; no new file). No contract in `ui.md`, `review-gate.md` or `core-invariants.md` requires page PII masking, so no amendment is needed.
- Protected test changes, judged one by one. (1) `test_ui_learn.py:139` pin `"<name>"` -> `"University Selection"`: it replaces the failing cycle-0 pin with the C6 requirement, the other six terms are unchanged. (2) Guard test: the `"Jamie Example" not in result.text` half became a presence assert on `name="Jamie jamie@example.test"`; `click.source_ref.locator not in result.text` kept; 503, ambiguous-screen, withheld-locator and secret-absence asserts unchanged. Exactly what D-159 authorizes, nothing else weakened. The new labels test strengthens coverage (adds an explicit secret-still-redacted assert).
- Public data: added lines hold only `jamie@example.test`, `one@example.test`, `two@example.test`, `private-userinfo@demo.test`, `+91 90000 00000` (reserved domains, all-zero number). No real person.
- Maker evidence identity: input blobs matched HEAD but no run log or runtime identity was supplied, so I reran everything and credited none of the maker's pasted results.

## PROPOSED-ISSUE
- P1 (low, wording): manifest "How to verify" says `16 passed` and Metrics `tests=16`; the Pre-check says 17 passed.
- P2 (low, process): Pre-check[C6] and C6 acceptance depend on uncommitted scratch (`.work/plan-d155/archive_probe.py`, `.work/archive-flowspec.json`); the probe is red without `AUTOTESTER_ALLOWED_HOSTS=testserver AUTOTESTER_AUTH_DISABLED=1` since the master merge, so it is not reproducible from the branch alone.
- P3 (low, process disclosure): early in cycle 1 I grepped the headings of the cycle-0 verdict, which a repair checker should not read; all judgement here is from the diff, criteria, D-159 and my own runs.
- P4 (low, process): `suite_lock.py run` has no `--slots` flag (only `--repo`, `--timeout`), so the 2-slot mode of policy .10-4 is unavailable through the CLI; the lock is not fair-queued, and this unit waited three 15-minute caps (three BLOCKED-PROCESS retries) behind later arrivals.

LIVE-BROWSER: own run, results above; Playwright snapshots under `d:/autoTesting/.playwright-mcp/` (not in the worktree); console 0 errors
CAPABILITY-COVERAGE: 2/2 rows reproduced (C6, C4b), each green-before in the copy, red-after for the named reason
ISSUES-WRITTEN: none (no ledger write; PROPOSED-ISSUE lines above)
EXECUTOR: claude-opus-main (manifest); checker claude-sonnet-subagent, `self != executor`

Metrics: start=2026-11-25T11:59:30Z end=2026-11-25T12:04:00Z wall_min=5 agent_min=unavailable blocked_min=0 suite_runs=0 repeat_runs=0 mutations=2 cycle=1 resumes=0 tokens=unavailable builder_min=unavailable check_min=unavailable maker_tokens=unavailable checker_tokens=unavailable policy=proportional-verification/2026-11-22.19 check_s=270 mutants=0 defects_unit=0 defects_6c=0
(Cycle-1 lock waits in the earlier BLOCKED-PROCESS retries, about 45 min, are recorded in `.r1-1.md` to `.r1-3.md`; the green and falsification test legs ran in the retry-1 lock run, 11:02:01Z to 11:05:53Z.)
