# Verdict crawl-ai-values - coordinator A - PASS
Cycle checked: 0
Policy-Version: proportional-verification/2026-10-19.17
Tier L, dual check (A of 2, blind). Head 95c307dcc3af (code d96c737e, base 52f1d54e). Contract: explore.md X19-X22, X24, X25 and the 2026-11-14 amendments to X4, X5, X10-b, X12, X18(e).

## Check plan
Rerun the manifest Tests[] (reuse refused: Pre-check lines hold test blobs only), one named mutant per major changed area (cap 10), sibling passes for moved helpers, protected-test ruling, X21(c) launcher read.

## Evidence (own)
- 12 test-pair runs, 334 tests, all green. Siblings green: approve_target_match+approve_cli 21, cli_subapp_hook+consent_followups 82. ruff clean.
- Falsification (green before, red after, restored; copy under chk-a, failing test shown):
  - X21 consent: M1 drop `approval.production` guard -> test_typing_is_refused_against_a_production_approval red.
  - X21(b) CLI/UI entry: M2 `synthetic_typing=True` -> both `..sets_synthetic_typing_from_crawl_typing[False]` red.
  - X22 saturated: M3 `>=`->`>` (4 red), M4 drop `n > 0` guard (zero-never-fires + bound-off red), M5 saturated not COMPLETED (3 red).
  - X20 guards: M6 guard dispatch removed -> 34 red (email, phone zeros, free text).
  - X19(c) redactor: M7 `assert_clean` removed -> 2 red.
  - X19(a)/X20 builder: M8 `name_is_value` ignored -> test_the_form_field_is_built_from_the_element... red.
  - X25 low_memory: M9 `<`->`<=` -> test_free_memory_equal_to_the_bound_does_not_stop red.
  - X24 dead browser: M10 `_recover` never re-raises -> 5 red.
- X21(c): deep_crawl.py build_policy reads project.crawl_typing; run_crawl gets no values_provider. Satisfied.
- Protected change: tests/test_crawl_guidance_seam.py. RULING: justified. It admits explore_runtime.py as a second holder of `Provider`, pinned to the import line and the `values_provider` field, adds a `.act(`/`values_provider(` absence assertion and sorts the list; narrow and strengthening, required by X19(a). baseline_crawl.json gains `min_free_memory_mb: 0`, `stop_after_no_new: 0` (X4 amendment defaults). No other edited test was weakened.

## Cap-driven limit (disclosed)
31 criteria, 10 mutants. Criteria not mutated by me (X19(b) cache and one call per form, X4/X5/X12/X18(e) amendments, X10-b conditions beyond M1, X21(d), X22 summary text, X25 finish path) are evidenced by my green reruns of their tests plus the maker's recorded falsifications in the manifest, which I did not re-execute. This is a limit of the cap, not a defect found.

## Findings (none blocks)
PROPOSED-ISSUE (low): PII (names, emails) in a screen title, placeholder or option text can reach the provider; Redactor.scrub and assert_clean mask declared secrets only. X19(c) permits it as written; candidate, not a FAIL.
PROPOSED-AMENDMENT X20(e): add "A phone field's own value is persisted only as the marker `<phone: own value never recorded>`."
INBOX-RULING: "X21(d)(2) payment gateway stop" -> no crawler change needed; an off-domain payment gateway is refused by X7 with nothing done there, in-domain "Pay" controls follow the X5 matrix (D-053, qa/gates/write-policy-tier.md). Clarify the wording.
INBOX-RULING: "item 11 PII scrub" -> out of scope for X19(c) as written; candidate.
INBOX-RULING: "X21(c) launcher not tracked" -> satisfied; gitignored scratch launcher honours crawl_typing.
INBOX-RULING: "X23 redaction", "X25 Cloud Run MemAvailable" -> open candidates, not part of this unit's criteria; remaining maker disagreement items are wording nits (low rows).

Metrics: start=2026-11-14T05:06:57 end=2026-11-14T05:20:30 wall_min=14 agent_min=unavailable blocked_min=0 suite_runs=0 repeat_runs=0 mutations=10 cycle=0 resumes=0 tokens=unavailable policy=proportional-verification/2026-10-19.17 check_s=810 mutants=10 defects_unit=0 defects_6c=0
