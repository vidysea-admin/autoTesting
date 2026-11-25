# Verdict - review-learned-workflows (Mode A feature check, Tier M)

**Verdict: FAIL** (C1-C5 PASS, C6 FAIL; one fix needed)
**Cycle checked:** 0
**Checked state:** worktree `.work/review-learned-workflows`, HEAD `ccc951ab`, code `beec50e4`. The five unit files (routes_learn.py, routes_product_map.py, theme.py, tests/test_ui_learn.py, tests/test_ui_learn_guard.py) are byte-identical between `beec50e4` and HEAD (`git diff --stat` empty); test blobs `6f4305a` / `1eb9cc6` match the manifest pre-check.
**Policy-Version:** proportional-verification/2026-11-22.19 (Tier M, Dual check: no)
**Checker:** claude-sonnet-5-5 fresh context, read-only toward code. Judged against C1-C6 verbatim (no contract file covers this unit, D-153).

## Evidence identity
- Maker's 2-file pytest ran WITHOUT the suite lock, so it was not reused. I re-ran it under `suite_lock.py run`: `uv run pytest tests/test_ui_learn.py tests/test_ui_learn_guard.py` at HEAD `ccc951ab` -> **16 passed, 2 warnings** (6.9 s).
- `uv run ruff check src tests scripts` -> All checks passed. File sizes 299 / 210 / 201 / 300 / 86 lines (within 300).
- The maker's 117-file depth-2 run (1608 passed, 1 red = `test_au14 /novnc`, recorded in `qa/checkpoints/baseline-reds.md`) was NOT re-run; accepted as the maker's evidence for non-regression only, because the unit files are unchanged since and the red is a route-policy test unrelated to this unit. No full suite run (rule).

## Per criterion
| C | Result | Evidence |
|---|---|---|
| C1 one disclosure per flow, distinguishable collapsed | PASS | Visible Chrome on the real archive: 17 `details`, 0 open, 17 distinct summaries, each "Flow N . name . K steps . flow id . route sequence . Flow exit ...". Tests `test_the_flowspec_page_shows_what_the_system_thinks_it_learned`, `test_private_ids_and_step_evidence_on_a_reconciled_draft` green. Falsification M1 red. |
| C2 each step binds its own screen / expectation / source | PASS | Chrome: flow_1d01473fcd20 step 2 "Acted on /dashboard", "Expected URL /career-quest/university-selection", Source crawl_01M3S0K5CZCKYR4M1J3BPNPHMX, Locator edge_1b4c161d0f61; step 3 acted on /career-quest/university-selection with its own edge_e4c7f45a9975. Test green; falsification M2 red. |
| C3 absence stated, never invented | PASS | Chrome step 3: "No expected result recorded."; tests cover "No source recorded", "Unknown screen", `t_start=0` shown as `0s`. Falsification M3 red. |
| C4 privacy | PASS | Chrome: 0 `a`/`img` elements inside the 17 disclosures. Tests: declared fake secret, userinfo, query, fragment, fill value, note, narration, `<A&B>` all absent/escaped; missing credentials -> 503 page; two masked private ids distinct by position. Falsification M4 red (2 tests). See PROPOSED-ISSUE 1 for an over-masking side effect. |
| C5 read-only, states kept | PASS | Test asserts stored FlowSpec equals the seeded one after GET; archive probe: file bytes unchanged, no `run*` entry created; cold page, 404, gate and refusal tests green (16 passed). Falsification M5 red. |
| C6 real 17-flow archive renders faithfully | **FAIL** | 17 flows, 17 distinct summaries, 43 steps, step order matches storage, file unchanged, no run created, step 3 "No expected result recorded": all met. BUT step 2 does not show "the University Selection click": the stored target `role=link[name="University Selection"] >> nth=0` renders as `click role=link[name="<name>"] >> nth=0`. The string "University Selection" appears nowhere in step 2 (probe field `s2_has_University_Selection_text: false`; seen in visible Chrome). The click is identifiable only through its expected URL and edge id. 20 of the 43 archive steps carry a `name=` selector and are masked the same way. The maker's own test pins `"<name>"` in the output, so the tests cannot catch it, and the maker's probe checked only `"click" in s2`. |

## Visible Chrome (checker's own, plan step 5)
Server: `AUTOTESTER_AUTH_DISABLED=1`, loopback `127.0.0.1:8765`, the 17-flow `.work/archive-flowspec.json` (sha256 prefix 17ac1b96530c; 17 flows, 43 steps, status draft) saved into a scratch root under the scratchpad (not the repo). Page `/projects/demo/flowspec` opened in the visible Chrome window: 17 collapsed disclosures, 17 distinct summaries, 43 steps, 0 links/images; opened flow_1d01473fcd20 and read steps 1-3 (screenshot ss_0216vtdtv). Server stopped (port 8765 free) and the tab closed.

## Falsification (1 per changed criterion, in a COPY under the scratchpad `mut/`, none in d:/autoTesting)
All run under `suite_lock.py run`, same 2 test files; copy baseline 16 passed before, 16 passed after restore.
- M1 (C1): summary id emptied (`<code></code>`) -> 1 failed `assert all(term in summary for term in (flow.name, flow.id, "3 steps"))`.
- M2 (C2): "Acted on" taken from the first screen instead of the step's own -> 2 failed (`/start -> /dashboard ...` summary; `Unknown screen` in the step).
- M3 (C3): "No source recorded." emptied -> 1 failed `assert "No source recorded" in ...`.
- M4 (C4): `review_text` stops scrubbing the redactor -> 2 failed (`fixture-private-word` and the guard test's secret reach the page).
- M5 (C5): GET saves a truncated FlowSpec -> 1 failed `assert store.load_flowspec() == spec`.
- M6 (C6, probe): step-screen lookup forced to miss -> probe `s2_acted_dashboard` true -> false ("Acted on Unknown screen"); restored -> true. This probe leg ran without the suite lock: the lock stayed busy 600 s (a sibling's crawl-depth run), and the leg is one light TestClient process, no pytest or Chromium.
Count: 6 falsifications, 6 red, all restored (copy only). Imports were fine in each (assertion failures, not import errors).

## Required fix (cycle 1)
`_step_html`/`learned_flow_html` pass the click target through `review_text` -> `mask_pii`, whose `name=`/label heuristic turns a selector's accessible name into `<name>`. A link or button label inside a role/aria selector is a UI label, not a person's name field. The step target must keep its UI label (still scrubbed for declared secrets, userinfo, query values), so step 2 shows `University Selection`; update the test that pins `"<name>"` to assert the label instead.

## PROPOSED-ISSUE
- PROPOSED-ISSUE 1 (C6, major): review page masks the accessible name in role/aria click selectors as `<name>` (20 of 43 archive steps, incl. flow_1d01473fcd20 step 2 "University Selection"); the unit's test pins the masked output. Source: `routes_product_map.py` `review_text` -> `core/redact.py::mask_pii`.
- PROPOSED-ISSUE 2 (minor, test gap): the maker's archive probe `.work/plan-d155/archive_probe.py` checks only `"click" in s2`, not the click's identity; a probe that asserts the label would have caught issue 1.
- PROPOSED-ISSUE 3 (note, not a defect of this unit): the screens table shows 21 rows with the same name "School" (several `/dashboard`); inherited from the archive, outside C1-C6.

## Scope not run (declared)
No full suite; the maker's depth-2 affected run was accepted as non-regression evidence (see above), not re-run; no persona walk (manifest: skip, no new navigation path).
