# Verdict: synthetic-guards (coordinator B) - PASS

Cycle checked: 2
Code sha: b0d41eba (head 0fbebdf9). Policy-Version: proportional-verification/2026-11-22.18 (.19-2 floor recompute applied). Tier L, dual-trigger security src/autotester/stages/synthetic_values.py:195.
Verdict: PASS. Every criterion MET; the falsification floor ran (9 of 9 killed, restored green). Dual-check PASS: no side effects; findings are PROPOSED-ISSUE lines only.

## Evidence (unchanged sha)
- Unit tests 382 passed; covering set 183 passed; ruff clean; doctor 2 violations (docs/SNAPSHOT.md only), identical on master 0258969f.
- Own probes, 30 outbound + 30 inbound inputs outside the tests (probe-out.txt): every contract-listed form masked, zeroed, rewritten or refused.
- Process note: the covering set started at 1960 MB free commit, under the original 3000 MB bar (clean run).

## Falsification floor (each in its own copy; green before / red after / restored)
c_open X19(c) (test_synthetic_guards_wire -k test_c_): 9 passed / 7 failed / 9 passed.
k_role X19(g)/(k) (wire -k test_k_a_select_by_role_override): 30 passed / 24 failed / 30 passed.
n_A X19(n) (route -k the_contract_examples or segments): 9 passed / 5 failed / 9 passed.
n_B X19(n) (route -k test_n_b_): 8 passed / 5 failed / 8 passed.
a_local X20(a) (wire -k test_a_an_email_field): 4 passed / 3 failed / 4 passed.
a_decode X20(a) (values -k test_a_): 20 passed / 12 failed / 20 passed.
l_gate X20(l) (secret file): 27 passed / 16 failed / 27 passed.
l_cache X20(l) (secret file): 27 passed / 1 failed / 27 passed.
l_replay X20(l) (secret file): 27 passed / 1 failed / 27 passed.
A first batch was void: tests/conftest.py could not import regression_proof in the copies (setup failure, not falsification). I fixed the harness to copy scripts/ and re-ran all nine.
Memory: free commit before the first mutant 2826 MB; runner peak 786 MB. Peak is the sum of all Python processes on the machine, so it includes other sessions; range over the nine was 608-850 MB.

## Per criterion
X19(c), (g), (k), (m), (n) and X20(a), (l): MET, floor killed. X19(l), X20(c), (g), (h), (i), (j), (k): MET on tests and probes (no change-driven falsification owed; mutants beyond the floor not run).
NOT MET: none.

## PROPOSED-ISSUE (low, outside the listed forms)
PROPOSED-ISSUE: low, src/autotester/stages/synthetic_guards.py: outbound `98765·43210` (middle dot) is not masked, though the inbound guard zeroes it (X20(g)); X19(m) does not name it.
PROPOSED-ISSUE: low, same module: outbound `ph: 98765 / 43210` (spaced slash) and `priya&amp;#64;gmail.com` (double-encoded at) are not masked.
PROPOSED-ISSUE: low, src/autotester/stages/synthetic_values.py (email path): `"jane doe"@gmail.com` is cut to `"jane`; harmless but lossy.
PROPOSED-ISSUE: low, stated limit: `98765:43210` (colon) is not treated as a phone.

Metrics: policy=proportional-verification/2026-11-22.18 tier=L verdict=PASS cycle=2 suite_runs=0 mutants=9 mutations=9 resumes=2 coordinator=B
