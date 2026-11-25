# Verdict - review-learned-workflows (fix cycle 1)

**VERDICT: BLOCKED-PROCESS**
Cycle checked: 1
Retry: 0 (first dispatch of cycle 1)
Checker: claude-sonnet-5-5, fresh context, bound to `d:/autoTesting` worktree `.work/review-learned-workflows` (branch fix/review-learned-workflows, HEAD af031f46, code SHA 3e2a0617)
Policy-Version: proportional-verification/2026-11-22.19 (pinned by the manifest)
Date: 2026-11-25
TIER: M (multi-file display change on an owner-visible gated page; `tick.mjs --route 2343417c..HEAD` -> `{"floor":null,"dual":false,"rules_fired":[]}`, so no floor above M)

The cycle-0 FAIL verdict that was at this path is intact in git history (commit 610d5d9e). This file is the cycle-1 record.

## Cited cause (BLOCKED-PROCESS)
The machine-wide suite lock stayed held for the full 15-minute wait cap (2026-11-25T10:39:26Z to 10:54:39Z, `suite_lock.py run --timeout 900` printed `BLOCKED: suite lock busy after 900s`). Holder, from `suite_lock.py status`: pid 42364, repo `.../scratchpad/wt-crawl-depth`, mode `integration` (exclusive), started 2026-11-25T16:05:20 local, `stale: null`, pid alive in `tasklist`. It is another unit's run, not ours, and it was not killed. No test, probe or falsification of this cycle has run. This burns no fix cycle (policy Process bullet). Retry after the holder releases.

## Check plan (step 0)
| Signal | Check | Status |
|---|---|---|
| C6 criterion changed (label shown) | green run of the two review files plus `tests/test_ui_product_map.py` (sibling), archive probe `.work/plan-d155/archive_probe.py` on the 17-flow archive | NOT RUN (lock) |
| C4 changed (scrub must still protect) | same run; falsification C4b (drop `redactor.scrub` in `review_text` and `_pattern`) in a copy, expect red | NOT RUN (lock) |
| C6 falsification | copy with `escape(mask_pii(clean))` restored, expect the two-file run and the probe red | NOT RUN (lock) |
| UI surface touched (`routes_product_map.py`) | Mode D: visible browser reopening of `/projects/<slug>/flowspec` for the archive, flow `flow_1d01473fcd20` step 2 and 3, console errors | NOT RUN; held until after the lock run so a Chromium process does not load the holder's run |
| Diff scope (4c), D-159 conformance, protected-test judgment, public-data check | read-only | DONE, below |

Prepared and ready for the retry (outside the repo): `git archive af031f46` copies `green`, `c6`, `c4b` under the scratchpad `rlw/` (c6 and c4b carry the one-line edits, `diff` confirms a single hunk each), `rlw/run.sh` (all legs in one lock run), `rlw/serve.py` (archive server for Mode D).

