# Verdict — grader-structured-judges (coordinator A)

Policy-Version: proportional-verification/2026-11-22.19 (from the manifest pin)
Cycle checked: 0
Retry: 1 (the earlier BLOCKED-PROCESS verdict is archived at qa/verdicts/grader-structured-judges.r0-1.md)
Head judged: ccbb025c (manifest commit) over 7fd04faf; base 6f7f52f6 (`git merge-base HEAD 6f7f52f6` = 6f7f52f6)
Date: 2026-11-25

## Check plan (step 0)
- Logic changed (the JSON schema a judge is given) -> affected tests + falsification floor (S1).
- Prompt text changed (grade SKILL.md) -> SK3 byte-identity test + floor (P1). No model call needed.
- Floor recompute: `tick.mjs --route 6f7f52f6..HEAD` -> floor L, dual true (prod-write, verdict.py). Equals the manifest; no `tier-below-floor`.
- Candidates/siblings tool (`shard_suite.py --affected ... --list --candidates`) added to the maker's 25 files: 10 reference-hit test files and 7 provider/gemini/isolated test files. No UI, no data, no persona walk.
- One bundled suite-lock run (lock acquired after 258 s, `blocked_min` 4 this retry, 15 on the first attempt). Evidence: scratchpad/checker-A/out2.txt.

VERDICT: PASS
SCOREBOARD: 2/2 criteria met (S1, P1; the folded criterion G3b proposed below), 0/0 invariants named
TIER: L (route prod-write by path name on src/autotester/schema/verdict.py:106; I judged the trigger not real on the merits and did not lower the tier or drop the dual check)

## Evidence (my own runs, HEAD ccbb025c, Git Bash under suite_lock)
- Collection: `uv run pytest --collect-only` -> 12324 tests collected, every file imports.
- Affected set: 42 files (the maker's 25 + 10 candidate files + test_gemini_schema, test_gemini_schema_allowlist, test_providers, test_isolated_provider, test_isolated_backend, test_provider_attempts, test_provider_deadline_consumers) -> `786 passed, 1 skipped, 22 warnings in 200.03s`. No failure. (The skip is not in the unit's files; not attributed to this unit.)
- `uv run ruff check src tests scripts` -> All checks passed. `uv run autotester doctor` -> `doctor: clean`.
- No full suite: the prod-write trigger is a path-name class (ruling 1), so .13-2(a) is not met on the merits; the behaviour-scoped set plus the full collection check is the .13-1 check. `suite_runs=0`.

## Falsification floor (own copies outside the repo: scratchpad/checker-A/copy-S1, copy-P1, git archive of HEAD; `autotester` imported from the copy, confirmed by the printed `__file__`)
| criterion | green before (copy) | edit | red after | restored |
|---|---|---|---|---|
| S1 | tests/test_judge_defect_required.py `11 passed` | master's `verdict.py` over the copy | `3 failed, 8 passed`: test_a_the_json_mode_schema_requires_a_non_null_boolean, test_a_the_schema_and_tool_strategies_send_the_same_tightened_schema, test_a_the_ollama_judge_call_carries_the_required_schema (the new `required` assertion, not an import error) | `11 passed` |
| P1 | tests/test_prompt_skills.py `16 passed` | master's grade SKILL.md over the copy | `1 failed, 15 passed`: test_sk3_rendered_prompt_is_byte_identical_to_the_pre_migration_file[grade] | `16 passed` |
The bound worktree was never edited.

## Criteria
- S1 MET: the schema every provider receives lists `required: [result, defect_observed, criteria_met, criteria_total, failures, scoreboard]` (probe), with no null alternative and no default (asserted by the 3 tests). The Gemini dialect (`gemini_schema(Judgment)`) carries the same six. The control `test_partial_compatible_pass_does_not_trigger_a_litellm_repair` is green: a partial PASS reply parses in one call, as the manifest states.
- P1 MET: SKILL.md and the rendered prompt carry the added paragraph; byte-identity test red without it, green with it; `test_sk1 [grade]` green.

