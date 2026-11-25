# Verdict (coordinator B, dual check) — grader-structured-judges

VERDICT: PASS
Retry: 2 (two earlier BLOCKED-PROCESS verdicts, lock held by other runs, kept as `.b.r0-1.md` and `.b.r0-2.md`)
TIER: L — floor recomputed with `tick.mjs --route 6f7f52f6..ccbb025c`: floor L, dual true, rule prod-write on src/autotester/schema/verdict.py. Not lowered, not raised.
Policy-Version: proportional-verification/2026-11-22.19 (as pinned by the manifest)
Head / base: ccbb025c (code at 7fd04faf, identical to the tree tested) / 6f7f52f6. Contract cycle 0, `Contract: none covers this yet` (fold proposal below).
Independence: nothing of coordinator A's was opened or counted.

## Check plan
Logic change on the schema a model judge is given, plus a prompt change: affected tests (reference hits and siblings per .13-8), falsification floor (1 per changed criterion), diff-scope read, security read of the changed lines. No UI, no persona walk (backend only), no live provider call.

## Diff read (step 4c, whole unit diff 6f7f52f6..ccbb025c, 5 files)
Scope matches the manifest: verdict.py (`model_json_schema` loop now also strips null/default and lists `criteria_met`, `criteria_total`, `failures`, `scoreboard` as required), grade/SKILL.md (one appended paragraph), two test files, the manifest. No file outside the declared scope.

## Criteria
- **S1 PASS** — the schema a model judge receives requires the four fields with no null and no default. Evidence: tests/test_judge_defect_required.py (11 tests) green inside the main run; the new assertion at its `_assert_required_boolean` covers the json-mode, tool-strategy and Ollama call paths. Falsification (own copy, `git archive` of 7fd04faf, `PYTHONPATH` verified to point at the copy): baseline 27 passed; master's verdict.py over the copy -> 3 failed / 8 passed (`test_a_the_json_mode_schema_requires_a_non_null_boolean`, `..._send_the_same_tightened_schema`, `..._ollama_judge_call_carries_the_required_schema`); restored -> 27 passed.
- **P1 PASS** — the grade prompt tells the judge to fill the counts and cite each failure. Evidence: tests/test_prompt_skills.py (16 tests) green; SKILL.md:60-61 read and equals the SK3 expectation at test_prompt_skills.py:119-124. Falsification: master's SKILL.md -> 1 failed / 15 passed (`test_sk3_rendered_prompt_is_byte_identical_to_the_pre_migration_file[grade]`); restored -> 27 passed.
- **Tolerant-parser control (maker's point 2) PASS** — extra check, not a floor: with `scoreboard` made required on `Judgment` in the copy, `test_partial_compatible_pass_does_not_trigger_a_litellm_repair` and `test_d_judgment_without_the_field_still_constructs_and_keeps_the_none_fallback` go red (2 failed / 9 passed), so those tests do pin that the parser stays tolerant and a partial PASS reply is parsed in one call and not repaired.

## Test evidence (one bundled suite-lock run, exit 0, lock released)
- Behaviour-scoped set of 47 test files (list in the run script) (the maker's 25, the .13-8 reference-hit tests, and the sibling `model_json_schema` callers: gemini_*, isolated_*, providers, provider_attempts, video_review_gates, vision_probe_schema, schema): 869 passed, 1 skipped, 22 warnings in 271 s. One skipped test was not investigated; there is no red.
- `uv run ruff check src tests scripts`: All checks passed. `uv run autotester doctor`: clean (two known-disputed notes, non-blocking).
- The maker's evidence was not reused; it was rerun on the same code.
- `full-suite trigger:` `shard_suite --affected` returned integration_required (dynamic rglob/exec in qa/evidence scripts, conftest). Under .13-2(d) the 6c pre-push step runs the full suite; this unit check runs none.

## Rulings asked for
- **prod-write dual trigger: formal, not substantive.** `tick.mjs:696` maps the path class `schema` to `prod-write`, so any file in `schema/` fires it. verdict.py has no DB or file write (checked for mongo/insert/pymongo: none); the diff changes only a classmethod that builds a JSON schema. `.10-7` forbids waiving a prod-write dual-trigger, so the dual check stands and this PASS is one of the two required.
- **Stored verdicts: unchanged, still readable.** What is stored is `Verdict` (verdict.py:140+, `ProjectStore.save_verdict`, grade.md G4), which the diff does not touch. `Judgment` is a transient model-reply type, built or parsed only in grade.py, grade_images.py and ai_judge.py:161 and never saved; its field defaults are untouched, so old judgments, mocks and `ai_judge.py` construct as before. Only the schema text sent to a judge model changes (Anthropic, Gemini, isolated and litellm all call `model_json_schema()`), and the Gemini and isolated schema tests pass on it. Nothing written to the store changes shape.
- **Security read of the changed lines:** no input, path, secret or write handling touched; the SKILL.md paragraph adds an instruction only. No defect.

## Fold proposal for qa/contracts/grade.md (not edited by me)
"G3b — The schema a model judge is given requires `criteria_met`, `criteria_total`, `failures` and `scoreboard` with no null alternative and no default, and `skills/grade/SKILL.md` instructs the judge to fill the counts, to cite each failure with `criterion_id`, `reason` and `evidence_refs`, and to return an empty `failures` for PASS. Constructing a `Judgment` stays tolerant of omitted fields. Evidence: the schema tests in tests/test_judge_defect_required.py, `test_partial_compatible_pass_does_not_trigger_a_litellm_repair`, and SK3[grade] in tests/test_prompt_skills.py."

## PROPOSED-ISSUE
- PROPOSED-ISSUE: process, S3 — `tick.mjs:696` maps path class `schema` to `prod-write`, so a Pydantic schema change costs a dual check that `.10-7` cannot waive. Narrow the class (for example require a write-capable import) or add an exclusion under `route.globs` in qa/adapter.json.
- PROPOSED-ISSUE: low — `Judgment.judge_required` (verdict.py:99) and the new `score_fields` tuple (verdict.py:109) are two lists of fields a model must answer, and the `judge_required` docstring still names only `defect_observed`. The four new fields are schema-instruction only: `litellm_schema.py:95` repairs and rejects only `judge_required`, and `grade._inconsistency` (G3) downgrades a wrong count afterwards. Merge the lists or document the split.
- PROPOSED-ISSUE: low — qa/contracts/grade.md has no criterion for this behaviour (fold proposal above).
- PROPOSED-ISSUE: low (process) — the suite lock is not fair-queued; two Retry cycles of this check were lost to back-to-back runs from one session (2 BLOCKED-PROCESS verdicts, 30 min blocked).

Metrics: start=2026-11-25T15:32:00 end=2026-11-25T16:04:00 wall_min=11 agent_min=unavailable blocked_min=30 suite_runs=0 repeat_runs=0 mutations=3 cycle=0 resumes=0 tokens=unavailable policy=2026-11-22.19 check_s=660 mutants=0 defects_unit=0 defects_6c=0
