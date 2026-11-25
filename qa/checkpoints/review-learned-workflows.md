# Checkpoint - review-learned-workflows, checker cycle 1 (BLOCKED-PROCESS, retry 0)

Head: af031f46 (code SHA 3e2a0617). Policy: proportional-verification/2026-11-22.19. Attribution: claude-sonnet-5-5 checker subagent, verdict `qa/verdicts/review-learned-workflows.md`.

## Completed checks (read-only, evidence identity)
| Check | Command / scope | Code hashes | Result |
|---|---|---|---|
| route floor | `node D:/ai_os/.claude/skills/maker/tools/tick.mjs --route 2343417c..af031f46` | range diff of 5 files | `{"floor":null,"dual":false,"rules_fired":[]}` |
| diff scope 4c | `git diff --stat 2343417c..HEAD -- src tests scripts pyproject.toml`; `git diff 610d5d9e..3e2a0617 -- src tests`; `git grep mask_pii_keep_labels mask_labels` | routes_product_map.py, test_ui_learn.py blob e7071d5, test_ui_learn_guard.py blob f97695f | in scope, helpers gone, core/redact*.py untouched |
| D-159 conformance | read `docs/DECISIONS.md` D-159 Changes-authorized vs diff; read `review_text` lines 36-42 | same | conforms |
| public data scan | grep of `+` diff lines for emails/phones | same | made-up values only |

## Not completed (reuse nothing; rerun)
Lock run (`rlw/run.sh`), Mode D browser check. Cause: suite lock held by pid 42364 (wt-crawl-depth, mode integration) beyond the 15-min cap.

Config/dependency/runtime fingerprint: not captured (no test run happened). Maker execution evidence rejected for reuse: no run log or runtime identity supplied (.8-2, missing identity is RERUN).

## Retry 1 additions (2026-11-25T11:02Z, own runs in git-archive copies af031f46, scratchpad rlw/)
| Check | Command / scope | Result |
|---|---|---|
| green | pytest -o addopts= tests/test_ui_learn.py tests/test_ui_learn_guard.py tests/test_ui_product_map.py, copy `green`, collected 19 | 19 passed, exit 0 |
| C6 falsification | copy `c6` (review_text -> escape(mask_pii(clean))), same two review files | 3 failed 14 passed, exit 1 |
| C4b falsification | copy `c4b` (clean = value in review_text and _pattern), same two review files | 3 failed 14 passed, exit 1 |
Probe legs and Mode D browser check not done: lock held by pid 36124 (chk-merge, integration) past the 15 min cap (11:16:22Z to 11:31:34Z). Probe needs AUTOTESTER_ALLOWED_HOSTS=testserver.

## Retry 2 additions (2026-11-25T11:45Z, own browser, server on copy `green` of af031f46)
Mode D on the 17-flow archive: 17 details closed at load, 17 distinct summaries, 43 steps, 0 a/img inside, no mask tokens; flow_1d01473fcd20 step 2 shows University Selection / Acted on /dashboard / Expected URL /career-quest/university-selection / edge_1b4c161d0f61; step 3 "No expected result recorded"; console 0 errors 0 warnings. Probe legs not run: lock cap 11:42:39Z-11:57:39Z, holders pid 13460 (wt-sched) then pid 27740 (chk-merge, integration).

## Retry 3 additions (2026-11-25T12:01Z, unlocked probe per the rewritten brief)
Archive probe, env AUTOTESTER_ALLOWED_HOSTS=testserver AUTOTESTER_AUTH_DISABLED=1: green copy exit 0 (17 flows, 17 distinct, 43 steps, orders_match, file_unchanged, step2/step3 true); c6 copy exit 1 on `step 2 of flow_1d01473fcd20 lacks the label University Selection`. Verdict: PASS (all mandatory evidence present).