## Rulings
1. prod-write trigger: not a real production-write trigger. `tick.mjs` ROUTE_CLASS maps any `schema/` path to prod-write by name; verdict.py is a Pydantic model file and the diff adds no Mongo client, migration or promotion code. It still fired as a formal dual (tick.mjs:402 allows no waiver for prod-write), so the dual stands and B judges independently; I did not drop it.
2. Stored verdicts: nothing written to the store changes shape. `Verdict` is untouched by the diff (its fields printed by the probe are the same set as before); `Judgment` is never persisted (src grep: only `ai_judge.py:164` dumps it, in memory). Old and partial Judgment inputs still construct: probe `Judgment(result="PASS")` -> `criteria_total=0, failures=[], scoreboard=''`, and `Judgment.model_validate_json('{"result":"PASS","defect_observed":false}')` parses. Only the schema document sent to a model gains four `required` entries.
3. Siblings and candidate tests (.13-8): the manifest lists only ai_judge.py:161 and UXJudgment as siblings. The other call sites of `Judgment.model_json_schema()` (anthropic.py:68, isolated.py:81, gemini_schema.py:203) and 10 reference-hit tests were not in the manifest. I ran all of them (786 passed), so the risk the rule guards against is closed on evidence; the missing lines are a process row (P1 below), not a criterion FAIL.
4. Limit of the fix (maker's flag 2): enforcement is by the schema instruction, and by Ollama format decoding only where the strategy sends the schema as a constraint; a reply that omits the fields still parses with defaults and gets INCONCLUSIVE from G3 (grade.py:80). That is the design the maker states; no test pins it end to end (P2).

FAILURES: none
CAPABILITY-COVERAGE: 2/2 rows reproduced (S1, P1)
LIVE-BROWSER: not-applicable (src/autotester/schema/verdict.py, src/autotester/skills/grade/SKILL.md, two test files)
ISSUES-WRITTEN: none (dual check: findings are PROPOSED-ISSUE lines)

PROPOSED-ISSUE: {"type":"process","severity":"low","title":"grader-structured-judges: manifest has no Sibling lines for providers/anthropic.py:68, isolated.py:81, gemini_schema.py:203 and its test set omitted 10 reference-hit files (test_agent_fallback, test_agent_layer, test_agent_lead_loop, test_analyze_cache, test_analyze_video, test_crawl_guidance_kg, test_ingest_persist, test_issues, test_reconcile, test_user_persona_report)","fix":"checker ran them all green; add the lines at the next manifest"}
PROPOSED-ISSUE: {"type":"coverage","severity":"low","title":"No test sends a judge reply with failures/scoreboard omitted through grade() and pins the INCONCLUSIVE outcome (the four fields are schema-required only)","fix":"candidate for a later unit, not part of this one"}
PROPOSED-ISSUE: {"type":"process","severity":"low","title":"route rule `schema`->prod-write fires on any file under schema/ by name, forcing a dual check on pure Pydantic edits","fix":"Mode B or human: add a content test (a Mongo write seam) or an adapter route exception for src/autotester/schema/; no waiver is allowed for prod-write today"}
PROPOSED-ISSUE: {"type":"wording","severity":"low","title":"`Judgment.judge_required` docstring (verdict.py:100-102) still names only defect_observed; the four score fields are schema-required via `score_fields` but not described there","fix":"one sentence in the docstring"}
CONTRACT FOLD PROPOSAL (checker only; qa/contracts not edited here): add to qa/contracts/grade.md as G3b: "The schema a model judge is given (`Judgment.model_json_schema()`, as sent by every provider) lists `criteria_met`, `criteria_total`, `failures`, `scoreboard` under `required` with no null alternative and no default; `skills/grade/SKILL.md` tells the judge to fill the counts and cite each failure by exact `criterion_id`, `reason`, `evidence_refs`; `Judgment(...)` stays tolerant to construct and a partial PASS reply is parsed in one call, not repaired. Falsifier: tests/test_judge_defect_required.py (3 schema tests) and test_sk3 [grade]; mutation: master's model_json_schema -> 3 red, master's SKILL.md -> 1 red."
EXECUTOR: claude-sonnet-subagent (checker: claude-sonnet-subagent)
EXPLANATION: Both criteria are evidenced by my own runs and falsified in copies, the 42-file scoped set (786 passed) plus ruff, doctor and a 12324-test collection check are green, and the prod-write trigger is a path-name false positive that does not change what the diff does. Stored verdicts keep their shape and no Judgment is persisted. This is coordinator A only; the unit closes when B also passes.
Metrics: start=2026-11-25T14:55:31 end=2026-11-25T15:32:00 wall_min=18 agent_min=unavailable blocked_min=19 suite_runs=0 repeat_runs=0 mutations=2 cycle=0 resumes=0 tokens=unavailable policy=2026-11-22.19 check_s=1080 mutants=0 defects_unit=0 defects_6c=0
slow: scoped run 3.3 min plus full collection 1.7 min (tier L, lock-bound)
