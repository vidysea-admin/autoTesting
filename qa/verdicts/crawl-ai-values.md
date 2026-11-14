# Verdict crawl-ai-values - cycle 1 (repair) - PASS
Cycle checked: 1
Policy-Version: proportional-verification/2026-10-19.17
Single checker (lead-assigned; see Security read). Bound to the wave/crawl-6c-fix worktree. Head 937764390b28 (code f0296db9, repair base 7a6f618d, verified ancestor). Failed-criteria list received: AT-1454 reds 1-3 only. The cycle-0 dual verdicts are in git history (cycle 0, not touched here).

## Check plan
Repair scope only: the 3 reds, the repair diff read in full (4c), whole-unit scope scan, one falsification per repaired criterion (x21a, x21c), protected-test ruling, one security probe. No full suite, no earlier reasoning read.

## Evidence (all own runs)
- (a) `pytest tests/test_coverage_wiring.py tests/test_multi_role_schema.py tests/test_explore_consent.py` -> 85 passed (both coverage_wiring reds and test_pre_g11_fixture_is_byte_identical_after_round_trip green). Also test_explore_typing_consent + test_crawl_real_cli + test_project_schema_team -> 32 passed.
- 4c: diff 7a6f618d..HEAD = project.py (1 line), explore_consent.py (2 lines), 4 test files, plus qa bookkeeping. All declared in the manifest's Fix cycle 1; nothing deleted or renamed; pinned fixture and tests/golden untouched.
- (c) Both Pathlynks project files read `crawl_typing: true`; the new parametrized test loads true, writes `"crawl_typing": true`, reloads true (green). Probe: absent/null -> None -> synthetic_typing False; false -> False; true -> True; 'maybe', 2, [1] rejected.
- (d) Same mechanism as platforms/platform_links/role_accounts: `X | None = None` plus `store/filestore.py:202` `model_dump_json(exclude_none=True)`. project.py stays 297 lines. No second concept.
- (e) Falsification x21a (copy under chk-w9/cp, git-archive of HEAD plus scripts, overlay confirmed by autotester.__file__): green before (65 passed); field reverted to `bool = False` -> 1 failed (test_pre_g11_fixture_is_byte_identical_after_round_trip), 64 passed. x21c: the 7a6f618d version of test_coverage_wiring.py against the fixed src -> TypeError `fake_run_crawl() got an unexpected keyword argument 'policy'` (red). 2 falsifications, 0 further mutants.

## Protected-test ruling
- tests/test_coverage_wiring.py: the fake's keyword list now mirrors stages/explore.py run_crawl; no assertion touched. Not a weakening. Accepted.
- tests/test_explore_consent.py::test_crawl_typing_defaults_false_and_a_file_without_it_loads: `is False` -> `not ...` (two sites). This IS a weakening on a contract-judged test (X21(a)), so protected and L. Justified: the default becomes None, which must read as off and must not be serialized (MP3 byte identity cannot coexist with a serialized `False` default; falsification (e) proves it). What the assertion existed for is still pinned: a legacy file without the key loads, `crawl_policy` is off for the default project (tests/test_explore_typing_consent.py:80), and flipping the default to True fails it. `is None` would have been tighter; accepted as is.
- New parametrized round-trip test: added, not weakened. Byte-identity test: untouched.

## Security read
The diff touches the security file explore_consent.py: `crawl_policy` lines 152-153, `synthetic_typing=bool(project.crawl_typing)`, the input of the typing gate whose rule sits at :171 (unchanged). `bool(None)` is False and `bool(True/False)` is unchanged: no behaviour change (probe above), fail-closed on unset. Product lines changed in the security file: 2 (<= 20); the area already passed a dual check at cycle 0. Rule .10-7 allows one checker, and I cite no behaviour change that would raise it back to dual. If the dispatch's "touches no security line" is read strictly, this is the disclosure: explore_consent.py:152-153. No FAIL, because there is no wrong behaviour to cite.

## Findings (non-blocking)
PROPOSED-ISSUE P1 (low, contract wording): qa/contracts/explore.md X21(a) says `Project.crawl_typing: bool = False`, "the default is False"; code is now `bool | None = None`, unset reads as off. Behaviour matches the criterion's intent. Contract is out of bounds this run: amend X21(a) at the next Mode B sweep as a routine amendment (record `bool | None = None`, unset = off, never serialized, MP3 byte identity).
PROPOSED-ISSUE P2 (low, process): the manifest still says `Dual check: required`. For a single checker it needs `Dual check: no` and `dual-waiver: small-security 2 lines; prior-dual qa/verdicts/crawl-ai-values.md and .b.md` per .10-7. The maker adds it at close-out.
PROPOSED-ISSUE P3 (low, process): the x21c Tests line cites "the existing entry-point tests" without node ids, and the fix round has no Sibling lines (the other run_crawl fakes are enumerated in prose only).
HOLD line: NOT removed. The checker skill says a Mode A checker never edits `HOLD:` lines (only Mode B consolidation on the root tree removes them after reading the PASS). `HOLD: crawl-ai-values - AT-1454` stays in qa/QUEUE.md for that step.
Ledger and goal: no ledger flip (AT-1454 stays open until the maker closes out), goal task untouched.

VERDICT: PASS
SCOREBOARD: 3/3 repaired reds green, x21a and x21c re-evidenced, 0 criteria failed
TIER: L (protected test change: assertion weakening in test_explore_consent.py; security-file touch explore_consent.py:152)
CAPABILITY-COVERAGE: 2/2 repaired rows reproduced
LIVE-BROWSER: not-applicable (changed paths src/autotester/schema/project.py, src/autotester/stages/explore_consent.py)
ISSUES-WRITTEN: none (P1-P3 proposed)
EXECUTOR: claude-sonnet-subagent (checker: claude-sonnet-subagent)
EXPLANATION: The repair is two source lines and the same None-default-plus-exclude_none mechanism the G11 fields use; all three reds pass and the falsification reproduces the byte-identity red. The only softened assertion is justified above; the contract wording gap is a low row.
Metrics: start=2026-11-14T02:34:00Z end=2026-11-14T02:42:00Z wall_min=8 agent_min=unavailable blocked_min=0 suite_runs=0 repeat_runs=0 mutations=2 cycle=1 resumes=0 tokens=unavailable builder_min=unavailable check_min=8 maker_tokens=unavailable checker_tokens=unavailable policy=proportional-verification/2026-10-19.17 check_s=480 mutants=0 defects_unit=0 defects_6c=0
