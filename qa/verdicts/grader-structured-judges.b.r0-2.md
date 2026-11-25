# Verdict (coordinator B, dual check) — grader-structured-judges

VERDICT: BLOCKED-PROCESS
Retry: 1
TIER: L (floor recomputed with `tick.mjs --route 6f7f52f6..ccbb025c`: floor L, dual true, rule prod-write on src/autotester/schema/verdict.py; not lowered)
Policy-Version: proportional-verification/2026-11-22.19 (as pinned by the manifest)
Head / base: ccbb025c (code at 7fd04faf) / 6f7f52f6

## Cause (cited)
Retry 1 (15:16-15:31): the first holder (pid 41764, coordinator A's crawl-depth leg) released, but a new lock holder took the lock before my queued run: `{"repo": ".../5fd12ace-.../scratchpad/wt-crawl-depth", "started_iso": "2026-11-25T15:30:45", "cmd": "bash.exe .../scratchpad/bundle.sh", "mode": "integration"}`; `suite_lock.py` exit=3 after 900 s. The lock is not fair-queued, so a second same-session run can starve this check. Retry 0 text follows (same cause, earlier holder; its file is kept as qa/verdicts/grader-structured-judges.b.r0-1.md).

The machine-wide suite lock was busy for the full 15-minute cap. Holder, still alive when I checked (Get-Process 41764 python, started 14:41:46):
`{"pid": 41764, "repo": ".../5fd12ace-.../scratchpad/wt-crawl-depth", "started_iso": "2026-11-25T14:53:40", "mode": "integration", "cmd": "bash.exe .../scratchpad/cd-a/run1.sh"}`
`suite_lock.py run` printed `BLOCKED: suite lock busy after 900s`. A lock owned by a PID that is not ours is a valid BLOCKED-PROCESS cause; it burns no fix cycle; I did not touch the holder. No test was run, so no PASS is possible.

## Check plan (what remains; nothing below has been executed)
1. One bundled suite-lock run, prepared at `.../scratchpad/b-work/run.sh` (outside the repo): the maker's 25 files plus the .13-8 reference-hit tests (test_agent_fallback, test_agent_layer, test_agent_lead_loop, test_analyze_cache, test_analyze_video, test_crawl_guidance_kg, test_ingest_persist, test_issues, test_reconcile, test_user_persona_report) plus the siblings that call `model_json_schema` (test_gemini_*, test_isolated_*, test_providers, test_provider_attempts, test_video_review_gates, test_vision_probe_schema, test_schema); then ruff and doctor.
2. Falsification floor in own copy (`.../scratchpad/b-copy`, `git archive` of 7fd04faf, `PYTHONPATH` pointed at the copy so the editable install is not used): S1 = master's verdict.py over the copy, expect red on the 3 schema tests; P1 = master's grade SKILL.md, expect red on SK3[grade]; restore; green.
3. `shard_suite --affected` returned `integration_required` (uncertain dependencies: dynamic rglob/exec in qa/evidence scripts, conftest). Under .13-2(d) that means the pre-push 6c step runs the full suite; it is not a per-unit check.

## Rulings that need no test run (read of the diff and the code, in this check)
- **prod-write trigger: formal, not substantive.** `tick.mjs:696` maps the path class `schema` to `prod-write`; verdict.py fired by directory name. `src/autotester/schema/verdict.py` has no Mongo/DB/file write (grep for mongo/insert/pymongo: none); the diff changes only `Judgment.model_json_schema` (verdict.py:104-117). So the policy's "a production data write" trigger is not met in fact. Still, `.10-7` forbids waiving a `prod-write` dual-trigger (`dual-waiver-not-allowed`), and the instruction was not to drop the dual check alone, so the dual check stands and a human or the maker may record the false positive as a route-rule issue (PROPOSED-ISSUE below).
- **Stored verdicts: unchanged shape.** What is persisted is `Verdict` (schema/verdict.py:140+, `ProjectStore.save_verdict`, grade.md G4), whose fields and defaults the diff does not touch. `Judgment` is a transient model-reply type: `git grep Judgment -- src` shows it is only built or parsed in stages/grade.py, grade_images.py and ai_judge.py:161 and never saved. The field defaults on `Judgment` are untouched, so old judgments, mocks and `ai_judge.py` still construct. Only the JSON Schema text sent to a judge model changes (also to the Anthropic, Gemini, isolated and litellm paths that call `model_json_schema()`: anthropic.py:68, gemini_schema.py:203, isolated.py:81, litellm_schema.py:31/54). Nothing written to the store changes shape. Not yet run: the sibling-path tests above, so "Gemini accepts the tightened schema" is read, not evidenced.
- **Criterion fold proposal** (qa/contracts is never edited by me): add to grade.md, under G3 or a new G3b: "The schema a model judge is given requires `criteria_met`, `criteria_total`, `failures` and `scoreboard` with no null alternative and no default, and `skills/grade/SKILL.md` instructs the judge to fill the counts, to cite each failure with `criterion_id`/`reason`/`evidence_refs`, and to return an empty `failures` for PASS. Constructing a `Judgment` stays tolerant of omitted fields. Evidence: the 3 schema tests in tests/test_judge_defect_required.py, `test_partial_compatible_pass_does_not_trigger_a_litellm_repair`, and SK3[grade] in tests/test_prompt_skills.py."
- Read-only observations: the diff replaced the old `model_json_schema` docstring (which named `judge_required`) with a one-line docstring, and `judge_required` (verdict.py:99-102) still names only `defect_observed`, so the code now has two lists of "fields a model must answer"; the repair-and-reject path (`litellm_schema.py:95`) enforces only `judge_required`, so the four new fields are instruction-only, as the maker said.

## Per-criterion result
- S1 (schema requires the four fields): NOT EVIDENCED by me (BLOCKED-PROCESS). Maker's pre-check and falsification exist but were not re-run here.
- P1 (grade prompt asks for counts and cited failures): NOT EVIDENCED by me (diff read only; the appended paragraph at SKILL.md:60-61 matches the SK3 expectation in tests/test_prompt_skills.py:119-124).
- Test counts: none run by me. Falsification: none run by me.

## PROPOSED-ISSUE
- PROPOSED-ISSUE: process, S3 — `tick.mjs --route` path class `schema` -> `prod-write` (tick.mjs:696) fires the prod-write dual check on any file under a `schema/` directory; a Pydantic schema module is not a data write. Every schema change now costs a dual check that `.10-7` cannot waive. Narrow the class (e.g. require a write-capable import) or add a project `route.globs` exclusion in qa/adapter.json.
- PROPOSED-ISSUE: low — `Judgment.judge_required` (verdict.py:99) and the new `score_fields` tuple in `model_json_schema` (verdict.py:109) are two lists of fields a model must answer; the docstring still describes only `defect_observed`. Fold the four names into one list, or state in the docstring that the four are instruction-only.
- PROPOSED-ISSUE: low — contract gap: qa/contracts/grade.md has no criterion for the judge schema requiring the four score fields and the SKILL.md paragraph (fold proposal above).

## Next step for the maker
Re-dispatch coordinator B (`Retry: 2`, the last before HUMAN_GATE) only when the maker has no other suite-lock run queued or running, so the lock stays free (the prepared run takes about 8 minutes once acquired) when the holder (pid 41764, wt-crawl-depth integration run) has released the lock; the plan above is ready to run as one bundled suite-lock call. This is not a code FAIL and no fix cycle is used.

Metrics: start=2026-11-25T15:16:00 end=2026-11-25T15:32:00 wall_min=1 agent_min=unavailable blocked_min=15 suite_runs=0 repeat_runs=0 mutations=0 cycle=0 resumes=0 tokens=unavailable policy=2026-11-22.19 check_s=960 mutants=0 defects_unit=0 defects_6c=0
