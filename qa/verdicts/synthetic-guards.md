# Verdict - synthetic-guards, coordinator A (dual check), resume 1 of 2

VERDICT: PASS
Cycle checked: 2
Code SHA: b0d41eba (head 0fbebdf9). Policy proportional-verification/2026-11-22.18. Tier L, dual (security trigger synthetic_values.py:195).
Earlier CONTINUE-NEEDED verdict kept as `verdict.r2-1.md` in this folder. Evidence on this unchanged sha from that run stays valid and was not re-run: 565 passed (affected set, one process), ruff clean, doctor = the same 2 `docs/SNAPSHOT.md` violations that master 0258969f has, floor recompute L + dual, diff scope inside "What changed", Pre-check claims re-derived, 60+ own probes.

## Falsification floor (one copy per mutant under my scratch folder, never `wt`, one pytest at a time; green before / red after / restored; each run is the criterion's own test selection)
| mutant | criterion | green | red (first red test) | restored |
|---|---|---|---|---|
| c19c: drop the `{{` guard on the title/route | X19(c) | 9 passed | 7 failed (test_synthetic_guards_wire::test_c_a_title_or_route_holding_an_opener_is_not_sent) | 9 passed |
| g19: send options without masking | X19(g) | 30 passed | 10 failed (wire::test_k_a_select_by_role_override_follows_the_same_rules) | 30 passed |
| k19: option cap 20 -> 50 | X19(k) | 39 passed | 5 failed (wire::test_k_a_select_by_role_override..., options0) | 39 passed |
| n19B: rule (B) off (last segment letter+digit) | X19(n) | 27 passed | 7 failed (route::test_n_the_contract_examples_send_the_route_with_the_name_segment_as_slug[Priya Sharma-/students/psharma42]) | 27 passed |
| a20dec: no decode of encoded address | X20(a) | 24 passed | 12 failed (values::test_a_an_encoded_address_is_typed_on_the_fake_domain[jane%40gmail.com]) | 24 passed |
| l20gate: last-step `{{` gate off | X20(l) | 27 passed | 16 failed (secret::test_l_a_model_reply_with_an_opener_is_not_typed) | 27 passed |
| h20: ISO-date check by year digits only | X20(h) | 26 passed | 2 failed (values::test_h_anything_else_of_that_shape_is_zeroed[2026-13-40]) | 26 passed |

Beyond the floor (guidance, all green / red / restored): m19 X19(m) 37 / 6 failed (mask::test_m3_zero_width...) / 37; l19 X19(l) 1 / 1 failed (mask::test_m_mask_pii_itself_is_byte_unchanged) / 1; n19r X19(n) 57 / 47 failed / 57; l20cache X20(l) 27 / 1 failed (secret::test_l_a_cache_row_holding_an_opener...) / 27; c20 X20(c) 6 / 4 failed (test_c_a_long_reply_is_capped) / 6; g20 X20(g) 49 / 8 failed / 49; i20 X20(i) 43 / 16 failed / 43; j20 X20(j) 19 / 9 failed / 19; k20 X20(k) 42 / 1 failed (test_k_guard_value_calls_the_module_not_a_copy) / 42; a20loc X20(a) 24 / 3 failed / 24 (wire test, `9876543210@gmail.com`). 17 of 17 mutants went red and restored green. The manifest's X20(h) "no mutation run" gap is closed by h20.
A first batch attempt gave exit 4 on every mutant (conftest could not import `scripts/regression_proof`); that is a setup failure, not falsification, and its results were discarded. Fixed by copying `scripts/` into the base copy and adding it to PYTHONPATH.

## Criteria
MET with command, result and falsification above: X19(c), X19(g), X19(k), X19(l), X19(m), X19(n), X20(a), X20(c), X20(g), X20(h), X20(i), X20(j), X20(k), X20(l). NOT MET: none.
The own-input security probes (outbound and inbound, 60+) found no real address, dialable number, markup or `{{` reaching the wire or a typed value, apart from the stated-limit gaps below.

