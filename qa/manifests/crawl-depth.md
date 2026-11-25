# Manifest - crawl-depth (D-141; X28(a)-(f))

## Status: checked-PASS
**Fix cycle:** 1
**Close-out:** dual check PASS cycle 1 on code 6a887c5a: coordinator A qa/verdicts/crawl-depth.md (77 stub + 35 live passed, X28(a)-(f) MET) and coordinator B qa/verdicts/crawl-depth.b.md (117 stub + 13 live passed, X28(c) D1 repaired); 2026-11-25.
**Contract:** qa/contracts/explore.md X28 (a)-(f) at commit 5c65569e. D-141, Approved-by Umesh 2026-11-22. Branch wave/crawl-depth, code commit abcdb749 (src last changed in b07c0e4a; the 4a616a8d review Block is answered by fixes 1-8).
Criteria: `x28a-shared-chrome`, `x28b-submit-after-typing`, `x28c-overlay-closed-on-return`, `x28d-records`, `x28e-safety`, `x28f-defaults-determinism`
**Issues addressed:** none
**Tier:** L
**Dual check:** required (X28 is Criticality HIGH: (b) presses submit controls on production test accounts)
dual-trigger: prod-write src/autotester/schema/crawl.py:285
Route: `tick.mjs --route 5c65569e..6faf2c92` and `--route 4b33b425..<merged head>` give the same line: {"floor":"L","dual":true}, rule `prod-write` fired on schema/crawl.py, schema/crawl_summary.py, schema/screen_graph.py.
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
- (c, fix cycle 1) `browser/enumerate.js` `isVeil/inVeil` (l.~224-247), used at the `overlay:` flag (l.~291): a control inside a role-less full-page veil is `overlay`-flagged too.
- (d) `schema/crawl.py`, `schema/crawl_summary.py`, `explore_summary.py::depth_fields`, `store/crawl_store.py::add_form/list_forms`: five counters, `forms.jsonl`.
- Review fixes 1-8 (e4fc3e12, b07c0e4a): lost return after a submit stops the typing; a form's identity is a per-page registry id (`enumerate.js` `__autotesterForms`), not its index; a Cancel-like first button is not the submit; typed values cleared by a mid-form navigation mean no submit (`lost_screen`); `is_submit` marks `SUBMIT_PRESSED` (performed or off-domain) so counts equal the form records; `_close_overlay` refuses an off-domain Close link, never closes on a node that is itself an overlay state, and drains after the close press; `_type_fields` under 50 lines; stubs carry the fields instead of `getattr` tolerance; `enumerate.js` `selectorFor` no longer builds a role selector for an unnamed `<select>` (a defect found by the first real browser run).
- Test files: `tests/depth_fake.py` (stubbed page), `tests/depth_site.py` (recording fixture server on 127.0.0.1), the `tests/test_explore_*.py` files named below, two real-Chromium files; two existing test stubs gained fields the real runtime carries (`shared_skips=[]`, node `elements=[]`).

