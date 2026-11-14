# Checkpoint - crawl-values-privacy, coordinator A, cycle 0 (all mandatory checks complete; verdict PASS)

Environment: win32, Python 3.11.15 (worktree .venv), pytest 9.1.1; lock hash uv.lock blob de12c575; conftest blob 4117bec5. Attribution: checker coordinator A, verdict qa/verdicts/crawl-values-privacy.md.
Code identity (blobs at 1ff34cc1): synthetic_values.py c5ceceb0, explore_replay.py 4eb79bf5, test_crawl_values_privacy.py ffbc96ae, test_synthetic_form_hardening.py c5873288, test_explore_ai_values_hardening.py 0a23a917, test_explore_ai_values.py 180141a6.

| check | command and scope | collected | result |
|---|---|---|---|
| X19(g)-(l), X20(e) tests | uv run --directory <worktree> pytest tests/test_crawl_values_privacy.py tests/test_synthetic_form_hardening.py -o addopts= -p no:cacheprovider | 73 | 73 passed |
| X20(e) read-back, phone marker | pytest tests/test_explore_ai_values_hardening.py tests/test_explore_ai_values.py (same flags) | 24 | 24 passed |
| reference-hit extras | pytest tests/test_explore_typing.py tests/test_crawl_entry_values.py (same flags) | 19 | 19 passed |
| ruff | ruff check on the 4 changed files | - | All checks passed |
| falsification g, h, i, j, k1, k2, l, e1, e2 | mutate.py in isolated copies of `git archive 1ff34cc1` (scratch chk7-a/mut/<name>); copy identity printed | 1 node each (k2: 15 params) | each green before, red after for the named reason, green restored |
| 4c diff scope | git diff 62461002 1ff34cc1 --stat/--name-status and full src diff | 4 files | in scope; `_texts` removal has no remaining reference |
| candidates | shard_suite.py --affected 62461002..1ff34cc1 --mode unit --list --candidates | cand.json | noisy identifiers; src-term hits read; integration-required (conftest/dynamic globs) is for the pre-push step, no full suite run here |
No data snapshot, build id or browser fields apply. Remaining: none.
