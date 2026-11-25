# Checkpoint (coordinator B) - crawl-depth-merge, cycle 0

Evidence identity common to all rows: code head `383f9747` (worktree head `aa62c0ef`, code-identical), merge base with master `79c6a86e`, lock file `uv.lock` blob de12c575, Python 3.11.15 (worktree `.venv`), policy `proportional-verification/2026-11-22.19`, attribution coordinator B (claude-sonnet-subagent), one lock run 2026-11-25 17:38-18:06 (`suite_lock.py run`, exclusive), logs `chk-merge-B/logs/`.

| Check | Command and scope | Code hashes (relevant) | Result |
|---|---|---|---|
| route floor | `tick.mjs --route 79c6a86e..HEAD` | schema/crawl.py d938db0e, crawl_summary.py 1c4769db, screen_graph.py aa6f9631 (equal at 32c15ffb and 383f9747) | floor L, dual true (3 prod-write path hits) |
| route resolution | `tick.mjs --route --plan` on explore_return/typing/node | explore_return.py, explore_typing.py, explore_node.py at 383f9747 | floor null, dual false |
| X28 set | `uv run pytest -o addopts= -p no:cacheprovider` on the 7 crawl-depth files, 90 collected | tests/depth_*.py, 7 test files, stages at 383f9747 | 90 passed, 883 s |
| AT-1447 set | same runner, resource_exhaustion + exhaustion_sites + node_recovery + host_memory, 74 collected | same | 74 passed, 80 s |
| neighbours | return_determinism, typing, typing_guards, traversal, crawl_coverage_bounds, crawl_coverage, 71 collected | same | 71 passed, 238 s |
| falsification x28 | copy `fz-x28`, `_after_typing` `is` -> `is not`, form_submit + form_review | explore_typing.py mutated, restored cmp-identical | green 37 passed -> red 27 failed -> restored |
| falsification at1447 | copy `fz-at1`, `return_to` guard removed, 2 named nodes | explore_return.py mutated, restored cmp-identical | green 4 passed -> red 2 failed -> restored |
| falsification fix | copy `fz-at2`, `_landed_on` guard removed, AST guard | explore_return.py mutated, restored cmp-identical | green 1 passed -> red 1 failed -> restored |
| ruff | `uv run ruff check src tests scripts` | tree 383f9747 | All checks passed |
| doctor | `uv run autotester doctor` | tree 383f9747 | clean |
| manifest lint | `tick.mjs --lint-manifest qa/manifests/crawl-depth-merge.md` | manifest aa62c0ef | WARN stage-log-missing only |

Environment fingerprint: Windows 11, Git bash, headless Chromium via the repo's Playwright for the live X28 files (127.0.0.1 fixture site, no external host).
Resumes: 0. Remaining: none. No process of this check is running.
