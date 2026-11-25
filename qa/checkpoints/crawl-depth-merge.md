# Checkpoint - crawl-depth-merge (Mode A, cycle 0, single checker)

Evidence identity common to every row: code tree of 383f9747 (tree a272353e; head 5d036184 differs only by qa/manifests/crawl-depth-merge.md), worktree clean (`git status --short` empty), python 3.11.15 from the worktree `.venv`, `uv.lock` sha1 c7acdf4bb912, run under `suite_lock.py run` (exclusive form; `--slots` is not accepted by `run`), `-o addopts= -p no:cacheprovider`, no `-q`. Original checker attribution: this checker, own runs 2026-11-25 16:39-17:10 +05:30. The maker's bundle3.out was NOT reused: it records only the start commit, no input blobs, config or runtime identity (.8-2: missing identity is RERUN).

| Check | Command and scope | Collected | Result |
|---|---|---|---|
| AT set | `uv run pytest tests/test_explore_resource_exhaustion.py tests/test_explore_exhaustion_sites.py tests/test_explore_node_recovery.py tests/test_host_memory.py` | 74 | 74 passed, 1 warning, 77.5 s |
| EX set (neighbours) | `uv run pytest tests/test_explore_return_determinism.py tests/test_explore_typing.py tests/test_explore_typing_guards.py tests/test_explore_traversal.py` | 47 | 47 passed, 1 warning, 227.5 s |
| CD set (live Chromium on 127.0.0.1) | `uv run pytest` the 7 crawl-depth files named in criterion merge-keeps-x28 | 90 | 90 passed, 1 warning, 756.2 s |
| ruff | `uv run ruff check src tests scripts` | - | All checks passed |
| doctor | `uv run autotester doctor` | - | doctor: clean |
| tick lint | `node tick.mjs --lint-manifest qa/manifests/crawl-depth-merge.md` | - | exit 0; WARN stage-log-missing only |

Falsification copies: `git archive 383f9747 src tests scripts pyproject.toml projects` into `<scratchpad>/chk-merge/base` (outside the repo); each mutant is a `cp -r` of that base with one edit; python = worktree venv with `PYTHONPATH=<copy>/src`. The base copy is never edited, so restore = discard; base compared with the worktree sources modulo CR: identical.

| Id | Criterion | Edit (copy only) | Green-before (base copy) | Red-after |
|---|---|---|---|---|
| m1 | merge-keeps-x28 | explore_typing.py:172 `return _type_one(...)` -> `_type_one(...)` (hunk 3, crawl-depth side) | forms files 37 passed | 32 failed, 5 passed |
| m2 | merge-keeps-at1447 | explore_return.py:285 drop `or is_resource_exhaustion(exc)` (hunk 2, master side) | AT2 files 56 passed | 2 failed, 54 passed |
| m3 | merge-keeps-at1447 | explore_typing.py:174 remove `raise_if_exhausted(exc)` in `_attempt` (hunk 3, master side) | 56 passed | 3 failed, 53 passed |
| m4 | merge-keeps-at1447 (fix) | explore_return.py:165 remove `raise_if_exhausted(exc)` in `_close_overlay` observe handler | 56 passed | 1 failed, 55 passed |
| m5 | merge-keeps-at1447 (fix) | explore_return.py:136 remove `raise_if_exhausted(exc)` in `_landed_on` | 56 passed | 1 failed, 55 passed |

AT2 = tests/test_explore_resource_exhaustion.py + tests/test_explore_exhaustion_sites.py; forms = tests/test_explore_form_submit.py + tests/test_explore_form_review.py. Floor is 1 per changed criterion (2); m3-m5 are guidance, within the L cap of 10.

Route recompute: see the verdict section ROUTE RULING.
