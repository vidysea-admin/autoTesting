# Checkpoint - crawl-memory-safety (cycle 0, PASS)

Code SHA 4cb23883, head d33ffeef, base 52f1d54e. Runtime: worktree .venv python 3.11.15, win32. Attribution: /checker Mode A, verdict qa/verdicts/crawl-memory-safety.md.

| check | command / scope | input blobs | result |
|---|---|---|---|
| x23 | pytest tests/test_explore.py (21) | tests/test_explore.py:63df319 | 21 passed |
| x25 a/c/d | pytest tests/test_explore_bounds_last_node.py (10) | :78be925 | 10 passed |
| x24, x25b | pytest tests/test_explore_node_recovery.py tests/test_host_memory.py (11) | :3366fb8, :a684f69 | 11 passed |
| importers | pytest tests/test_crawl_coverage_bounds.py tests/test_explore_typing_guards.py | unchanged files | 30 passed |
| falsification x23 | copy, frames[-1] -> frames[0] | explore_status.py | green before, red after |
| falsification x24 | copy, raise -> pass in _recover | explore_return.py | green before, red after |
| falsification x25-bound | copy, free < floor -> <= | explore_runtime.py | green before, red after |
| falsification x25-reader | copy, drop // 1024 | host_memory.py | green before, red after |
| extra mutant | copy, drop "low_memory" from terminal_status.bounded | explore_status.py:163 | SURVIVES 50 tests (low ledger row) |
