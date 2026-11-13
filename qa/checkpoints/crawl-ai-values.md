# Checkpoint crawl-ai-values (coordinator A) - cycle 0
Policy-Version: proportional-verification/2026-10-19.17
Identity: worktree D:/autoTesting/.worktrees/crawl-ai-values--engine, head 95c307dcc3af (code d96c737e, base 52f1d54e), uv.lock blob de12c5751568, Python 3.11.15, pytest 9.1.1, contract = main checkout explore.md @ 68e44899.
Evidence (all own runs, none reused; manifest Pre-check lines carry test blobs only, so identity is incomplete = RERUN):
- 12 test-pair runs on the worktree, 334 tests, all green (scope: every Tests[] file of the manifest except test_persona_diff_pipeline.py and test_explore_completeness.py, which the brief excludes).
- Sibling pairs green: test_approve_target_match+test_approve_cli (21), test_cli_subapp_hook+test_consent_followups (82). ruff check src tests scripts: All checks passed.
- Mutants M1..M10 (copies under chk-a, overlay via -p mutpath plugin because scripts/regression_proof.py:24 re-inserts worktree src at sys.path[0]; a first harness using PYTHONPATH alone was INVALID, all 7 mutants survived because the worktree src was still imported, that log is chk-a/mut.invalid-harness.log and is not evidence). Final log chk-a/mut.log: each mutant green on baseline, red on mutant, mutant copy deleted, bound tree never edited.
Remaining: none. Resumes: 0.