## Memory measurements (resume 1)
Free commit before the first mutant: 3136 MB. Peak working set of the runner (largest Python process of the mutant's tree, sampled every 200 ms): 186 MB (186-190 MB across all mutants). Free commit moved between about 2600 and 7900 MB during the batch from other processes; the 800 MB stop was never reached.

PROPOSED-ISSUE: {"severity":"medium","feature":"explore","type":"security-gap","title":"X20(i) scheme-less host with an underscore label survives: `my_site.example.com`, `foo_bar.example.com/pay` typed unchanged (real host)","evidence":"src/autotester/stages/synthetic_guards.py:252 `_LABEL = (?:(?!_)[\\w\\-])` and :253 lookbehind `(?<![\\w@.-])`; probe_out.txt lines 75-76. Contract (i) names labels of letters, digits, hyphens, so outside its text; browsers resolve underscore labels"}
PROPOSED-ISSUE: {"severity":"low","feature":"explore","type":"security-gap","title":"X20(g) hyphen look-alikes between digit groups are not separators: U+2010, U+2011, U+2012, U+2015, U+FF0D, U+05BE, U+FE63 (`98765\\u201143210` typed as written)","evidence":"synthetic_guards.py:169 `_SEPARATORS` lists only . middle dot / _ ( ) - en dash, em dash, minus; probe_out.txt lines 54-58, 73-74. Contract (g) lists exactly en/em dash and minus. Candidate: any Unicode category Pd"}
PROPOSED-ISSUE: {"severity":"low","feature":"explore","type":"security-gap","title":"X19(m) outbound mask does not decode `\\x40` or a double-encoded `&amp;#64;` at sign, so `priya\\x40gmail.com` is sent as written","evidence":"synthetic_guards.py:38-40 `_unescape_entities` is one `html.unescape` pass and no `\\xNN` decode; probe_out.txt lines 15-16. Outside the six forms of (m); the typed side (X20(a)) decodes both"}
PROPOSED-ISSUE: {"severity":"low","feature":"explore","type":"limit","title":"X20(j) `%u003c` and 4-layer entity nesting are not decoded; X19(n) greeting-and-lead titles (`Edit Student: Priya Sharma`, `Dr. ...`) are sent","evidence":"probe_out.txt lines 34, 37, 117, 123; stated limits or outside the lists (contract (j): 3 rounds; (n) stated limits)"}

## Process notes (low, never a FAIL)
- Manifest `Metrics:` line carries retired `lane=normal` and `cycle=0` while `Fix cycle: 2`.
- The mutant driver once crashed on a non-UTF-8 console decode (m19 red run); fixed to UTF-8 with replace and the mutant re-run.

CAPABILITY-COVERAGE: 14 of 14 listed criteria reproduced by the checker (tests green, one named falsification each)
LIVE-BROWSER: not-applicable (src/autotester/stages/*.py and tests only)
ISSUES-WRITTEN: none (dual coordinator: PROPOSED-ISSUE lines above; no commit, push, merge or goal edit)
EXECUTOR: claude-sonnet-subagent (fresh agent, never the maker's context)
EXPLANATION: All 14 listed criteria are met on b0d41eba: 565 affected tests green, ruff clean, doctor shows only master's 2 SNAPSHOT violations, and every one of the 17 mutants went green, red on the named test, and green again after restore. My own 60+ probe inputs in both directions found only stated-limit gaps, filed as low and medium PROPOSED-ISSUE lines, none a FAIL under evidence-to-block.
Metrics: start=2026-11-23T11:25:14+05:30 end=2026-11-23T12:25:00+05:30 wall_min=60 agent_min=unavailable blocked_min=6 suite_runs=0 repeat_runs=0 mutations=17 cycle=2 resumes=1 tokens=unavailable policy=proportional-verification/2026-11-22.18 check_s=3584 mutants=17 defects_unit=0 defects_6c=0
