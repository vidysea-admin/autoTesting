# Verdict — grader-structured-judges (coordinator A)

Policy-Version: proportional-verification/2026-11-22.19 (from the manifest pin)
Cycle checked: 0
Head judged: ccbb025c (manifest commit) over 7fd04faf, base 6f7f52f6 (verified: `git merge-base HEAD 6f7f52f6` = 6f7f52f6)
Date: 2026-11-25
Retry: none carried by the dispatch

## Check plan (step 0)
- Logic changed (schema JSON the judge is given) -> affected tests + falsification floor (S1, P1).
- Prompt text changed (grade SKILL.md) -> SK3 byte-identity test (rubric grading is that test; no model call needed).
- Floor recompute: `tick.mjs --route 6f7f52f6..HEAD` -> `{"floor":"L","dual":true, prod-write on src/autotester/schema/verdict.py}`. Equals the manifest's tier L and dual line; no gap, no `tier-below-floor` row.
- No UI, no external data, no persona walk (backend-only).

VERDICT: BLOCKED-PROCESS
Cause (cited): the machine-wide suite lock was held for the whole 15-minute cap by another session: `[suite_lock] BLOCKED: suite lock busy after 900s; holder pid 41764, repo .../5fd12ace-.../scratchpad/wt-crawl-depth, mode integration, started 2026-11-25T14:53:40, cmd .../scratchpad/cd-a/run1.sh`. A PID not ours; I did not touch it. My bundled run (collection check, affected set, ruff, doctor, both falsifications, compatibility probe) never started, so none of my test evidence exists. Output: `.../scratchpad/checker-A/out.txt`. Per policy this burns no fix cycle; the maker retries (max 2).

SCOREBOARD: not scored (mandatory test evidence missing; never PASS with it missing)
TIER: L (route `prod-write` on src/autotester/schema/verdict.py:106 by path name; see ruling 1)

## Done without the lock (read-only, in this check)
- Step 4c diff read in full: 5 files vs base. verdict.py hunk is only inside `Judgment.model_json_schema` (lines 104-117: the loop also covers `criteria_met, criteria_total, failures, scoreboard`). SKILL.md +2 lines (blank + one paragraph). Two test edits. No deletion or rename of any function, test or key; every file is in the manifest's What-changed. No out-of-scope file.
- I read grade.py `_inconsistency` (:72-86), `litellm_schema._require_answered` (:93-107, enforces only `judge_required`), the SKILL.md rules (already says "`criteria_total` must equal the number of criteria"), and the other `model_json_schema` call sites (anthropic.py:68, isolated.py:81, gemini_schema.py:203).
- Candidate/sibling tool (`shard_suite.py --affected 6f7f52f6..7fd04faf --mode unit --list --candidates`, exit 2 integration-required, 675 tests selected): reference-hit tests the maker's 25-file set does NOT contain: tests/test_agent_fallback.py, test_agent_layer.py, test_agent_lead_loop.py, test_analyze_cache.py, test_analyze_video.py, test_crawl_guidance_kg.py, test_ingest_persist.py, test_issues.py, test_reconcile.py, test_user_persona_report.py. Siblings: providers/anthropic.py:68, providers/isolated.py:81, providers/gemini_schema.py:203 (all call `Judgment.model_json_schema()` and now receive four more `required` fields). The manifest has `Sibling:` lines only for ai_judge.py:161 and UXJudgment, and no `## Test selection (haiku)` section.

## Rulings
1. prod-write trigger: NOT a real production-write trigger on the merits. It fires from tick.mjs `ROUTE_CLASS` (`schema` -> prod-write), a path-name class; verdict.py is a Pydantic model file, the diff touches no Mongo client, `ReadOnlyCollection`, migration or promotion code, and nothing writes. But I do not drop the dual check: tick.mjs:402 forbids a waiver for kind prod-write, the manifest cites the line, and B must judge independently. Dual stays formally required; the maker/human may raise the path-name false positive as a route-rule issue (PROPOSED-ISSUE P3). Consequence for my part: a full suite is not required on the merits (.13-2(a) names a production data write); I planned the behaviour-scoped set plus one full collection check, which is why the run list is bounded.
2. Stored verdicts (static evidence only; my runtime probe did not run): `Verdict` (verdict.py:128+) is untouched by the diff, so every stored `<case>.verdict.json` row reads and writes exactly as before and nothing written to the store changes shape. `Judgment` is not persisted anywhere (grep of src: only `ai_judge.py:164` dumps it to validate into another model, and grade.py consumes it in memory). Its field declarations and defaults are unchanged, so old or partial Judgment JSON still constructs; only the schema document handed to a model gains four `required` entries. CONFIRM-BY-RUN pending: `Judgment(result="PASS")` and the old-shape probe in `scratchpad/checker-A/fals.sh`.

