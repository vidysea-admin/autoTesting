# Verdict - judge-batch-ollama (AT-1423, AT-1413)

**Verdict: PASS**
**Cycle checked:** 0
**Checked:** branch `fix/judge-batch-ollama`, code `b51425fb`, manifest `a2b2ff8b` (base `a42eaf0e`). Fresh context, read-only toward src/tests. Earlier BLOCKED-PROCESS verdicts (lock busy, no code finding) kept as `judge-batch-ollama.r0-1.md` and `.r0-2.md`.
**Policy-Version:** proportional-verification/2026-11-22.19
**Tier used: M** (raised from the maker's S: "M: ... shared module"; `stages/grade.py` is imported by ai_judge, orchestrate_downstream, agents/tools, run_case_pipeline and its behaviour changes raise -> return). No L trigger.

## Per criterion
| Criterion | Result | Evidence |
|---|---|---|
| E2.4(b) `grade()` returns INCONCLUSIVE with the scrubbed reason on a judge `ProviderError` | PASS | `grade.py:229-235` try/except around `judge_images` only; non-provider errors still raise (`test_a_non_provider_failure_still_raises`). Falsified (below). Note scrubbed by `judge_failure_note` (`Redactor.scrub` then `SecretStore.scrub_optional`); scrub test red when the fix is removed. |
| G4 every path returns a persisted Verdict; the batch and the `grade_case` tool keep going | PASS | Batch test (2 verdicts, `grading_error is None`) and tool test (`ok`, summary `INCONCLUSIVE: ...`) green; red with the fix removed. Callers read: `orchestrate_downstream.py:160-168` now only reaches `grading_error` for non-provider bugs; `agents/tools.py:160-166` runs `_withhold_if_credential` and `save_verdict` on the verdict; `ai_judge.py:171,227` gets INCONCLUSIVE instead of an exception; INCONCLUSIVE consumers (`report_delivery`, `run_artifacts:87`, `run_service:147`, `real_acceptance:113`) already handle it. |
| AT-1413 (no code change claimed) | VERIFIED | `6d630ed5` is an ancestor of HEAD; `langchain_fallback.py:76` uses `ollama_cloud.base_url()` (cloud URL when `OLLAMA_API_KEY` set, `ollama_cloud.py:24-29`); Ollama before Gemini; `qa/verdicts/e2e-fixes-e2.md` PASS; `tests/test_langchain_ollama_tier.py` green in my run. |

## Rulings on the builder's judgement calls
- (a) Any `ProviderError` (incl. `AttemptBudgetExhausted`, `ProviderDeadline`, both subclasses) -> per-case INCONCLUSIVE: ACCEPTED. Matches the literal E2.4(b) text and C12 (fail closed); later cases fail fast on an exhausted budget, no extra spend; only `explore_guidance.py:292` treats exhaustion specially and it does not call `grade()`.
- (b) `grader_provider="rule"`: ACCEPTED. Keeps the AT-573 pin (`test_run_case_pipeline_resilient.py:47`) and truthfully says no model verdict.
- Security read: the note cannot carry a known secret value on the callers' shapes (orchestrate passes `secrets`, tools passes both). Residual, not blocking: PII (not secret values) is not masked in the note, and a caller passing neither redactor nor secrets gets raw provider text, same as the pre-existing catch-all at `run_case_pipeline.py:271`.

## Commands (all under `suite_lock.py run`, no `-q`, one pytest at a time, no full suite)
1. `uv run pytest <manifest 18-file set> tests/test_langchain_ollama_tier.py` on `b51425fb` -> **362 passed, 10 warnings in 48.46s** (351 maker number reproduced + 11 ollama-tier).
2. `uv run ruff check src tests/test_grade_judge_failure.py` -> All checks passed.
3. `uv run autotester doctor` -> 4 violations, none from this code: `stale-generated` + `stale-committed` `docs/SNAPSHOT.md` (pre-existing); 2x `decision-citation-dangling` for D-155 in the manifest (D-155 is on master, absent on this branch; resolves on merge).
4. Falsification (floor 1 per criterion; one edit removes the fix for both E2.4b and G4), in a `git archive` copy `scratchpad/fals-judge` (never in the repo), driver `scratchpad/fals-run.py`:
   - edit `grade.py:231` `except ProviderError as exc:` -> `except KeyboardInterrupt as exc:` -> `pytest tests/test_grade_judge_failure.py`: **4 failed, 2 passed** (red: `..._grades_inconclusive_not_raises`, `..._scrubbed_of_known_secret_values`, `..._does_not_stop_the_grading_batch`, `..._grade_case_agent_tool_reports_an_inconclusive_verdict`; the 2 controls stay green).
   - restored, `filecmp` byte-identical to the worktree `grade.py` -> **6 passed**. Matches the maker's red@base (4 failed, 2 passed).

## PROPOSED lines (not written to qa/issues.jsonl)
- PROPOSED-CLOSE: AT-1413 - fixed by `6d630ed5` (e2e-fixes E2, `qa/verdicts/e2e-fixes-e2.md` PASS), `langchain_fallback.py:76` + `ollama_cloud.py:24-29`; pinned by `tests/test_langchain_ollama_tier.py`, green in this check (362 passed). Maker may close the row.
- PROPOSED-ISSUE (low, contract): `qa/contracts/e2e-fixes.md:907` records E2.4(b) as satisfied by `run_and_grade_case_resilient` because "`grade()` itself propagates by design". After this unit `grade()` itself returns INCONCLUSIVE; fold the note, and add the criterion the manifest says is missing ("one unanswered case does not stop the batch / the grade_case tool").
- PROPOSED-ISSUE (low): the INCONCLUSIVE verdict names no judge id (`grader_provider="rule"`); the failing tier is only in the note text.
- PROPOSED-ISSUE (process, low): `grade.py` and `run_case_pipeline.py` are exactly 300 lines; the next change to either must split.
- PROPOSED-ISSUE (process, low): the crawl-depth builder's back-to-back lock runs starved this check for about 40 min (blocked_min=40, two 900 s lock timeouts).

slow: lock wait 40 min (blocked, not budget); active check time well under 5 min.
Metrics: start=2026-11-25T13:51:00 end=2026-11-25T14:38:00 wall_min=7 agent_min=unavailable blocked_min=40 suite_runs=0 repeat_runs=0 mutations=1 cycle=0 resumes=0 tokens=unavailable policy=2026-11-22.19 check_s=420 mutants=0 defects_unit=0 defects_6c=0
