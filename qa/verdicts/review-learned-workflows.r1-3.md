# Verdict - review-learned-workflows (fix cycle 1)

**VERDICT: BLOCKED-PROCESS**
Cycle checked: 1
Retry: 2
Checker: claude-sonnet-5-5, fresh context, bound to `d:/autoTesting` worktree `.work/review-learned-workflows` (branch fix/review-learned-workflows, HEAD af031f46, code SHA 3e2a0617)
Policy-Version: proportional-verification/2026-11-22.19 (pinned by the manifest)
Date: 2026-11-25
TIER: M (`tick.mjs --route 2343417c..HEAD` -> `{"floor":null,"dual":false,"rules_fired":[]}`)

Earlier same-cycle files: `review-learned-workflows.r1-1.md` (retry 0), `review-learned-workflows.r1-2.md` (retry 1). Cycle-0 FAIL is in git (610d5d9e).

## Cited cause (BLOCKED-PROCESS, retry 2)
The probe legs need one exclusive lock run. The wait ran 2026-11-25T11:42:39Z to 11:57:39Z (cap 15 min) and ended `BLOCKED: suite lock busy after 900s`. It first waited on pid 13460 (wt-sched, a scoped run), then pid 27740 (`chk-merge`, mode `integration`, started 17:24:41 local) took the lock first (the lock is not fair-queued) and still holds it at 11:58:33Z (`stale: null`). Neither is ours; none was killed. No fix cycle burned. One finding on the tool: `suite_lock.py run` has no `--slots` flag (`--repo`, `--timeout` only), so only the exclusive form exists.

## Evidence so far (all own runs; copies of `git archive af031f46` and one server on the green copy, outside the repo)
| Check | Result |
|---|---|
| green: `pytest -o addopts= tests/test_ui_learn.py tests/test_ui_learn_guard.py tests/test_ui_product_map.py` (lock run, 11:02Z) | 19 passed, exit 0 |
| C6 falsification (`review_text` -> `escape(mask_pii(clean))`, copy `c6`) | 3 failed, 14 passed, exit 1; fired on the missing `role=link[name="University Selection"] >> nth=0` |
| C4b falsification (`clean = value` in `review_text` and `_pattern`, copy `c4b`) | 3 failed, 14 passed, exit 1; the declared secret `Hunter2-Zebra-4411` reached the page |
| Mode D, own visible browser (Playwright MCP; server `rlw/serve.py` on the green copy, 127.0.0.1:8765, `AUTOTESTER_AUTH_DISABLED=1` loopback switch plus `AUTOTESTER_ALLOWED_HOSTS` for the browser's Host) on the real 17-flow archive | status 200. 17 `details`, none open at load, 17 distinct summaries, 43 steps, 0 `a`/`img` inside the disclosures, no `<name>`/`<email>`/`<phone>` mask anywhere in the page HTML. I clicked the `flow_1d01473fcd20` summary (Flow 8, "3 steps", `/dashboard -> /dashboard -> /career-quest/university-selection`, "Flow exit /career-quest/university-selection"): step 2 reads `click role=link[name="University Selection"] >> nth=0 Acted on /dashboard Expected URL /career-quest/university-selection Source crawl_01M3S0K5CZCKYR4M1J3BPNPHMX · Locator edge_1b4c161d0f61`; step 3 reads `click [aria-label="Take a tour"] Acted on /career-quest/university-selection No expected result recorded. Source ... Locator edge_e4c7f45a9975`. Console: 0 errors, 0 warnings. Server and browser stopped afterwards. |

Read-only checks from retry 0 stand: diff scope (5 files, in the manifest), `core/redact.py` and `core/redact_pii_forms.py` untouched, helpers removed, D-159 Changes-authorized respected, both protected test changes exactly as D-159 authorizes, test values made up.

## Not done
The archive probe legs (`rlw/run2.sh`: green copy expect exit 0, c6 copy expect red, `AUTOTESTER_ALLOWED_HOSTS=testserver`). What they add beyond the evidence above: stored step order equality, file-unchanged and no-run-created on the archive. The browser check and the passing tests already show C6 on the real archive, and C5 is unchanged this cycle and covered by the tests; I still did not PASS because the dispatch required the probe through the lock. If the coordinator accepts the browser plus test evidence for C6, or allows the single-process probe without the lock, the unit is a PASS on this evidence with no finding.

## PROPOSED-ISSUE
- P1 (low, wording): manifest "How to verify" says `16 passed` and Metrics `tests=16` while the Pre-check says 17 passed.
- P2 (low, process): Pre-check[C6] and C6 acceptance depend on uncommitted scratch (`.work/plan-d155/archive_probe.py`, `.work/archive-flowspec.json`); the probe also predates the master host guard and is red without `AUTOTESTER_ALLOWED_HOSTS=testserver`, so it is not reproducible from the branch alone.
- P3 (low, process disclosure): early in cycle 1 I grepped the headings of the cycle-0 verdict, which a repair checker should not read; every judgement here comes from the diff, the criteria, D-159 and my own runs.
- P4 (low, process): `suite_lock.py run` has no `--slots` flag, so the 2-slot counting mode the policy (.10-4) describes is not available through the CLI; the lock is not fair-queued, so a unit can wait three 15-minute caps behind later arrivals.

LIVE-BROWSER: own browser, results above (flowspec page of the archive, 0 console errors); evidence is the inline list above and the Playwright snapshots under `d:/autoTesting/.playwright-mcp/`
ISSUES-WRITTEN: none
EXECUTOR: claude-opus-main (manifest); checker claude-sonnet-subagent, `self != executor`

Metrics: start=2026-11-25T11:40:00Z end=2026-11-25T11:59:00Z wall_min=4 agent_min=unavailable blocked_min=15 suite_runs=0 repeat_runs=0 mutations=2 cycle=1 resumes=0 tokens=unavailable builder_min=unavailable check_min=unavailable maker_tokens=unavailable checker_tokens=unavailable policy=proportional-verification/2026-11-22.19 check_s=240 mutants=0 defects_unit=0 defects_6c=0
