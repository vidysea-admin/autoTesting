# Manifest — judge-batch-ollama
**Contract:** qa/contracts/e2e-fixes.md (E2.4(b), `grade()` returns INCONCLUSIVE on a judge `ProviderError`); qa/contracts/grade.md (G4 every path returns a Verdict). Authorizing decision: D-155 (Lane 4 item 3). No contract criterion covers "one unanswered case must not stop the batch / the grade_case tool"; the checker folds one (`Contract: none covers this yet` for AT-1423 beyond E2.4(b)).
**Goal task:** none
**Date:** 2026-11-25
**Fix cycle:** 0
**Persona walk:** skip (backend-only: no screen touched)
**Issues addressed:** AT-1423 (fixed); AT-1413 (already fixed in master by 6d630ed5, e2e-fixes E2, verdict PASS; the issue row is stale and needs the checker to close it)
**Executor:** claude-sonnet-subagent
**Executor rationale:** two-file in-place fix plus one test file; no external model worthy.

## What changed
- src/autotester/stages/grade.py:205-235 — `grade()`: the `judge_images(...)` call is wrapped in `try/except ProviderError`, returning an INCONCLUSIVE `Verdict` (`grader_provider="rule"`, scoreboard `NOT_JUDGED`, note = scrubbed `Type: message`). New constant `NOT_JUDGED` (`:32`), docstring tightened to stay at 300 lines.
- src/autotester/stages/grade_images.py:`judge_failure_note` — scrubs the provider-supplied error text through the redactor and the SecretStore before it reaches a verdict file.
- src/autotester/stages/run_case_pipeline.py:21,273 — the existing catch-all verdict (AT-573) now uses the shared `NOT_JUDGED` instead of a duplicate literal (one concept, one place); behaviour byte-identical.
- tests/test_grade_judge_failure.py — 6 new tests (fakes only).
- Not changed (AT-1413): `providers/langchain_fallback.py` already has the Ollama tier on `OLLAMA_API_KEY`, ahead of Gemini (`:76`, commit 6d630ed5); `tests/test_langchain_ollama_tier.py` pins it and passes.

## Root causes
- AT-1423: `grade()` let a `ProviderError` from the judge (E2.4 makes an omitted `defect_observed` one) propagate. Only `run_case_pipeline.py:271` caught it; `orchestrate_downstream.py:160-168` recorded `batch.grading_error` and re-raised, and `agents/tools.py:160` called `grade()` bare, so one weak answer stopped every remaining case.
- AT-1413: no remaining defect in code. The legacy chain gated Ollama on `OLLAMA_BASE_URL` only; E2 (6d630ed5) made `OLLAMA_API_KEY` alone enough and put Ollama before Gemini. Row left open in `qa/issues.jsonl`.

## Verification scope
Policy-Version: proportional-verification/2026-11-22.19
Tier: S (route output below: no floor, no dual; 3 src files, ~35 changed src lines, no security/auth/prod-write path)
Round: 4 files, 2 criteria (E2.4(b), G4), est 5 min — one wrapper, one helper, one constant reuse, one new test file
Base / checked state: a42eaf0e / HEAD b51425fb (clean tree)
Route: `node tick.mjs --route a42eaf0e..HEAD --root .` -> `{"floor":null,"dual":false,"rules_fired":[]}`
Gate answers: none + scope reason (no gate applies; D-155 authorizes the lane)
Affected tests / full-suite trigger: none beyond the set below; `grade.py` is imported widely, so shard_suite `--affected` selects hundreds of files (every browser-session test); the targeted set is the tests that call `grade()`, `run_and_grade_case*`, `make_grade_stage` or `grade_case`. The builder runs no full suite.
Tests[E2.4b]: tests/test_grade_judge_failure.py::test_a_judge_that_cannot_answer_grades_inconclusive_not_raises, ::test_the_failure_note_is_scrubbed_of_known_secret_values, ::test_a_non_provider_failure_still_raises — grade() returns the verdict with the reason, scrubbed, and real bugs still raise
Tests[G4]: tests/test_grade_judge_failure.py::test_one_unanswered_case_does_not_stop_the_grading_batch, ::test_the_grade_case_agent_tool_reports_an_inconclusive_verdict, tests/test_run_case_pipeline_resilient.py::test_run_and_grade_case_resilient_keeps_the_real_result_when_grading_raises — every path yields a persisted Verdict; the batch and the tool keep going
Sibling: src/autotester/stages/run_case_pipeline.py:273 — changed (shared constant only); src/autotester/stages/ai_judge.py:171,227 — not affected because they pass a judge that already returns computed judgments and now simply get INCONCLUSIVE instead of an exception on ProviderError
Pre-check[E2.4b]: b51425fb uv run pytest tests/test_grade_judge_failure.py tests/test_run_case_pipeline_resilient.py tests/test_orchestrate_downstream.py tests/test_agent_tools.py tests/test_run_case_pipeline.py tests/test_grade.py tests/test_grade_evidence.py tests/test_judge_defect_required.py (18-file set in How to verify) -> 351 passed t=35 blobs=tests/test_grade_judge_failure.py:a749425
Pre-check[G4]: b51425fb uv run pytest tests/test_grade_judge_failure.py tests/test_run_case_pipeline_resilient.py tests/test_orchestrate_downstream.py tests/test_agent_tools.py tests/test_run_case_pipeline.py tests/test_grade.py tests/test_grade_evidence.py tests/test_judge_defect_required.py (18-file set in How to verify) -> 351 passed t=35 blobs=tests/test_grade_judge_failure.py:a749425
Falsify[E2.4b]: tests/test_grade_judge_failure.py::test_a_judge_that_cannot_answer_grades_inconclusive_not_raises red@a42eaf0e green@b51425fb
Falsify[G4]: tests/test_grade_judge_failure.py::test_one_unanswered_case_does_not_stop_the_grading_batch red@a42eaf0e green@b51425fb
Metrics: start=2026-11-25T11:30:00 end=2026-11-25T13:50:00 wall_min=140 agent_min=unavailable blocked_min=110 suite_runs=0 repeat_runs=0 mutations=0 cycle=0 resumes=0 tokens=unavailable policy=2026-11-22.19