## Maker notes (not hidden)
1. Real-Chromium fixture tests exist for (a), (b), (c) and (e) (12 tests, files `tests/test_explore_depth_live.py` and `tests/test_explore_depth_live_review.py`; headless Chromium via `BrowserSession`, pages from 127.0.0.1 only, the fixture server's own request record `DepthSite.log` is the ground truth for (b)). (d) and (f) are stub-tested only. This was the first real run of `enumerate.js`; it found one defect (an unnamed `<select>` was selected by a role selector that could never match, a 30 s click timeout), fixed in place with a failing live test first.
2. (Fix cycle 1: SUPERSEDED, see Fix cycle 1 below.) A veil with no dialog role is not an overlay for (c): only `overlay`-flagged controls count.
3. Contract question A: a form whose only submit-like button is Cancel-like (cancel, close, back, go back, reset, clear, discard, dismiss, abort, decline, skip, never mind, no thanks, not now; prefix of the folded name) is recorded `no_submit_control`, nothing is sent (the conservative reading of X28(b)(1) "the submit button of the HTML form"; a Cancel with no type is a submit button to the HTML spec). A checker may rule the other way.
4. Contract question B: typed values lost to a mid-form navigation (the crawl got back to the form with empty fields) are recorded `lost_screen`, the closest reason of the closed set in X28(b)(6); the closed set has no "values lost" reason.
5. Contract question C: a chrome control already tried on the SAME screen is skipped silently, with no `SharedSkip` row (X28(a)(7)(i) lists "every skipped appearance"; the same screen is not a second appearance).
6. The `<header>`, `<nav>`, `<aside>` chrome limit is the stated limit of X28(a)(1) and (a)(4) ("Known limit, stated not hidden: a chrome button with an unchanged name whose effect depends on the screen is pressed once only"); `tests/test_explore_depth_live_review.py::test_a_page_scoped_aside_button_is_shared_by_name_as_the_contract_says` pins it (a `shared_skips` row, not a hole).
7. Findings, not changed: the CR2 replay re-enters a result screen by replaying the edge that found it, which can POST a form a second time (pre-existing; the live /find assertion uses the first hit); `session.py::first_option` ignores an option without a value attribute (outside the unit).
8. Docstrings condensed in `schema/crawl.py`, `explore_node.py`, `explore_typing.py` to hold the 300-line cap; `closed_error`, `crashed_error`, `browser_is_dead` moved from `explore_return.py` to `explore_runtime.py` (re-imported, still importable from `explore_return`) for room.
9. `forms.jsonl` and the counters also appear where an older fixture typed into no-form fields. `tests/test_explore_depth_safety.py` imports fixtures from sibling test modules (coupling), as do the two new files.
10. Doctor: the 2 `docs/SNAPSHOT.md` staleness violations seen at the base were cleared by the merge of master (see the Doctor line in Verification scope for the head).
11. Phase 1b review item 2 (an ERRORED typing edge inside a form), read as REAL: `explore_typing.py::_after_typing` (l.213-234) set `run.cleared` only for a PERFORMED outcome (old l.227) and then called `return_to`; `explore_return.py::return_to` (l.76) skips every rung only when the current url and fingerprint already match (l.97-99), otherwise it closes an overlay, goes back, or reloads the node url (l.100-109), which drops every typed value. An ERRORED (or off-domain) field that left the page elsewhere therefore got the form sent with part of its values. Fixed in place: `explore_return.py` l.92 and l.100 set `rt.return_moved` (`explore_runtime.py` l.127) when `return_to` goes past the first match, `explore_typing.py` l.227-229 sets `run.cleared` on it for any outcome once a value of the form was typed (`run.typed > 0`, phase 1c). Test: `test_an_errored_typing_that_moved_the_page_means_no_submit`; the guard `test_an_errored_typing_that_left_the_page_alone_still_submits` pins that an errored field on an unmoved page does not clear the form.
12. Known limit (not changed, for the coordinator's issue rows): replaying a path that contains a submit posts the form again. `explore_return.py::_replay_discovery` l.196 -> `explore_replay.py::perform` l.213 (re-clicks the edge, after `replay_fills` l.165 refilled the form); replay actions are not checked against the bounds, and a replayed submit is neither marked `is_submit` nor counted in `forms_submitted` / the records.
13. Estimate only (replay count): to make the summary count replayed submits, `perform` (explore_replay.py, 255 lines, +2) increments a new `rt.replayed_submits` when `edge.is_submit` (explore_runtime.py 230, +1); `explore_summary.py::depth_fields` (144, +1) adds it; `schema/crawl_summary.py` (47, +1) holds the number. No `schema/crawl.py` field (it is at the 300 cap), so a summary-only number; about 5 lines in 4 files, fits every cap. Bounding replayed presses is a separate, larger change.
14. Known limit: `browser/session.py::first_option` l.250-257 skips an option with no `value` attribute (`get_attribute` gives None, l.255-256), so a `<select>` whose options carry only text is recorded `no selectable option found`.
15. Known limit: `enumerate.js::formIndex` (l.225-231) is numbered per page life (`window.__autotesterForms`, reset by a reload) while `node.elements` keeps the ids of the first observation, so a form id in a stored node may not name the same form after a reload; and a `button[form=...]` placed outside its form is not seen as that form's submit (`form_ix` l.264 follows the DOM ancestor only).
16. Known limit: old code cannot load records written by new code: the models are `extra="forbid"` (`schema/crawl.py` l.25 and following), and new code writes the counters in `crawl.json` (l.285-289) and the summary, and `is_submit` in `edges.jsonl`. Records written before (no counters) load with zero, pinned by `test_a_crawl_written_before_the_counters_loads_with_zero`.
17. Phase 1c review items fixed in this round (read-only review of c20af233..8e2286b7, each finding checked by a skeptic): (1) BLOCK, `test_a_submit_typed_dismiss_button_is_not_marked_a_submit` ran under READ_ONLY, where `explore_safety.py::deny_reason` l.127 refuses a `type=submit` control, so `_close_overlay` (explore_return.py l.168-171) never pressed and the test could not reach its assertion; it now runs under `typing_policy()` (TEST_ACCOUNT), with the READ_ONLY sibling `test_a_read_only_policy_refuses_a_submit_typed_dismiss_button` pinning the refusal; (2) `explore_typing.py::_after_typing` l.227 set `cleared` on a move even when nothing of the form was typed yet (a first field that errored after moving the page blocked the form as `lost_screen`); it now counts the move only when `run.typed > 0` (test `test_an_errored_first_field_that_moved_the_page_does_not_block_the_submit`). Commits: tests 42e032cb, fix c7ec218b. Nothing run.

## Fix cycle 1 (dual check cycle 0: coordinator B FAIL D1, coordinator A BLOCKED-PROCESS)
- D1 fixed at `src/autotester/browser/enumerate.js` `isVeil` / `inVeil` (l.~224-247) and the `overlay:` flag (l.~291). Python side unchanged: `explore_return.py::_dismiss_control` already keys on `el.overlay`. Contract X28(c)(1) reads "a full-page veil that covers the screen's own controls". Reading implemented (the narrowest one B's probe covers): an element, or an ancestor of the control, that is `position` fixed or absolute, spans the whole viewport, and has at least one control of the page that is NOT inside it lying under it at that control's centre (`elementFromPoint`). The dialog / alertdialog / aria-modal paths are untouched (OR-ed).
- Ambiguity named (no wider guess made): the contract does not say what "full-page" and "covers" measure. Not covered by this reading: a veil that is `position: sticky`, one smaller than the viewport, a veil that covers no control, a veil whose cover is only partial (a corner modal without role), and a veil whose covered controls are all outside the viewport. A full-page app shell that holds every control covers none, so it is not a veil.
- Test (red then green): `tests/test_explore_depth_live.py::test_an_overlay_met_on_return_is_closed_once_and_the_rest_is_tried[roleless-veil]` (the (c)(5) tour fixture, same page and same Skip button, the veil div without `role` and `aria-modal`; the `[dialog]` case is the old test, unchanged). On the old `enumerate.js`: `1 failed, 1 passed` (`assert ('next' == 'skip'`: the screen was abandoned, the first beacon was Next from the tour's own screen). On the fix: `2 passed`.
- Left for the checker's ledger, NOT fixed here: P2 (replay of a submit edge re-POSTs, unbounded and uncounted; notes 12-13), P3 (the dispatched `suite_lock.py run --slots 2` does not exist; the form is `suite_lock.py run --repo <dir> -- <cmd>`), P4 (the dual-trigger line cites `schema/crawl.py:285`, a counter field, not the write path), P5 (X28(e)(8) has no dedicated test; no `Sibling:` lines; affected-set tool reports integration-required).

## Verification scope
Round: 2 files, 1 criteria, est 30 min — fix cycle 1 (src/autotester/browser/enumerate.js, tests/test_explore_depth_live.py), criterion X28(c): red-then-green of the role-less veil test, stub and live regression on the touched surface, one falsification of X28(c), ruff, doctor. Earlier round (cycle 0): 7 files, 6 criteria, phase 2: red-then-green of the 8 new form-review tests, six per-criterion falsifications on the head, no new code
Policy-Version: proportional-verification/2026-11-22.19
Merged with master 4b33b425 (synthetic-guards, store-public-keys, advice-collector-fix) in 8bb075a0, clean; both sides changed `explore_typing.py::_type_one` in different hunks, auto-merged, both kept. Merged again with master a42eaf0e in e77c3ee0, clean (changes: docs/DECISIONS.md, qa/checkpoints/baseline-reds.md, qa/manifests/session-store-clock.md, tests/session_store_support.py; no `src/` file).
Phase 2 (this round) ran on e77c3ee0 (the head; `src/` is identical in the manifest commit that follows it). The new tests of tests/test_explore_form_review.py are RED on the old source and GREEN on the head: on `src` of 9148da18 (before the four review fixes, tests of the head, private copy) 4 failed, 12 passed: test_an_untyped_refused_field_does_not_poison_the_next_form, test_an_errored_typing_that_moved_the_page_means_no_submit, test_a_submit_press_that_errored_is_not_pressed_again, test_a_submit_typed_dismiss_button_is_not_marked_a_submit; on `src` of 58a3aad3 (before c7ec218b) 1 failed, 15 passed: test_an_errored_first_field_that_moved_the_page_does_not_block_the_submit; on the head all 16 pass (inside the 558). The others are guards or stay green by design (test_an_errored_typing_that_left_the_page_alone_still_submits, test_a_read_only_policy_refuses_a_submit_typed_dismiss_button).
Regression on the head: 40 stub files (`tests/test_explore_*.py` except the two live-depth files, plus `test_crawl_coverage*.py`, `test_crawl_toggle_coverage.py`, `test_crawl_stop_rules_review.py`, `test_crawl_record_gaps.py`, `test_store_crawl.py`): 558 passed in 1363 s. Live depth files: 12 passed in 400 s. One pytest process at a time under `suite_lock.py`; the two long lock waits were other builders' suites.
Route on the head: `tick.mjs --route a42eaf0e..e77c3ee0` and `--route 4b33b425..e77c3ee0` both give {"floor":"L","dual":true} (rule `prod-write` on schema/crawl.py, crawl_summary.py, screen_graph.py).
Base / checked state: 5c65569e / abcdb749 (final code commit; `src/` last changed in b07c0e4a, b42c374f and abcdb749 only reformat tests)
Memory-gated runs (one pytest process at a time; the 4000 MB gate was lowered by the conductor to 1500 MB, 2500 MB with Chromium); free commit at each start is in the lines below.
Regression (existing explore/crawl tests, one pytest process, on b07c0e4a): 40 files (`tests/test_explore_*.py` except the three live files, plus `test_crawl_coverage*.py`, `test_crawl_toggle_coverage.py`, `test_crawl_stop_rules_review.py`, `test_crawl_record_gaps.py`, `test_store_crawl.py`): 537 passed. The first run of the 29-file set had 405 passed, 3 failed (a stub node without `elements`; a reason order in `_submit_for`): both fixed in b07c0e4a.
Ruff on 6a887c5a (fix cycle 1): `uv run ruff check src tests scripts` -> All checks passed!
Doctor on 6a887c5a (fix cycle 1): `uv run autotester doctor` -> 2 violations, both `docs/SNAPSHOT.md` (`stale-generated`, `stale-committed`), identical with the fix stashed; nothing else; enumerate.js 296 lines (cap 300), `isVeil` 15 and `inVeil` 7 lines.
Ruff on e77c3ee0: `uv run ruff check src tests scripts` -> All checks passed!
Doctor on e77c3ee0: `uv run autotester doctor` -> exit 1 on `stale-generated` and `stale-committed: docs/SNAPSHOT.md` only; a42eaf0e itself (private extracted copy) reports the same `stale-generated` finding, and master's working tree carries an uncommitted `docs/SNAPSHOT.md`; no design-rule violation (file <= 300, function <= 50) from this unit; the rest is known-disputed and advisory citation lines, non-blocking. Not regenerated here (a generated file master is changing).
Line counts on c7ec218b (unchanged by the merge of a42eaf0e, which touched no src) (files at 290 or more that this unit touches): schema/crawl.py 300, explore_node.py 300, screen_graph.py 299, explore.py 299, explore_traversal.py 298, explore_typing.py 294 (explore_return.py 284, explore_runtime.py 230); longest touched functions by AST: _click_loop 48, _type_one 48, _close_overlay 47, return_to 46, compute_coverage 49.
Tests[x28a-shared-chrome]: tests/test_explore_shared_chrome.py::test_shared_chrome_is_pressed_once_and_every_screen_is_still_found_once, ::test_every_skipped_appearance_is_recorded_and_the_books_balance, ::test_the_limit_is_the_pages_own_and_a_real_limit_still_shows, ::test_no_cap_hole_when_all_the_pages_own_controls_were_tried, ::test_a_body_control_with_the_same_name_is_pressed_on_every_screen, ::test_a_chrome_link_with_another_target_is_still_pressed, ::test_a_header_control_that_is_body_elsewhere_is_pressed_where_it_is_body, ::test_a_refusal_is_never_a_skip, ::test_a_try_that_errored_does_not_make_the_control_shared, ::test_a_chrome_search_box_is_typed_once_with_its_submit — the chrome-once, own-limit, refusal and typing rules of (a), stub plus the two header/body browser tests below
Pre-check[x28a-shared-chrome]: e77c3ee0 uv run pytest <the 40 stub files> -o addopts= -p no:cacheprovider -> 558 passed t=1363 blobs=tests/test_explore_shared_chrome.py:82ad156 (this criterion's file: 11 tests, all within one run of 40 stub files (558 tests, merged head); the live file is the Browser line above)
Browser[x28a-shared-chrome]: tests/test_explore_depth_live.py::test_a_header_button_is_really_pressed_once_across_five_screens, ::test_a_body_button_with_the_header_buttons_name_is_pressed_on_every_page; tests/test_explore_depth_live_review.py::test_a_page_scoped_aside_button_is_shared_by_name_as_the_contract_says (pins the header/nav/aside limit of (a)(1) and (a)(4))
Tests[x28b-submit-after-typing]: tests/test_explore_form_submit.py::test_submit_is_pressed_once_right_after_typing_with_the_values_in_it, ::test_the_submit_edge_carries_the_mark_and_no_other_edge_does, ::test_the_submit_is_not_pressed_a_second_time_by_the_click_loop, ::test_a_submit_the_destructive_list_names_is_held_back[param], ::test_a_submit_not_on_the_list_is_pressed_at_once[param], ::test_every_filled_form_has_one_record_with_one_reason_and_the_books_balance, ::test_fields_in_no_form_have_no_submit_control, ::test_a_bound_that_latched_stops_the_submit_and_says_so, ::test_the_submit_is_one_action_of_the_screens_own_limit, ::test_a_submit_that_navigates_enqueues_the_new_screen, ::test_a_typed_action_that_ends_off_domain_means_the_form_is_not_submitted, ::test_a_form_whose_screen_was_lost_is_recorded_lost_screen, ::test_typing_off_changes_nothing, tests/test_explore_form_review.py::test_a_screen_lost_after_a_submit_stops_the_typing, ::test_a_cancel_like_button_before_the_save_is_not_the_submit[param], ::test_a_form_with_only_a_cancel_like_button_has_no_submit_control, ::test_a_value_lost_to_a_mid_form_navigation_means_no_submit, ::test_an_off_domain_submit_is_marked_as_a_submit_like_its_record_says, ::test_an_untyped_refused_field_does_not_poison_the_next_form, ::test_an_errored_typing_that_moved_the_page_means_no_submit, ::test_an_errored_typing_that_left_the_page_alone_still_submits (a guard, green before and after the fix), ::test_a_submit_press_that_errored_is_not_pressed_again, ::test_a_submit_typed_dismiss_button_is_not_marked_a_submit (TEST_ACCOUNT policy), ::test_a_read_only_policy_refuses_a_submit_typed_dismiss_button (the READ_ONLY sibling: no close edge), ::test_an_errored_first_field_that_moved_the_page_does_not_block_the_submit — submit right after typing, the reason set, the books and the review cases of (b)
Pre-check[x28b-submit-after-typing]: e77c3ee0 uv run pytest <the 40 stub files> -o addopts= -p no:cacheprovider -> 558 passed t=1363 blobs=tests/test_explore_form_submit.py:78cab61,tests/test_explore_form_review.py:6359d02 (30 tests of the two files, all within one run of 40 stub files (558 tests, merged head))
Browser[x28b-submit-after-typing]: tests/test_explore_depth_live.py::test_the_server_receives_the_form_once_with_every_typed_value, ::test_an_unlabelled_field_is_not_lost_between_typing_and_the_submit; tests/test_explore_depth_live_review.py::test_a_screen_the_submit_took_away_stops_the_typing, ::test_a_form_inserted_above_does_not_change_which_submit_is_pressed, ::test_the_save_is_pressed_not_the_cancel_that_comes_first, ::test_a_form_whose_values_a_navigation_cleared_is_not_submitted
Tests[x28c-overlay-closed-on-return]: tests/test_explore_overlay_return.py::test_overlay_is_closed_once_and_the_other_controls_are_tried, ::test_the_tour_state_stays_a_screen_of_its_own, ::test_an_overlay_that_comes_back_is_closed_once_per_return, ::test_a_page_that_differs_by_one_control_is_not_accepted, ::test_no_dismiss_control_means_nothing_is_pressed, ::test_a_refused_dismiss_control_is_not_pressed, ::test_a_return_that_lands_on_a_different_page_closes_nothing, ::test_the_close_press_is_an_action_under_x4, ::test_the_close_spends_none_of_the_screens_own_limit, ::test_a_failed_return_names_where_it_landed, ::test_an_off_domain_close_link_is_not_pressed, ::test_nothing_is_closed_when_the_screen_returned_to_is_itself_an_overlay, ::test_the_close_press_is_drained_before_the_next_action — the close-once return ladder, the full-match rule, the refusals and the review cases of (c) (an overlay-close press is never marked a submit: tests/test_explore_form_review.py::test_a_submit_typed_dismiss_button_is_not_marked_a_submit and ::test_a_read_only_policy_refuses_a_submit_typed_dismiss_button, listed under x28b)
Pre-check[x28c-overlay-closed-on-return]: 6a887c5a uv run python D:/ai_os/.claude/skills/checker/tools/suite_lock.py run --repo <wt> -- uv run pytest tests/test_explore_depth_safety.py tests/test_explore_form_review.py tests/test_explore_form_submit.py tests/test_explore_overlay_return.py tests/test_explore_return_determinism.py tests/test_explore_shared_chrome.py tests/test_explore_typing_guards.py tests/test_observe.py tests/test_enumerate_wrapper_name.py tests/test_crawl_coverage_bounds.py -> 127 passed t=326 blobs=tests/test_explore_overlay_return.py:704b6a4 (10 stub files, no tour/veil stub changed; the veil clause is judged in the browser: the Browser[x28c] test, run as Pre-check[X28(c) veil] below)
Pre-check[X28(c) veil]: 6a887c5a uv run python D:/ai_os/.claude/skills/checker/tools/suite_lock.py run --repo <wt> -- uv run pytest tests/test_explore_depth_live.py::test_an_overlay_met_on_return_is_closed_once_and_the_rest_is_tried -> 2 passed t=41 blobs=tests/test_explore_depth_live.py:21e4745,src/autotester/browser/enumerate.js:e1b6636 (headless Chromium, 127.0.0.1 only; [dialog] and [roleless-veil]; red on the old enumerate.js: 1 failed, 1 passed)
Browser[x28c-overlay-closed-on-return]: tests/test_explore_depth_live.py::test_an_overlay_met_on_return_is_closed_once_and_the_rest_is_tried[dialog|roleless-veil] (the role-less full-page veil of (c)(1), fix cycle 1, D1); tests/test_explore_depth_live_review.py::test_the_tour_step_returned_to_is_not_closed_over
Tests[x28d-records]: tests/test_explore_depth_safety.py::test_each_counter_equals_a_count_made_from_the_graph[chrome|forms|overlay], ::test_a_crawl_written_before_the_counters_loads_with_zero — each counter equals a count made from the graph (d)
Pre-check[x28d-records]: e77c3ee0 uv run pytest <the 40 stub files> -o addopts= -p no:cacheprovider -> 558 passed t=1363 blobs=tests/test_explore_depth_safety.py:ca2c036 (16 tests, within one run of 40 stub files (558 tests, merged head); stub only)
Tests[x28e-safety]: tests/test_explore_depth_safety.py::test_never_click_names_stay_refused_in_all_three_places, ::test_the_destructive_list_is_unchanged, ::test_a_submit_that_sends_the_browser_to_a_payment_gateway_is_refused, ::test_the_host_is_rechecked_after_the_close_press, ::test_typing_only_where_the_project_allows_it, ::test_an_unsigned_or_missing_approval_is_refused_before_any_press[False|None], ::test_a_press_by_each_part_is_an_action_for_the_bounds; plus the destructive / not-on-the-list parametrised tests of tests/test_explore_form_submit.py — every safety rule of (e), both directions, plus the destructive and not-on-the-list submits
Pre-check[x28e-safety]: e77c3ee0 uv run pytest <the 40 stub files> -o addopts= -p no:cacheprovider -> 558 passed t=1363 blobs=tests/test_explore_depth_safety.py:ca2c036,tests/test_explore_form_submit.py:78cab61 (46 tests of the two files, within one run of 40 stub files (558 tests, merged head))
Browser[x28e-safety]: tests/test_explore_depth_live.py::test_a_destructive_submit_and_a_gateway_submit_are_not_followed
Tests[x28f-defaults-determinism]: tests/test_explore_depth_safety.py::test_no_chrome_no_form_no_overlay_changes_nothing, ::test_two_crawls_of_each_fixture_give_the_same_edges_in_the_same_order[chrome|forms|overlay]; tests/test_explore_shared_chrome.py::test_without_chrome_nothing_is_skipped_and_two_crawls_agree — no-chrome-no-change and two-crawls-agree of (f)
Pre-check[x28f-defaults-determinism]: e77c3ee0 uv run pytest <the 40 stub files> -o addopts= -p no:cacheprovider -> 558 passed t=1363 blobs=tests/test_explore_depth_safety.py:ca2c036,tests/test_explore_shared_chrome.py:82ad156 (27 tests of the two files, within one run of 40 stub files (558 tests, merged head); stub only)
Pre-check[browser a,b,c,e]: 6a887c5a uv run python D:/ai_os/.claude/skills/checker/tools/suite_lock.py run --repo <wt> -- uv run pytest tests/test_explore_depth_live.py tests/test_explore_depth_live_review.py tests/test_explore_modal.py tests/test_explore_live.py tests/test_explore_login_spa_live.py tests/test_unauth_menu_live.py -> 35 passed t=628 blobs=tests/test_explore_depth_live.py:21e4745,tests/test_explore_depth_live_review.py:e7403e4,src/autotester/browser/enumerate.js:e1b6636 (headless Chromium, 127.0.0.1 only; the two depth files give 13 of the 35 tests)

## Falsification (one per criterion, re-made on the head e77c3ee0; each mutant in a private `git archive` copy of src, tests, scripts and pyproject.toml outside the repo, green before, one breaking edit, red after, file restored; the build worktree stayed clean; script scratchpad/fals.py under `suite_lock.py`; python of the build venv with PYTHONPATH=<copy>/src)
- X28(a): `explore_traversal.py::shared_skip` `if tried_on is None:` -> `if True:` => tests/test_explore_shared_chrome.py::test_shared_chrome_is_pressed_once_and_every_screen_is_still_found_once green (1 passed), then RED (1 failed).
- X28(b): `explore_typing.py::_close_form` `return typed` added ahead of `return typed + explore_traversal.finish_form(` => tests/test_explore_form_submit.py::test_submit_is_pressed_once_right_after_typing_with_the_values_in_it green (2 passed), then RED (`[False]` failed).
- X28(c): `explore_return.py::_close_overlay` `if rt.overlay_pressed:` -> `if True:` => tests/test_explore_overlay_return.py::test_overlay_is_closed_once_and_the_other_controls_are_tried green (1 passed), then RED (1 failed).
- X28(d): `explore_summary.py::depth_fields` `"forms_filled": len(forms)` -> `0` => tests/test_explore_depth_safety.py::test_each_counter_equals_a_count_made_from_the_graph green (3 passed), then RED (the [forms] case; 1 failed, 1 passed, stopped at the first failure).
- X28(e): `explore_traversal.py::_submit_for` `if is_destructive(...)` -> `if False and is_destructive(...)` => tests/test_explore_form_submit.py::test_a_submit_the_destructive_list_names_is_held_back green (4 passed), then RED (the [Submit] case failed).
- X28(f): `shared_skip` and `note_tried` treat every control as chrome (`if el.chrome else None` -> `if True else None`; `if el.chrome and outcome` -> `if True and outcome`) => tests/test_explore_depth_safety.py::test_no_chrome_no_form_no_overlay_changes_nothing green (1 passed), then RED (1 failed).
- X28(c) veil clause (fix cycle 1, on 6a887c5a; copy of src, tests, scripts, pyproject.toml under the session scratchpad, outside the repo; python of the build venv with PYTHONPATH=<copy>/src): `enumerate.js` `overlay:` flag `inVeil(el, elements),` -> `false,` => tests/test_explore_depth_live.py::test_an_overlay_met_on_return_is_closed_once_and_the_rest_is_tried green before the edit (2 passed), RED with it (`[roleless-veil]` failed, `assert ('next' == 'skip'`; `[dialog]` passed), file restored (byte-identical to the build tree) and GREEN again (2 passed). Copy runs were not under suite_lock (done while no other pytest of mine ran; one process at a time).
- Every criterion has a non-browser falsifier; none rests on a browser test alone.
- Red against the pre-fix source (`src` of 25910a7b, the tests of abcdb749, same copy method): the new stub tests (tests/test_explore_form_review.py, tests/test_explore_overlay_return.py) are RED (a form typed after the screen was lost: `['#ay'] == []`; the Cancel pressed as the submit: `'#sc' == '#sx'`); the new browser tests (tests/test_explore_depth_live_review.py) are RED: the second form typed after the screen was lost (`#second-q` fill timed out at 30 s), the Cancel pressed before the Save (`assert 1 < 0`), a form with cleared values submitted (`assert (not True)`). Pass/fail counts of these two runs were not kept (the output filter kept the first six matching lines).
