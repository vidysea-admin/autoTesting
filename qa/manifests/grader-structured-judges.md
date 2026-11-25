# Manifest — grader-structured-judges
**Contract:** qa/contracts/e2e-fixes.md (E2.4(a), the judge's schema marks fields required and non-null; this unit applies the same mechanism to four more fields); qa/contracts/grade.md (G3, `criteria_total` must equal the rubric count, PASS needs empty `failures`, FAIL a non-empty cited one); qa/contracts/skills.md (SK3, a documented and reviewed diff of the grade prompt). `Contract: none covers this yet` for the behaviour itself: "the schema a model judge is given requires `criteria_met`, `criteria_total`, `failures` and `scoreboard`, and `skills/grade/SKILL.md` tells it to fill counts and cite each failure". The checker folds a criterion.
**Goal task:** none
**Dual check:** required
**Date:** 2026-11-25
**Fix cycle:** 0
**Persona walk:** skip (backend-only: no screen touched)
**Issues addressed:** none match in qa/issues.jsonl (searched `criteria_met`, `criteria_total`, `structured judge`, grade-feature rows; AT-1414/E2.4 is the neighbouring fixed work, not this defect). Defect source: .work/visible-validation-20261124/VALIDATION.md (local qwen3:8b judge omitted the counts and failure details; the parser filled defaults, then G3 rejected the contradictory counts, so four cases graded INCONCLUSIVE and the login regression went unreported).
**Executor:** claude-sonnet-subagent
**Executor rationale:** a cherry-pick of one already-reviewed commit (9127955b, now 7fd04faf) plus manifest and evidence; no new code written.

## What changed
Cherry-pick of 9127955b onto master 6f7f52f6 as 7fd04faf, no conflicts, no edits (4 files, +21 -3):
- src/autotester/schema/verdict.py:104-117 — `Judgment.model_json_schema`: the loop now also strips the null alternative and default from `criteria_met`, `criteria_total`, `failures`, `scoreboard` and lists them under `required`. Constructing a `Judgment` stays tolerant (field defaults untouched), so mocks, stored judgments and `ai_judge.py:161` are unaffected; only the schema a model is given changes.
- src/autotester/skills/grade/SKILL.md:60-61 — one appended paragraph: fill the counts; FAIL lists at least one failure with exact `criterion_id`, reason, `evidence_refs`; PASS returns an empty `failures`.
- tests/test_judge_defect_required.py — `_assert_required_boolean` also asserts the four fields are `required` with no `default`; new `test_partial_compatible_pass_does_not_trigger_a_litellm_repair` (reply `{result, criteria_met, criteria_total, defect_observed}` still parses in one call).
- tests/test_prompt_skills.py:119-124 — the SK3 byte-identity expectation for `grade` appends the new paragraph (the documented SK3 diff).

## Root cause
A text-only local judge answered only the fields the schema marked required (`result`, `defect_observed`); `Judgment` defaulted the rest to 0 / [] / "". `grade._inconsistency` (G3) then saw `criteria_total != rubric count` and downgraded to INCONCLUSIVE, so the real failure was never reported. The model was never asked for the counts or citations.

## Verification scope
Policy-Version: proportional-verification/2026-11-22.19
Tier: L (route output below), dual check required per the route. Maker's note: the `prod-write` hit looks like a path-rule false positive (verdict.py is a Pydantic schema; no Mongo or other write); I did not judge it away. The human or the checker may waive it with the policy's own mechanism; the tier-L floor forces the checker's full-suite run either way.
dual-trigger: prod-write src/autotester/schema/verdict.py:106
Round: 4 files, 2 criteria (S1, P1), est 5 min — one schema loop, one prompt paragraph, two test edits
Base / checked state: 6f7f52f6 / HEAD 7fd04faf (clean tree; manifest commit follows)
Route: `node tick.mjs --route 6f7f52f6..HEAD --root .` -> `{"floor":"L","dual":true,"rules_fired":[{"id":"prod-write","path":"src/autotester/schema/verdict.py", ...}]}`
Gate answers: none + scope reason (the commit had a 24 Nov senior review and a local dual PASS at 9127955b on the release branch; both were on a different base, so neither substitutes for a checker verdict here)
Affected tests / full-suite trigger: behaviour-scoped set below (25 files that import `Judgment`, build the grade prompt, or drive the judge schema through litellm); the builder runs no full suite. Tier L means the checker's run covers the rest.
Tests[S1]: tests/test_judge_defect_required.py::test_a_the_json_mode_schema_requires_a_non_null_boolean, tests/test_judge_defect_required.py::test_a_the_schema_and_tool_strategies_send_the_same_tightened_schema, tests/test_judge_defect_required.py::test_a_the_ollama_judge_call_carries_the_required_schema, tests/test_judge_defect_required.py::test_partial_compatible_pass_does_not_trigger_a_litellm_repair — the first three assert the four score fields are `required` with no `default` in every schema a judge receives; the fourth is the control that a partial reply is still parsed with one call
Tests[P1]: tests/test_prompt_skills.py::test_sk3_rendered_prompt_is_byte_identical_to_the_pre_migration_file[grade], tests/test_prompt_skills.py::test_sk1_each_skill_is_a_valid_agent_skills_folder[grade] — the rendered grade prompt equals the old text plus the documented paragraph, and the SKILL.md stays a valid folder
Sibling: src/autotester/stages/ai_judge.py:161 — not affected, builds a `Judgment` directly with all fields; src/autotester/schema/ux_report.py `UXJudgment` — not affected, separate model with its own schema
Pre-check[S1]: 7fd04faf uv run pytest tests/test_judge_defect_required.py (11 tests; also inside the 25-file set in How to verify) -> 571 passed in the set t=166s
Pre-check[P1]: 7fd04faf uv run pytest tests/test_prompt_skills.py (16 tests; also inside the 25-file set in How to verify) -> 571 passed in the set t=166s
Falsify[S1]: tests/test_judge_defect_required.py (3 tests) red@6f7f52f6-verdict.py green@7fd04faf
Falsify[P1]: tests/test_prompt_skills.py::test_sk3_rendered_prompt_is_byte_identical_to_the_pre_migration_file[grade] red@6f7f52f6-SKILL.md green@7fd04faf
Metrics: start=2026-11-25T14:30:00 end=2026-11-25T15:00:00 wall_min=30 agent_min=unavailable blocked_min=1 suite_runs=0 repeat_runs=0 mutations=2 cycle=0 resumes=0 tokens=unavailable policy=2026-11-22.19

## How to verify (commands + expected)
- `uv run pytest tests/test_judge_defect_required.py tests/test_prompt_skills.py tests/test_litellm_provider.py tests/test_litellm_guard.py tests/test_grade.py tests/test_grade_assertion_rule.py tests/test_grade_defect_field.py tests/test_grade_e2e_notes.py tests/test_grade_evidence.py tests/test_grade_injection.py tests/test_grade_judge_failure.py tests/test_grade_negative_path.py tests/test_grade_note_guard.py tests/test_grade_pii.py tests/test_grade_visual.py tests/test_image_privacy.py tests/test_ai_capture.py tests/test_ai_persist.py tests/test_agent_tools.py tests/test_orchestrate_downstream.py tests/test_run_case_pipeline.py tests/test_run_case_pipeline_resilient.py tests/test_regression_trigger.py tests/test_video_evidence.py tests/test_ux_advisory_wiring.py tests/test_user_persona.py` -> 571 passed
- `uv run ruff check src tests scripts` -> All checks passed
- `uv run autotester doctor` -> `doctor: clean`

## Actual outputs (from maker's own run)
- One bundled `suite_lock.py run` (acquired after 30 s), worktree C:/Users/Lenovo/AppData/Local/Temp/claude/7726e3965b40a159/49d53413-507c-4ce4-a104-6d4d79c36a96/scratchpad/wt-grader-fix at 7fd04faf: `571 passed, 18 warnings in 166.22s`; ruff `All checks passed!`; doctor `doctor: clean`.
- Falsification in a second detached worktree (`wt-grader-falsify`, same commit, outside the repo and outside the unit's worktree), same run:
  - unmutated baseline: `27 passed` (test_judge_defect_required.py 11 + test_prompt_skills.py 16)
  - S1 mutation: `git show 6f7f52f6:src/autotester/schema/verdict.py` over verdict.py -> `3 failed, 8 passed`; failing: test_a_the_json_mode_schema_requires_a_non_null_boolean, test_a_the_schema_and_tool_strategies_send_the_same_tightened_schema, test_a_the_ollama_judge_call_carries_the_required_schema (AssertionError at test_judge_defect_required.py:60, the new `required` assertion). Restored with `git checkout --`, tree clean.
  - P1 mutation: master's SKILL.md over the grade SKILL.md -> `1 failed, 15 passed`; failing: test_sk3_rendered_prompt_is_byte_identical_to_the_pre_migration_file[grade] (diff shows the missing "Fill in criteria_met ..." paragraph). Restored, tree clean.
  - after restore: `27 passed`.

## Capability coverage (each new claim -> its isolating falsification)
| Criterion | capability | the check that covers it | the falsifying edit | observed |
|---|---|---|---|---|
| S1 | the schema given to a model judge requires `criteria_met`, `criteria_total`, `failures`, `scoreboard` (no null, no default) | tests/test_judge_defect_required.py (3 schema tests) | restore master's `model_json_schema` (drop `score_fields` from the loop) in a separate copy | red 3 failed / green 11 passed |
| P1 | the grade prompt tells the judge to fill counts and cite each failure | tests/test_prompt_skills.py::test_sk3_...[grade] | restore master's grade SKILL.md in a separate copy | red 1 failed / green 16 passed |

## Live browser evidence
Not UI-touching — no surface changed (schema/verdict.py, skills/grade/SKILL.md, two test files). Prior live evidence on the old base (local qwen3:8b four INCONCLUSIVE, configured grader PASS/PASS/FAIL/PASS with a cited unmet DOM assertion) is in .work/visible-validation-20261124/VALIDATION.md; it does not stand in for a check on this base.

## Things the checker should look at
1. Route says tier L plus dual, `prod-write` on verdict.py. It looks like a false positive of the path rule; waive or confirm as the policy allows.
2. No test sends a reply with `failures`/`scoreboard` omitted through a judge and shows it rejected: the parser stays tolerant by design (`Judgment` defaults kept), so enforcement of the four new fields is by schema instruction only, plus G3's downstream downgrade. `test_partial_compatible_pass...` pins that a partial PASS reply is NOT repaired. If the checker wants these fields enforced on the reply (like `defect_observed`), that is a larger change than this commit.
3. The `judge_required` docstring in `schema/verdict.py` (just under the field list) still says only `defect_observed` is model-required; the four new fields are schema-required but not in `judge_required`.
4. The senior review of 24 Nov was on the release branch base 33a27f8a; this cherry-pick onto master had no conflicts, the diff is identical (21 insertions, 3 deletions).
5. Scoreboard: `scoreboard` is now schema-required but G3/grade.py does not validate it; an empty string still passes parsing.

## Status: checked-PASS
**Close-out:** dual check PASS cycle 0 (tier L) on code 7fd04faf: coordinator A qa/verdicts/grader-structured-judges.md (42-file scoped set, 786 passed, 1 skipped; S1 and P1 falsified red then restored) and coordinator B qa/verdicts/grader-structured-judges.b.md (47-file scoped set, 869 passed, 1 skipped; S1 and P1 falsified red then restored). Earlier BLOCKED-PROCESS verdicts kept as .r0-1, .b.r0-1, .b.r0-2 (suite-lock waits, no cycle burned). shard_suite --affected returned integration_required, so the 6c pre-push check runs the full suite (.13-2 d). 2026-11-25.