## How to verify (commands + expected)
- `uv run pytest tests/test_grade_judge_failure.py tests/test_orchestrate_downstream.py tests/test_orchestrate_downstream_privacy.py tests/test_agent_tools.py tests/test_run_case_pipeline.py tests/test_run_case_pipeline_resilient.py tests/test_grade.py tests/test_grade_evidence.py tests/test_grade_visual.py tests/test_grade_defect_field.py tests/test_judge_defect_required.py tests/test_at1384_mask_limit_wiring.py tests/test_ai_capture.py tests/test_ai_persist.py tests/test_oracle_tenant.py tests/test_orchestrate.py tests/test_orchestrate_runners.py tests/test_run_budget_judge_time.py` -> 351 passed
- `uv run ruff check src tests/test_grade_judge_failure.py` -> All checks passed
- `uv run autotester doctor` -> only the two pre-existing `docs/SNAPSHOT.md` stale-generated/stale-committed rows (not touched by this unit; `grade.py` and `run_case_pipeline.py` are exactly 300 lines, no size violation)

## Actual outputs (from maker's own run)
- Green on b51425fb (18 files, via `suite_lock.py run`, one run): `351 passed, 10 warnings in 35.45s`.
- Red on the base (separate detached worktree at a42eaf0e with only the new test file copied in): `4 failed, 2 passed` — failing: `test_a_judge_that_cannot_answer_grades_inconclusive_not_raises` (ProviderError propagates), `test_the_failure_note_is_scrubbed_of_known_secret_values`, `test_one_unanswered_case_does_not_stop_the_grading_batch` (ProviderError at the first case), `test_the_grade_case_agent_tool_reports_an_inconclusive_verdict` (`ToolOutcome ok=False refusal=STAGE_ERROR summary='ProviderError: judge answer omitted defect_observed after one repair'`). The two passing there are the controls (non-provider error still raises; a normal judgment still grades).
- One existing pin met a deliberate shift and stayed green by design: `test_run_and_grade_case_resilient_keeps_the_real_result_when_grading_raises` asserts `grader_provider == "rule"` and the "grader failed after execution completed" scoreboard; the first cut used the judge id and turned it red, so the new verdict uses the same label via `NOT_JUDGED`. No existing test was edited.

## Capability coverage (each new claim -> its isolating falsification)
| Criterion | capability | the check that covers it | the falsifying edit | observed |
|---|---|---|---|---|
| E2.4b | a judge `ProviderError` becomes this case's INCONCLUSIVE verdict with the scrubbed reason | tests/test_grade_judge_failure.py::test_a_judge_that_cannot_answer_grades_inconclusive_not_raises | drop the `try/except ProviderError` in `grade()` (`grade.py:229-235`); this is the base tree | red@a42eaf0e: `autotester.providers.base.ProviderError: judge answer omitted defect_observed after one repair` raised from the test line; green@b51425fb in the 351-pass run |
| G4 | the checkpointed GRADE stage persists a verdict for every case, none aborts | tests/test_grade_judge_failure.py::test_one_unanswered_case_does_not_stop_the_grading_batch | same edit | red@a42eaf0e: ProviderError raised out of `ctx.runners[StageName.GRADE]`; green@b51425fb: 2 verdicts, `grading_error is None` |
| G4 | the `grade_case` agent tool reports the verdict instead of a STAGE_ERROR | ::test_the_grade_case_agent_tool_reports_an_inconclusive_verdict | same edit | red@a42eaf0e: `ok=False refusal=STAGE_ERROR`; green@b51425fb |

## Live browser evidence
Not UI-touching — no surface changed (src/autotester/stages/grade.py, grade_images.py, run_case_pipeline.py, tests/test_grade_judge_failure.py).

## Things the checker should look at
1. Scope of the catch: any `ProviderError` (including `AttemptBudgetExhausted`, `ProviderDeadline`) now ends in INCONCLUSIVE per case instead of aborting the stage; the later cases will each try and likely fail the same way. The resilient UI path already behaved so (AT-573). If a budget exhaustion should still stop the batch, narrow the `except` at `grade.py:229`.
2. `grader_provider` is `"rule"` (not the judge's id) to keep the AT-573 pin; the judge id is not in the verdict. Say if the verdict should name it (that would change `test_run_case_pipeline_resilient.py:47`).
3. `_recover_grading` (`orchestrate_downstream.py:127`) is untouched; a non-provider exception still records `grading_error` and aborts, pinned by `test_downstream_failed_grade_resumes_without_repeating_browser`.
4. AT-1413: no code change; issue row `qa/issues.jsonl` is stale, and the checker should close it against `qa/verdicts/e2e-fixes-e2.md`.

## Status: checked-PASS
**Close-out:** checker PASS cycle 0 (tier M) on code b51425fb: 362 passed, falsification red 4 / restored green 6, AT-1413 verified fixed by 6d630ed5; verdict qa/verdicts/judge-batch-ollama.md, commit 34fb6afe (2026-11-25).