## Remaining (mandatory, copy to the retry's `Remaining:`)
1. One bundled suite-lock run, scripts ready and unchanged: `scratchpad/checker-A/run.sh` (full collection check; affected set = maker's 25 files + the 10 candidate files above + gemini/providers/isolated tests; ruff; doctor) and `scratchpad/checker-A/fals.sh` (S1: master verdict.py over the copy -> expect 3 red, then restore; P1: master SKILL.md over the copy -> expect 1 red, then restore; schema/compat probe). Copies are in `scratchpad/checker-A/copy-S1` and `copy-P1`, outside the repo.
2. Judge the result: S1 and P1 criteria, falsification floor (2), stored-compat probe.
Estimate: about 12 min of wall once the lock is free.

## Findings for the maker (not FAILs; no criterion shown wrong)
PROPOSED-ISSUE: {"type":"process","severity":"low","title":"grader-structured-judges: .13-8 candidate list not worked: 10 reference-hit test files and 3 provider siblings (anthropic.py:68, isolated.py:81, gemini_schema.py:203) have no Tests/Sibling lines","fix":"add Sibling lines and run those files at the retry; the checker runs them anyway"}
PROPOSED-ISSUE: {"type":"coverage","severity":"low","title":"The four required fields are enforced only by schema instruction and Ollama/format decoding; a reply that omits them still parses with defaults and gets INCONCLUSIVE from G3 (grade.py:80). No test sends such a reply through grade() and pins the INCONCLUSIVE outcome","fix":"candidate test for a later unit; the new control test pins only the partial PASS path"}
PROPOSED-ISSUE: {"type":"process","severity":"low","title":"route rule `schema`->prod-write fires on any file under schema/ (path-name class), forcing a dual check on pure Pydantic edits; tick.mjs:402 then forbids the waiver","fix":"Mode B / human: add a content test (a Mongo write seam) or an adapter route exception for src/autotester/schema/"}
PROPOSED-ISSUE: {"type":"wording","severity":"low","title":"`Judgment.judge_required` docstring (verdict.py:100-102) still names only defect_observed; the four score fields are schema-required via `score_fields` but not documented there","fix":"one sentence in the docstring"}
CONTRACT FOLD PROPOSAL (checker only; nobody edited qa/contracts/): add to qa/contracts/grade.md as G3b: "The schema a model judge is given (`Judgment.model_json_schema()`, as sent by every provider) lists `criteria_met`, `criteria_total`, `failures`, `scoreboard` under `required` with no null alternative and no default, and `skills/grade/SKILL.md` tells the judge to fill the counts and cite each failure by exact `criterion_id`, `reason` and `evidence_refs`; `Judgment(...)` stays tolerant to construct and a partial PASS reply is parsed in one call, not repaired. Falsifier: tests/test_judge_defect_required.py (3 schema tests) and test_sk3 [grade]; mutation: revert `score_fields` -> 3 red, revert the SKILL.md paragraph -> 1 red."

CAPABILITY-COVERAGE: UNVERIFIED-by-checker (2 of 2: S1, P1; the copies are prepared, the runs did not start)
LIVE-BROWSER: not-applicable (src/autotester/schema/verdict.py, src/autotester/skills/grade/SKILL.md, two test files)
ISSUES-WRITTEN: none (dual check: findings are PROPOSED-ISSUE lines above)
EXECUTOR: claude-sonnet-subagent (checker: claude-sonnet-subagent)
EXPLANATION: The diff read is clean and the dual-trigger and stored-verdict rulings are above, but another session's integration run held the suite lock for the full 15-minute cap, so I have no test, falsification or ruff/doctor evidence of my own and cannot PASS. Re-dispatch when the lock is free; the prepared scripts make the retry about one run.
Metrics: start=2026-11-25T14:55:31 end=2026-11-25T15:17:30 wall_min=7 agent_min=unavailable blocked_min=15 suite_runs=0 repeat_runs=0 mutations=0 cycle=0 resumes=0 tokens=unavailable policy=2026-11-22.19 check_s=1320 mutants=0 defects_unit=0 defects_6c=0
