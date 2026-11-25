# Verdict - at1447-memoryerror (D-137 item 8; X23 note, X26; AT-1447)

**Verdict: PASS**
**Cycle checked:** 0
**Manifest:** qa/manifests/at1447-memoryerror.md (Tier M, Dual check: no, Policy-Version proportional-verification/2026-11-22.19)
**Checked state:** worktree `wave/d137-fixes` HEAD e6dc5403; code SHA bafdb4f9 (`git diff bafdb4f9 HEAD -- src tests` is empty, so the code and tests checked are the manifest's). Base a42eaf0e.
**Checker:** /checker Mode A, fresh context, read-only toward code, tests, manifests, contracts and issues.

## Evidence identity
- Maker's `Affected-run` (50 files, 776 passed, exit 0) reused: `affected.out` shows the acquired lock at 12:0x and a run of 17:55; commit bafdb4f9 is dated 12:05:13 and no src/test file has changed since, so the run is on the checked code.
- The hand-picked 50-file set was judged against the importers of the 10 changed src modules. Importers it omitted: `test_crawl_toggle_coverage`, `test_crawl_stop_rules_review`, `test_crawl_status_surfaces`, `test_crawl_redact_timestamp`, `test_crawl_liveness`, `test_crawl_guidance_seam`, `test_crawl_coverage_finish`, plus the tests that inject errno/OSError (`test_crawl_values_privacy`, `test_browser_session_cdp`, `test_synthetic_guards_secret`). Checker ran those itself (below).

## Commands (all through suite_lock.py run; no -q; one pytest at a time)
1. Checker affected-gap run, worktree, `--timeout 60`: `uv run pytest tests/test_explore_exhaustion_sites.py tests/test_explore_resource_exhaustion.py tests/test_host_memory.py tests/test_crawl_toggle_coverage.py tests/test_crawl_stop_rules_review.py tests/test_crawl_status_surfaces.py tests/test_crawl_redact_timestamp.py tests/test_crawl_liveness.py tests/test_crawl_guidance_seam.py tests/test_crawl_coverage_finish.py tests/test_crawl_values_privacy.py tests/test_browser_session_cdp.py tests/test_synthetic_guards_secret.py -o addopts=` -> **219 passed, 1 warning in 251.79s**. Log: scratchpad `chk-at1447-run2.out`. (A first attempt of the same set, run1, hit the 900 s lock wait and exited 3 without running; the rerun got the lock.)
2. Falsification runner `chk-at1447-fz.py` under one lock acquisition (lock wait 785 s, blocked time not budget): 6 mutants on git-archive copies of bafdb4f9 under `scratchpad/fz-at1447-<n>/`, each file restored from a saved copy and checked with `cmp`. Log: `chk-at1447-fz.out`.
3. `ruff check src tests scripts` (worktree venv) -> All checks passed!
4. Diff read in full for the 10 src files: every site in the manifest's list of 18 is present with `raise_if_exhausted(exc)` as the first line; `_recover` keeps X24 (`_crashed_error`, dead browser) and adds `is_resource_exhaustion`; `NavigationRefused` handlers stay ahead of the broad handler.

## Per criterion
| Criterion | Result | Evidence |
|---|---|---|
| x23-parenthetical | PASS | Ordinary goto error stays an errored edge and the crawl continues; resource error reaches crash_reason. Restored copy: 2 passed. |
| x26a-which-errors | PASS | Set is MemoryError, RecursionError, OSError with ENOMEM/ENOSPC/EMFILE/ENFILE (host_memory.py `_EXHAUSTED_ERRNOS`); ECONNRESET and others are not members. Restored copy: 6 passed; also in run 1 (219 passed). |
| x26b-not-swallowed | PASS | goto, click, fill, select, settle, back, observe propagate from walk, return ladder, `_recover`, replay and the REAL session (tests in `test_explore_exhaustion_sites.py` run in the 219). AST guard `test_every_broad_handler_is_guarded_or_listed` green. Restored copy: 4 passed. |
| x26c-reports-aborted | PASS | status aborted, stop_reason names type, message and file:line:function for MemoryError, RecursionError, ENOSPC on goto and on click. Restored copy: 6 passed. |
| x26d-screens-queued | PASS | no node abandoned, `unreached_paths` non-empty, earlier nodes load. Restored copy: 6 passed. |
| x26e-other-direction | PASS | ordinary Exception, ECONNRESET, NavigationRefused (OFF_DOMAIN_REFUSED) and dead browser (X24) unchanged; `test_explore_node_recovery.py` included. Restored copy: 13 passed. |

## Falsification (exactly 1 per criterion, green -> red -> restored, `cmp` identical)
| Criterion | Mutant | Red | Restored |
|---|---|---|---|
| x23-parenthetical | `explore_node.py::try_action` `raise_if_exhausted(exc)` -> bare `raise` | 2 failed (ordinary-goto test) | 2 passed |
| x26a-which-errors | `host_memory.py` `_EXHAUSTED_ERRNOS` drops `errno.ENFILE` | 1 failed, 5 passed | 6 passed |
| x26b-not-swallowed | `explore_return.py::return_to` `raise_if_exhausted(exc)` -> `pass` | 2 failed, 2 passed | 4 passed |
| x26c-reports-aborted | `explore_status.py::crash_reason` frame suffix dropped (`where = ""`) | 6 failed | 6 passed |
| x26d-screens-queued | `explore_summary.py::_split_paths` returns `[]` for the unreached list | 6 failed | 6 passed |
| x26e-other-direction | `host_memory.py::is_resource_exhaustion` true for any `OSError` | 10 failed, 3 passed | 13 passed |

These mutants differ from the maker's for x26a-x26c (a different errno, a different handler, a different layer), so they are independent evidence, not a replay.

## Findings (none block the PASS)
PROPOSED-ISSUE: severity low, category robustness, unit at1447-memoryerror. Broad handlers outside the AST guard's `GUARDED_FILES` (`stages/explore*.py`, `browser/evidence.py`, `browser/assertions.py`, `browser/session.py`) still swallow a resource error on the click/fill path: `browser/click_recovery.py` (`_probe` 46, `ready_to_click` 65 and 75), `browser/destroy_guard.py` (`_page_context` 42, `_guard_destroy` 56, `_guard_focused` 66), and `browser/locators.py:106` `locate` (a MemoryError from `wait_for` is rewrapped as `LocatorNotFound`, an ordinary error, so the walk records an errored edge; semantic targets only). All but `locate` are best-effort pre-steps whose following real click would meet the same exhaustion, so X26(b) holds for the six named session calls; the guard simply does not see these files. Suggest adding the three modules to `GUARDED_FILES` and guarding `locate`, as a follow-up unit; `locate` is the only one with a path to a wrong "errored" edge.

PROPOSED-ISSUE: severity info, category process. `shard_suite.py --affected` exits 2 (integration-required) on this diff because test text mentions `docs/ARCHITECTURE.md`, so the affected set is hand-picked; it missed 10 importers (all pass, see run 1). The maker's manifest records no importer-derivation command; a grep of tests for the changed module names (the checker's method) would make the hand-picked set reproducible.

## Not run, and why
- No full suite (policy). `autotester doctor` not re-run: the maker's report (2 stale `docs/SNAPSHOT.md` rows, byte-identical to base) was not contradicted by anything checked, and no changed file is in its scope.
- No live browser evidence: the manifest declares no UI surface changed, and the crawl-runs-on-deployed-server rule applies.
- Persona walk: skip, no screen or flow change.

## Close-out
Maker may flip the manifest to `checked-PASS` and commit this verdict. Checker did not commit, and did not touch `qa/issues.jsonl`, code, tests, contracts or manifests. AT-1447 can be closed by the maker on the PASS commit.