## Done read-only (no lock needed)
1. **Diff scope.** Unit diff against merge-base 2343417c: 5 files, exactly the manifest's What changed (`routes_learn.py`, `routes_product_map.py`, `theme.py`, `tests/test_ui_learn.py`, `tests/test_ui_learn_guard.py`). Cycle-1 repair range 610d5d9e..3e2a0617: `src/autotester/ui/routes_product_map.py` (`review_text`, line 36-42, `return escape(mask_pii(clean))` became `return escape(clean)`), `tests/test_ui_learn.py` (1 line), `tests/test_ui_learn_guard.py`. `src/autotester/core/redact.py` and `core/redact_pii_forms.py` have no diff against 610d5d9e or against the merge-base. `git grep mask_pii_keep_labels mask_labels` over src, tests, scripts: no hits (helpers removed). Nothing removed or renamed beyond the helpers, no file outside the declared scope, no new file. `mask_pii` is still imported and used by `_identifier` (line 46), which D-159 does not authorize changing and the repair did not touch.
2. **D-159 conformance.** Changes-authorized lists `review_text`, removal-only in the two core files, the two test files, no new file. The diff stays inside that list. `redactor.scrub` and the private-URL withhold (`?\S`, `/\S*#\S`, `//[^/\s]*@` -> "Details withheld") are still in `review_text` (read at lines 38-42 in this check). No contract in `qa/contracts/ui.md`, `review-gate.md` or `core-invariants.md` requires PII masking on this page (grep for pii/mask found only secret-masking lines), so no contract amendment is needed for this unit.
3. **Protected test changes (both justified, nothing else weakened).** (a) `test_ui_learn.py:139` pin `"<name>"` became `"University Selection"`: this flips the cycle-0 failing pin to the C6 requirement and the other 6 terms in that loop are unchanged. (b) `test_ui_learn_guard.py` `test_private_legacy_review_...`: click target `Jamie Example` became `Jamie jamie@example.test`, and the line `"Jamie Example" not in result.text and click.source_ref.locator not in result.text` became two asserts: the label now shows (`html.unescape`) and `click.source_ref.locator not in result.text` is kept. The 503, ambiguous-screen, withheld-locator and secret-absence asserts are unchanged. The new test `test_labels_show_names_emails_and_phones_but_never_a_secret` asserts five labels show verbatim, no `<name>`, `<email>`, `<phone>`, and `Password {SECRET}` renders `Password [REDACTED]` with the secret absent from the page. Reading only; the run is pending.
4. **Public repo data.** Grep of the `+` lines of the unit diff for emails and phone numbers: `jamie@example.test`, `one@example.test`, `two@example.test`, `private-userinfo@demo.test`, `+91 90000 00000`. All made up (reserved `.test` domains, an all-zero number). No real name or phone of a real person in tests or the manifest. I did not open the committed evidence directory beyond the manifest.
5. **Maker evidence identity (.8-2).** The Pre-check lines cite 3e2a0617 and blob ids `test_ui_learn.py:e7071d5`, `test_ui_learn_guard.py:f97695f`; these equal the blobs in HEAD af031f46 (diff index lines), and af031f46 differs from 3e2a0617 only in `qa/manifests`. The path and input identity match, but no execution log of the maker's bundled run, command selection output or config/runtime fingerprint was in the dispatch or committed, and the archive probe lives uncommitted in the main tree `.work/plan-d155/`. Identity is incomplete, so the policy says RERUN; I did not credit the maker's 17 passed, 277 passed or probe-green claims.

## Remaining (copy into the retry dispatch `Remaining:`)
1. One lock run of `rlw/run.sh`: green two files + `test_ui_product_map.py`; archive probe green; C6 falsification (c6 copy: files red and probe red); C4b falsification (c4b copy: red, expected 3 failed); each leg's green-before from the copy.
2. Mode D browser check of the 17-flow archive (serve `rlw/serve.py`): 17 collapsed distinct summaries; flow_1d01473fcd20 step 2 shows `University Selection`, `Acted on /dashboard`, `Expected URL /career-quest/university-selection`, `edge_1b4c161d0f61`; step 3 "No expected result recorded"; console error count.
3. Verdict decision: PASS only if all of the above hold; the read-only items above raise no finding so far.

## Findings so far (non-blocking, no FAIL)
- PROPOSED-ISSUE low (wording, not a FAIL): manifest "How to verify" says `16 passed` and Metrics `tests=16`, while the Pre-check says 17 passed. Stale count after the new test was added.
- PROPOSED-ISSUE low (process): Pre-check[C6] and the unit's C6 acceptance depend on `.work/plan-d155/archive_probe.py` and `.work/archive-flowspec.json`, both uncommitted scratch, so the C6 probe is not reproducible from the branch alone.
- Process note: while checking the dispatch I ran a grep over the cycle-0 verdict file's headings (it was at this path), which a repair checker should not read. I read the C4/C6 headline lines only, and I judge every criterion independently from the diff, the criteria text and D-159; nothing from it is relied on above.

LIVE-BROWSER: not run (BLOCKED-PROCESS before it; planned after the lock run)
ISSUES-WRITTEN: none (no `qa/issues.jsonl` write; PROPOSED-ISSUE lines above)
EXECUTOR: claude-opus-main (manifest); checker claude-sonnet-subagent, `self != executor`

Metrics: start=2026-11-25T10:35:00Z end=2026-11-25T10:57:00Z wall_min=7 agent_min=unavailable blocked_min=15 suite_runs=0 repeat_runs=0 mutations=0 cycle=1 resumes=0 tokens=unavailable builder_min=unavailable check_min=unavailable maker_tokens=unavailable checker_tokens=unavailable policy=proportional-verification/2026-11-22.19 check_s=420 mutants=0 defects_unit=0 defects_6c=0
