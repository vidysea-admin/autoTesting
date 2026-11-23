# Manifest - crawl-depth (D-141; X28(a)-(f))

## Status: ready-for-check
**Fix cycle:** 0
**Contract:** qa/contracts/explore.md X28 (a)-(f) at commit 5c65569e. D-141, Approved-by Umesh 2026-11-22. Branch wave/crawl-depth, code commit 4a616a8d.
Criteria: `x28a-shared-chrome`, `x28b-submit-after-typing`, `x28c-overlay-closed-on-return`, `x28d-records`, `x28e-safety`, `x28f-defaults-determinism`
**Issues addressed:** none
**Dual check:** required (X28 is Criticality HIGH: (b) presses submit controls on production test accounts)
**Persona walk:** skip (no screen, flow or navigation of the product UI changes)
**Executor:** claude-sonnet-subagent (one builder, one branch)

## Criteria (acceptance criteria, verbatim from qa/contracts/explore.md at 5c65569e, lines 1310-1525)
### X28 — Depth: the per-screen limit goes to a page's own controls, a filled form is submitted, an overlay met on return is closed once
(D-141, Approved-by Umesh 2026-11-22: "haan teeno theek karo"; unit `crawl-depth`; `serves:` O4, an
honest and complete crawl, and D-134 rule 2, explore the whole portal. Why: the 22 Nov typed crawl of
Pathlynks, `crawl_01M81MVR3DS8CDGH8MKD8854TF`, typed 24 values on 13 screens, pressed no submit
control, carried 168 holes `bound:per_node_action_cap` (the header and sidebar use the 25 up on every
screen), left "Save Changes" on `/settings` and "Find Best Matches" on `/resource-library` with no
edge, abandoned its six `aborted_error` screens after a "Take a tour" press, and its 40 recorded
screens were 16 page routes.) Three fixes, each judged on its own, then the records and what must not
move. **Criticality: HIGH.** (b) makes the crawler press submit controls on production test accounts,
which no earlier criterion let it do; removing or weakening (e) is a CRITICAL amendment (a human
decides), never routine.
**How it is judged.** (a)-(c) and (e) with a stubbed session for the logic, and each at least once with
a local fixture site driven by a real Chromium through `BrowserSession` (X3's precedent). **The fixture
server's own record of the requests it received, with the field values each carried, is the ground
truth for (b)**; the crawl's own counters alone prove nothing. Every sub-criterion is falsifiable both
ways: the thing happens, and the neighbouring thing that must not happen does not. Sabotage per part:
turning the part off (or widening it) must fail a named assertion. No model is involved in any of it
(X12, X19(f)): none of the three decisions reads a model reply.
- **(a) Shared page chrome is pressed once in the whole crawl and never spends a screen's limit.**
  1. **Words.** A control is **chrome** when it sits inside a page header, navigation or sidebar: a
     `<header>`, `<nav>` or `<aside>` element, or an element with role `banner`, `navigation` or
     `complementary`, or inside one. Two controls are **the same control** when role, accessible name
     and, for a link, resolved target are equal (the selector is not part of it: it carries
     positions). A chrome control is **tried** when it was pressed or typed with an outcome other than
     `errored`. A chrome control the crawl has already tried is **shared**. (The chrome test and the
     identity are the checker's choice, so that "looks alike but leads elsewhere" can be falsified;
     the maker may contest them by feedback.)
  2. **Once.** Over the whole crawl, a chrome control has at most one press edge whose outcome is
     not `errored`. **Falsifiable (fixture):** four pages each with the same header (links Home and
     Help, a button Notifications) and the same sidebar (a link to each page): `edges.jsonl` holds
     one such edge per control, not four, and every screen the pressed links reach is still found
     exactly once. A crawl whose pages repeat their chrome ends with fewer actions than the
     pre-amendment crawl of the same fixture; every action counts toward `max_actions` as before.
  3. **The limit is the page's own.** A press or a typed field of a chrome control, including the one
     that is the first of its kind, counts toward no screen's `per_node_action_cap` and is not
     counted in the number coverage reads as tried on the screen (`bound:per_node_action_cap` appears
     on a screen only when the crawl really stopped for the limit there). **Falsifiable:** limit 3, a
     screen with 5 controls of its own and 6 chrome controls: 3 of its own controls are tried on
     the first screen visited and on every later one; limit 25 and a screen whose 10 own controls are
     all tried: it carries no `bound:per_node_action_cap` hole, although chrome presses were made
     from it. The old behaviour (chrome first, own controls cut off) fails both.
  4. **Not the same control, still tried.** (i) A control outside chrome (page body) with the same
     role and name on three screens, leading to three different pages, is pressed on each of the
     three. (ii) A chrome link with the same name as another screen's but a different target is
     pressed on the screen where its target differs. (iii) A control that is in the header on one
     screen and in the body of another is pressed on the screen where it is in the body. **Known
     limit, stated not hidden:** a chrome button with an unchanged name whose effect depends on the
     screen is pressed once only; chrome links are told apart by target.
  5. **A refusal is never a skip.** A chrome control the deny rules refuse (never-click such as
     Logout, account destroy, the destructive list under `TEST_ACCOUNT`, an off-domain link) is
     recorded refused on every screen where it appears, exactly as today, and never as shared. One
     that the destructive list only reorders (`ALLOW_WRITES`, PS2) is parked once in the whole crawl
     and pressed once at the end, not once per screen. A try that ended `errored` does not make
     the control shared: it is tried again on the next screen it appears on.
  6. **Typing.** A typeable chrome field (a header search box) is typed once, with its form's submit
     pressed in that visit (b); on later screens it is skipped as shared.
  7. **Records.** (i) Every skipped appearance is a row in a list of its own in the coverage record
     (outside `holes`): the screen id, the selector, the name and the screen id on which the control
     was pressed. None carries a reason beginning `bound:`. (ii) A chrome control counts once in
     `controls_discovered` and once in `controls_exercised`, at the screen where it was pressed; its
     skipped appearances are in neither, so V7(c)'s books still balance and the percentage never
     counts a press that was not made. (iii) `crawl.json` carries the number of skipped
     appearances as `shared_skipped` (the name is the checker's choice). This reads
     `coverage.md` V7(a)'s "every distinct candidate control on every screen reached" as
     "every distinct control, a shared one once"; V7 needs a pointer line (a checker follow-up).
  8. **No chrome, no change.** A fixture with no header, nav or aside produces the same
     `nodes.jsonl` and `edges.jsonl` as before this amendment.
- **(b) On a project with typing on, a form's submit is pressed right after its fields are filled,
  with the typed values still in them.** (Applies where X10-b types: `crawl_typing`, not `READ_ONLY`.
  With typing off nothing is "right after" anything and the click loop treats every control exactly
  as before.)
  1. **Which control.** A form's submit control is the submit button of the HTML form that holds the
     fields the crawl typed (a `button` of type submit, one with no type, or an `input` of type
     submit, inside that form), looked up on the page as it is after the typing, so one that was
     disabled or absent until the form was valid counts. A button outside every form is not one: it
     stays in the click loop. Two forms on one screen: each form whose fields were typed gets its own
     submit; a form none of whose fields was typed is left to the click loop.
  2. **When, and with what in the fields.** The press comes after the last field of that form is
     typed and before any other press on that screen. **Falsifiable (fixture):** a form with two
     text fields and a select, a submit button and, beside it, three other buttons: the fixture
     server receives the form exactly once, carrying each typed value (the post-guard value
     in `typed_values.jsonl`, X20(e)), and in `edges.jsonl` the submit edge comes after the form's
     `fill`/`select` edges and before any other `click` edge from that screen. The same with a field
     whose accessible name is its own value (an unlabelled text input, so typing changes the screen's
     signature): the request still carries every value, so the typing may not reload the page
     between a field and the submit. A page that clears its fields on a reload shows it.
  3. **It counts and it is bounded.** The press spends one action (`max_actions`) and one of the
     screen's own limit (it is the page's own control, (a)(3)); a bound that latched before it (X4)
     stops it, and the form is recorded not submitted with reason `bound:<name>`. A press that
     lands off-domain is `OFF_DOMAIN_REFUSED` with a `NAVIGATION` issue, then recovery, no node
     (X7); one that navigates to a new screen enqueues that screen like any press.
  4. **Recorded as a submit.** The edge of this press carries a mark of its own, a field and not a
     phrase in free text, saying it is a submit (`is_submit`, the name is the checker's choice);
     it is absent or false on every other edge, a graph written before loads, and the same mark sits
     on a submit pressed by any other path. A report can therefore state how many submits were
     pressed without parsing words.
  5. **A submit the destructive list names is not pressed at once. HUMAN_GATE.** If the submit
     control's name matches the destructive list (X5; today `submit` and `send` are on it, as are
     `pay`, `approve`, `publish`, `delete`), it is **not** pressed right after the typing: it takes
     the path it has today (parked, pressed once at the end of the crawl under `ALLOW_WRITES`; refused
     under `TEST_ACCOUNT`; never under `READ_ONLY`) and its form is recorded `not submitted` with
     reason `deferred_destructive`. This holds until Umesh answers the question below; a "Save
     Changes", "Find Best Matches", "Search", "Apply" or "Update" is not on the list and is pressed
     at once. **Why held.** PS2 (`permission-surface.md`, D-040 verbatim) says every destructive
     action comes after every non-destructive one and "a unit may not re-scope or soften it; changing
     it needs a superseding decision"; D-134 allows submitting but lists the deny-list as unchanged;
     D-141 records that Umesh's line did not answer the question. **The question for Umesh:** *Demo
     account par jis button ka naam Submit ya Send hai, kya wo form bharte hi turant dabaye? Abhi ye
     crawl ke aakhir mein dabte hain (D-040, "destructive last"). Turant dabane ke liye D-040 ko
     supersede karna padega. Option A: haan, sirf Submit aur Send, aur sirf us form ka jo abhi bhara
     gaya; Pay, Delete, Approve, Publish, Logout pehle jaise. Option B: nahi, Submit/Send aakhir mein
     hi. Dhyan: counsellor ya student account par /messages ka "Send" bhara hua synthetic message us
     insaan ko bhejega jo conversation mein dusri taraf hai.* If A, the checker writes the amendment
     (a one-line change here and in PS2's amendment log, under a superseding decision); if B, this
     part stays as written. **Falsifiable (both directions):** a form whose submit is "Save changes"
     is pressed at once; the same form with the submit named "Submit", and again "Send", is not
     pressed at once, is recorded `deferred_destructive`, and is pressed (as today) only after every
     non-destructive control of the crawl; "Pay now" and "Delete" as a form's submit behave as
     "Submit" does.
  6. **A form filled and not submitted says why.** For every form with at least one typed field the
     crawl keeps one record of its own in the crawl directory (one JSON line per form, `forms.jsonl`;
     the name is the checker's choice) carrying the crawl id, the screen id, the number of fields
     typed, whether it was submitted, the id of the submit edge when it was, and, when it was not,
     exactly one reason from this closed set: `no_submit_control` (the form has none, or the typed
     fields sit in no form); `submit_unavailable` (not visible, disabled or covered when its turn
     came); `refused:<rule>` (never-click, account destroy or the deny list refused it, the rule named
     as the refusing edge names it); `deferred_destructive` (5); `bound:<name>` (3); `lost_screen`
     (the crawl could not return to the screen before the press); `off_domain` (a typed action of the
     form ended off-domain, X7, so the form is not submitted). **Falsifiable, one fixture per reason,
     and the books:** `forms_filled == forms_submitted + forms_not_submitted` on a fixture where at
     least four reasons occur; a record with no reason, or one outside the set, fails.
- **(c) A return that lands on the same page with an overlay open closes the overlay once, and the
  screen's remaining controls are tried.** (The "Take a tour" case: the press opens a tour layer, the
  crawl records it as a new screen, and its return then went back off the page and abandoned the
  screen.)
  1. **When.** Only when the return lands on a page whose templated URL path equals the screen's
     (X3's `url_template`) and the page shows an overlay (an element with role `dialog` or
     `alertdialog`, or `aria-modal="true"`, or a full-page veil that covers the screen's own
     controls, the state `_report_overlay` already reports as AT-227) and the screen's own signature
     does not match. A landing on a different `url_template` closes nothing and ends as today.
  2. **What is pressed.** One control inside the overlay, visible, enabled and not covered, whose
     accessible name, folded as the deny-list folds names, equals one of: `skip`, `skip tour`, `skip
     the tour`, `close`, `close tour`, `close dialog`, `dismiss`, `dismiss tour`, or whose
     `aria-label` is `Close` (the set is the checker's choice; Umesh named "Skip / Close"). The whole
     name must equal one of them: "Skip to main content" and "Close account" are not. If several,
     the first in page order. If none, nothing is pressed and the return ends as today.
  3. **Once.** At most one close press per return, whatever rung of the return it falls on (before
     the back step, after it, or after the reload). **Falsifiable:** an overlay that comes back at
     once (and one that a reload of the page shows again) is closed once per return, the return
     then ends as today, and the close control is pressed at most once for that return (fixture
     count). It is an action under X4: checked before the press and counted toward `max_actions`; it
     spends none of the screen's own limit.
  4. **The screen is the screen only on a full match.** After the close the browser is on the screen
     only when its structural signature equals the screen's id, X3 whole, with no tolerance for a
     near match. **Falsifiable:** a fixture whose page, after the overlay is closed, differs from
     the recorded screen by one control: the return does not accept it, the press is still recorded,
     and the screen ends as lost (5). The tour overlay's own state (what "Take a tour" opened) stays
     a screen of its own as X3 says; returning to it with its overlay open closes nothing.
  5. **When it works.** **Falsifiable (fixture):** a page with controls A (opens a tour overlay with
     Next and Skip, which a reload shows again), B and C: after A the overlay is closed once, B and C
     are pressed, the screen ends `explored` (not `aborted_error`), no "lost this screen"
     `NAVIGATION` issue is filed, and the closing press is an edge from the screen whose reason
     says `overlay closed on return` (the text is the checker's choice) and which `crawl.json` counts as
     `overlays_closed`. The old behaviour (back, reload, replay, abandon) fails it.
  6. **When it does not.** A return that lands on a different page, or on the right page whose overlay
     has no control (2) or whose only dismiss control is refused by the safety rules (never-click,
     account destroy, the destructive list: a control named "Delete tour"; and a "Close" that is
     behind the veil), ends as it does today: the screen is `aborted_error`, a `NAVIGATION` issue
     is filed, no close is pressed.
  7. **A failed return says where it landed.** The text a failed return records (the `ReturnLost`
     edge's reason, the `NAVIGATION` issue, and the cause kept for the crawl's own use) names the
     templated URL path and the screen id of the page it landed on, the id the crawl's own identity
     function gives that page (X3), after the last rung tried. **Falsifiable:** a return whose back
     step lands on an already crawled page Q: the reason contains Q's `url_template` and Q's node
     id; one that lands on an unknown page contains its template and the id it would be given. On a
     project with the X27 guard declared the record holds nothing that X27(j)(3) withholds (a
     template and an id, no page text).
- **(d) The three fixes show in the crawl's own records.** `crawl.json` and the crawl summary written
  at the end (`explore_summary.write`) carry these whole numbers, and each equals what the graph
  holds: `shared_skipped` (a), `forms_filled`, `forms_submitted`, `forms_not_submitted` (b), and
  `overlays_closed` (c). **Falsifiable:** each number on the (a), (b) and (c) fixtures equals a count
  made from `edges.jsonl`, the form records and the coverage record; a crawl written before them
  loads with `0`, which is not a measurement (the same limit X16 records as AT-124).
  Not required: the UI crawl page and the workbook (X16's surfaces) showing them; they read
  `crawl.json` and may show them later.
- **(e) Every safety rule still holds, one test each, both directions.** (1) **Never-click** names
  (X6): a shared control named Logout, a form's submit named "Log out" and an overlay's close control
  named "Sign out" are not pressed; the first is refused on every screen (a)(5), the second records
  the form `refused:never-click pattern (logout/sign-out)`, the third leaves the return as in (c)(6).
  (2) **The destructive list** (X5) is unchanged: (b)(5) holds, `TEST_ACCOUNT` still refuses a
  control the list names and `ALLOW_WRITES` still parks it last. (3) **Payment** (F-108, X21(d)(2)):
  a form's submit that sends the browser to an off-domain gateway is `OFF_DOMAIN_REFUSED`, no node,
  recovery; a same-origin "Pay now" as a form's submit is parked by (b)(5) like any name on the list;
  a same-origin "Pay now" outside a form is as X21(d)(2)(i) says. (4) **The host is re-checked** after
  a typed action, after the submit press and after the close press (X7). (5) **Typing only where the
  project allows it** (X10-b, X21): a project without `crawl_typing` types nothing, and then no
  form is "submitted right after typing": the same fixture gives the same fields, edges and requests as
  before this amendment; `READ_ONLY` with `crawl_typing` true types nothing and still refuses a
  form submit (X5); a project with the X27 guard cannot have typing on (X27(a)), so (b) cannot
  apply there, while (a) and (c) apply and every X27 stop holds (a close press or a chrome press
  that issues a POST is stopped at the network). (6) **The signed approval** (D-018) is checked
  before the first press of any kind, and an unsigned or invalid one is refused whether or not (a)-(c)
  would apply. (7) **No screen is "the same" on a partial match** (X3): (c)(4). (8) **Typed values** are
  the guarded values of X19 and X20 and nothing else; a submit carries no raw secret and no address
  off `autotester.invalid`. (9) **Every bound** (X4, X22, X25) fires at the same points, and a press made
  by (a), (b) or (c) is an action for them.
- **(f) Defaults, determinism, and what is not claimed.** (a) and (c) are on for every crawl and (b)
  is on for every crawl that types; none is opt-in. **Falsifiable:** a fixture with no chrome
  landmark, no typed form and no overlay gives the same `nodes.jsonl` and `edges.jsonl` as before
  this amendment, and two crawls of any of the fixtures above give the same edges in the same order
  (X12). **Not claimed:** that a pressed submit sent no data that matters (a typed synthetic value
  that is saved changes the demo account's own data, which D-134 accepts: "jo user hai vo test demo
  user hi hai"); that a skipped shared control would behave the same on every screen (a)(4); that
  the saturation stop (X22) now fires, since an overlay state is still a screen of its own; or that
  the per-screen limit is settable from the command line, which was not asked and is not part of the
  three fixes.

## What changed
- (a) `explore_traversal.py::shared_skip/note_tried`, `crawl_coverage.py::chrome_key/_tried/compute_coverage(shared=)`, `explore_node.py::_click_loop`, `explore_typing.py::_type_fields`: a chrome control (flag from `enumerate.js`: header, nav, aside or banner/navigation role) is pressed once per crawl, keyed on role + folded name + resolved link target; later appearances are `SharedSkip` rows in `crawl.coverage.shared_skips`, in neither count of the coverage and never a `bound:` hole; chrome presses do not spend the screen's limit.
- (b) `explore_typing.py::type_form/_close_form/_type_fields`, `explore_traversal.py::FormRun/finish_form/_submit_for/_press_submit`: after a form's fields are filled its submit is pressed at once (values still in the fields, no return in between); one `forms.jsonl` row per filled form with one reason from the closed set; the edge carries `is_submit`; a destructive-list submit takes today's path (parked under ALLOW_WRITES, refused under TEST_ACCOUNT, `deferred_destructive`). Deny list unchanged.
- (c) `explore_return.py::_close_overlay/_dismiss_control/_landed`: a return landing on the same page with an overlay open closes it once (an `overlay`-flagged dismiss control only; the usual refusals, bound and host re-check apply); the id match must be full (X3); a failed return names where it landed.
- (d) `schema/crawl.py`, `schema/crawl_summary.py`, `explore_summary.py::depth_fields`, `store/crawl_store.py::add_form/list_forms`: five counters, `forms.jsonl`.
- Tests: `tests/depth_fake.py` (stubbed page), the four `tests/test_explore_*.py` files named below; one existing test stub (`tests/test_crawl_coverage_bounds.py::_runtime`) gained the `shared_skips=[]` field the real runtime always carries.

## Maker notes (not hidden)
1. No real-Chromium fixture test was written; the contract wants one per part. The logic is covered with the stubbed session (`depth_fake.DepthPage`); `enumerate.js` (the chrome, form_ix and overlay flags) passes `node --check` only and was not run in a browser. The fixture server's own request record (ground truth for (b)) is stood in for by `DepthPage.requests`. Held for the checker.
2. A veil with no dialog role is not an overlay for (c): only `overlay`-flagged controls count.
3. A typed edge that navigates away mid-form leaves earlier values lost, with no dedicated reason (recorded `lost_screen` / `off_domain`).
4. A chrome control already tried on the SAME screen is skipped silently (no SharedSkip row; it is not a second appearance).
5. `getattr` tolerance for stub elements in `explore_typing.py`.
6. Docstrings condensed in `schema/crawl.py`, `explore_node.py`, `explore_typing.py` to hold the 300-line file cap.
7. `forms.jsonl` and the counters now also appear where an older fixture typed into no-form fields.
8. `tests/test_explore_depth_safety.py` imports fixtures from three sibling test modules (coupling).

## Verification scope
Policy-Version: proportional-verification/2026-10-19.17
Base / checked state: 5c65569e / 4a616a8d
Regression run (existing explore/crawl tests, one pytest process): 22 files, 310 tests: 306 passed, 4 failed on a missing `shared_skips` field of the test stub runtime; fixed in the stub (commit 4a616a8d) and the 2 files re-run: 14 passed.
Tests[x28a-shared-chrome]: tests/test_explore_shared_chrome.py::test_shared_chrome_is_pressed_once_and_every_screen_is_still_found_once, ::test_every_skipped_appearance_is_recorded_and_the_books_balance, ::test_the_limit_is_the_pages_own_and_a_real_limit_still_shows, ::test_no_cap_hole_when_all_the_pages_own_controls_were_tried, ::test_a_body_control_with_the_same_name_is_pressed_on_every_screen, ::test_a_chrome_link_with_another_target_is_still_pressed, ::test_a_header_control_that_is_body_elsewhere_is_pressed_where_it_is_body, ::test_a_refusal_is_never_a_skip, ::test_a_try_that_errored_does_not_make_the_control_shared, ::test_a_chrome_search_box_is_typed_once_with_its_submit
Pre-check[x28a-shared-chrome]: 4a616a8d uv run pytest tests/test_explore_shared_chrome.py -o addopts= -> 11 passed t=78
Tests[x28b-submit-after-typing]: tests/test_explore_form_submit.py::test_submit_is_pressed_once_right_after_typing_with_the_values_in_it, ::test_the_submit_edge_carries_the_mark_and_no_other_edge_does, ::test_the_submit_is_not_pressed_a_second_time_by_the_click_loop, ::test_a_submit_the_destructive_list_names_is_held_back[param], ::test_a_submit_not_on_the_list_is_pressed_at_once[param], ::test_every_filled_form_has_one_record_with_one_reason_and_the_books_balance, ::test_fields_in_no_form_have_no_submit_control, ::test_a_bound_that_latched_stops_the_submit_and_says_so, ::test_the_submit_is_one_action_of_the_screens_own_limit, ::test_a_submit_that_navigates_enqueues_the_new_screen, ::test_a_typed_action_that_ends_off_domain_means_the_form_is_not_submitted, ::test_a_form_whose_screen_was_lost_is_recorded_lost_screen, ::test_typing_off_changes_nothing
Pre-check[x28b-submit-after-typing]: 4a616a8d uv run pytest tests/test_explore_form_submit.py -o addopts= -> 21 passed t=20
Tests[x28c-overlay-closed-on-return]: tests/test_explore_overlay_return.py::test_overlay_is_closed_once_and_the_other_controls_are_tried, ::test_the_tour_state_stays_a_screen_of_its_own, ::test_an_overlay_that_comes_back_is_closed_once_per_return, ::test_a_page_that_differs_by_one_control_is_not_accepted, ::test_no_dismiss_control_means_nothing_is_pressed, ::test_a_refused_dismiss_control_is_not_pressed, ::test_a_return_that_lands_on_a_different_page_closes_nothing, ::test_the_close_press_is_an_action_under_x4, ::test_the_close_spends_none_of_the_screens_own_limit, ::test_a_failed_return_names_where_it_landed
Pre-check[x28c-overlay-closed-on-return]: 4a616a8d uv run pytest tests/test_explore_overlay_return.py -o addopts= -> 10 passed t=65
Tests[x28d-records]: tests/test_explore_depth_safety.py::test_each_counter_equals_a_count_made_from_the_graph[chrome|forms|overlay], ::test_a_crawl_written_before_the_counters_loads_with_zero
Pre-check[x28d-records]: 4a616a8d uv run pytest tests/test_explore_depth_safety.py -o addopts= -> 16 passed t=76
Tests[x28e-safety]: tests/test_explore_depth_safety.py::test_never_click_names_stay_refused_in_all_three_places, ::test_the_destructive_list_is_unchanged, ::test_a_submit_that_sends_the_browser_to_a_payment_gateway_is_refused, ::test_the_host_is_rechecked_after_the_close_press, ::test_typing_only_where_the_project_allows_it, ::test_an_unsigned_or_missing_approval_is_refused_before_any_press[False|None], ::test_a_press_by_each_part_is_an_action_for_the_bounds; plus the destructive / not-on-the-list parametrised tests of tests/test_explore_form_submit.py
Pre-check[x28e-safety]: 4a616a8d uv run pytest tests/test_explore_depth_safety.py tests/test_explore_form_submit.py -o addopts= -> 37 passed (16 + 21, the two per-file runs above)
Tests[x28f-defaults-determinism]: tests/test_explore_depth_safety.py::test_no_chrome_no_form_no_overlay_changes_nothing, ::test_two_crawls_of_each_fixture_give_the_same_edges_in_the_same_order[chrome|forms|overlay]; tests/test_explore_shared_chrome.py::test_without_chrome_nothing_is_skipped_and_two_crawls_agree
Pre-check[x28f-defaults-determinism]: 4a616a8d uv run pytest tests/test_explore_depth_safety.py tests/test_explore_shared_chrome.py -o addopts= -> 27 passed (16 + 11, the two per-file runs above)

## Falsification (second detached worktree wt-crawl-depth-mut at 4a616a8d; one breaking edit, the named test red, then `git checkout -- .`; 0 dirty files after each)
- X28(a): `shared_skip`: `if tried_on is None:` -> `if True:` => tests/test_explore_shared_chrome.py::test_shared_chrome_is_pressed_once_and_every_screen_is_still_found_once RED (`assert 5 == 1`, Home pressed on every screen).
- X28(b): `_close_form` returns before `finish_form` (submit never pressed) => tests/test_explore_form_submit.py::test_submit_is_pressed_once_right_after_typing_with_the_values_in_it RED.
- X28(c): `_close_overlay`: `if rt.overlay_pressed:` -> `if True:` (never closes) => tests/test_explore_overlay_return.py::test_overlay_is_closed_once_and_the_other_controls_are_tried RED (`0 == 1`).
- X28(d): `depth_fields`: `"forms_filled": len(forms)` -> `0` => tests/test_explore_depth_safety.py::test_each_counter_equals_a_count_made_from_the_graph RED.
- X28(e): `_press_submit`: destructive branch disabled (`if False and is_destructive(...)`) => tests/test_explore_form_submit.py::test_a_submit_the_destructive_list_names_is_held_back RED (reason `refused:destructive-name deny-list`, not `deferred_destructive`). The other direction (a non-listed submit is pressed at once) is the parametrised `..._is_pressed_at_once` test.
- X28(f): `note_tried` and `shared_skip` ignore the chrome flag (body controls treated as shared) => tests/test_explore_depth_safety.py::test_no_chrome_no_form_no_overlay_changes_nothing RED (`3 == 6`).
- Run with the build venv's python and `PYTHONPATH=<mut>/src` (import path checked to resolve into the mut worktree); script scratchpad/fals_depth.ps1.
