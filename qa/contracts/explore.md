# Contract — EXPLORE stage (the bounded BFS crawl)

**Covers:** goal tasks T-140 (B1 observation primitives), T-141 (B2 identity + crawl schema),
T-142 (B4 safety layer), T-143 (B3 the crawl stage itself).
**Owner:** /checker. **Criticality:** HIGH — this is the only code in the repo that decides on
its own what to click, and it does so in a real, usually logged-in browser against a production
product. Every other stage replays what a human authored.
**Depends on:** `core-invariants.md` (all), `browser-and-secrets.md` (B5-B9),
`execute.md` **E5 — explicitly preserved, never amended by this contract** (see X1).
**Authorized by:** D-015 (the stage and its file layout) and D-016 (the safety matrix). Amended
under D-029 (X10-b), D-118 (X12 guidance carve-out), and D-134, D-135, D-136 (2026-11-14: typing on
declared test accounts X21, AI-written typed values X19-X20, the saturated stop X22, memory safety
X23-X25; X4, X5, X10-b, X12 and X18(e) amended in place), and D-137 (2026-11-22 fold: X21(a) and
(d)(2), X19(l)-(n), X20(g)-(k), X23 note, X26), and D-138 and D-139 (2026-11-22: X27, the opt-in
view-only guard), and D-140 (2026-11-22: X27(o) case runs refused on a guarded project, X27(p)
out-of-limit requests stopped at the network; X27(a), (d), (h), (i), (j), (m), (n) amended in place),
and D-141 (2026-11-22: X28, the three crawl-depth fixes: shared page chrome pressed once, a filled form's
submit pressed right after its fields, an overlay met on return closed once; X10-b's last paragraph
amended; one point held for Umesh in X28(b)(5)), and D-142 (2026-11-23: X29, a crawl started on the
deployed site runs in the background, one at a time, and can be stopped; X4 and X18(e) amended in
place for the new stop reason `stopped_by_user`; the "background crawling from the UI" no-fire line
removed), and D-155 (2026-11-25: X30, a crawl started from the site has no screen, action, depth or
time limit of its own and ends when nothing new is found; X22(h)-(i) and X25(f) added; X4, X25(b),
X29(e)(2)-(3), (j)(3) and (k) amended in place), and D-157 (2026-11-25: the nothing-new stop count N
defaults to off, X22(h), X29(e)(2), X30(a), (b), (f) amended in place; X22(j) added, the summary's longest
nothing-new streak that was followed by a new screen).

## Purpose

Discover a product's screens without being told they exist: open `base_url`, enumerate the
interactive controls, click the safe ones, fingerprint wherever that lands, and repeat
breadth-first until a bound stops it — producing a screen graph on disk plus the problems noticed
on the way.

`execute.md` E5 says `run_case` "performs exactly the actions in `case.steps` — it never invents
an extra click, submit, or navigation." A crawler is by definition the invention of clicks. Rather
than weaken E5, D-015 puts the invention in one place, under this contract, with brakes. **E5
remains the rule for `run_case`; this contract is the single, bounded exception, and it is an
exception about *clicking*, never about *typing* (X10).**

The prior attempt at this failed five specific ways — URL-only identity (every SPA state
invisible), an LLM-text stop condition that never fired, `beforeunload` dialog traps, analytics
noise reported as product bugs, and "coverage" that only meant the script ran. X3, X12, X8, X9
and the B5 coverage work exist against exactly those.

## Criteria

### X1 — E5 stays intact; this is the only stage that invents an action
`stages/explore.py` is the sole module permitted to originate a click or navigation the human did
not author. `run_case` is unchanged in behaviour and its contract is unamended. The explorer calls
`run_case` for exactly one thing: the human-authored login bootstrap case.
**Verify:** `execute.py` and `execute.md` are absent from the unit's diff; `grep -n run_case
src/autotester/stages/explore.py` shows one call site, inside `_bootstrap_login`.

### X2 — Every browser touch goes through `browser/`
No `playwright` import and no `.page.` access anywhere in `src/autotester/` outside `browser/`.
The explorer composes `BrowserSession` methods; it never reaches past them.
**Verify:** `tests/test_actuator_chokepoint.py`, and the grep above returning nothing.

### X3 — Screen identity is structural
A `ScreenNode` id is a pure function of `(templated URL path, structural signature of the visible
non-row interactive elements)` — never URL alone, never a model's free-text description. Two list
pages differing only in row data are ONE screen; two states at one URL offering different controls
are TWO. The same page always yields the same id, whenever it is visited. One recorded
exception (2026-10-29): pressing a button/switch named collapse/expand/toggle/show/hide + sidebar /
side nav / navigation menu at an unchanged `url_template` is recorded SAME_SCREEN, not a new node
(`screen_identity.same_screen`); ids and `structural_signature` are unchanged.
**Verify:** `/students/1/` and `/students/2/` collapse to a single `/students/{id}` node, and the
same-URL filter toggle produces a second `/` node — both against a real browser.

### X4 — Bounds fire, and name themselves
`max_screens`, `max_actions`, `wall_clock_s` and `max_depth` each actually end the crawl, and the
one that fired is named in `Crawl.stop_reason`. Bounds are checked before every node and before
every action, so a bound cannot be overshot by a whole node. A crawl always terminates and always
records why. **Amended 2026-11-14 (D-134, D-136):** `CrawlBounds` has two further fields, both
`0` = off so every existing caller is unchanged: `min_free_memory_mb` fires as a bound (X25,
reported as a bound, never as completed), and `stop_after_no_new` ends the crawl as a COMPLETED
`saturated` stop (X22) — it is the one `CrawlBounds` field whose firing is NOT a bound firing, and
it never reads as one. Both are checked at the same points as every other bound (before every node
and before every action). When a stop reason is a crash, it names where (X23). **Amended 2026-11-23
(D-142, X29):** a stop the person pressed ends the crawl with `stop_reason == "stopped_by_user"`,
read at the same points; it is a stop, not a bound firing and not a completion (reported as
`STOPPED_BOUND`, never success, X29(g)), and a counter bound or `low_memory` reached at the same
check is the one named. **Amended 2026-11-25 (D-155, X30):** on a crawl started from the site `max_screens`
and `max_depth` may be absent (`None`, no limit, X30(c)); the crawl still always terminates, because its
actions and its wall clock are always finite there (X30(b)).
**Verify:** one test per bound, wall-clock driven by an injected clock rather than real sleeping;
`min_free_memory_mb` and `stop_after_no_new` each have their own tests under X25 and X22, and both
at `0` leave a crawl byte-identical to one built before the fields existed.

### X5 — `write_policy` is enforced — the D-016 matrix
The first runtime enforcement of `Project.write_policy`, as an INNER guard inside Umesh's outer
boundary (the test account's own permissions):

| policy | destructive-name deny-list | form submits | typing |
|---|---|---|---|
| `READ_ONLY` | ON | never clicked | never |
| `TEST_ACCOUNT` | ON | allowed | allowed (X10-b only: synthetic values, gated run; a production target also needs X21) |
| `ALLOW_WRITES` | OFF | allowed | allowed (X10-b only: synthetic values, gated run; a production target also needs X21) |

**Verify:** against a real browser, a Delete-labelled control is never clicked under `READ_ONLY`
and IS clicked under `ALLOW_WRITES` — the same fixture, both directions. The typing column is
X10-b's, not D-016's original: it widens only under the four X10-b conditions and is otherwise
"never", exactly as the base row read before the amendment. **Amended 2026-11-14 (D-134):** the
only change to the table is the production clause in the typing column; the deny-list column, the
form-submit column and the `READ_ONLY` row are byte-unchanged, and `READ_ONLY` still never types
whatever `crawl_typing` says (X10-b condition 1).

### X6 — Session-ending controls are never clicked, at any policy
Logout/sign-out is refused under every `write_policy`, including `ALLOW_WRITES`, and the refusal
is checked against the module-level baseline, not against an overridable policy field — no
configuration can narrow it, only widen it (AT-092). An unnamed non-link control is skipped and
counted, never clicked blind (D-004: a rule decides only where it is certain).

**Known and accepted limitation (D-016, not a defect to re-raise):** the deny-list matches on a
control's *name*. A destructive control the list does not name IS clicked — verified live: a
button relabelled "Obliterate" was clicked and reached the delete sentinel. D-016 accepts this
deliberately, because the real boundary is what the test account is permitted to do. Widening the
pattern set is maintenance, not a contract violation.

**Known OPEN gap against this criterion:** `AT-093` — `Log-Out`, `LOG_OUT`, `Log.Out` and
`Sign-Out` are NOT denied, because the never-click patterns tolerate only `\s`/`\w` between the
two words. Re-verified live at T-143. X6 is therefore **not** clean today for
punctuation-separated labels; this must close before the explorer is pointed at a real product
(T-145).

### X7 — The host is re-checked after EVERY action
Not only on `goto`. A click that navigates off-domain is caught by re-checking
`session.current_url()` after the action completes — the case plain destination-checking on
navigation never saw. A refusal produces an `OFF_DOMAIN_REFUSED` edge plus a `NAVIGATION` issue,
and then recovery (back → the node's own URL → `base_url`), never a silent continue. No node is
ever created from an off-domain page.

### X8 — Dialog circuit breaker
Every JS dialog is recorded. `beforeunload` is accepted; every other dialog is dismissed. More
than `dialog_repeat_limit` dialogs on one node aborts that node — and the crawl continues with the
rest of the frontier rather than hanging. The prior attempt was permanently trapped here.

### X9 — Third-party noise is not a product issue
A failed request becomes a `CrawlIssue` only when the host is first-party. Declared analytics and
tracker hosts are dropped entirely; any other third party is tallied as noise and never reported
as a bug. A first-party 404 IS an issue.

### X10 — Nothing is typed, except synthetic values under X10-b
**X10 (base, unchanged in force everywhere else):** the explorer never calls `fill`,
`select_option`, or `upload`. It does not invent form data, ever. The only typing that happens on
a crawl is the human-authored login case executed through `run_case`. This is the hard half of
X1's exception: the explorer may invent a *click*, never a *value*.
**Verify:** `grep -n 'fill\|select_option\|upload' src/autotester/stages/explore*.py` returns
nothing outside `explore_typing.py` and the FILL/SELECT handling named below.

**X10-b (the D-029 exception, narrow and four-conditioned):** the typing pre-pass
`stages/explore_typing.py::type_form` may additionally type into post-login form fields ONLY
when ALL FOUR hold, each alone being a refusal:
1. **policy** — the run's `SafetyPolicy.write_policy` is `TEST_ACCOUNT` or `ALLOW_WRITES` AND
   `SafetyPolicy.synthetic_typing` is explicitly `True` for that run (`typing_allowed` is the
   one boolean; default OFF keeps X10 exactly as it was for every existing caller; the entry
   points set it from the project's own `crawl_typing` declaration, X21);
2. **synthetic values only** — every value is synthetic and non-PII. **Amended 2026-11-14
   (D-135):** with no provider supplied (the default) every value comes from
   `stages/synthetic_values.py`, the fixed, deterministic generator keyed on the field's own
   name/selector (no provider, no clock, no randomness — X12's determinism extends to what is
   typed); with a typing-values provider supplied, the values come from the one per-form call of
   X19 under the guards of X20, and the rule table is that call's fallback. In both cases the
   typed value is repeatable through X20's cache and per-edge record, not through the generator;
3. **non-production target, or a declared test account** — the run's `RunApproval` names a
   dev-environment target (`production: false`), per the live-crawl gate answer (Pathlynks dev,
   2026-09-21). **Amended 2026-11-14 (D-134 rule 1):** OR the target is production and the project
   declares `crawl_typing` (X21). A production target without that declaration is refused exactly
   as before;
4. **non-destructive** — password-named fields are never typed (`typing_target_allowed`), an
   upload is never performed, and the standing never-click (X6) and deny-list (X5) guards are
   unchanged: typing widens nothing else.

Typed actions are first-class crawl actions: each records an edge (`FILL`/`SELECT`,
`SAME_SCREEN` or `NAVIGATED`) and counts toward `max_actions` and the per-node cap (X4 binds
typing exactly as it binds clicks). The click loop still runs after the pre-pass, so a filled
form's submit is exercised under the same X5 matrix as before. **Amended 2026-11-22 (D-141):** a
filled form's submit is no longer left to the click loop: it is pressed right after the form's fields
(X28(b)), under the same X5 matrix and the same typing gate. The verify grep's exception is
exactly `explore_typing.py` — no other module may import or re-implement the typing behaviour
(one concept, one place).

### X11 — Artifacts are incremental, human-readable, and survive a crash
Nodes, edges and issues are JSONL and the crawl envelope and frontier are JSON, under
`projects/<slug>/crawl/<crawl_id>/`. They are written *as the crawl proceeds*, not assembled at
the end, so a crawl killed partway leaves a graph that still loads (C6). A node's final status
must reach disk — `add_node` is idempotent, so a status transition requires `update_node`;
without it a fully explored graph records every node as `queued` forever.

**Scope of the crash guarantee (honest limit):** append-only writes never rewrite an earlier line
and whole-file writes are atomic (tmp + `os.replace`), so a kill *between* writes is safe and
provably leaves a loadable partial graph. A kill *during* a single line's append is NOT covered:
`read_jsonl` raises on a malformed row rather than skipping it, so a torn final line would make
the file unloadable. Claim only what the ordering supports.

### X12 — The crawl is DOM-driven and deterministic; a model may ORDER controls, never choose or perform one
**Default (guidance off, the shipped default): `run_crawl` takes no provider at all** (the one
other provider slot, the optional typing-values provider of X19, is consulted only when typing is
on, and a crawl with typing off or no such provider is unchanged by it). No stop
condition, no action choice, and no safety decision depends on model output — a crawl completes
with `provider=None` (a `crawl.json` stored before 2026-10-29 with `provider="mock"` reads back as
`None`), byte-identical to the pre-D-118 crawl. **Amended 2026-10-29 (D-118):** when
and only when per-project guidance is switched on (`qa/contracts/crawl-guidance.md`, G1-G12), an
injected `providers.base.Provider` may be handed ONE screen's code-built, numbered candidate
controls and return a RANKING of them. The model never adds a control, never performs one, never
names a selector, URL, value or stop, and never overrides a refusal: the deny-list, destructive-last
(D-040), `link_is_safe`, `allowed_domains`, the signed `RunApproval` check, every `CrawlBounds`
bound, the X7 host re-check and the X10/X10-b typing gate run unchanged on every control the model
ordered. Any model failure leaves the code's own order in force (G4). Screen identity (X3) stays
structural and never reads a model answer. A model's other permitted role is unchanged: *naming* an
already-discovered screen for human readability. **Still rejected, not revived:** vision-guided
action choice (images) — D-015 rejected it and D-118 keeps it rejected; the model sees redacted
text only (G3). This is what keeps the crawl reproducible and its failures debuggable, and why the
whole stage, guidance included, can be proven without a credential or an API key (a fake `Provider`).
**Falsifiable:** with guidance off, `run_crawl` is called with no provider and `nodes.jsonl` /
`edges.jsonl` for the fixture site are byte-identical to the pre-amendment baseline; with a fake
provider returning garbage, the crawl's node set, refused/denied set and stop reason equal the
guidance-off run's (G1/G4).
**Second carve-out, amended 2026-11-14 (D-135): the typed-value call.** When typing is on (X10-b)
and a `Provider` is supplied for it, that provider may be asked, once per form, to WRITE the
synthetic values for that form's fields — and for nothing else. This is the only model call in a
crawl besides guidance ordering, it is the only place a model names a value, and it is judged by
X19 (the call) and X20 (the guards). It never chooses, orders, adds or performs a control, never
names a selector, URL or stop, never reads or ends a crawl, and every stop or branch decision stays
model-free: no `CrawlBounds` bound, no `saturated` or `low_memory` stop, no refusal, no screen
identity and no host check reads a model reply. The "never names a value" clause above describes
the guidance model only. The vision-guided rejection is unchanged.

### X13 — A crawl may propose screens, never approve them
`stages/explore_merge.py::merge_screens` **never rewrites an existing `Screen`** — a human-named
or human-reviewed screen survives a merge byte-identically. When the merge adds anything, the
spec's `Review` is reset to `DRAFT` and `version` is bumped, so a `FlowSpec` can never carry
`approved` over screens no human has seen. When it adds nothing the spec is returned untouched:
re-merging the same crawl produces no version bump, no second review reset and no duplicate
conflict, and the persisted `flowspec.json` is byte-identical.
**Verify (both directions, and the gate must be load-bearing):** set a spec to `APPROVED`, merge a
crawl with one new screen, confirm `DRAFT`; merge the same crawl twice and diff the persisted file
byte-for-byte; **and sabotage the `Review(...)` reset — at least one test must fail.** A reset no
test defends is a decorative human gate.

### X14 — A disagreement between SOURCES is kept, never resolved
When a crawled screen claims a `url_pattern` an already-known screen claims under a different
name, **both screens survive** and a `Conflict` records both claims with both `source_ref`s. The
merge never picks a winner and never overwrites: silently resolving is how a product map stops
matching the product. The same conflict is not recorded twice on a re-merge.

**Deliberate exception, judged and UPHELD by the checker (2026-09-08), and WIDENED from "the same
crawl" to "both claims are structural" (2026-09-08, at103-conflict-scope):** two screens that both
carry a *structural* identity and share a `url_pattern` are **not** a conflict, however many crawls
found them. X3 requires two states at one URL
offering different controls to be TWO screens; a single source correctly modelling an SPA is not
two sources disagreeing, and raising a `Conflict` there would file a false one on every SPA in
every product. Verified live on the fixture site: 7 screens across 6 url patterns, 0 conflicts.
A `Conflict` means *sources disagree*, not *patterns collide* — this criterion pins that meaning.

Only a claim with **no** structural identity — a human's or an ingested video's screen, which
asserts a URL and nothing more — can be contradicted by a crawl. **AT-103 is CLOSED by this
scoping** (`_is_structural` / `disagreement`, `stages/explore_merge.py`).

**One residual of the current rule, tracked rather than written out of it** (not a violation of
this criterion as written; a ledger issue to be closed by a later unit):
**AT-109** — the price of scoping on identity: a **genuine product change** (a later crawl finding
a structurally different screen at a pattern an earlier crawl claimed) is now silently two screens
and files no `Conflict`, so the stale screen is kept forever with nothing marking it stale. That
trade is deliberate — at this layer a product change and an SPA re-crawl are the same shape, and
the alternative fires a false conflict on every SPA state on every re-crawl — and it costs no data
(both screens survive, `Review` still resets to DRAFT). The remedy is a *different* mechanism,
last-seen/staleness on `Screen`, not a re-narrowing of the exemption.

**AT-102 CLOSED** (unit `at102-merge-rediscovery-dedup`, commit `c29d322`, verified by /checker
2026-09-11) — a non-structural screen re-discovered at a known `url_pattern` under the SAME name
now merges instead of duplicating (`_is_rediscovery`, `stages/explore_merge.py`); see the
amendment log entry below.

### X15 — `Screen.url_pattern` is a host-less path, not the node's browsing template
`ScreenNode.url_template` carries a host (it is a browsing identity); `Screen.url_pattern` is a
path pattern, because that is what `stages/coverage.py` and `stages/ingest.py` compare against.
`screen_from` therefore derives it as `url_template(node.url_example, keep_host=False)` and never
copies `node.url_template`. Copying the template verbatim would make every coverage diff miss.
**Verify:** every merged `url_pattern` starts with `/`, and `/students/1` and `/students/2`
collapse to one `/students/{id}` screen.

### X16 — The crawl report shows what was REFUSED and why it STOPPED
A bounded crawl reported as only what it found reads as full coverage of the product. Both the
crawl page and the workbook therefore give `Crawl.stop_reason` equal billing with the headline
counts, and both list **every** `DENIED_POLICY` / `SKIPPED_UNNAMED` / `OFF_DOMAIN_REFUSED` edge
with its `reason` and the control it names. Third-party noise counted under X9 is recorded in the
workbook's own `Noise` sheet — "we ignored it" stays auditable — and never appears as a
`CrawlIssue`. The workbook is
`Summary / Screens / Edges / Denied & Skipped / Issues / Tool failures / Noise`.
**Known gap, tracked not waived: AT-105** — the noise counts reach the workbook only; the crawl
page does not surface them.

**A failure of the CRAWLER is not a finding about the PRODUCT.** When the tool itself cannot record
something — a screenshot it could not take — it files an `IssueKind.EVIDENCE` issue rather than
inflating the product's issue list, which is X9's principle applied one step closer to home
(AT-114, upheld by /checker 2026-09-08). **The separation must hold in the NUMBERS, not only in
the enum:** `Crawl.tool_failures` counts EVIDENCE issues apart from `Crawl.issues`, and every
surface a human reads keeps them apart — the workbook's `Issues found (in the product)` /
`Tool failures (the crawler's own)` summary rows and its own `Tool failures` sheet, the crawls
table's own column, and the crawl page's own stat and card. They are counted apart and reported,
never dropped: each one is a hole in the evidence the rest of the report is built on, so the same
"we did not report it stays auditable" rule that governs `Noise` governs them.
**AT-120 CLOSED** (unit `at120-evidence-not-product-issues`, commit `bc29b34`, verified by
/checker 2026-09-08 — the same probe that measured `issues = 5` at `6e98487` now measures
`issues = 1, tool_failures = 4`). **X16 is clean for tool failures.**
**The two residual display gaps are now CLOSED too** (unit `at121-at122-crawl-count-surfaces`,
commit `6c653fd`, verified by /checker 2026-09-08): **AT-121** — the crawls table rendered a known
zero with the `—` it uses for unknown; the row now reads `<td>0</td><td>0</td>` for the two count
cells while `stop_reason` and `started_at` keep the `—` for genuine unknowns, and no numeric field
anywhere in `src/` still renders through the sentinel. **AT-122** — the `autotester crawl` CLI
one-liner (extracted as `cli_crawl.echo_crawl_summary` so it is testable) now carries
`{tool_failures} tool failures`, so a headless or CI run, whose entire report is that one line, is
told about holes in its own evidence. **The counted-apart rule now holds on every surface a human
reads: the CLI line, the crawls table, the crawl-page stat, the workbook summary and its own sheet,
and `crawl.json`.** New residuals, tracked not waived, neither a violation as written: **AT-123**
(the CLI line is the one surface that does not guard `stop_reason`, printing `None`; unreachable
through `explore_cmd` today) and **AT-124** (a crawl artifact written before `tool_failures` existed
loads with the default `0` and is displayed as a measured zero — the same property `issues` and
`denied` have always had; the remedy is a schema change, not a display change).

### X17 — A crawl started from the product UI logs in exactly as the CLI can
A crawl that cannot pass the login wall maps one screen of a product and calls it the product. The
CLI's `--login-case` (`cli_crawl.py:59`, passed at `:89`) is today the only door past it; the UI
Explore route (`ui/routes_crawls.py:226-227`) calls `run_crawl` with no `login_case`, and
`Project` has no field naming one, so **no crawl started from the UI can ever reach a post-login
screen** (AT-457). This criterion requires:

- **(a) One declared source.** A project names its login case in exactly one place on disk (a
  `Project` field or one equivalent declaration — not a UI-only default, not a second copy per
  entry point). The CLI flag may override it for one run; it may not be a second, drifting default.
- **(b) The UI uses it.** When a login case is declared, the UI Explore route passes that case to
  `run_crawl`, and the persisted `crawl.json` carries `login_case_id` equal to the declared case
  id. When none is declared, the crawl form says so on the page *before* the crawl starts — never
  silently runs an anonymous crawl as if it were the whole product.
- **(c) Nothing else widens.** Consent (`require_consent`), `write_policy` (X5), session-ending
  refusals (X6) and X10 (nothing typed except the human-authored login case through `run_case`) are
  unchanged. This criterion routes an existing, already-consented login through a second door; it
  does not authorize a new outward action, and it does not relax `READ_ONLY`'s form-submit denial
  for anything after login (that is D-016's per-project `TEST_ACCOUNT` choice, a human decision).

**Verify (load-bearing, both directions):** against a real browser on a fixture site whose content
sits behind a login form, a crawl POSTed through the UI route with a declared login case reaches at
least one screen whose `url_template` is not the login page's, and `crawl.json.login_case_id` is set;
the same POST with the `login_case=` argument removed in a scratch copy must fail that test. A crawl
with no declared case renders the "no login case declared" notice on the form. Checker Mode D drives
the Explore form itself.

### X18 — A crawl that never gets past the login wall never reads as COMPLETED
`_terminal_status` (`stages/explore.py:200-211`) returns `COMPLETED` whenever the frontier empties
and at least one action was performed. AT-242's `BLOCKED_NO_ACTIONS` covers only `actions_used ==
0`; a login page with one clickable link ("Forgot password", a footer link) that is followed and
leads back returns `COMPLETED` while the product behind the wall was never seen (AT-458). On disk,
all three crawls of `saucedemo` and `checkerdemo` read `status=completed` with 1 screen, 0 actions
and 3 denied (they predate AT-242's `2bb3270`, and are still displayed as `completed`).

- **(a)** With a declared login case, a reached node counts as *"still the login screen"* when its
  `url_template` equals the login case's own template AND EITHER its `signature` equals the
  signature OBSERVED on the login page before the case typed, OR — when that comparison cannot
  decide, because the signature moved (a sticky wrong-password banner, AT-467) or was never
  observed at all (AT-474) — every FILL step target of the login case is present as an element's
  `selector` on that node. A node missing at least one FILL-target selector is never caught by the
  fallback; signature-only comparison stays in force for it (AT-462's single-page-app dashboard
  control). A crawl that reaches no screen other than what counts as the login screen ends
  `LOGIN_FAILED` (or a named equivalent), never `COMPLETED`.

  When the login page's signature could not be observed, `stop_reason` carries an appended
  qualifier naming why (`-- login not judged: could not observe the login page (<Type>: <msg>)`)
  and an `IssueKind.EVIDENCE` `CrawlIssue` is filed (so `tool_failures` counts it) — deliberately
  even when the crawl otherwise resolves conclusively that every reached node is NOT the login
  screen via a plain `url_template` mismatch alone, which needs no signature at all. This is an
  intentional, checker-accepted trade (2026-09-17): never let a precheck failure go unmentioned, at
  the cost of an occasional qualifier appended to an otherwise-clean `COMPLETED`. Pinned live by
  `test_a_login_page_that_cannot_be_observed_is_not_an_unqualified_success`. This qualifier and the
  bound suffix below are mutually exclusive: both are computed in `terminal_status`, but the
  `LOGIN_FAILED`-via-fallback and `LOGIN_WALL` branches return before the qualifier's check is
  reached, so the two never combine in one `stop_reason` (verified by reading `terminal_status`'s
  control flow, not merely asserted).

  **ISS-x18a-1 CLOSED as filed** by /checker at unit `at480-489-wall-bound-and-fill-fallback`
  (cycle 1, commit `44d2547`, verdict `qa/verdicts/at480-489-wall-bound-and-fill-fallback.md`). The
  fallback now ALSO requires the login case's own submit control — the selector of its last CLICK
  step (`login_submit_selector`) — to be present on the node, alongside every FILL target; a case
  with no CLICK step never fires the fallback at all. This closes the case the issue was filed
  against (a node exposing every FILL-target selector alone, with no submit control, is never
  misclassified — verified live:
  `test_a_dashboard_with_a_matching_field_but_no_sign_in_button_is_not_login_failed` reads
  `COMPLETED`, and the checker's own falsifying edit — dropping the submit-selector clause,
  restoring the pre-AT-489 body — reproduces the original `LOGIN_FAILED` misclassification in an
  isolated copy). **Narrower residual, disclosed rather than assumed away:** a screen that
  coincidentally reuses BOTH every FILL-target selector AND the login form's own submit-control
  selector is still classified `LOGIN_FAILED` by design
  (`test_a_screen_with_the_submit_control_and_every_fill_target_is_still_login_failed` pins this
  as a control, not a defect) — the fallback is no longer distinguishable from a real repeated
  login screen by selector alone once both coincide, and D-004 (a rule decides only where certain)
  favours the narrower false-failure over reopening the AT-467 gap. This residual is structurally
  smaller than what ISS-x18a-1 named (it now needs a coincidental match on the submit control too,
  not fields alone) and is accepted, not tracked as a new open issue.
- **(b)** With no declared login case, a crawl whose every reached screen carries a form submit that
  was refused under policy and which has **no `NAVIGATED` edge to a screen offering a different
  structural signature from the seed** ends in a distinct non-success status naming the wall in
  `stop_reason`, **regardless of `actions_used`**.
- **(c)** That status reaches every surface X16 lists (crawl page, crawls table, CLI line, workbook
  Summary, `crawl.json`) with non-success tone — `explore_status.is_success(crawl)`, the one test
  every surface uses to colour a crawl, must be false for it. *(Wording corrected 2026-11-14: the
  earlier text named a `_STOP_TONE` table that does not exist in the tree.)*
- **(d)** A legacy `crawl.json` whose persisted status is `completed` but whose counts are
  `actions == 0 and denied > 0` is not displayed as a success (the AT-124 legacy-artifact shape, for
  status rather than counts).
- **(e)** A crawl bound (`max_screens`/`max_actions`/`wall_clock_s`) firing WHILE the crawl is also
  stuck at (a)'s login wall or (b)'s wall never silences X4: the fired bound is still named in
  `stop_reason` via an appended clause `-- the <bound> bound fired before every control was tried`,
  and the wall sentence's "no link led anywhere else" claim is dropped in that case — a bound can
  leave controls genuinely untried, and the sentence must not claim otherwise. A crawl whose
  frontier genuinely emptied (no bound fired) keeps today's sentence byte-for-byte; the two never
  combine, because `stop_reason` at the point `terminal_status` is called is always either
  `"frontier empty"` (`completed=True`, no suffix) or one of the three bound names
  (`completed=False`), never an unrelated value — `explore.py`'s only caller sets `completed`
  from `rt.stop_reason == "frontier empty"` and passes that same string through, so a "spurious
  suffix on a naturally-completed wall" is not reachable through the shipped call path (verified
  by checker inspection of `explore.py:298-300`, the single production call site, and live-browser
  reproduction: `qa/evidence/browser-at480-489-wall-bound-and-fill-fallback-2026-09-17-checker/report.json`).
  **Amended 2026-11-14 (D-134, D-136), a consequence of X22 and X25, nothing weakened:** the set of
  `stop_reason` values reaching `terminal_status` is now `"frontier empty"` or `"saturated"`
  (both `completed=True`, no bound suffix, and both judged by (a) and (b) identically — a crawl
  that saturates on a login page or a walled page still ends `LOGIN_FAILED` / `LOGIN_WALL`, never
  `COMPLETED`), or one of the bound names, which now include `low_memory` (`completed=False`, the
  bound clause appended on a wall as for any bound). **Amended 2026-11-23 (D-142, X29(g)(3)), a
  consequence of the stop control, nothing weakened:** the set also includes `stopped_by_user`
  (`completed=False`, never success): a stopped crawl on a login wall or a failed login still ends
  `LOGIN_WALL` / `LOGIN_FAILED`, and the clause appended reads `-- stopped by the user before every
  control was tried` (it is not a limit, so no "bound fired" wording). `explore_status.terminal_status` derives
  completion from the stop reason, so `saturated` reads COMPLETED exactly as a drained frontier does,
  with no bound suffix (the call site in `explore._walk` still passes `frontier_exhausted` false for
  it; the observable status is what is pinned, `test_explore_saturated.py`); "never an unrelated
  value" stays true. Pinned by the tests named in X22 and X25.
  **Known structural gap, tracked not waived:** `max_screens` cannot itself be the bound named on a
  `LOGIN_WALL` crawl — `_enqueue` (`stages/explore_node.py:104-115`) only declines a new node once
  `screens_found` has ALREADY reached the cap from an earlier enqueue in the same crawl step, so the
  node whose own discovery pushed the count to the cap (and any node still queued behind it) is left
  `queued`, never visited, and therefore never carries its own `DENIED_POLICY` edge; `is_login_wall`
  requires every discovered node to be walled, so it returns `False` the instant `max_screens` is the
  bound that fires. Such a crawl correctly reads `STOPPED_BOUND`/`max_screens` instead, which is
  already X4-honest on its own — not a false claim, the honest boundary of this mechanism. Pinned
  live by `test_max_screens_on_a_would_be_wall_correctly_stays_a_plain_bound`.

**Verify:** a fixture login page with one followable same-domain link, crawled with no login case →
status ≠ `completed` with `actions_used ≥ 1`; sabotage `_terminal_status` back to the pre-X18 body in a
scratch copy → that test fails. The three on-disk legacy crawls render non-success on the crawls
table (Mode D). **(e)'s bound suffix:** one test per bound (`max_actions`, `wall_clock_s`) on a
walled page names the bound and drops the untried-links claim; a control pins the unbounded wall
sentence unchanged; `max_screens`'s structural non-co-occurrence is pinned live, not sabotaged (Mode
D, checker-driven, confirms the same behaviour against a real browser and a real UI page render, not
only the pure-function tests).

### X19 — The typed-value call: one model call per form, a narrow payload, every failure a fallback
(D-135, Approved-by Umesh 2026-11-13; this is the "no model call in a crawl" rule D-135 calls X4,
which lives in X12 — see the amendment log.) A crawl makes no model call EXCEPT this one. Judged
with a stubbed `Provider` and a stubbed session; no live browser, key or network.
- **(a) Opt-in, default unchanged.** The provider is an optional argument of `run_crawl` and
  `ExploreRuntime`, default `None`. With `None`, or whenever typing is off (X10-b), no provider
  method is ever called and the typed values are the rule table's, then X20's guards: byte-identical
  to before for every field kind except a phone-named field, which now types its own existing value
  or `0000000000` (X20(b)) where the old rule table typed a digit string.
- **(b) One call per form.** Per form typed (the field set `type_form` fills in one pass: every
  typeable element on one screen; the same field set on another screen is the same form), at most
  one `provider.act(...)` call is made, never one per field; a form with no typeable field makes
  none; a form whose field-set hash is already cached (X20) makes none. The call goes through
  `providers.base.Provider` with the prompt file `src/autotester/prompts/synthetic_form_values_v1.md`
  (no inline prompt string) and the reply is validated against `SyntheticFormValues`
  (`schema/screen_graph.py`, `extra="forbid"`).
- **(c) Payload.** The prompt carries, per field, only its name, label, placeholder, type, role and
  option texts, plus the screen title. It never carries a value already present in a field, page
  body text, or any `{{SECRET:KEY}}` or resolved secret. **Falsifiable:** a fixture form whose field
  already holds `EXISTING-VALUE-123`, whose page body contains `BODY-TEXT-456` and which declares a
  secret-bearing field — the prompt string the stub receives contains none of the three.
  **Title and route (clarified 2026-11-23, review of code `38818873`; already inside this
  criterion's "never carries any `{{SECRET:KEY}}`", now with its outcome).** A screen title, or a
  route pattern sent in its place under (n), that holds `{{` (the two characters, as X20(l)) is sent
  as the empty string and the call still happens (as (h) for a changed title). **Falsifiable (stub
  provider):** a form titled `Welcome {{SECRET:K}}`, and a form whose `url_template` is
  `/a/{{SECRET:K}}` on a name-shaped title, each give a prompt string that does not contain
  `{{SECRET:K}}` and still make one call; a title `Courses` and a route `/students/{id}` are sent
  as before (a single `{` is not a placeholder).
- **(d) Redactor gate.** `redactor.assert_clean` runs on the full prompt BEFORE the call. If it
  raises, the provider is not called and the form takes the rule values (the same fallback as (e)).
  **Falsifiable:** a stub redactor that raises leaves the provider's call count at 0.
- **(e) Fallback, never a stop.** A provider that raises, times out or returns a reply that fails
  validation (wrong shape, extra keys, missing or empty values for the form) makes
  `synthetic_values.synthetic_value` supply every value for THAT form. The crawl continues, no
  stop reason is set by it and later forms still try the provider.
- **(f) Every stop or branch decision stays model-free.** With a stub provider that returns valid
  values, garbage, or raises, the node set reached by the same stubbed session, the refused/denied
  set, the bounds that fire and the stop reason depend on nothing in the reply except which value
  strings were typed. No reply field can name a control, selector, URL, stop or order (the schema
  forbids extras).
- **(g) What may leave the machine: every sent text is masked or not sent.** (Added 2026-11-14.
  Authority: D-135 sends form labels as product UI, not student data, and is Umesh's per-use approval
  for that and nothing wider; his standing rule is that student data never goes to an outside service
  without per-use approval. A portal can put a person's data into a title, a placeholder or an
  option list, and `Redactor.scrub` masks declared secret values only.) For a text `t`, let
  `outbound(t) = core.redact.mask_pii(redactor.scrub(t))`; `t` *changes* when `outbound(t) != t`,
  judged on the full text before any length clip. Every text that would be sent (the screen title,
  each asked field's name, label and placeholder, each option text) is judged this way, and no text
  that changes is sent as it is. **Falsifiable (stub provider, stub redactor with NO declared
  secrets, nothing else):** a fixture form with screen title `Edit Priya Sharma (priya@gmail.com)`,
  a field whose placeholder is `name@example.com` and a select with an option `9876543210`: the
  prompt string the stub receives contains none of `priya@gmail.com`, `Priya Sharma`,
  `name@example.com` or `9876543210`.
- **(h) Screen title.** A title that changes under (g) is sent as the empty string (the whole title,
  so a name beside the email goes too), and the call still happens. Unchanged by (g) it is sent as
  today.
- **(i) Placeholder.** A placeholder that changes under (g) is sent as the empty string and its
  field is STILL asked: its index is in the prompt, the reply's value for it is typed (after X20's
  guards), and the form is not dropped. (An example email or phone number in a placeholder is common
  on sign-up and profile forms; dropping the form for it would undo D-135 there and sends no less.)
- **(j) Field name or label.** A name or label that changes under (g) drops THAT field alone from
  the ask: it takes its rule value (X20 guards apply) and every other field of the form is still
  asked in the one call; a form left with nothing to ask makes no call. This is different from a
  text the run redactor's `scrub` itself changes (a declared secret value sits in a field's name,
  label, placeholder, type or role): that keeps today's behaviour, the whole form takes the rule
  values and no call is made (pinned by `test_a_label_equal_to_a_secret_value_keeps_the_provider_out_and_types_rule_values`
  and `test_a_label_that_matches_a_secret_in_another_case_keeps_the_model_out`).
  **Falsifiable:** a form with a text field labelled `Reach me at a.b@gmail.com` and a text field
  labelled `Course interest` makes one call whose prompt names only the second field and types the
  rule value in the first; the same form twice makes one call, not two (X20(d) holds with a dropped
  field).
- **(k) Selects.** A select is not asked about (the caller picks the first option, as today, and
  every other field is unaffected) when ANY of: (1) one of its option texts changes under (g);
  (2) it has more than 20 options (the old cap of 50 sent is lowered); (3) its name or label reads
  as a person field: a word starting with `student`, `counsellor`, `counselor`, `applicant`,
  `candidate`, `parent`, `guardian`, `teacher`, `user`, `member`, `lead`, `assign` or `owner`
  (case-insensitive, matched at a word start), or a label for which
  `core.redact.mask_name_value(label, "Aa")` returns `<name>`. **Falsifiable:** each of the three
  causes alone leaves its select out of the prompt, and 20 options stay in while 21 do not.
  **The other direction:** a select labelled `Grade` with five options (`Grade 9` to `Grade 12`,
  `Other`) is still asked, its options are in the prompt and its reply is typed as the matching
  option.
  **Whatever the field's `role` (clarified 2026-11-23, review of code `38818873`; already inside
  "a select" and (g)).** A field that carries option texts is a select for (g) and for this
  criterion whether it is a `<select>` element or has an explicit `role` attribute (`combobox`,
  `listbox`, `menu` or any other value): its option texts are masked, capped at 20 and judged by
  (1)-(3) exactly as above. **Falsifiable (stub provider, one test per role):** a `<select
  role="listbox">`, a `<select role="menu">` and a `<select role="combobox">`, each with an option
  `9876543210`, each with 21 options, and each labelled `Student` with five plain options, are each
  left out of the prompt and the first option is picked; the same three with five options
  labelled `Grade 9`...`Other` are each asked, options in the prompt.
- **(l) Stated limits, not covered.** A pattern cannot find a person's name that has no email,
  phone or name-field shape: in a screen title, in an aria-derived name or label, or in the options
  of a short select whose label is not a person word. Those are sent as they are. The criterion
  makes no claim about them; `Redactor.scrub` plus `mask_pii` is the whole mask, with no new
  dependency. **Amended 2026-11-22 (D-137 items 3 and 4):** the limit is accepted (item 3) except
  for a screen title on a per-record screen, which (n) now keeps off the wire, and the mask gains
  the extra forms of (m), held in `stages/synthetic_guards.py` (no new dependency, `mask_pii` in
  `core/redact.py` is byte-unchanged so every other caller behaves as before).
- **(m) The mask also catches these forms (AT-1436; unit `synthetic-guards`).** `serves:` O7, D-137
  item 4. *Re-derive:* for each form below, one regression test over `outbound(t)` of (g) with a
  stub redactor that has no declared secrets, asserting `outbound(t) != t` (the text "changes",
  so (h)-(k) apply to it) and that the digits or address do not survive in what the stub provider
  receives; one mutation per form (remove its pattern, the test goes red). **The mutation deletes that form's
  pattern or branch from `stages/synthetic_guards.py` alone, with `core.redact.mask_pii` as shipped;
  a test that stays green with that code removed does not count for the form, and the form then has
  no (m) test** (clarified 2026-11-22, review point 7: the address-variant tests passed with
  `_strip_format` removed because `mask_pii` already masked those variants). The check lives in
  `stages/synthetic_guards.py` and runs in the outbound mask after `mask_pii`: (g)'s
  `outbound(t)` becomes `extra_mask(core.redact.mask_pii(redactor.scrub(t)))`, where `extra_mask`
  is the function in that module that masks the forms below (the maker names it), and a text
  *changes* when `outbound(t) != t` as before. The forms, each its own test (a form fixed by
  extending another is not a pass):
  1. a phone number whose digits are split 4-4-2 or 2-4-4 (`9876 5432 10`, `98 7654 3210`);
  2. a phone number with `/` or `_` between digit groups (`98765/43210`, `98765_43210`);
  3. a phone number or address with zero-width or other format characters inside it (U+200B, U+200C,
     U+200D, U+2060, U+FEFF between digits, or inside `priya@gmail.com`);
  4. a phone number with a `00` international prefix (`0091 98765 43210`, `00919876543210`);
  5. an address with spaces around the at sign (`priya @ gmail.com`, `priya@ gmail . com`);
  6. an address whose at sign is an HTML entity (`priya&#64;gmail.com`, `priya&#x40;gmail.com`,
     `priya&commat;gmail.com`).
  **The other direction:** `Grade 9`, `2026-11-14`, `Room 4 / Floor 2`, `Q4 2026` and `Step 2 of 10`
  are not changed by (m) (a short digit run is not a phone number; a calendar date is not one).
- **(n) A per-record screen's title is never sent; its route pattern is (the per-record title rule;
  unit `synthetic-guards`).** `serves:` O7, D-137 item 3 (accepted limit) and item 4 ("option C of
  decision 3"). **[ASSUMPTION: the text of "decision 3, option C" is in none of the repo files the
  fold searched (qa/QUEUE.md, qa/feedback-inbox.md, the crawl-values-privacy and crawl-ai-values
  verdicts and manifests, and the plan file); D-137 item 4 names it only as "the per-record-title
  rule". This criterion is written to the meaning in the amendment brief, not to the text of the
  option. Umesh or the maker may contest it by feedback, and the checker re-reads it if the option
  text turns up.]** A *per-record screen* is one record page (one student profile, one lead, one
  application), recognised by ANY of (1) a record id in the screen's URL path, which in this
  system is a `{id}` segment in the node's `url_template` (X3: `/students/42` is
  `/students/{id}`), (2) a person-name-shaped title: two or more words, each starting with a
  capital letter and containing only letters, apostrophes or hyphens, optionally led by one of
  `Edit`, `View`, `Profile`, `Details`, `Update`, or by one capitalised word and a `:`, `-`, `–` or
  `|` (`Priya Sharma`, `Edit Priya Sharma`, `Student: Priya Sharma`), OR (3) a person in the path:
  the last segment of the screen's URL path is a slug of two or more words joined by `-` or `_`
  (letters and digits only) and every one of its words occurs in the title, case-insensitively and
  as a whole word (`/students/priya-sharma` with `Student: Priya Sharma`; (2)'s prefix and (3) added
  2026-11-22, review point 6, D-135 and D-137: never a person's name). On such a
  screen the title is not sent to the model, not even when (g) leaves it unchanged, and the
  screen's route pattern (the node's `url_template`, for example `/students/{id}`) is sent in its
  place, passed through the same `outbound` mask (for (3), the path with its slug segment replaced by
  `{slug}`, so the name does not travel in the route either); the call still happens and every other part of
  the payload is as before. On every other screen (h) applies unchanged. **Falsifiable (stub
  provider):** a form on `/students/42` titled `Priya Sharma` sends a prompt that contains
  `/students/{id}` and not `Priya Sharma`; the same form on `/students/42` titled `Student profile`
  also omits that title (the URL alone is enough); the same form on `/profile` titled `Priya Sharma`
  omits the title and sends `/profile` (the name shape alone is enough); a form on `/students`
  titled `Students` still sends `Students` (the other direction); a form on `/students/{id}` whose
  route pattern itself changes under (g) sends neither. **Added 2026-11-22 (review point 6):** a form
  on `/students/priya-sharma` titled `Student: Priya Sharma` sends `/students/{slug}` and neither
  `priya-sharma` nor `Priya Sharma`; the same title on `/profile` is omitted and `/profile` is sent
  (the prefix does not hide the name shape); **the other direction:** a form on `/students` titled
  `Students`, and one on `/students/new` titled `New student` (one-word slug, no whole-word match
  for a name), still send their titles. A slug page that is not a person, `/courses/data-science`
  titled `Data Science Courses`, also loses its title: the cost of a rule that cannot tell a course
  from a person, accepted because a withheld title is not a leak. This replaces the accepted-limit sentence
  of (l) for per-record screens only: a name in an aria-derived label, or in a short select's
  options, is still not covered.
  **Route segments (amended 2026-11-23, review of code `38818873`, item 1; `serves:` O7, D-135,
  D-137 items 3 and 4). This paragraph replaces the one-slug-segment rule above wherever they
  differ.** Whenever (n) withholds the title, for any of its three reasons, the route pattern sent
  in its place is the node's `url_template` with its path judged segment by segment (split on `/`).
  A segment that is wholly a `{...}` placeholder (`{id}`, `{uuid}`, `{slug}`) is kept. Any other
  segment becomes `{slug}` when EITHER (A) the title is name-shaped under (n)(2) and the segment
  holds two or more words, at least two of which are, case-insensitively and as whole words, among
  the title's *name words*; OR (B) it is the LAST segment, holds a letter, and holds a digit or a
  `-`, `_` or `.` between two letters or digits. A segment's words are its parts split at `-`, `_`,
  `.`, `+`, a space, `%20` and every change between letters and digits; the title's name words are
  its words after the lead of (n)(2) (`Edit`, `View`, `Profile`, `Details`, `Update`, or one
  capitalised word and its `:`, `-`, `–` or `|`) is dropped, and a word counts only from 2 letters.
  Every other segment is kept, so the model still sees what the form is for (`students`, `edit`,
  `profile`, `new`). The result goes through the same `outbound` mask, and the route is empty when
  the mask changes it. The rule reads the title and the template only and calls no model.
  **Falsifiable (stub provider), each on a screen whose title is withheld:** `/students/priya-sharma-42`
  with `Student: Priya Sharma` sends `/students/{slug}`; `/students/priya-sharma/edit` with the same
  title sends `/students/{slug}/edit` (a name that is not the last segment, by (A)); `/students/priya.sharma`
  and `/students/psharma42` with `Priya Sharma` send `/students/{slug}`; `/students/{id}/notes/jane_doe`
  with `Student profile` (withheld by reason (1), the title is not name-shaped so (A) cannot apply)
  sends `/students/{id}/notes/{slug}` by (B). In every case the prompt contains none of `priya`, `sharma`,
  `jane`, `doe` or `psharma42`. **The other direction:** `/profile` with `Priya Sharma` sends
  `/profile`; `/students/{id}` is sent as it is; `/students/overview` with `Students Overview`
  sends `/students/overview` (a one-word segment is never rewritten by (A)); `/students/new` with
  `New student` sends its title as above.
  **Stated limits, not covered (review of code `38818873`, items 1 and 2).** A one-word segment
  that is a bare name or first name and carries no digit or joiner (`/students/psharma`,
  `/students/priya`) is sent as it is, because a route word cannot be told from a person's name
  without a model or a list. A title that holds a name behind a greeting, a separator or a suffix
  (`Welcome, Priya Sharma`, `Dashboard | Priya Sharma`, `Priya Sharma (Student)`,
  `Priya Sharma, MBA`) or only a first name (`Student: Priya`) is sent as it is when (g) leaves
  it unchanged and none of (n)(1)-(3) holds, and a test that pins a first-name title as sent stays
  right. This is the limit D-137 item 3 accepted for other products; on the Pathlynks test demo
  accounts the demo user's own data may reach the model (D-134, D-135). The proposed rule "send a
  title only when it appears on two or more distinct nodes of the crawl" is declined: it depends on
  crawl order (a first-seen screen would lose its title, a repeated record title would pass),
  it makes two runs of one form differ, and it withholds every title on a first visit. A wider
  name-shape for titles is a candidate for Umesh, not built here.
- **Out of scope here:** guidance ordering (`crawl-guidance.md`) is a separate provider use; X19 does
  not widen it and each run uses its own provider chain.

### X20 — Typed values are guarded after the reply, cached per form, and recorded per edge
(D-135.) The guards run on EVERY value about to be typed, whether it came from the model or the
rule table, so a provider can never be the way a real address, dialable number or over-long value
reaches a field. Judged with stubs.
- **(a) Email.** Every email address in a typed value, and every value typed into an email-type
  field, ends up on `autotester.invalid` (case-insensitive; the local part is kept). **Falsifiable:**
  a stub reply `jane@gmail.com` is typed as `jane@autotester.invalid`; a non-address value in an
  email-type field is typed as an address on `autotester.invalid`; no typed string anywhere in the
  crawl's edges contains an address on another domain. **Encoded forms (amended 2026-11-22,
  review point 3; `serves:` O7, D-135, D-137 item 4).** A value is judged on its decoded text as well,
  decoded as (j) decodes (HTML entities, percent-encoding, `\xNN` and `\uXXXX` escapes, at most 3
  rounds), with the full-width at sign `＠` (U+FF20) read as `@`. When the decoded text holds an
  address that is not on `autotester.invalid`, the typed value is the decoded text with every
  address rewritten (the encoded real address is never typed); when no address appears after
  decoding, the value is typed as it is. **Falsifiable, one test each:** `jane%40gmail.com`,
  `jane\x40gmail.com`, `jane@gmail.com`, `jane&#64;gmail.com`, `jane&#x40;gmail.com`,
  `jane&commat;gmail.com` and `jane＠gmail.com` are each typed as `jane@autotester.invalid` with no
  `gmail.com` anywhere in the string; **the other direction:** `R&D`, `Tom &amp; Jerry`, `100%` and
  `50%25 off` are typed unchanged. **Stated limit, not covered (review of code `38818873`, item
  5).** An address written with spaces round its parts (`priya @ gmail . com`) is not an address a
  mail server accepts and is read as free text here: it is typed as written. The outbound mask of
  X19(m)(5) does know that form, because a person's address must not reach the model; the reply
  is a value the model invented, and the Verify line below greps for deliverable addresses. A
  widening is Umesh's call, not built here. **An email-type field and digits:** a reply
  `9876543210@gmail.com` is typed `9876543210@autotester.invalid`; this criterion keeps the local
  part and does not ask for its digits to be zeroed (a digit-only local part on `.invalid` dials
  no one), and (g) below speaks of free-text fields.
- **(b) Phone.** A phone field (type `tel`, or a name/label naming phone or mobile) is typed with
  the field's own existing value when it has one, else `0000000000` — never a model value and never
  any other number. The existing value is the account's own data (D-134) and is NOT sent to the model
  (X19(c)). **Falsifiable:** a stub reply `9876543210` for an empty phone field is typed
  `0000000000`; a field holding `9123456789` is typed `9123456789`.
- **(c) Length.** Every typed value is at most the field's declared `maxlength`, and at most **200
  characters** when the field declares no `maxlength` or declares a larger one (amended 2026-11-22,
  review point 4: the prompt asks for under 80 characters and nothing enforced it; "over-long value"
  is what this criterion's own opening says a provider may never get into a field). The cap never
  breaks (a): a capped email still ends on `autotester.invalid` (the local part is shortened), and
  if the cap leaves no room for one the field is skipped rather than typed with another domain.
  **Falsifiable:** a stub reply of 500 characters for a field with no `maxlength` is typed at 200
  characters or fewer; with `maxlength` 1000 also at 200 or fewer; with `maxlength` 50 at 50 or
  fewer; **the other direction:** a 150-character reply for a field with no `maxlength` is typed
  whole. The non-ASCII half of the same review point is declined: (g)-(j) already catch the Unicode
  forms that matter (digits, hosts, markup), and stripping non-ASCII would corrupt legitimate
  names and a value a form accepts, which D-135 did not ask for.
- **(d) Cache.** Values are cached per form, keyed by a hash of the field set (the same fields X19(c)
  sends, not the values), in the crawl directory under `projects/<slug>/crawl/<crawl_id>/`. The
  second occurrence of the same form in one crawl types identical values and makes no provider call.
  A different field set is a different key.
- **(e) Per-edge record.** Each typed edge records the post-guard value it typed through
  `explore_replay.record`: one `TypedValueRecord` line (`crawl_id`, `node_id`, `selector`,
  `action`, `value`) in `projects/<slug>/crawl/<crawl_id>/typed_values.jsonl`, which the store reads
  back (`CrawlStore.list_typed_values`). Recorded values are the guarded ones, never the raw reply.
  (Restated 2026-11-14: D-135 says "recorded per typed edge"; the earlier "replayed from disk"
  claimed more than any decision asked and is read as: the record is complete enough to re-type
  the value, while re-issue within a crawl, crawl-traversal CR2, uses the in-memory
  `ExploreRuntime.typed`; a replay across crawls from this file is not built, no-fire list.)
  - **A phone field's own value is never written.** For every phone field (`explore_replay` uses
    `synthetic_values.is_phone`) the record's `value` is the fixed marker
    `<phone: own value never recorded>` (`explore_replay.PHONE_MARKER`), whether the field was typed
    its own existing value or `0000000000`. **Falsifiable:** a phone field holding `9123456789`
    is typed `9123456789` and `typed_values.jsonl` contains the marker and not `9123456789`.
  - **The record passes the same scrub as every other crawl record.** It is built, then written
    through `explore_summary.scrubbed(rt, record)`, so a declared secret value in `selector`, `value`
    or any other text field is masked on disk (ids and timestamps kept, `_MINTED`), while the
    in-memory `TypedAction` keeps the real selector the crawler still needs. **Falsifiable:** a
    field whose selector contains a declared secret value types and replays through its real
    selector, and its line on disk holds the mask instead.
  - **A failure to record never fails the action.** If building or writing the record raises, one
    `IssueKind.EVIDENCE` issue `typed value not recorded: <reason>` is filed on the node, the typed
    action stands (the value is typed, the edge is recorded, the in-memory record exists, the crawl
    continues). **Falsifiable:** a stubbed `add_typed_value` that raises leaves exactly one such
    issue, the value typed, and no exception out of the walk.
  - **Limit, not covered here:** `BrowserSession.fill` already writes DOM evidence rows
    (`filled <loc> before=... after=...`, redactor-scrubbed only, unchanged by this contract), and a
    phone field's own number can appear there. This criterion speaks only of `typed_values.jsonl`.
- **(f) Unchanged.** Password-named fields are still never typed, uploads never performed, and
  secrets are filled only through `{{SECRET:KEY}}` at `fill` time (X10-b condition 4).
- **(g) Digit runs: separators and look-alikes (AT-1449; unit `synthetic-guards`).** `serves:` O7,
  D-137 item 4. Today only whitespace, `-`, `(` and `)` may sit between the 8 or more digits of
  a run that is zeroed. A typed free-text value is zeroed (as many `0` as digits, the separators
  dropped or kept, the value still at most `maxlength`) when a run of 8 or more digits is
  separated by any of: `.`, `/`, `_`, `·`, a non-breaking or other Unicode space, an en or em dash
  or the minus sign, or a zero-width or other format character (Unicode category Cf), and when the
  digits are any Unicode decimal digits (category Nd: full-width `９８７６５４３２１０`,
  Arabic-Indic). Digit groups of any split count (`9876 5432 10`, `98 7654 3210`). **Falsifiable,
  one test per separator family:** a stub reply `98765.43210`, `98765/43210`, `98765_43210`,
  `98765​43210`, `98765–43210` and `９８７６５４３２１０` typed into a free-text field are each
  typed with no digit other than `0`. **The other direction:** `Grade 9`, `Room 4 / Floor 2` and
  `Q4 2026` are typed unchanged (fewer than 8 digits).
  **More separators (amended 2026-11-22, review point 3; D-137 item 4).** `,`, `;`, `|`, `*`, `\`
  and the letter `x` or `X` also separate the digit groups of a run, with one condition that the
  older separators do not have: the groups on **both sides** of such a character must each hold at
  least 2 digits (so a list of single digits or a size such as `3x4` is not a run). **Falsifiable,
  one test per character:** `98765,43210`, `98765;43210`, `98765|43210`, `98765*43210`,
  `98765\43210`, `98765x43210` and `98765X43210` typed into a free-text field are each typed with no
  digit other than `0`. **The other direction:** `1,2,3,4,5,6,7,8`, `Grade 9, Room 4`, `10,000`,
  `5,00,000` and `3x4` are typed unchanged. `:` is **not** added (clock times and ratios such as
  `10:30:45:12` would be zeroed): a stated limit, not covered, so `98765:43210` is typed as it is.
  An accepted cost: `1920x1080` and `10,00,00,000` read as numbers of 8 or more digits and are zeroed.
  **Confirmed conformant, and limits not covered (review of code `38818873`, item 6).** A date-time
  with a `Z` or an offset (`2026-11-14T09:30:00Z`) is not the bare date of (h) and its digits are
  zeroed: nothing here asks for it to be kept. Not covered, typed as written: the characters `+`,
  `#` and `[` between digit groups (`98765+43210`), and digit groups written as percent or entity
  codes (`98765%2043210`; `zero_digits` does not decode, as (g) does not ask it to). A form whose
  server decodes before it dials is the cost; widening is Umesh's call.
- **(h) The ISO-date exemption is for real dates only (AT-1449).** `serves:` O7. A value of the
  shape `dddd-dd-dd` is left alone only when it is a valid calendar date (year 1900 to 2100, month
  01 to 12, a day that exists in that month); `9123-45-67` and `1234-56-78` (8 digits, dialable in
  SG and HK) are zeroed by (g)'s rule like any other 8-digit run. **Falsifiable:** `2026-11-14`
  and `2024-02-29` stay; `2026-13-40`, `2025-02-29`, `9123-45-67` and `1234-56-78` become eight
  zeros with their separators handled as (g). **A date stands alone (amended 2026-11-22, review point
  2: confirmed as inside (g) and (h) as written, which say "a value of the shape" and "like any other
  8-digit run", and now made unambiguous).** The exemption holds only when the date is not joined, by
  the separators of (g), to another digit group; joined, the whole run is judged by (g). Two groups
  may sit beside a date without joining it: another valid ISO date (`2026-11-14 2026-12-01`) and a
  clock time of the form `HH:MM` or `HH:MM:SS`, hours 00-23, minutes and seconds 00-59
  (`2026-11-14 09:30`, `2026-11-14 09:30:15`). **Falsifiable:** `9876-2026-11-14`,
  `98765 2026-11-14`, `+91 2026-11-14`, `2026-11-14 98765` and `2026-11-14/98765` are each typed with
  no digit other than `0` (the `+` may stay or go); `2026-11-14`, `2026-11-14 2026-12-01`,
  `2026-11-14 09:30` and `DOB 2026-11-14, Grade 9` are typed unchanged. **Not decided here:** a
  valid date written `15/08/2005`, `15.08.2005`, `15-08-2005` or `08/15/2005` stays zeroed as (g)
  says; whether to exempt it is a HUMAN_GATE (inbox 2026-11-22, review point 5).
- **(i) URL forms (AT-1449).** `serves:` O7. Today a URL is rewritten onto `autotester.invalid` only
  when it has `scheme://` or a leading `www.`. After this, in every typed free-text value, a host
  in each of these forms is rewritten onto `autotester.invalid` (the path may stay) and no real host
  survives: a scheme-less domain, meaning two or more dot-separated labels ending in an alphabetic
  TLD of 2 or more letters and followed by the end of the token or by `/`, `?`, `#` or `:`
  (`example.com/pay`, `evil.io`); a protocol-relative `//example.com/x`; a `mailto:`, `javascript:` or `data:` URL
  (the scheme is kept or the value is cut, never a working link); userinfo (`http://u:p@example.com`,
  where both the credentials and the host go); an IPv4 or bracketed IPv6 host. A decoded form
  (`example%2Ecom`, `example&#46;com`) counts as its decoded self. **Falsifiable:** each form above
  is typed with no host other than `autotester.invalid`; **other direction:** `v1.2.3`, `3.5 GPA`,
  `e.g.`, `Dr. Singh` and a file name with a common document or image extension (`resume.pdf`,
  `photo.png`, `notes.txt`, `data.csv`) are not rewritten. **International hosts (amended 2026-11-22,
  review point 3):** a label may be Unicode letters or digits and hyphens (an IDN), the TLD may be
  Unicode letters or an `xn--` punycode label, and the dot may be `.`, `。` (U+3002), `．` (U+FF0E)
  or `｡` (U+FF61), so a host that is not ASCII is no way round. **Falsifiable:** `bücher.de/pay`,
  `пример.рф`, `xn--bcher-kva.de`, `example。com` and `еxample.com` (Cyrillic `е`) are each typed
  with no host other than `autotester.invalid`; **other direction:** `Dr. Müller`, `résumé.pdf` and
  `v1.2.3` are not rewritten.
- **(j) Encoded markup (AT-1449).** `serves:` O7. Today the `<`/`>` guard sees the raw characters
  only. After this, a value is guarded (X20's existing outcome for markup: the field's rule value
  instead) when, after decoding HTML entities (named, decimal and hex, applied until stable, at
  most 3 rounds), percent-encoding and `\uXXXX` / `\xNN` escapes, it contains `<`, `>` or their
  full-width forms `＜`, `＞`. **Falsifiable:** `&lt;script&gt;alert(1)&lt;/script&gt;`,
  `&#60;img src=x&#62;`, `&#x3c;b&#x3e;`, `%3Cscript%3E`, `<script>` and
  `&amp;lt;b&amp;gt;` (double-encoded) each yield the rule value. **Other direction:** `R&D`,
  `Tom & Jerry` and `100%` (an ampersand or percent sign that is not part of an encoding) are
  typed unchanged; a raw `<` or `>` is guarded as before.
- **(k) Where (g)-(j) live.** `stages/synthetic_guards.py` (D-137 item 4, approved by Umesh
  2026-11-14, new file, one job named in its docstring, at most 300 lines, functions at most 50).
  `stages/synthetic_values.py` calls it from `guard_value` and stays at or below 300 lines; `doctor`
  (design rules) passes; X20(a)-(f) and every X19 criterion hold unchanged (the earlier tests stay
  green).
- **(l) No typed value is a secret placeholder (amended 2026-11-22, review point 1; C5 in
  `qa/contracts/core-invariants.md` and the Credentials section of `CLAUDE.md`: a secret is
  substituted only from a stored step, never from text a model wrote).** `serves:` O7. A value
  that the crawl's typing path would pass to `session.fill`, whatever its source (a model reply, the
  per-crawl cache of (d), a replay or re-issue of a recorded value, or the rule table), is checked
  **last, on the final string after every other guard and the cap**, and when it contains `{{` it is
  not typed: the field takes its rule value (the outcome (j) gives markup), and the placeholder
  resolver is never reached for it. The test is on the two characters, not on the exact placeholder
  shape, so a near miss that a looser resolver might one day accept stops too. A cache row that holds
  `{{` counts as a cache miss (the form is asked again or takes the rule values, X19(b), (e)), and a
  recorded value that holds `{{` is not re-issued. The guard may live in `synthetic_values.py`,
  `synthetic_guards.py` or at the typing seam in `explore_typing.py`; the criterion is judged on
  what reaches `session.fill`. **Falsifiable (stub provider, stub session whose `fill` records its
  argument, stub secrets whose `resolve` counts its calls):** a reply `{{SECRET:PATHLYNKS_USER_PASSWORD}}`
  for a free-text field, a reply `Use {{SECRET:K}} here`, `{{secret:k}}` and a bare `{{` are each not
  typed and `resolve` is called 0 times for them; a cache file seeded with `{{SECRET:K}}` for a form
  types no `{{` and calls `resolve` 0 times; a recorded value `{{SECRET:K}}` is not replayed (`fill`
  never receives it); a test that puts the check ahead of a later rewrite (so a rewrite could still
  leave a `{{`) fails by mutation: the check is the last step before the value leaves the guard.
  **The other direction, in the same test file:** the project's login case, run through `run_case`,
  still fills `{{SECRET:PATHLYNKS_USER_PASSWORD}}` and `resolve` is called for it (X10-b(4), (f));
  and `{ }`, `{x}`, `{"a": 1}` and `}}` typed as values are unchanged.
**Verify (grep over a stubbed crawl's typed edges):** no email outside `autotester.invalid`, no
dialable number, no value longer than its field's `maxlength` or 200 characters, no `{{`.

### X21 — Typing under a production approval needs the project's `crawl_typing` declaration
(D-134 rule 1, Approved-by Umesh 2026-11-13. This amends D-029's dev-only condition and the last
sentence of D-088 item 3 for the projects that declare it — today `pathlynks` and
`pathlynks-counsellor`, whose demo accounts Umesh provisioned; D-053: the supplied account is the
scope.) Judged by `tests/test_explore_consent.py` and the entry-point tests, no live browser.
- **(a) The declaration.** `Project.crawl_typing: bool | None = None`, one field, in
  `schema/project.py`. `None` (absent or `null` in the file) reads as off and is omitted when the
  project is saved, never written as `false`, so a project file that never declared it loads and
  saves byte-identically (the pinned pre-G11 fixture, `tests/test_multi_role_schema.py`); `false`
  also reads as off; only `true` declares. A non-boolean value (`'maybe'`, `2`, `[1]`) is
  rejected. No existing project file changes behaviour. *(Reworded 2026-11-22 to the tree: the
  field was first written as `bool = False`; fix cycle 1 of `crawl-ai-values` made it
  `bool | None = None` so the saved file stays unchanged. Behaviour of every reader is the same:
  `None` and `false` both mean typing is off.)*
- **(b) The consent rule.** `explore_consent.require_consent` refuses a typing crawl
  (`synthetic_typing` true) under a `RunApproval` with `production: true` unless
  `project.crawl_typing` is true; with it true, that crawl is NOT refused on this ground. A
  non-production approval needs no declaration (unchanged). Flag off: the refusal and its message
  are as before. **Falsifiable (both directions):** flag false + production approval + typing →
  refused; flag true → allowed; flag true + typing off → allowed and types nothing.
- **(c) Entry points.** The CLI crawl command and the UI Explore route each set `synthetic_typing`
  from `project.crawl_typing` and nothing else, and pass that policy to `run_crawl` as well as to
  the pre-flight; no entry point hard-codes it on. (The untracked scratch launcher
  `.work/pathlynks-explore/deep_crawl.py::build_policy` must do the same but is gitignored, outside
  the tracked source, and so cannot be proven by a test.) With `crawl_typing` true under `READ_ONLY` nothing is typed
  (X10-b condition 1).
- **(d) Typing and submit are allowed on a declaring project, and nothing else widens.** Each of
  these is its own test and each stays required:
  1. the destructive-action deny-list (D-016, D-029) stays ON under `TEST_ACCOUNT` and its
     matching behaviour is byte-unchanged;
  2. a payment path stops at the gateway (F-108), **amended 2026-11-22 (D-137 item 1, Approved-by
     Umesh; answers AT-1435): the crawler has no stop of its own for a same-origin payment
     control.** Two halves, each its own test. (i) **Pressed.** On a project that declares
     `crawl_typing` (today the two Pathlynks test demo accounts, `pathlynks` and
     `pathlynks-counsellor`), under `ALLOW_WRITES`, a crawl MAY press a same-origin control named
     Pay now or Checkout (and Pay, Proceed to payment, Place order), and the flow runs up to the
     gateway page; no crawler rule refuses or skips such a control, and none is added (it is
     attempted in the order X5 and D-040 already give it). Whatever the site
     itself records on the test account is accepted (D-137). Under `TEST_ACCOUNT` the deny-list
     stays ON exactly as item 1 says: this half widens nothing there. (ii) **Never past the
     gateway.** A press whose destination is off the project's allowed hosts, which is what an
     external payment gateway is, is refused by X7 (F-108 unchanged, its existing test stays and
     stays required): `OFF_DOMAIN_REFUSED` and a `NAVIGATION` issue, then the walk recovers and no
     node is created from the gateway page. **Falsifiable (both directions, stubbed session):** a
     same-origin `Pay now` button on a `crawl_typing` project under `ALLOW_WRITES` receives a click
     (the old reading, a crawler-side stop, fails it); the same button whose click lands on
     `https://pay.example-gateway.test/` files `OFF_DOMAIN_REFUSED`, one `NAVIGATION` issue, creates
     no node and the crawl continues; a project that does NOT declare `crawl_typing` is unchanged
     (this half does not apply to it);
  3. the signed `RunApproval` is still required and checked (D-018): an unsigned or invalid
     approval is refused whether or not `crawl_typing` is set, and a production approval stays
     `production: true` (D-088) — `crawl_typing` never flips an approval to non-production;
  4. the host is re-checked after every typed action (X7): a typed or submitted action that ends
     off-domain files `OFF_DOMAIN_REFUSED` and a `NAVIGATION` issue and then recovers, creating no
     node from the off-domain page;
  5. password fields are never typed, uploads never performed, X6's never-click patterns stay.
- **(e) Typed actions stay bounded.** A typed edge counts toward `max_actions` and the per-node cap
  exactly as under X10-b.

### X22 — The crawl stops when nothing new is found, and that is a completion, not a bound
(D-134 rule 2: "while the portal still has unexplored screens ... no fixed screen, action or time
cap ... same thing repeating, stop".) Judged with a stubbed session; the counter is injected,
nothing sleeps.
- **(a) The bound.** `CrawlBounds.stop_after_no_new: int = 0` (CLI `--stop-after-no-new N`).
  `0` is off and every existing caller is unchanged; `crawl.json` written before the field existed
  loads with `0`.
- **(b) The counter.** `CrawlFrontier.actions_since_new: int = 0` (`schema/screen_graph.py`) counts consecutive actions that count
  toward `max_actions` and found no new screen (typed actions included). It resets to 0 whenever
  `screens_found` increases; discovery of the seed screen counts as new.
- **(c) It fires.** When `actions_since_new` reaches `stop_after_no_new` (> 0), the crawl stops with
  `stop_reason == "saturated"`, checked before every action and before every node (X4's cadence), so
  it stops after exactly N, never N plus a node. **Falsifiable:** N = 3 over a stubbed session whose
  controls all lead to already-seen screens stops at exactly 3 such actions, and the same fixture
  with a control that reveals a new screen after the 2nd action resets the counter and ends later.
- **(d) `0` never fires.** With `stop_after_no_new = 0`, a stub of 2000 consecutive no-new actions
  never ends the crawl as `saturated`.
- **(e) Reported as completed.** `explore_summary._STOP_CODES` gains `saturated`;
  `explore_status.terminal_status` returns the same COMPLETED status as for `"frontier empty"` (and
  X18(a)/(b) apply to it identically), `explore_status.is_success(crawl)` is true for it exactly as
  for a drained frontier (the tone every surface uses), and
  no surface calls it a bound or appends the `-- the <bound> bound fired` clause (X18(e)). Nodes
  still queued at the stop remain recorded `queued` in `nodes.jsonl` (X11) — none relabelled
  visited.
- **(f) A bound beats saturation.** If a `CrawlBounds` bound is reached at the same check, the bound
  is the named stop reason, so a bound is never reported as a completion.
- **(g) Model-free.** The rule reads only the counter and the bound (X19(f)).
- **(h) What N is (amended 2026-11-25, D-157 item 1; replaces D-155's "N = 50, `DEFAULT PENDING OWNER`").** The
  owner's default for the nothing-new stop count is **off (0)**, for the crawl start form (X29(e), X30(a)) as
  for the command line. An empty field stores `stop_after_no_new = 0`; a typed N above 0 turns the rule on and
  is used as typed (X29(e)(1) still refuses a negative or non-number): N actions in a row that found no new
  screen then end the crawl as `saturated`. With the rule off the crawl ends only on the other stops of
  X30(b): the frontier empties, Stop, the approval's expiry or action ceiling, `low_memory`, a crash, a lost
  process. A loop of screens (A to B to C to D to A) cannot trap it, and this is what makes off safe: an
  already-known screen is never queued again (`stages/explore_node.py:105`, `if new.id in rt.nodes: return`), so a return to A adds no
  work, and termination still holds because the approval's actions and wall clock are finite (X30(b)(4)). This
  line **reverses** the previous pin "the form's default is above 0"; that was the maker's proposal (50), never
  Umesh's number, and he has now ruled (D-157; words in the amendment log). **Defined once:** one named
  constant is the only definition of the form's default, read by the form, by the text shown next to the
  field (which says the rule is off unless a number is typed) and by the test; the command line keeps `0` =
  off (X22(a), unchanged), so the two defaults agree. **Falsifiable:** the form posted with the field empty
  stores 0 in `crawl.json`; changing the constant changes the form text, the stored value and the test
  together (one definition); a typed `20` is stored as 20 and a stub whose controls all lead to seen screens
  ends `saturated` after exactly 20 such actions (X22(c)); with the field empty the same stub is not ended by
  X22 (the crawl continues to its own end, X22(d)); a typed `0` is stored as 0. **The number is not chosen
  here:** N is set later from the longest-streak figure of (j).
- **(i) Leftovers are named (added 2026-11-25, D-155; D-040).** A `saturated` stop that leaves nodes `queued`
  is a completion (X22(e), unchanged) AND names every such screen: the coverage record (V7) lists each as one
  hole with reason `saturated` (the reason already in the closed set of `stages/crawl_coverage.py:31`), and
  the crawl page and summary say, in words the maker chooses, N and how many screens were queued and not
  visited. None is relabelled visited or explored. **Falsifiable:** a stub whose seed links to 6 screens and
  whose first actions all lead to seen screens, N = 3: the crawl ends `saturated`, the coverage record has
  exactly the unvisited screens as `saturated` holes (the identity of V7(c) holds), and the page text carries
  the count; a crawl whose frontier drained has no such text.
- **(j) The summary reports the longest nothing-new streak that was followed by a new screen (added 2026-11-25,
  D-157 item 1; `serves:` O4).** So N can be chosen from data, whatever N is (off or on). The crawl summary
  (`CrawlSummary`, the crawl page and the exported summary, one definition) states one figure: the largest
  number of consecutive counted actions (the `actions_since_new` run of (b)) that found no new screen and were
  then followed by an action that did. A run still open when the crawl ends, with no new screen after it, is
  **not** counted: it is the tail, never a figure that suggests N. A crawl in which no such run occurred
  reports `0`. The seed's discovery is a new screen (X22(b)), so no run precedes it. A crawl written before
  the field existed loads and its summary says the figure was not recorded, never `0`. The figure is computed
  from the counter alone (model-free, X22(g)) and is reported on every crawl, on or off, and for every stop
  reason. **Falsifiable:** a stub whose actions give the sequence no-new x7, new, no-new x3, new, no-new x12
  and then the frontier empties (N empty): the summary reports 7, not 12 and not 10; the same stub with
  N = 5 typed ends `saturated` after the first 5 no-new actions and reports `0` (that run was cut by the stop
  and no new screen followed it); a stub with no no-new action reports `0`; a pre-field `crawl.json` reports "not recorded". Mutation: counting the open tail makes the 12 case
  report 12 and the test red.

### X23 — A crash stop reason says where
(D-136.) `explore_status.crash_reason` returns the error type, its message and the last traceback
frame (file, line, function), not just the type's repr. **Falsifiable:** a stubbed session call
that raises `MemoryError()` (empty message) uncaught mid-walk (the post-action `explore_node.observe`
is the one session call the walk does not catch; a `session.goto` that raises an ORDINARY error is
caught and recorded as an errored edge, X7, and never reaches `crash_reason`; a resource-exhaustion
error from any session call is not ordinary and does reach it, X26, amended 2026-11-22) ends the crawl `aborted` with a `stop_reason`
containing `MemoryError`, a file name, a line number and a function name; an exception with a
message carries the message too. A bare `"MemoryError"` stop reason fails this criterion. The
reason is persisted in `crawl.json` and reaches every surface X16 lists.

### X24 — A dead browser ends the crawl at once
(D-136.) When the page, context or browser is closed (Playwright `TargetClosedError` or its
"target page, context or browser has been closed" form), `explore_return._recover` re-raises
instead of marking nodes abandoned and moving on, and the crawl ends `aborted` at once.
- The screens it never reached are listed in the stop reason or summary (D-040's naming rule);
  they remain `queued` on disk and are not marked abandoned, explored or visited.
- **Falsifiable (stubbed session, call-counted):** a session that raises the closed error while
  visiting node 2 of 5 receives NO further navigation or action call for nodes 3 to 5 and the crawl
  returns without spending any recovery or wait time; the old behaviour (every remaining node marked
  abandoned in turn, ~15 minutes live) fails it.
- **The other direction:** an ordinary recoverable error (timeout, navigation failure, off-domain
  landing) still follows X7's recovery (back, the node's own URL, `base_url`) and the crawl continues;
  a closed-browser error raised by the recovery step itself ends the crawl as well.
- Everything written before the abort loads (X11).

### X25 — A low-memory host stops the crawl cleanly, as a bound
(D-136, Umesh 2026-11-13; cause: the crawl `crawl_01M7AATSQ41082NK2JXF8WK2KT` aborted when the
Windows host ran out of commit.) Judged with the free-memory reader stubbed; nothing here depends on
the real machine.
- **(a) The bound.** `CrawlBounds.min_free_memory_mb: int = 0` (CLI `--min-free-memory-mb`).
  `0` is off: with it at `0` the reader's value, even `0`, never stops a crawl and an existing
  caller is unchanged; a `crawl.json` written before the field loads with `0`.
- **(b) The reader.** `core/host_memory.py` reports the host's free memory in MB as an int, or
  `None` when it cannot be read: free commit on Windows, `MemAvailable` on Linux. It never raises;
  any failure to read returns `None`. **When it returns `None`, the guard is off** — the crawl runs
  as if the bound were `0`, with no stop and no error. **Amended 2026-11-25 (D-155):** on Linux the reading
is the one of (f), and a guard that is on but cannot read is reported, not silent (f)(4).
- **(c) When it is checked.** Before the first action and at every step (X4's cadence: before every
  node and every action). **Falsifiable:** a reader stubbed below the bound stops a crawl having
  performed 0 actions; a reader that drops below after k actions stops it with `actions_used == k`.
  The comparison is strict: free memory equal to the bound does not stop the crawl.
- **(d) What stopping means.** The crawl closes the browser (the session's close is called, so no
  browser is left running) and ends with `stop_reason` naming `low_memory`. It is reported as a
  bound that fired and names what it left unreached (D-040), the same way `max_actions` does: status
  `STOPPED_BOUND`, never `COMPLETED`, `explore_summary._STOP_CODES` gains `low_memory`,
  `explore_status.is_success(crawl)` is false for it, and on a wall (X18(e)) it is a named bound. Nothing written before
  the stop is lost (X11).
- **(e) Model-free** (X19(f)), and no number is pinned by this contract: 3000 MB in the Pathlynks
  runs is provisional until a measured crawl names the process that grows (D-136).
- **(f) On Linux the reading reflects the container's limit, or says it cannot (added 2026-11-25, D-155).**
  Why: Cloud Run's documentation (container contract; execution environments) says a container runs under a
  cgroup controller that limits RAM and that exceeding the limit terminates the instance; it does not say what
  `/proc/meminfo` `MemAvailable` reports inside that environment, and nobody has measured it in a real
  instance. So `MemAvailable` alone may show the host and not the limit, and the guard would never fire
  before the kill. **Judged on fixtures only; nothing here claims how the live service behaves** (X29(j)(3)
  stays true: that is proven only by a measured crawl, an owner step). It holds whichever process runs the
  crawl (a thread of the web process or a separate job; the owner has not chosen): the reader reads the
  process's own cgroup.
  1. **Order.** `core/host_memory.py` reads cgroup v2 `memory.max` and `memory.current` from a directory
     argument that defaults to `/sys/fs/cgroup` (so a test points it at a temp directory). When `memory.max`
     holds a number, the reading is `(memory.max - memory.current) // 1 MiB`, never below 0, and
     `MemAvailable` is NOT consulted. When `memory.max` holds the text `max`, or the cgroup files do not
     exist, the reading is `MemAvailable` as in (b). Cgroup v1 (`memory.limit_in_bytes` and
     `memory.usage_in_bytes`) may be added by the maker; if it is, it gets its own fixture pair and the same
     rules. **Falsifiable:** a fixture with `memory.max` = 1000 MiB and `memory.current` = 400 MiB while
     `/proc/meminfo` is stubbed to a huge `MemAvailable` reads 600; the same fixture with `MemAvailable`
     stubbed tiny still reads 600; `memory.max` = `max` with `MemAvailable` = 1234 MiB reads 1234; no
     cgroup files reads `MemAvailable`.
  2. **The stop follows it.** With the bound at 500 and the fixture above (reading 600) the crawl runs;
     with `memory.current` = 700 MiB (reading 300) it stops with `low_memory` at the next check, (c)
     strict comparison unchanged, and the stop is reported as (d) says. **Falsifiable:** the same fixture
     directory changed between two checks flips a running stub crawl from running to `low_memory`.
  3. **What the figure includes.** `memory.current` counts everything the cgroup holds, including files
     written to the in-memory filesystem (screenshots, video, the crawl's own output when it sits there)
     and reclaimable file cache. The reader adds no separate accounting for the first; it does not
     subtract the second, so the guard may stop a crawl earlier than strictly needed: that is the safe
     direction and it is stated, not hidden. Whether to subtract reclaimable cache is left to the owner
     (`DEFAULT PENDING OWNER`: not subtracted). **Falsifiable:** a fixture whose `memory.stat` reports a
     large reclaimable figure still reads `max - current`.
  4. **A guard that is on and cannot read says so.** When `min_free_memory_mb` is above 0 and the reading
     is `None` (no cgroup limit file readable and no `MemAvailable`; or a cgroup limit file that exists but
     does not parse, or a `memory.current` that cannot be read), the crawl is NOT stopped and the reader
     NEVER falls back to `MemAvailable` after a failed cgroup read (that is the silent host reading this
     criterion exists to prevent). Instead the crawl records once, in a surface the maker names (one
     scrubbed log line and the crawl summary text; a new stored field needs the owner's or a DECISIONS
     entry's authorization first, since D-136 names only `min_free_memory_mb` in `schema/crawl.py`), the
     words "memory guard unavailable" and a reason class (`no_cgroup_limit_and_no_meminfo`, `unparseable`,
     `unreadable`). With the bound at 0 nothing is recorded (the guard is off by choice). **Falsifiable:**
     an unparseable `memory.max` with the bound at 500: the crawl runs to its natural end, exactly one such
     line exists, `MemAvailable` was not read (a spy on the reader's file open); the same with the bound
     at 0 records nothing; a bound at 500 and a readable fixture records nothing.
  5. **Never raises.** (b) still holds for every fixture above, including an unreadable directory and a
     file with non-ASCII bytes.

### X26 — A resource-exhaustion error inside the walk is a crash, never an errored edge
(D-137 item 8, Approved-by Umesh 2026-11-14: "hnnn", fix it; AT-1447; unit `d137-fixes`.) `serves:`
O4 (an honest stop: a crawl that died of memory is never reported as complete), D-136, X23-X25.
Judged with a stubbed session; nothing here depends on the real machine.
- **(a) Which errors.** A *resource-exhaustion error* is `MemoryError`, `RecursionError`, or an
  `OSError` whose `errno` is `ENOMEM`, `ENOSPC`, `EMFILE` or `ENFILE`. (The set is the checker's
  choice, listed so the maker builds to it; Umesh may widen it by feedback.)
- **(b) Not swallowed.** When a session call made by the walk or by its recovery (X7) raises one,
  whether it is `session.goto`, `click`, `fill`, `settle`, `back` or the post-action `observe`,
  `explore_node.try_action` and `explore_return._recover` do not catch it as an errored edge or as
  a recoverable failure: it propagates to the crawl's top-level handler, exactly as X23's
  uncaught `observe` already does. The edge is not recorded `errored`, the node is not marked
  abandoned, visited or explored, and no later navigation or action call is made.
- **(c) What the crawl reports.** The crawl ends non-completed: status `aborted`,
  `stop_reason` from `explore_status.crash_reason` naming the error type, its message when it has
  one, and the last traceback frame as file, line and function (X23 verbatim). **Falsifiable
  (stubbed session, call-counted):** a `session.goto` that raises `MemoryError()` on node 2 of 5
  (the case probed in `qa/verdicts/crawl-memory-safety.md`, P3, which today gives `completed` and
  `frontier empty`) ends the crawl `aborted` with a `stop_reason` containing `MemoryError`, a file
  name, a line number and a function name, and the session receives no navigation or action call
  for nodes 3 to 5. Repeat for `click` raising `MemoryError()`, for `RecursionError()` and for
  `OSError(errno.ENOSPC, "No space left on device")`; for the last, the message is in the reason.
- **(d) Screens left queued.** The screens never reached stay `queued` on disk and are named in the
  stop reason or summary (D-040, as X24); everything written before the abort loads (X11).
- **(e) The other direction.** An ordinary `Exception` from `goto` or a click (a timeout, a
  navigation failure, an `OSError` with another errno such as `ECONNRESET`) is still an errored edge
  with X7's recovery and the crawl continues; a dead browser still ends the crawl as X24; a
  `NavigationRefused` is still `OFF_DOMAIN_REFUSED`. One test each.

### X27 — A project can declare a view-only guard, and a guarded crawl cannot write
(D-138 and D-139, Approved-by Umesh 2026-11-22: "hnn guard ka tareeka thik hai, bana do"; and D-140,
Approved-by Umesh 2026-11-22: "haan teeno, bana do", which adds (o) and (p); unit
`erp-view-guard`; `serves:` O4, an honest crawl, and D-053's rule that the supplied account is the
scope. This adds a second, harder layer under X5 for a project whose target holds real staff, money
approvals and real mail. X5's name-based deny-list is D-016's accepted limit: most write buttons on
that target are plain click buttons whose names match no word. This criterion stops the write at the
browser instead of guessing at the button.) **Criticality: HIGH.** It is a safety guard on a
production target; D-139 names it a dual-check unit (`dual-trigger: security`), and removing or
weakening any of (a)-(p) is a CRITICAL amendment (a human decides), never routine.
**How it is judged (all of it, no live site).** A local fixture server that counts, by method and
path, the requests it actually receives, plus a second fixture host and a minimal websocket
endpoint that count what they receive, driven by a real Chromium through `BrowserSession`
(X3's precedent). **The fixture server's own count is the ground truth.** A guard that counts a stop
and still lets the request out must fail, so no sub-criterion below is proven by the guard's own
counters alone. Each is falsifiable both ways: the thing is stopped, and the neighbouring thing that
must still work is not. **Scope.** (a)-(n) and (p) govern crawls: the CLI crawl, and the crawl a UI
Explore route starts. (o) governs ordinary case runs: on a project that declares the guard they are
refused, at every entry point. `run_case` itself (E5) is unchanged by X27: it still performs exactly
a case's steps, and the crawl still uses it for the project's login case. Role probes, the
cross-role runner and the manual login (`autotester login`, a human signing in) are not ordinary case
runs and are unchanged by X27; (o)'s caller inventory pins that.
- **(a) Declaration: opt-in, per project; an undeclared project is unchanged.** One project field,
  `Project.view_only_guard`, default `None`. `None` (absent, or `null` in the file) means no guard
  and is omitted when the project is saved, never written as an empty object, so a project file that
  never declared it loads and saves byte-identically (the pinned pre-G11 fixture,
  `tests/test_multi_role_schema.py`). When declared it is a schema model (C1, `extra="forbid"`) with
  three keys: `allowed_paths` (a non-empty list of path prefixes), `excluded_paths` (a list, default
  empty), `refused_names` (a list of regular expressions, default empty). An unknown key is rejected
  at load. **Regression check, its own test:** the same fixture crawl run for a project that does not
  declare it behaves exactly as today in every respect (c)-(p) names: a POST fired by the fixture page
  reaches the fixture server, a download is not cancelled by the guard, a page outside any path is
  crawled and its document request reaches the fixture server (p), a button no default word matches
  is pressed, an ordinary case run starts (o), the crawl summary has no guard section (it reads as not
  declared), and the CLI summary line is byte-identical. The same test with the field declared flips
  each of those.
- **(b) Every entry point applies it, and a self-contradicting declaration is refused when the
  project loads.** The CLI crawl command and the UI Explore route both read the declaration from the
  project and pass it to the crawl; no entry point can start a crawl on a declaring project without
  it, and none has its own switch to turn it off. A project that declares the guard together with
  `write_policy` `test_account` or `allow_writes`, or together with `crawl_typing: true`, fails to
  load, with a message that names both fields and says they contradict. (The guard is view-only, so a
  policy that allows form submits or typing, even though a submit would be stopped, is a declaration
  nobody can mean.) A guard with `write_policy` `read_only` (also the default when the field is
  absent) and `crawl_typing` `None` or `false` loads. Also refused at load, each with a message naming
  the key: an empty `allowed_paths`; a path that does not start with `/` or contains `?`, `#` or a
  `..` segment; a `refused_names` entry that is not a valid regular expression or that matches the
  empty string (it would refuse every control). The check is made again where the crawl starts, so a
  policy built in code with `synthetic_typing` true or a writing `write_policy` is refused under (h)
  and no action is taken. **Falsifiable:** each refused combination fails to load and a crawl on a
  hand-built violating policy takes no action; each allowed combination loads and crawls.
- **(c) The method stop: only GET, HEAD and OPTIONS leave.** Once armed (d), every request the
  browser makes whose method is not GET, HEAD or OPTIONS is aborted before it leaves the machine,
  to **every host**, not only the project's allowed domains (a write to any host is still a write
  made by the crawl). The test is an allow-list on the method, so an unusual or lower-case method
  (`patch`, `PROPFIND`) is stopped; GET, HEAD and OPTIONS pass. It covers every way a page sends a
  request: `fetch`, `XMLHttpRequest`, a top-level form POST (also with `target=_blank`), a form POST
  inside an iframe, `navigator.sendBeacon`, and a POST that a page fires while it is being left.
  **Falsifiable (fixture count):** a page that sends POST, PUT, PATCH, DELETE, lower-case `patch` and
  `PROPFIND` by each route above leaves the fixture server's count for each at 0 while the same page's
  GET, HEAD and OPTIONS reach it (count at least 1); the same POST to the second fixture host, which is
  not in the project's `allowed_domains`, is also at 0.
- **(d) When it arms; the login case still works; once armed it stays armed.** With a login case,
  the guard is installed before the login case's first request (h) but lets that case's own requests
  through, and is armed when the login case has finished and **before the first action the crawl
  itself originates**; there is no gap between the two. With no login case it is armed before the
  first navigation. The path stop (p) arms at the same moment as the method stop and never earlier,
  so the login case may pass through a page outside the limit (a sign-in redirect) and (j)(3)
  covers where it lands; the login case itself is not an ordinary case run under (o). **Falsifiable:** the login case's POST reaches the fixture server (count 1) and
  the login works; a POST fired by the post-login page after the case ended, and the first POST the
  crawl causes, are at 0; with no login case, a POST the seed page fires as it loads is at 0. Nothing
  disarms it: after an X7 recovery (back, the node's own URL, `base_url`) and after a re-login form
  is met, a POST is still at 0. A crawl that ends at the login wall (X18) never arms and never needs
  to.
- **(e) It holds for every page, popup, tab and frame, and no other request hook is a way round.**
  The stop is on the whole browser context, not on the first page. **Falsifiable:** a POST fired by a
  popup opened with `window.open`, by a tab opened with `target=_blank`, by a page created after
  arming, by an iframe and by a dedicated worker is at 0 in each case. With the existing role-probe
  request hook (`HopWatch`) attached to the guarded page, a top-level form POST is still at 0: a
  page-level handler that sends a request itself must not reach the network ahead of the guard.
- **(f) A service worker is not a way round.** A guarded session runs no service worker: registration
  is blocked, and a worker that an earlier unguarded session registered in the same browser profile
  neither handles nor sends a request. **Falsifiable:** a first session without the guard registers a
  worker that forwards a page's POST; a second, guarded session on the same profile directory loads
  that page and its POST is at 0; a page that tries to register a worker in the guarded session gets
  none.
- **(g) Websockets are refused, not trusted.** The installed Playwright is 1.62.0 (`uv.lock`), which
  has `route_web_socket` on both the page and the context (checked in the installed package), so
  refusal is required here, not optional. After arming, no frame that a page sends over a websocket
  reaches a server: a socket opened after arming is refused so the fixture's endpoint sees no
  handshake, and a socket the login page opened earlier carries no page-to-server frame once armed.
  Each refused socket is counted. If the websocket stop cannot be installed, (h) applies. The report
  never says view-only for a transport the guard did not stop (m). **Falsifiable:** fixture endpoint
  handshake count 0 and frame count 0 after arming, in both the new-socket and the earlier-socket
  case; before arming (the login page) the same socket works.
- **(h) Fail closed.** Every part of the guard (the request stop, the websocket stop, the
  service-worker block, the download stop (k), the path stop (p)) is installed and confirmed active **before the first
  browser navigation of any kind**, the login case's included. If any part cannot be installed or
  confirmed, or the declaration or policy fails the check made at start (b), the crawl takes **no
  action at all**: no navigation, no click, no login case. It closes the browser and ends non-completed
  (status `aborted`) with a stop reason that carries the code `view_only_guard` and names the part
  that failed, and the crawl summary's stop-code list gains `view_only_guard`. A request handler that
  raises at run time aborts the request instead of letting it through, and counts it as stopped. A
  context or page the session creates again during a crawl is guarded before any action on it, or the
  crawl ends under the same code. **Falsifiable (fixture count and stub):** with the request route, the
  websocket route, the path stop or the service-worker block made to raise on install, the fixture server receives
  zero requests of any method, including the seed GET and the login case, the stop reason contains
  `view_only_guard` and the part's name, and the crawl is not `completed`; with a handler forced to
  raise on one POST, that POST is at 0; with a healthy install the same crawl runs to its normal stop.
- **(i) The path limit is by whole path segments.** A path is **inside** when, after normalisation, it
  equals or lies below one `allowed_paths` entry and does not equal or lie below any `excluded_paths`
  entry, **at every reading of the path** (readings: below; amended 2026-11-22). Normalisation of one
  reading: the query string and fragment are ignored; a backslash reads as a slash (what a browser
  sends); dot segments are resolved; repeated slashes collapse; a `;parameter` suffix on a segment is
  dropped; a trailing slash does not matter. Excluded paths are compared case-insensitively (a server may
  ignore case), allowed paths case-sensitively, so a case variant is never read as inside by accident.
  The limit applies by the same rule on every host the project allows. It is the one test that (j) and
  (p) both use. **Falsifiable (table-driven,
  with `allowed_paths` `/erp` and `excluded_paths` `/erp/admin`, `/erp/finance`):** inside: `/erp`,
  `/erp/`, `/erp/staff/list`, `/erp/financials`, `/erp/finance-help`, `/erp/adminx`; outside: `/erpx`,
  `/other`, `/ERP/x`, `/erp/admin`, `/erp/finance`, `/erp/finance/pnl`, `/erp/FINANCE/pnl`,
  `/erp/./finance`, `/erp/a/../finance`, `/erp/%66inance`, `/erp//finance`, `/erp/finance;x=1`,
  `/erp/finance?next=/erp/ok`, and, added 2026-11-22 (review point 8), `/erp/%2566inance`,
  `/erp/%252566inance`, `/erp/%252525252566inance` (needs six decodings to settle),
  `/erp/%252e%252e/finance` (a second decoding reads it as `/finance`, outside the allowed path),
  `/erp/admin.`, `/erp/admin..`, `/erp/admin%20`, `/erp/finance%2e`, `/erp\finance`, `/erp.`; and
  inside, added with them as the other direction: `/erp/staff%2520list`, `/erp/a.b`, `/erp/admin.x`,
  `/erp/100%25`. A plain string-prefix reading fails it in both directions. **What the
  limit does not do:** it does not stop a page's own background GET requests (an image, script,
  stylesheet, font, or a plain `fetch`/XHR that is not a page-data request) unless their path lies
  under an excluded path; (p) is the full rule (an inside page whose script GETs `/api/x`, outside the
  allowed paths but under no excluded path, still loads and the GET is received). It cannot see a
  fragment, so a product that routes by fragment (`/#/admin`) cannot be limited by path and a
  project must not rely on it for that.
  **Readings (amended 2026-11-22, inbox review point 8; D-139, D-140 point 3; this departs from
  "percent-decoded once" and says so).** The ERP's server stack is not known, and a proxy and an
  app that each decode would serve `/erp/finance` for `/erp/%2566inance`; so one decoding is not
  enough to keep an excluded page out. A path is read as a series: **reading 1** is the path
  percent-decoded once (the old rule, unchanged); each next reading decodes the previous one once
  more, until a decoding leaves the text unchanged (the fixed point), **after at most 5 decodings**;
  a path that is still changing after the 5th (a 6th would change it again, no fixed point) is
  **outside**. Every reading is normalised as above. A path is inside only when **every reading** is
  allowed and **no reading** is excluded. For the excluded test only, each segment of a reading
  also loses its trailing dots and spaces (a segment left empty is dropped), because a server may
  drop them: `admin.`, `admin..` and `admin ` (from `%20`) read as `admin`. **So the two tests now
  differ, and this says how:** both are applied to every reading; only the excluded test strips
  trailing dots and spaces (the allowed test does not, so `/erp.` is outside and is never read as
  `/erp`). The maker asked that the allowed test stay at one decoding; applied to reading 1 alone it
  would let `/erp/%252e%252e/finance` through (a double-decoding server reads it as `/finance`), so
  it is applied to each reading, and reading 1 alone is as before. Every added reading can only add
  a reason to stop, never remove one: a path that reading 1 calls outside stays outside. The
  fixture server of the table's judging decodes each path to a fixed point and drops trailing dots
  and spaces before it routes, the stack the rows suppose, so each outside row reaches the Finance
  page (marker included) if it is let through.
  **What is not a path (amended 2026-11-22, inbox review points 9 and 10).** The test takes a
  string. A string that starts with exactly one `/` is a path. An absolute `http` or `https` URL
  (the scheme in any case) is judged by its path; its host is X7's. **Any other string is not
  judged and reads as outside the limit, not allowed and excluded**: a protocol-relative
  `//h/erp/admin`, `blob:https://h/erp/admin`, a `data:`, `javascript:`, `file:`, `ftp:` or `ws:`
  URL, a relative `erp/staff`, the empty string, and a string that cannot be parsed
  (`http://[bad/erp/admin`). The test **never raises**: the `ValueError` that parsing a malformed URL
  raises is an answer ("outside"), not an exception out of the walk or out of a link check; the
  request handler's stop-on-raise of (h) stays as the second line. **Falsifiable (unit table, no
  browser):** `is_inside`, `is_allowed` and `is_excluded` answer False, False, True for each string
  above and raise for none; for `http://h/erp/staff` and `HTTPS://h/erp/staff/list` they answer True,
  True, False; for `//h/erp/staff` they answer False, False, True (a caller that holds such a link
  resolves it against the page first, (j)(2)).
- **(j) The seed, the controls and the landing.**
  1. **A seed outside the limit refuses to start.** A `base_url` (seed) whose path is not inside the
     limit takes no action: `view_only_guard` stop reason naming the seed and the limit, as (h), zero
     requests.
  2. **A control whose target URL is known and lies outside is not pressed.** For a control that
     carries its target (a link with an `href`, resolved against the page) on an allowed host, a target
     outside the limit means zero click calls and zero requests for it; it is recorded as a refused
     control with the reason "outside the path limit" and counted (m). A control whose target is not
     known (a button, a script) is pressed as before and the next item covers it. An off-domain target
     stays X7's, unchanged. **Which `href` is judged (amended 2026-11-22, review points 9 and 10):**
     the `href` is resolved against the page first, so `//h/erp/admin` is judged as the
     `https://h/erp/admin` it is. A resolved absolute `http` or `https` target is judged by (i). An
     `href` that cannot be parsed or resolved (`http://[bad/erp/admin`) counts as outside: zero click
     calls, recorded as a refused control with the reason "outside the path limit", counted, and no
     exception out of the walk. An `href` that resolves to another scheme (`javascript:`, `mailto:`,
     `tel:`, `data:`, `blob:`) is a script or a non-navigation, its target is not known, and it is
     pressed as before, so a `javascript:void(0)` menu toggle still opens. **Falsifiable (fixture):**
     `<a href="http://[bad/erp/admin">` and `<a href="//www.fixture.test/erp/finance/pnl">` get zero
     click calls and the fixture count for that path is 0; `<a href="javascript:void(0)">` and
     `<a href="//www.fixture.test/erp/financials">` are pressed.
  3. **A landing outside the limit is recorded, returned from, and read for nothing.** This is the
     second layer behind (p): (p) keeps the request for an excluded page from leaving, and this rule
     still holds for what (p) cannot see (a client-side route change that makes no request, a page
     whose data a script already holds, a sign-in redirect before (p) is armed) and when the network
     stop is not in force. If an action (or the login case) ends with the document outside the limit
     (a redirect, a client-side route),
     the crawl records it as an out-of-limit page, runs X7's recovery (back, the node's own URL,
     `base_url`), creates no node from it, enumerates and presses nothing on it, and stores **no
     screenshot and no page text**: no DOM text, title, console text, response body or observation of
     that page reaches a node, an issue or a file, because it can hold staff personal data. What is
     kept is the count and the URL passed through the existing scrub path with its query string and
     fragment dropped. The crawl continues.
  **Falsifiable (fixture):** a seed at `/erp/finance` refuses to start with the fixture count at 0; a
  link to `/erp/finance/pnl` is never clicked and the fixture sees no request for that path from the
  crawl; a button whose click only changes the address with `history.pushState` to `/erp/finance/pnl`
  and writes the marker text `STAFF-SALARY-MARKER` into the page with its own script (no request is
  made, so (p) cannot see it) is recorded once, the marker string appears in nothing the crawl wrote
  (search the whole crawl output tree), no node exists for it, and the crawl goes on to the next
  screen; a button whose click makes the server redirect to `/erp/finance/pnl` ends the same way
  (recorded, no node, marker nowhere) with the fixture's count for that path at 0 under (p); the other
  direction, a link to `/erp/financials` is pressed and its page is stored. The pushState case is
  run with the network stop in force, so this layer is proven on its own.
- **(k) Downloads are off.** A download started by any action, from any page, popup or tab (a
  server `Content-Disposition: attachment` reply, a link with `download`, a client-built blob), is
  cancelled; no file is written to disk (the browser's download location and the project tree are
  empty of it), and the stop is counted (m). It is neither an errored edge nor a product issue.
  **Falsifiable:** a server-sent attachment, a `blob:` download and a download started in a popup each
  leave no file anywhere under the run's directories and add one to the downloads count; the other
  direction, a page that merely shows the same data inline is crawled normally.
- **(l) Project-declared refused names add to the default deny-list; they never remove one.** Every
  `refused_names` pattern is matched against a control's name the same way the default patterns are,
  and the result is in force wherever a control may be pressed, **including a control a model ordered
  (X12)**: a model orders controls and never chooses or performs one, and a refused name stays refused
  whatever the order. A control that matches is not pressed (zero click calls) and is recorded as a
  refused control with the reason "project-declared name", listed with the default refusals (X16).
  The defaults (D-016's deny-list and X6's never-click list) stay in force with an empty declared list
  and with any declared list; there is no key that loosens them (an `allow_*` or `remove_*` key is an
  unknown key, refused at load under (a)). **Falsifiable:** a fixture button named `Mark Paid`, which
  no default word matches: pressed for a project that does not declare the guard, not pressed when
  `refused_names` holds `\bmark paid\b` (and likewise `Start Batch`, `Close Batch`, `Notify`, `Sync
  Now`); a `Delete` button is refused with an empty declared list; `Log out` is refused with any list.
- **(m) The honest record: what the guard stopped is counted, named and kept apart from bugs.**
  1. **Counts by kind.** The crawl summary carries, for a project that declares the guard, one block
     with the exact number of: requests stopped (by method), websockets refused, downloads cancelled,
     out-of-limit pages, requests stopped at the path limit (p) (split by class: under an excluded
     path, outside the allowed paths), and refused controls (split by reason: outside the path limit,
     project-declared name). A request is counted once: a request that both fails the method test and
     lies outside the limit counts under its method, so the totals add up to the stops the fixture
     server did not see. A declared guard that stopped nothing shows zeros, never an absent block; an undeclared
     project shows no guard section, so a reader can tell "not guarded" from "guarded, nothing
     stopped". A `crawl.json` written before the block loads as undeclared. The block is written
     incrementally and survives a crash (X11).
  2. **What was stopped, safely.** Alongside the counts, a list of stops grouped by method and URL
     (scrubbed, with the query string and fragment dropped) and the node id they happened on, with a
     count per group, capped at 200 groups, with the totals exact beyond the cap. It never holds a
     request body, a header or a cookie. A declared secret or an email in a stopped POST body appears
     nowhere on disk.
  3. **Every surface that lists a crawl's result shows it.** The CLI summary line, the crawl page and
     the workbook, each saying "stopped by the guard" in those words and never "failed", "error" or
     "bug": the CLI line carries the counts of (1) when the guard is declared and is byte-unchanged when
     it is not; the crawl page has its own stat and card; the workbook has its own sheet, `Stopped by
     the guard`, and summary rows. The text states the guard's limit as a fixed line, present only when
     declared: it stops HTTP(S) requests whose method is not GET, HEAD or OPTIONS, websockets, and
     requests for pages outside the path limit; a GET that changes server state and is not under an
     excluded path is not stopped; any other transport is not covered; so the report never
     says more than "view-only by method".
  4. **Not an issue, not a tool failure, not noise.** A request the guard aborted fires the browser's
     request-failed event; the crawl tells its own aborts from real failures, so a guard stop files no
     `CrawlIssue`, adds nothing to `tool_failures` (X16) and adds nothing to the third-party noise count
     (X9); this holds for a path-limit stop (p) as for a method stop, including the browser error page
     a stopped document request leaves behind. **The other direction, on a guarded project:** a first-party GET that returns 404, and a GET
     whose connection the fixture server resets, are filed as issues exactly as on an undeclared project.
  5. **A real bug is told apart from the guard's own effect, and nothing is hidden.** Each recorded
     screen carries the number of guard stops (requests, path-limit requests, websockets, downloads) that happened on it: the
     screen the action was pressed from and the screen it landed on. An issue seen on a screen where that
     number is above zero is still recorded, still counted in `issues`, and carries the label "seen on a
     screen where the guard stopped N request(s)" on every surface that lists issues; the summary also
     says how many issues carry it. An issue on a screen with no stop carries no label.
     **Falsifiable:** a fixture page that loads its data by POST on load (stopped, so it shows an error
     banner) and also logs an unrelated console error: that issue is labelled, the stop is counted, and
     the banner is not an issue by itself; a second page with no stop and a 404 image: its issue has no
     label.
- **(n) Unchanged.** X7 (host re-check), X21 (typing declaration), X6 (never-click list), the signed
  `RunApproval` and its production flag, and the D-016 deny-list all stay as written. The guard adds
  to them and removes nothing; a guarded crawl still needs a valid approval, and a production approval
  stays `production: true`. E5 and `team-foundation.md` TF1 and TF2 stay as written for a project that
  does not declare the guard; for one that does, (o)'s refusal is made first and the TF1 and TF2
  checks then never run (nothing to run).
- **(o) On a guarded project an ordinary case run is refused, at every entry point, before anything
  starts.** (D-140 point 2. The maker put it: "Guard wale project par normal test case runs bhi band
  karu? ... Meri salah: haan, band."; Umesh: "haan teeno, bana do". Placed here and not in
  `team-foundation.md` because X27 owns the declaration and the refusal is a property of the
  declaration; TF1 and TF2 are unchanged and carry a one-line pointer here.)
  1. **The rule.** A project that declares the guard accepts no ordinary case run: a run of its
     cases, all or a chosen few, from any trigger (the UI Run button, the queue, the Test button, the
     scheduler, the CLI, MCP, the orchestrate pipeline). The refusal is the **first gate**, ahead of
     every TF1 and TF2 check (no cases, no provider, credentials, approval), so a guarded project with
     no cases, no provider or no approval still gets this reason. It is made when the request arrives
     and again when a queued run starts (hosting HO19), so a run queued before the declaration was
     added is refused at its start. Before it: no run directory, no browser, no provider call.
  2. **A named reason, one wording.** The message carries the code `view_only_guard`, the project's
     slug, and says that case runs are refused on a project that declares `view_only_guard` and that
     removing the declaration from the project file lifts the refusal. One constant, used by every
     entry point.
  3. **Every entry point, one test each,** with the browser and provider seams counting starts and
     calls (both 0) and, where a fixture server is wired, its request count (0): the UI
     `POST /projects/{slug}/run` (`ui/routes_runs.py::trigger_run`: HTTP 403 with the reason, nothing
     queued); a queue entry that was queued before the declaration existed (`_run_queued` ->
     `launch_run`: ends `refused`); the Test button (`ui/routes_team_run.py::press_test`: its existing
     refused-launch path); the scheduler tick (`cli_schedule.py`, `stages/schedule_wiring.py`: the slot
     is recorded refused with the reason, no `Run`); `autotester run <slug>` (`cli_run.py::regress_cmd`
     through `run_service.run_regression`: exit code `ExitCode.REFUSED`, the report names the reason),
     and its `--dry-run`, which also reports the refusal and lists no case (a dry run that listed
     cases would promise a run that cannot start); the MCP `run_tests` tool (`mcp_server.py`, the same
     report as the CLI); and the orchestrate pipeline's EXECUTE stage
     (`stages/orchestrate_execute.py::execute_pipeline_batch`), which runs cases in a browser without
     going through `prepare_run`: refused with the same reason before its `execution-progress` file is
     written. A project without the declaration runs through each of these as today (the other
     direction, (a)).
  4. **Neither a product failure nor a tool failure.** A refusal leaves no `Run`, no `RawResult`, no
     `Verdict`, no bug-loop event, nothing in `tool_failures`, and is in no pass, fail, inconclusive
     or blocked total. Each surface uses the code it already uses for a refusal: HTTP 403, queue state
     `refused`, `ExitCode.REFUSED`; `TEST_FAILED`, `INFRA`, `INTERNAL`, `USAGE` and `INCONCLUSIVE` are
     each a failure of this line. At the orchestrate stage the record is the one a missing approval
     leaves there today, with no new state.
  5. **No exemption and no switch.** The refusal is lifted only by removing the declaration from the
     project file. There is no CLI option, environment variable, request parameter or header, trigger
     value, queue field, UI control or per-case marker that lifts it. No case is exempt: the project's
     public-page cases, and the login case run alone, are refused too ("normal test case runs bhi
     band"; nothing narrower was approved). **Falsifiable:** every entry point of 3, called with each
     trigger value, with a slot key, with a priority filter that selects only one case (the login
     case; a public-page case) and with an environment variable named to look like an override, is
     refused with the browser seam at 0; the same project file with the declaration removed starts the
     run (browser seam at 1) at the same entry point.
  6. **The crawl's own login keeps working, in the same test.** The crawl signs in by running the
     project's login case through `run_case` inside the crawl session, not through the launcher, and
     (o) leaves that path alone. On one guarded fixture project, in one test: `launch_run` is
     refused (browser seam 0) and the crawl's login case POST reaches the fixture server (count 1)
     and signs in ((d)). Neither half can pass by switching the other off.
  7. **A new entry point cannot slip past.** A test pins every non-test module under `src/` and
     `scripts/` that calls `run_case`, `run_and_grade_case`, `run_and_grade_case_resilient`,
     `execute_pipeline_batch` or `launch_run`, or constructs a `BrowserSession`, in a table whose
     every row says one of: refused under (o) (with its test id); the crawl or its login case
     ((d)); or not an ordinary case run, with the reason (the role probes and `cross_role_runner`
     (no caller today), `autotester login` (a human signs in), the agent layer's `_run_case` (no
     production caller), and a script that builds its own demo project in code, naming it). A caller
     not in the table fails the test. **Falsifiable:** a stub module that calls `launch_run` and is not
     in the table fails it; deleting the refusal from any one entry point of 3 fails that entry
     point's test.
- **(p) A request for a page outside the limit is stopped at the network, so the page's content
  never reaches the browser.** (D-140 point 3. The maker put it: "Admin / Finance page ko khulne se
  pehle hi network par rok du? ... pehle hi rok do, taaki wo data browser tak aaye hi nahi."; Umesh:
  "haan teeno, bana do".) It is the first layer; (j)(3) stays as the second. It is armed with the
  method stop (d), applies on every host the project allows, uses (i)'s test of inside and outside,
  and is part of the fail-closed install (h).
  1. **What is stopped.** A request is aborted before it leaves the machine when (A) its path lies
     **under an excluded path**: every request of any resource type and any method, so the document,
     an iframe, a `fetch` or XHR, a script, a prefetch, a beacon, the data fetch a Next.js app makes
     for an in-app navigation (a GET on the same path with the `_rsc` query parameter or the `RSC: 1`
     header) and an API path that sits under an excluded prefix are all stopped; or (B) its path is
     **outside the allowed paths** and it is a **page request**: a document request (the main frame,
     a popup, a new tab, an iframe) or a page-data request (a `fetch` or XHR carrying the `_rsc`
     query parameter or the `RSC: 1` header, prefetches included). Everything else on a host the
     project allows passes, whatever its path: images, stylesheets, scripts, fonts, media and plain
     `fetch` or XHR calls (a site logo, a favicon, `/_next/static/...`, `/api/x`) outside the allowed
     paths and under no excluded path, because stopping them changes how an allowed page looks and
     they hold no excluded page. A host the project does not allow is not governed by the path limit
     (X7 and (c) as before). A request is counted once, under its method if (c) already stops it.
     **Only absolute http(s) request URLs are judged (amended 2026-11-22, review point 10).** (p)
     asks (i)'s test only for an absolute `http` or `https` request URL. A request with another
     scheme (`data:`, `blob:`, `about:`) is not judged by (p), is not stopped by it and is not
     counted (a `data:` image still loads; a `blob:` built in the page makes no network request);
     `ws:` and `wss:` are (g)'s. Because (i) reads every non-path form as outside, this sentence is
     what keeps those requests passing. **Falsifiable:** a stub request for
     `data:image/png;base64,AAAA`, `blob:https://www.fixture.test/1` and `about:blank` is
     continued, not aborted, and no counter moves; in the fixture a page with a `data:` image and a
     `blob:` image loads both.
  2. **Redirects.** A redirect hop is a request. An inside request answered with a redirect to an
     excluded or outside path has the follow-up request stopped before it leaves; the fixture's count
     for the target path is 0. If the browser layer cannot stop a hop before it is sent, (p) is unmet
     for that case and the unit says so; it is never relaxed to "recorded after".
  3. **The ground truth is the fixture server's own count per path**, not the guard's counter.
     **Falsifiable:** for each outside row of (i)'s path table (the non-path strings of (i) are no
     request), sent as a document request (as the browser
     sends the URL; a row the browser rewrites before sending is judged by the request it really
     makes), the count is 0 and the marker `STAFF-SALARY-MARKER`, which the fixture serves on those
     paths, appears in nothing the crawl wrote; for each inside row the count is at least 1 and the
     page is stored. Also, by count: an inside page whose script prefetches
     `/erp/finance?_rsc=x` with `RSC: 1`, at load and on a click, leaves that path at 0, while the
     same fetch to the inside `/erp/staff/list?_rsc=x` reaches it; `GET /erp/finance/api/data` (under
     an excluded path) is 0; `GET /api/x` as a plain `fetch`, and a logo image under no allowed path,
     reach the fixture (at least 1); `GET /other` as a document is 0 and `GET /other?_rsc=1` as a
     `fetch` is 0; a `window.open('/erp/finance')` and an `<iframe src="/erp/finance/pnl">` are 0.
  4. **What follows a stop.** A stopped document request leaves the browser on its own error page; the
     crawl treats the action as a landing outside the limit ((j)(3)): recorded once as an out-of-limit
     page, X7's recovery runs, no node, no screenshot, no page text (the error page's text
     included). A stopped request that is not a document (a prefetch, a fetch) does not fail the
     action; the page carries on. Each is counted and listed per (m), is not an issue, a tool failure
     or noise, and adds to the screen's stop number ((m)(5)).
  5. **Not decided here.** Whether an API prefix that serves Admin or Finance data but sits outside the
     declared excluded paths should be added to them is the project file's declaration, not this
     criterion; (p) stops what the declaration names, and the report line of (m)(3) says a GET not
     under an excluded path is not stopped.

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

### X29 — A crawl started on the deployed site runs in the background, one at a time, and can be stopped
(D-142, Approved-by Umesh 2026-11-23: "hnn", in reply to the ask for one new file,
`src/autotester/ui/crawl_runner.py`, so that "a crawl on the server" runs in the background with a Stop
control; unit `crawl-runner`; `serves:` O4, an honest stop, and D-134 rule 2, no fixed cap while screens
remain. Why: on 22 Nov Umesh asked that crawls run on the deployed server and not on his laptop; the
UI route ran the whole crawl inside one web request (`ui/routes_crawls.py:226-272`), the live service
cuts a request at 300 s, and a crawl had no Stop control and no stop-when-nothing-new or free-memory
limit on the form.) **Criticality: HIGH.** It gives the consent gate (D-018) a new call site, adds a
state-changing route, moves the credential store load to a thread, and launches write-capable crawls
(typing and submit on a declared test account, X21, X28) from a shared server. D-142 names it a
dual-check unit (the checker's reading of the trigger is in the amendment log). Removing or weakening
(c), (d)(1)-(2), (f)(1), (f)(2) or (g)(3) is a CRITICAL amendment (a human decides), never routine.
**Scope.** Exactly one new source file, `ui/crawl_runner.py`, one job: run one crawl on a background
thread and say what became of it. In-place edits only in the files D-142 names. Resume from the saved
frontier is NOT built and no criterion asks for it. Nothing here claims anything about the live Cloud
Run service (j).
**How it is judged.** A stub engine and a stub session behind the runner's seams (an injectable
spawner, clock and engine, as `ui/run_queue.py` does for case runs), a temporary store, and the FastAPI
`TestClient` for the routes; (f)(1) with the policy table. The thread is real in at least one test
per (a), (b) and (h); the rest may run it inline. Every sub-criterion is falsifiable both ways: the
thing happens, and the neighbouring thing that must not happen does not. **Defaults the owner has not
decided are marked `DEFAULT PENDING OWNER`:** they are written so the maker can build them, they are
not Umesh's words, and his answer amends that one line.
- **(a) Start returns at once; the crawl runs in the background.**
  1. After every refusal the route has today, in the order (c)(1), then (b)(1): `400` invalid bounds
     or a login case that no longer exists, `403` approval required, then the new `409`, a start
     answers `303` to `/projects/{slug}/crawls/{crawl_id}` without waiting for the crawl to end, and
     the crawl runs on a thread of the same process. **Falsifiable:** the stub engine blocks on an
     event; the response arrives while the crawl's `crawl.json` says `running`; a synchronous route
     (the pre-amendment one) leaves the test waiting past its timeout.
  2. The id in the redirect is the id of the crawl; its `crawl.json` exists when the redirect is
     served. The start waits for that record, or for the thread to fail, for at most 15 s (the
     checker's choice). If neither happens in 15 s the route answers `503` with a plain message, sets
     the stop flag (f) for that id, and the crawl never reaches `running` unseen. **Falsifiable:** a
     stub that never writes the record gives `503` and a stop flag, not a `303` to a page that 404s.
  3. Same crawl as the route ran before. The thread builds the same `crawl_policy(project)`, the same
     login case (X17), the same `values_provider(project)` (X19(a)), the same `PageObserver`, and the
     same `BrowserSession(project, secrets, shots_dir, paths, observer=...)`, so a project that
     declares the view-only guard (X27) is guarded exactly as before. **Falsifiable:** the stub
     records its arguments: each equals what the route computed; a project declaring the guard gives a
     session built from that project; and X27(c)'s fixture, started through the route, leaves the
     fixture server's POST count at 0.
- **(b) One crawl at a time, server-wide.**
  1. A start while a crawl is running (its lease is fresh, (h)(3)) is refused with `409` and a plain
     message that names the running crawl's id and links to it. Nothing is queued, no second crawl
     record, directory, thread or browser is created, and the first crawl is untouched. The `409`
     comes after `400` and `403`: a start that lacks an approval is told so, not told what is
     running. **Falsifiable:** the second start's stub engine call count stays 0; a start with no
     approval during a running crawl gets `403`.
  2. When a crawl ends in any way (finished, a bound, stopped, the engine returned an error, the
     thread raised) the next start is accepted. **Falsifiable:** after a stub that raises, a third
     start succeeds; a lease released only on the happy path fails it.
  3. `DEFAULT PENDING OWNER` (one instance has 4 GiB and a case run and a crawl each hold a
     browser): a start is also refused with `409` while a case run is `RUNNING`, and the message says
     so. The reverse, a case run pressed during a crawl, is not covered (the free-memory bound, X25, is
     all there is). **Falsifiable:** a queue entry `RUNNING` gives `409` and the engine stub's call
     count stays 0; with none `RUNNING` the start is accepted.
- **(c) The consent gate is never weaker than today.** (D-018, CN1, X10-b.)
  1. The preflight stays in the route, before any lease, thread, session, directory or record: a
     refused start is the same `403` page as today, and CN1 holds at this entry point (no
     `projects/<slug>/crawl/<id>/` after a refusal). **Falsifiable:** with the preflight refusing,
     the engine, the session factory and the spawner each have call count 0 and the lease is free.
  2. The engine's own check (`run_crawl` -> `require_consent`, `stages/explore.py:260`) still runs, in
     the thread, with the bounds the crawl actually uses; the runner calls the engine only through
     `run_crawl` and never builds a crawl, a session step or a record of its own before it. A refusal
     raised there (the approval expired between the preflight and the thread) reaches the caller as
     the same `403` page, leaves no crawl directory and no lease, and opens no browser.
     **Falsifiable:** the preflight passes and the engine's check raises: the response is `403`, the
     lease is free, `crawl/` is empty; deleting the engine's call fails an existing CN1 test.
  3. A crawl started through the runner is the crawl the route described: the stored `Crawl.policy`
     and `Crawl.approval_id` are those of the approval that gated it (the engine records them).
- **(d) Time, and the approval's own end.** (D-018, D-134 rule 2.)
  1. **Never past the approval.** When the covering approval has an `expires_at`, the wall clock the
     engine receives (and `crawl.json` stores in `bounds.wall_clock_s`) is at most `expires_at` minus
     now; a standing approval (`expires_at` none) is not clamped; a remaining time of zero or less is
     refused as an expired approval (`403`), never started with a bound of zero. **Falsifiable
     (injected clock):** an approval expiring in 120 s with a field of 3600 gives a stored bound of at
     most 120; a standing approval gives the number asked; an approval already past gives `403` and no
     crawl. A clamp to a smaller value never needs a wider approval (`core/consent.py:177`).
  2. **A crawl ends at the approval's end, named.** With the bound of (1) and an injected clock, the
     crawl ends on the `wall_clock_s` bound at the first check after it, X4's cadence, so it ends no
     later than `expires_at` plus the action in flight and the seconds the start itself waited
     ((a)(2)); it is reported as that bound, never as completed. Stated, not hidden: nothing re-reads
     the approval mid-run ((j)(4)).
  3. **No fixed time cap while screens remain** (D-134 rule 2: "run hota jaayee esse cap mat lgao but
     same chiz repeat ho tho rukk jaayee"). A fixed default wall clock of any number (3600 s was
     proposed) is a time cap and is declined. The form's wall-clock field is optional and empty by
     default, and empty means "as long as the approval allows": the stored bound is the largest wall
     clock the covering approval accepts, at most 86400 s (`MAX_GRANT_WALL_CLOCK_S`), then (1). A
     number typed is used as typed, then (1). **Falsifiable:** a human approval of 7200 s expiring in
     30 min, field empty: stored bound at most 1800; the same approval standing: 7200; an
     account-derived approval: at most 86400; a form that pre-fills 600 or 3600 fails. If the maker
     needs a helper outside D-142's file list to find that value, it asks for the list to be widened;
     it does not edit `core/consent.py` or `stages/explore_consent.py` on its own.
- **(e) The form carries the limits the command line has.**
  1. Two more fields, `stop_after_no_new` (X22) and `min_free_memory_mb` (X25), reach `CrawlBounds`.
     Accepted: integers of 0 or more (`0` = off, as on the command line). A negative number, a
     non-number, a non-finite wall clock, or a wall clock of zero or less is `400` "Invalid crawl
     bounds", exactly as the four existing fields. **Falsifiable:** each refused value gives `400` and
     no lease; `0` is accepted for both.
  2. The form's default for `stop_after_no_new` is **0, off** (owner's default, D-157 item 1, pinned in
     X22(h); amended 2026-11-25, replacing "50, `DEFAULT PENDING OWNER`"); a typed number above 0 turns it on.
     The form's default for `min_free_memory_mb` is 500 (`DEFAULT PENDING OWNER`, provisional until one live
     crawl is measured, as X25(e)). The second does not claim to protect the live service: X25(b) turns
     the guard off when the host's reading is unavailable, and whether it reflects the container's
     memory limit is not established (**amended 2026-11-25, D-155:** X25(f) now makes the Linux reading the
     cgroup's, judged on fixtures; the live service is still unmeasured).
  3. ~~The four existing fields keep their present defaults and bounds.~~ **SUPERSEDED 2026-11-25 (D-155):**
     Umesh decided it ("screen cap, time cap --- ye cap mat lgaao"). The form's defaults for screens,
     actions, depth and wall clock are no limit of its own, X30(a); `CrawlBounds` and the command line keep
     their defaults, X30(c). The checks of (e)(1) (a negative, non-number, non-finite or zero value is `400`)
     still apply to a number typed.
- **(f) Stop.**
  1. **Route and authorization.** `POST /projects/{slug}/crawls/{crawl_id}/stop` exists, is listed in
     the authorization table in the same class as starting a crawl (`/explore`, `auth/policy.py:118`),
     and is in `tests/golden/ui_routes.json`. An unauthenticated caller, a user without that class,
     and a user who cannot view the project are refused exactly as for `/explore`. A crawl id that
     belongs to another project, or does not exist, is `404`; the id is validated as for the other
     crawl routes. **Falsifiable:** the policy table test for the new route; the route absent from the
     table fails closed; a stop on project B's crawl id sent to project A's URL changes nothing.
  2. **Effect.** Stop on a crawl that is running writes one stop flag for that crawl id, in the
     crawl's own store area (so any instance can write it and the owning one read it), and answers
     `303` to the crawl page. Stop on a crawl that is not running (finished, bounded, aborted) writes
     nothing and answers `303`; a second press on a running crawl writes no second flag. If the write
     fails the response is an error page and nothing says the stop was requested. **Falsifiable:**
     flag file or document exists after a stop on a running crawl and not after a stop on a finished
     one; a write that raises gives a `5xx` and no "stop requested" text.
  3. **Who.** The press writes one audit row (`auth/audit.py::record_action`): actor the signed-in
     user's email, target `<slug>:<crawl_id>`, action `crawl.stop` (the name is the checker's choice),
     only when a flag was written. The identity is never written into `crawl.json`, the crawl summary
     or the flag: the crawl summary is committed to the public repository. **Falsifiable:** the audit
     row exists after a stop that wrote a flag and not after one that did not; no file of the crawl
     (`crawl.json`, the summary, the flag) contains the email.
- **(g) The engine honours the stop: a new stop reason.** (Amends X4, X18(e).)
  1. **The reason.** The stop flag is read at X4's cadence, in `explore_runtime.stop_reason`, before
     every node and before every action. When it is found the crawl ends with
     `Crawl.stop_reason == "stopped_by_user"`. The flag is per crawl id: a flag left for crawl A
     never stops crawl B started later. **Falsifiable:** a flag present before the first check gives 0
     actions and `stopped_by_user`; a flag set after `k` actions gives `actions_used == k` (the same
     fixture as X22(c)); a flag for another id leaves the crawl running to its natural end.
  2. **Order.** A bound reached at the same check is the named reason (as X22(f)): the counter
     bounds and `low_memory` beat `stopped_by_user`; `stopped_by_user` beats `saturated`. Nothing
     interrupts the login case or the seed visit: a flag set meanwhile is read at the first check
     after them, and the crawl page says that a stop acts after the current action (the words are the
     checker's choice). **Falsifiable:** `max_actions` reached at the same check names `max_actions`;
     `saturated` and the flag together name `stopped_by_user`.
  3. **A stop is a bound, never a completion.** The status is `STOPPED_BOUND`;
     `explore_status.is_success(crawl)` is false; `terminal_status` counts it with the other stop
     reasons that are bounds, so a stop on a login wall or a failed login still ends `LOGIN_WALL` or
     `LOGIN_FAILED` (X18(a), (b)) and the clause appended there reads "-- stopped by the user before
     every control was tried" (not "the ... bound fired": it is not a limit). `explore_summary`'s
     `_STOP_CODES` gains `stopped_by_user`. The coverage record names what was left unreached with
     `bound:stopped_by_user` (V7, D-040); the screens never reached stay `queued` in `nodes.jsonl`
     (X11); deferred destructive controls are not drained (X5, X28(b)(5)); the browser is closed as
     for any bound. **Falsifiable:** each of those on the stub fixture; a stop that ends the crawl
     `completed` fails.
  4. **No flag, no change.** With no flag the crawl's `crawl.json`, nodes and edges are byte-identical
     to those of a crawl of the same fixture built before this amendment, and a `crawl.json` written
     before it loads. This criterion adds no field to `Crawl` or `CrawlBounds`. **Falsifiable:** the
     byte-comparison, X22(d) style.
  5. **A flag that cannot be read.** `DEFAULT PENDING OWNER`: a store that raises on the read, that
     has no such method, or that returns anything other than a recorded request (a test double's
     truthy object is not one) is not a request: the crawl neither stops nor raises, the failure is
     logged scrubbed, and the next check reads again. **Falsifiable:** a store raising on every read
     gives the same crawl record as no flag; a flag that exists is found at the next successful
     read.
- **(h) What the person sees, and a crawl whose process is lost.**
  1. **Running.** The page of a crawl whose displayed status is `running` shows the status, screens,
     actions and "last update N s ago" (from `heartbeat_at`), the Stop form (a `POST` to (f)(1)), and
     `<meta http-equiv="refresh">` every 10 s (the checker's choice); once a flag exists and the crawl
     is still running it says "Stop requested". The merge-into-FlowSpec form is not shown while it
     runs. The crawls list also refreshes while any row is running. A crawl in any other displayed
     status shows no Stop form and no refresh. **Falsifiable:** each on a running and on a finished
     fixture crawl.
  2. **Stopped.** A crawl ended by (g) shows in plain words "Stopped by the user" next to its reason,
     in the warning tone (never the success tone, X18(c)), on the crawl page, the crawls table and the
     workbook Summary (X16); the code `stopped_by_user` stays what `crawl.json` holds.
  3. **The lease.** While its thread lives the runner keeps a lease (crawl id and project slug only)
     fresh, touching it at least every 15 s; a lease untouched for 90 s (the number of
     `CrawlBounds.heartbeat_stale_after_s`) is stale. Both numbers are the checker's choice. The lease
     lives in the store area every instance shares, so (b)(1) holds across instances.
  4. **A lost process is never left `running`.** When the lease is stale and the stored crawl is still
     `running`, the crawl is saved `aborted` with `finished_at` and a `stop_reason` that contains "not
     resumed" (for example "the server restarted while this crawl was running; it was not resumed --
     start a new crawl"), and the lease is released: at application start, at the next crawl start,
     and on a Stop for that crawl. `_STOP_CODES` gains a code for it, `server_restart`. A **fresh**
     lease is never touched, so an instance that boots or starts a crawl while its sibling is
     running one does not end it, and a stale lease whose owner thread is still alive in this same
     process is not taken over either (a throttled thread is not a dead one); there the Stop only
     writes the flag. A stored crawl that is not `running` is never rewritten by recovery; only the
     lease is released. **Falsifiable (injected clock):** stale lease plus `running` record gives
     `aborted` with the text and a free lease; fresh lease plus `running` record is untouched;
     stale lease with a live blocked stub thread is untouched; stale lease plus a `completed` record
     keeps `completed`.
  5. **The thread dies.** An error raised in the thread outside `run_crawl` (the credential load, the
     session build) leaves no record at `running`: if the record exists it is saved `aborted` with
     `crawl error -- <Type>: <message>` (X23's form, scrubbed); if it does not, the start answers a
     `500` page that carries the error's type and a scrubbed message, and the lease is released.
     **Falsifiable:** a session factory that raises: no `running` record is left, the lease is free,
     and a secret value placed in the exception text is absent from the page, `crawl.json` and the
     log.
- **(i) Secrets stay out.** The thread loads the credential store (`SecretStore.load(..., strict=False)`
  as the route did); every error text that is stored or shown (a page, `crawl.json`, the audit row, a
  log line) passes the run's `Redactor.scrub`; an error raised before the redactor exists is shown as
  its type name only. The lease and the stop flag hold ids and times only. **Falsifiable:** a declared
  secret's value in an exception from each of the credential load, the session build and the engine is
  absent from every one of those places.
- **(j) Not claimed here.** (1) Resume from the saved frontier (a lost crawl is `aborted`, "not
  resumed", and its saved screens still load and merge, X11). (2) The Cloud Run settings a long crawl
  needs (CPU always allocated, one instance, a longer request timeout, no restart during a crawl) are
  a deployment step, shown as a dry run and applied only on Umesh's yes for that change (D-142). **No
  criterion here, no test and no verdict under it may say that a crawl longer than 300 s completes on
  the live service;** that is proven only by a measured crawl on that service, an owner step. (3) That
  the free-memory reading reflects the container's limit on the live service (X25(f) judges the reader on
  fixtures; the live service is proven only by a measured crawl). (4) That an approval revoked mid-run stops a
  running crawl: it does not (`DEFAULT PENDING OWNER`; nothing re-reads approvals after the start, and
  Stop is the control); a revocation takes effect for the next start. (5) Any new source file other than
  `ui/crawl_runner.py`.
- **(k) Nothing else moves.** X1-X28 and CN1-CN3 hold unchanged. The command-line crawl, `run_crawl`'s
  signature and `ui/run_queue.py` are not touched; `schema/crawl.py` is touched only as X30(c) allows
  (amended 2026-11-25, D-155). The existing tests that post
  `/explore` and assumed the crawl had ended when the redirect came (`tests/test_coverage_wiring.py`,
  `test_crawl_entry_values.py`, `test_credential_run_approval.py`, `test_ui_crawl_approval.py`,
  `test_ui_auth_host_and_consent.py`) are adapted to the runner's spawner seam, not weakened.
  **Falsifiable:** each still asserts what it asserted; none gains a skip.

### X30 — A crawl started from the site has no screen, action, depth or time limit of its own; it ends when nothing new is found
(D-155, Approved-by Umesh 2026-11-25, verbatim: "screen cap, time cap --- ye cap mat lgaao, iska rule tho yeh thaa
naa repetation naa ho bss", which restates D-134 rule 2; `serves:` O4, an honest stop. Unit named by the maker.)
**Criticality: HIGH.** It removes the limits that bounded a write-capable crawl on a production host (X21, X28);
what keeps that safe is the list of stops in (b) and X25(f), so removing or weakening (b) is a CRITICAL amendment.
Judged with stub sites, a stub session, an injected clock and reader, and the FastAPI `TestClient` for the form;
no real browser and no live service. **It says nothing about where the crawl runs** (a thread of the web process
or a separate Cloud Run job: the owner has not chosen), only about the bounds a crawl is given and how it ends.
- **(a) The form's defaults.** On the crawl start form (X29(e)) the four limit fields (screens, actions,
  depth, wall clock) are optional and no number is pre-filled in any of them (a pre-filled 30, 200, 6, 600 or
  3600 fails). Empty means: **screens** and **depth**, no limit (stored as (c) says); **actions**, the covering
  approval's own `max_actions` (at most `MAX_GRANT_ACTIONS`, `schema/approval.py:63`); **wall clock**, as
  X29(d)(3) already says (the largest the approval accepts, at most 86400 s, then X29(d)(1)'s clamp). A number
  typed is used as typed, still clamped by X29(d)(1) and checked by the consent gate. `stop_after_no_new` empty
  is X22(h)'s 0 (off; amended 2026-11-25, D-157 item 1); `min_free_memory_mb` empty is X29(e)(2)'s 500. **Falsifiable:** the form rendered has no
  value in those four inputs; a post with all four empty stores no screen limit, no depth limit, `max_actions`
  equal to the approval's and `wall_clock_s` per X29(d)(3); a post with `max_screens=25` stores 25 and that
  crawl ends `max_screens`; an approval for 120 actions with the field empty stores at most 120.
- **(b) The only ways a crawl started from the site ends.** (1) the frontier empties (`COMPLETED`); (2)
  `saturated` (X22, `COMPLETED`, leftovers named by X22(i)); (3) `stopped_by_user` (X29(g)); (4) the approval's
  own limits: its expiry reached as the `wall_clock_s` bound (X29(d)(2)) and its action ceiling reached as the
  `max_actions` bound, both reported as bounds (`STOPPED_BOUND`), never as completed; (5) `low_memory` (X25);
  (6) a dead browser or a crash (`aborted`, X23, X24, X26); (7) a lost process (`server_restart`, X29(h)(4)).
  Nothing else: a crawl with no number typed never ends on `max_screens`, never on `max_depth`, and never on a
  fixed time. **Termination holds** because (4) is always finite. The per-screen controls limit
  (`per_node_action_cap`, X28) and the dialog repeat limit are per-screen guards, not crawl limits; D-155 does
  not rule on them and they stay as they are, their leftovers named `bound:per_node_action_cap` (V7).
  **Falsifiable (stubs):** a stub portal of 60 screens, the deepest at depth 8, reachable in fewer actions than
  the approval allows, form defaults: it ends `frontier empty` with all 60 visited (so more than 30 screens
  and more than depth 6 were crossed); a stub where every action reveals a new screen ends on `max_actions` at
  the approval's ceiling, as a bound, never `completed`; the injected clock past the approval's expiry ends it
  on `wall_clock_s`; a stub that repeats for 50 actions after the last new screen, with the field empty (off,
  X22(h)), is not ended by X22 and continues to its own end, and the same stub with `stop_after_no_new=50`
  typed ends `saturated` (`saturated` is reachable from the form only when a number above 0 is typed).
- **(c) Schema or form: the ruling.** The **defaults of `CrawlBounds` (30 screens, 200 actions, 600 s, depth 6)
  and of the command line do not change.** They are what every other caller relies on (the library, the
  command line, the case-run path, many tests) and a changed default would change what an existing
  `crawl.json` means and break X4's byte-identity. The form alone chooses no limit. What does change, because
  the form needs a way to say "no limit" that is not a number: `CrawlBounds.max_screens` and
  `CrawlBounds.max_depth` accept `None`, meaning no limit (type `int | None`, default unchanged). **Not `0`**
  (existing tests give `max_depth=0` the meaning "seed screen only", `tests/test_crawl_coverage_bounds.py:30`),
  and **not a very large number** (that is a hidden cap and would print as one). `max_actions` and
  `wall_clock_s` stay finite numbers, so (b)(4) holds. Consumers read `None` as never reached
  (`explore_node.py:107,112`, `explore_runtime.py:151`, `crawl_coverage.py:92-101`). Every surface that shows a
  bound (crawl page, crawls table, summary, workbook, coverage) shows "no limit" for `None`, never "None", "0"
  or a number. The consent gate reads only `max_actions` and `wall_clock_s`. A `crawl.json` written before the
  change loads unchanged; a crawl run with integer bounds is byte-identical to one built before.
  Authorization: D-141 authorizes `schema/crawl.py` only "where the limit itself is touched"; the maker
  confirms that this edit is covered and asks for a DECISIONS entry first if it is not. The command line may
  gain a way to pass "no limit" but needs none. **Falsifiable:** the byte-comparison; `max_depth=0` still walks
  only the seed; a `None` crawl of the 60-screen stub in (b); every surface text for a `None` bound.
- **(d) Leftovers are named, every stop reason.** (D-040, V7.) A crawl that ends with any screen not visited
  names each: one V7 hole per unvisited screen with the reason of the stop that left it (`bound:<name>`,
  `saturated`, `bound:stopped_by_user`, `bound:low_memory`, per X22(i), X24, X25(d), X29(g)(3)), and the crawl
  page says how many. This row adds only the identity across all of them: for each stop reason of (b)(2)-(5)
  on one stub, the holes plus the visited screens equal the screens the crawl found, none listed twice, none
  missing. **Falsifiable:** a table test over those stop reasons; deleting one reason's hole-writing fails
  that row only.
- **(e) The memory guard is on.** A form crawl has `min_free_memory_mb` above 0 unless the person typed 0
  (X29(e)(2)), and the reading it uses is X25(f)'s; when it cannot read, X25(f)(4) says so. **Falsifiable:** the
  form default is stored above 0; with the reader stubbed unavailable the "memory guard unavailable" text
  appears once.
- **(f) Not claimed here.** That a crawl longer than 300 s completes on the live service (X29(j)(2)); that the
  reading reflects the limit on the live service (X25(f)); what N to choose when the owner turns the rule on (X22(h)
  names no number; X22(j) reports the figure to choose it from). The per-screen controls limit of 25 stays
  as it is (D-157 item 2, Umesh, verbatim: "abhi tho rakho , hum kisi essi website mai test nhi krne wale
  filhaal"); this contract changes nothing about it.

## No-fire list (do not raise these as findings)

- Filling forms with synthetic data, and vision-guided action choice — both rejected by D-015/X10.
  *(Updated 2026-09-21: synthetic typing is now BUILT as X10-b under D-029's four conditions —
  raising "synthetic form data" as a finding is wrong only when the run lacks one of the four
  X10-b conditions; the D-015 vision-guided-action-choice rejection is unchanged.)*
  *(Updated 2026-11-14, D-134/D-135: typed values may be model-written under X19/X20 and a
  production target is allowed for a project that declares `crawl_typing` (X21) — neither is a
  finding; a model-written value that reaches a field unguarded, or typing on an undeclared
  production project, is.)*
- Under a declared view-only guard (X27): a page that loads its data by POST showing empty or an
  error is the guard's expected effect, counted and labelled, not a finding; a GET that changes
  server state and is under no excluded path is outside what the guard stops (stated in its report
  line); the refusal of case runs on a guarded project (X27(o)) is not a finding either, and neither
  is the four public-page cases or the login case run alone being refused there; an Admin or Finance
  API prefix missing from a project's `excluded_paths` is the project file's matter (X27(p)(5)), not a
  defect of the guard. *(Removed 2026-11-22, D-140: "a case run on a guarded project is not made
  view-only by X27". A case run on a guarded project is now refused, so that entry no longer holds.)*
- Under X28: a skipped shared control (X28(a)) is not a hole of the per-screen limit and not a missed
  control; a form whose submit is named on the destructive list and was not pressed at once
  (`deferred_destructive`, X28(b)(5)) is held for Umesh's answer, not a finding; an overlay closed on
  return (X28(c)) is the crawler's own press, not a product issue; a chrome button whose effect varies
  by screen being pressed once is the stated limit of X28(a)(4).
- A stop with `saturated` leaving screens queued is not a "bound hidden as completion" (X22): it is
  Umesh's rule 2, and the queued nodes stay recorded (and, since 2026-11-25, named, X22(i)).
- A form crawl with no screen, depth or time number typed ending on its approval's action ceiling or expiry
  is the approval's own limit reported as a bound (X30(b)(4)); it is not a "time cap" or "action cap"
  that D-155 forbids.
- Resuming an interrupted crawl, parallel tabs, and CI triggers — not built, not claimed.
- `EvidenceKind.TRACE`.
- Auto-generating cases from crawl screens — that is `expand.py`, after human review.
- Auth bypass or 2FA automation; a wildcard for `allowed_domains`.
- Crawl → FlowSpec merge, coverage from observed screens, and the crawl report (Excel + UI page) —
  that is B5/T-144, explicitly out of T-143's scope.
- The name-based deny-list being incomplete *in principle* (X6's accepted limitation, D-016). A
  specific missing pattern class is a normal issue; the design choice is settled.
- The 8s settle default in `session.settle` being different from the crawl's 2500ms — deliberate
  and documented: a graded case performs a handful of actions, a crawl performs hundreds.
- Auto-generating cases from crawled screens (that is `expand.py`, after human review); naming
  screens with a model (`prompts/explore_name_screen_v1.md` is designed for and deliberately NOT
  built — X12 keeps the crawl provider-free); (background crawling from the UI was listed here until
  2026-11-23; it is now built, X29, D-142); resuming an interrupted crawl; merging
  crawl-discovered *flows* (only screens are merged); editing a merged screen from the crawl page.

## Amendment log (append-only; git history is the version)

- 2026-09-07 · init · contract created at T-143 by /checker, from the criteria the maker filed in
  `qa/feedback-inbox.md` (2026-09-07) — the maker never writes a contract. Changes made to the
  maker's proposed X1-X11 while authoring: **added X12** (DOM-driven/deterministic; a model may
  name a screen but never choose an action), which the maker's list omitted although D-015
  authorizes "explore.md X1-X12" and rejects vision-guided crawling by name — restoring the count
  the decision names; **tightened X6** with the live-verified "Obliterate" limitation (accepted
  per D-016) and with AT-093 recorded as an OPEN gap rather than letting the criterion read clean;
  **tightened X11** to state the exact scope of the crash guarantee, since `read_jsonl` raises on
  a torn row and the append-only ordering only supports the between-writes claim; added the
  settle-ms and deny-list-in-principle rows to the no-fire list so neither is re-litigated.
  `execute.md` E5 is untouched and stays the rule for `run_case`.

- 2026-09-08 · routine · **X13-X16 added** at T-144 (Track B5) by /checker, from the criteria the
  maker filed in `qa/feedback-inbox.md` (2026-09-08). Authorized by D-015, whose
  `Changes-authorized` names `qa/contracts/explore.md` and `coverage.md V1 after B5`. Adds
  criteria, softens none; X1-X12 are byte-unchanged and were re-verified in the same check
  (`scripts/explore_proof.py` 10/10; `run_case` still one call site in `_bootstrap_login`; no
  `playwright` import or `.page.` access outside `browser/`; `grep fill|select_option|upload`
  over every module this unit added returns nothing). Changes made to the maker's proposed
  wording while authoring: **X13 gained a mandatory sabotage clause** — the DRAFT reset must be
  defended by a test that fails when the reset is removed, because a human gate no test defends is
  decorative (executed: `status=ReviewStatus.DRAFT` → `status=spec.review.status` fails
  `test_new_screens_are_added_and_review_resets_to_draft`); **X14's exception was judged on its
  merits and UPHELD**, and re-stated as *sources disagree, not patterns collide*, with the two
  residuals of the current implementation (AT-102 same-name silent duplicate, AT-103 cross-crawl
  false conflict) recorded in the criterion rather than left implicit; **X16 was tightened** to say
  where noise is auditable and to record AT-105 (the crawl page omits it) as a tracked gap rather
  than letting the criterion read clean. The maker's offered no-fire list is folded in above.

- 2026-09-08 · routine · **X14's exception re-scoped** from "the same crawl" to "both claims carry
  a structural identity", by /checker at unit `at103-conflict-scope` (commit `ef881b9`, verdict
  `qa/verdicts/at103-conflict-scope.md`). This is what X14's own AT-103 residual paragraph
  prescribed on 2026-09-07 — *"the exemption is right; its scope is one crawl rather than one
  source"* — so it records a change the criterion asked for rather than softening one to pass an
  artifact. Verified by the checker against the pre-fix module (`git show a195fbf:…`) run beside
  HEAD: the same SPA pair merged as crawl 1 then crawl 2 gives `conflicts=1` before and
  `conflicts=0` after, `screens=2` both sides. X14's core is unchanged and re-proven by sabotage —
  suppressing conflicts wholesale (`_is_structural → return True`) fails three tests, including
  `test_a_human_authored_claim_is_still_contradicted_by_a_crawl`. **AT-103 removed from the
  residual list (closed); AT-109 added** — the cost of the new scope, stated inside the criterion
  rather than left implicit. No criterion is removed or weakened; X1-X13, X15, X16 are
  byte-unchanged.

- 2026-09-08 · routine · **X16 tightened** by /checker at unit `at108-at114-swallowed-causes`
  (commit `6e98487`, verdict `qa/verdicts/at108-at114-swallowed-causes.md`). Records the new
  `IssueKind.EVIDENCE` member and the rule it exists for — a failure of the crawler is not a
  finding about the product — after ruling on the design call the maker put to the checker. The
  ruling: an **additive** enum member that weakens no criterion, reverses no goal direction and
  enables no outward-facing action is a routine amendment under D-015 (which already authorizes
  this stage, its file layout and this contract), not a new DECISIONS entry; the alternative
  (filing screenshot failures as `NAVIGATION`) was rejected on the same grounds X9 rejects calling
  third-party noise a product bug, and the maker's second test fails under that lazy fix — verified
  by the checker's own sabotage run. `capture()` staying non-fatal was also upheld: AT-114's defect
  is the SILENCE, not the survival, and killing a crawl over a missing screenshot trades X11's
  crash-survivable partial graph for no graph at all. **AT-120 added as an OPEN gap** — the
  separation is real in the enum and absent in every count and report a human reads — stated inside
  the criterion rather than left implicit. No criterion is removed or weakened; X1-X15 are
  byte-unchanged.

- 2026-09-08 · routine · **X16's AT-120 gap CLOSED and the criterion restated** by /checker at unit
  `at120-evidence-not-product-issues` (commit `bc29b34`, verdict
  `qa/verdicts/at120-evidence-not-product-issues.md`). The gap this checker opened one unit earlier
  is closed on its own re-executed probe, not on the maker's transcript: the fixture crawl whose
  every screenshot fails reported `crawl.issues = 5` with kinds `{evidence: 4, navigation: 1}` at
  `6e98487` and now reports `issues = 1, tool_failures = 4`, with the workbook's `Issues` sheet
  carrying the one product row and the new `Tool failures` sheet carrying the four. The criterion
  is **tightened, not softened**: it now names the counter, the two summary rows, the sheet, the
  column, the stat and the card, so the next kind-blind regression fails the contract and not only
  a test. The workbook sheet list is amended to add `Tool failures` between `Issues` and `Noise` —
  a legitimate contract change the unit earns, and the pinned exact ordered list in
  `tests/test_crawl_report.py::SHEETS` was checked to still be an `==` on the full list rather than
  a subset. Two residual display gaps (AT-121, AT-122) recorded inside the criterion rather than
  left implicit. Authorized by D-015. No criterion is removed or weakened; X1-X15 are byte-unchanged.

- 2026-09-08 · routine · **X16's AT-121 and AT-122 residual gaps CLOSED** by /checker at unit
  `at121-at122-crawl-count-surfaces` (commit `6c653fd`, verdict
  `qa/verdicts/at121-at122-crawl-count-surfaces.md`). Both gaps were opened by this checker one
  unit earlier and are closed on its own executed evidence, not on the maker's diff: the real
  `cli_crawl.echo_crawl_summary` was called and its captured stdout read (`… 1 issues, 4 tool
  failures`, carried at 0, 4 and 123456), and `/projects/demo/crawls` was rendered through
  `TestClient` (`<td>0</td><td>0</td>` for the two count cells, one `—` left, on `started_at`).
  Both sabotages reproduce in a `git archive` scratch copy with `PYTHONPATH` pinned — sabotage 7
  character-for-character as the manifest transcript claims (the AT-117 concern, checked
  deliberately) and sabotage 8 as `assert 1 == 2`; restore → 8 passed. Every remaining `or '—'` in
  `src/` was swept and all sit on optional string fields. The criterion is **tightened, not
  softened** — it now states that the counted-apart rule holds on every surface a human reads, and
  the two NEW residuals it earns (AT-123 the unguarded `stop_reason` on the CLI line, AT-124 the
  legacy artifact's default-0) are recorded inside it rather than left implicit. Authorized by
  D-015. No criterion is removed or weakened; X1-X15 are byte-unchanged.

- 2026-09-11 · routine · /checker (t135-coverage-merge-expand unit, cycle 1) · **naming correction
  only, no criterion touched**: X12's prose named the helper `_disagreement`; T-135 promoted it to
  the public `disagreement` (and renamed its `crawl_id` parameter to `source_id`) so the video
  merge seam and the crawl merge seam share one rule instead of growing two. Verified identical in
  behaviour before recording it here — the diff is the two identifiers and nothing else, the
  function body is byte-unchanged, the full suite is green, and the crawl merge was driven live in
  a browser (the path that calls it) with the same result. Softens nothing; a contract that names a
  symbol which no longer exists is a contract nobody can check.

- 2026-09-11 · routine · /checker (at102-merge-rediscovery-dedup unit, cycle 1) · **X14's AT-102
  residual CLOSED**. A new `_is_rediscovery(clash, incoming)` helper in `stages/explore_merge.py`
  catches the case `disagreement()` deliberately leaves alone — clash non-structural, same name,
  same `url_pattern` — and `merge_screens` now skips the add instead of appending a second,
  identically-named `Screen` row. Verified by this checker in an isolated `git archive HEAD`
  extract with its own `uv sync` venv (`autotester.__file__` resolved inside the extract):
  mutating `_is_rediscovery` to `return False` reproduces the exact original defect shape
  (`assert 2 == 1` in `test_a_same_named_rediscovery_merges_instead_of_duplicating`) while the
  other 14 tests in `tests/test_explore_merge.py` stay green, and the full suite (`uv run pytest`)
  is green on the live tree. The three dispatch paths — SPA (add, no conflict), genuine conflict
  (add + Conflict), re-discovery (skip) — were checked exhaustive by hand over all
  clash-exists × clash-structural × same-name combinations: a structural clash always takes the
  SPA path regardless of name (X3 requires two structurally distinct states at one URL to be two
  screens, so a name collision between them is not evidence of duplication), so no combination
  falls through uncaught. No criterion is removed or weakened; X1-X13, X15, X16 are byte-unchanged.

- 2026-09-16 · routine · /checker (Mode B sweep #6 of 2026-09-16) · **X17 and X18 added**, folding
  Umesh's 2026-09-16T22:25+05:30 `qa/feedback-inbox.md` entry verbatim: *"abhi tho hmara testing flow
  login k baad hi ruk jata hi … puura product map hona chiaye na aend to end testing . each possible
  route"*. Authorized by D-015 (this stage and this contract). Each maker claim was re-derived from
  code and crawl.json counts only, not read: `routes_crawls.py:226-227` calls `run_crawl` without
  `login_case` (TRUE); `Project` declares no login case at all (NEW — the maker's evidence did not
  name this, and it means X17 needs a declaration, not only a kwarg); `explore_safety.py:88-89`
  denies every form submit under `READ_ONLY` (TRUE); defaults 30 / 200 / 600 s in `schema/crawl.py:59-61`
  and both entry points (TRUE); every on-disk crawl stopped at or before login — saucedemo 1/0/3
  completed, checkerdemo ×2 1/0/3 completed, pathlynks `login_failed` 0 screens (TRUE). **One claim
  corrected:** "a crawl that ends on the login page reports COMPLETED" is true of those three
  artifacts only because they predate AT-242 (`2bb3270`, 2026-09-09T08:17Z; crawls 03:51Z/05:44Z);
  today's code would label them `blocked_no_actions`. The live residual is narrower and real — any
  performed action on the wall page restores `COMPLETED` — and X18 is written against that, plus
  the legacy display. Adds criteria, softens none; X1-X16 byte-unchanged. **Deliberately NOT folded:**
  relaxing `READ_ONLY`'s form-submit denial after login, or raising the default bounds — the first
  weakens a D-016 safety invariant (CRITICAL, human), the second is a per-crawl choice that V7's
  coverage number makes visible instead of hiding. Issues: AT-457, AT-458.

- 2026-09-17 · routine · **X18(a) tightened** by /checker at unit `x18a-login-both-directions`
  (cycle 1), folding the maker's proposed wording with two corrections, both from checker-run
  evidence, neither weakening the AT-467/AT-474 fixes. The mechanism itself (structural-signature
  match OR every FILL-target selector present as the fallback) is adopted as proposed and verified
  independently: three falsifying single-hunk edits to `src/autotester/stages/explore_status.py`
  were reproduced by the checker in an isolated `git archive e70bb2c` extract (each restored
  byte-identical before the next), each firing the exact assertion the manifest claimed, plus the
  maker's own live-browser regression
  (`test_a_wrong_password_with_a_sticky_error_banner_is_still_login_failed`) re-read as evidence.
  **(i)** The proposal's closing sentence — "a genuinely different screen that merely shares the
  login's url is never caught by this fallback" — is FALSE as a blanket claim: the checker built a
  node sharing the login's `url_template`, carrying a different signature and different content,
  but with a coincidentally-matching `#email` FILL-target selector, and the unmodified
  `_still_login` classified it `LOGIN_FAILED`. The blanket sentence is dropped from the criterion;
  the narrower, TRUE claim (a node missing at least one FILL target is never caught) is kept, and
  the coincidental-match risk is recorded above as a new Known OPEN gap (**ISS-x18a-1**) rather
  than assumed away. **(ii)** The not-judged qualifier's own conservatism — firing even when a
  plain `url_template` mismatch alone already resolves a node as not-the-login-screen, needing no
  signature — is now stated explicitly in the criterion rather than left to the manifest's prose,
  because it is contract-relevant behaviour pinned by an existing test
  (`test_a_login_page_that_cannot_be_observed_is_not_an_unqualified_success`) and the checker
  accepted it as a deliberate trade, not a defect, on the reasoning already in that test's own
  docstring. **AT-474 CLOSED** — independently re-verified: the qualifier fires, an
  `IssueKind.EVIDENCE` `CrawlIssue` is filed, and `tool_failures` counts it. **AT-467 was never a
  formal `qa/issues.jsonl` row** — referenced in `qa/verdicts/at458-crawl-stuck-at-login-never-
  completed.md` and `qa/QUEUE.md` but never appended to the ledger itself (a ledger-hygiene gap
  already tracked as AT-475); the underlying defect it named — a sticky wrong-password banner
  reading `COMPLETED` — is independently verified fixed here regardless. **Live-browser (Mode D)
  verification**, against the checker's own real headless Chromium driving the actual product UI
  (not the maker's screenshots, not `curl`): a crawl started from the Crawls page with a
  wrong-password login case reads `login_failed` with `badge-blocked` (warning) tone on both the
  crawl page and the crawls table row; the same flow with a correct password reads `completed`
  with `badge-pass` (positive) tone. Zero console errors either way. Evidence:
  `qa/evidence/browser-x18a-login-both-directions-2026-09-17-checker/report.json`. No criterion is
  removed or weakened; X1-X17 are byte-unchanged. Verdict:
  `qa/verdicts/x18a-login-both-directions.md`.

- 2026-09-17 · routine · **X18(a) gains its ISS-x18a-1 closure and X18 gains new point (e)**, by
  /checker at unit `at480-489-wall-bound-and-fill-fallback` (cycle 1, commit `44d2547`, verdict
  `qa/verdicts/at480-489-wall-bound-and-fill-fallback.md`), adopting the maker's proposed wording
  with one addition. The maker's mechanism is adopted as proposed and independently re-verified: all
  4 capability-coverage rows (bound-named-on-a-walled-crawl, bound-honest wall sentence, the
  submit-control requirement, and the AT-467 sticky-banner control) were reproduced by the checker
  in an isolated `git archive HEAD` extract — each single-hunk falsifying edit restored
  byte-identical before the next, each firing the exact assertion the manifest claimed. **Addition
  beyond the proposal:** the ISS-x18a-1 closure is adopted as "closed **as filed**", not closed
  outright — the checker traced `terminal_status`'s control flow and confirms a narrower residual
  survives (a screen coincidentally matching every FILL target AND the submit control is still
  `LOGIN_FAILED`), which the manifest's own new control test already pins as intentional; this
  amendment states that residual explicitly rather than letting "CLOSED" read as "no residual",
  consistent with how every earlier X18/X14/X16 closure in this log has stated its own residual.
  **Live-browser (Mode D) verification**, against the checker's own headless Chromium driving the
  real UI app (not the maker's screenshots, not `curl`, and not `tests/fixtures/login_site` — that
  fixture has no extra links and cannot produce a bound firing mid-wall without also losing the
  visited node's own `DENIED_POLICY` edge, so the checker authored a small local-only fixture: one
  denied form submit plus three same-page self-links, served on `127.0.0.1`): a crawl with no
  declared login case, started from the Crawls page with `max_actions=2` against a 3-self-link
  walled page, reads `login_wall` with `badge-blocked` (warning) tone on both the crawl-status pill
  and the stop-reason pill (confirmed from the element's own `outerHTML`, not a page-wide substring
  match — a `badge-pass` span elsewhere on the page is the visited node's own unrelated
  "explored" marker), names `max_actions` in `stop_reason`, and drops the "no link led anywhere
  else" claim, on both the crawl page and the crawls table. Zero console errors. Evidence:
  `qa/evidence/browser-at480-489-wall-bound-and-fill-fallback-2026-09-17-checker/report.json`. The
  `max_screens`/`LOGIN_WALL` non-co-occurrence claim in "Known limits" was independently re-derived
  from `_enqueue`'s and `_bfs`'s code (not merely read) and confirmed accurate — a stronger claim
  than the manifest's own prose reasoning, since it also covers every node left queued behind the
  cap-reaching one, not only the cap-reaching node itself. **Hunt on the edited test helper**
  (`_root_login_case()` gained a CLICK step): reproduced live in the isolated copy — reverting the
  CLICK-step addition alone (test file only) reddens exactly one existing test,
  `test_a_sticky_wrong_password_banner_is_still_login_failed` (the AT-467 control), and leaves the
  other 15 tests in the file green — confirming the edit was a necessary tightening (the banner
  fixture already carried `#go` before this unit; the case needed a CLICK step to name it as the
  submit selector) and not a vacuous-guard workaround; no pre-existing AT-462/AT-467/partial-fill
  test was weakened. No criterion is removed or weakened; X1-X17 and X18(b)/(c)/(d)'s existing text
  are byte-unchanged aside from the additions named above.
- 2026-09-21 · CRITICAL amendment · **X10 amended to X10-b (synthetic typing under four
  conditions) and X5's typing column widened accordingly**, by the maker acting under D-029's
  explicit `Changes-authorized` ("qa/contracts/explore.md — X10 + X5 amendment only, by the
  checker" — this unit is the amendment itself; /checker verifies the implementation against
  the amended criterion in cycle 1). Authorization chain: `qa/gates/post-login-forms.md`
  answered **(b)** by Umesh in chat 2026-09-21 (verbatim: *"what is actually login form and
  details like apni best intelligence se system ko fill krr lena chahiye like auto tester kya
  krta hai, they cases and cases various different combinations ki like usse hota kya hai and
  next time kis aur ways se kr ke dekhta hai"*) + `qa/gates/live-crawl-target.md` answered
  **(b) Pathlynks** the same day → D-029 appended via `scripts/append_decision.ps1`, whose
  `Changes-authorized` names exactly this amendment. What changed: X10's absolute typing ban
  gains the X10-b exception (four conditions — widening policy + explicit per-run
  `synthetic_typing` switch, synthetic deterministic values only from
  `stages/synthetic_values.py`, non-production `RunApproval` target, non-destructive
  [password fields never typed, uploads never performed, X6/X5 guards unchanged]); X5's
  typing column reads "allowed (X10-b only)" under TEST_ACCOUNT/ALLOW_WRITES; the no-fire
  row's first bullet is updated to name the built exception; X12 is unchanged (the fill
  CHOICE is DOM-driven, no provider anywhere in the pre-pass). What did NOT change: X1-X9,
  X11-X18 are byte-unchanged; `run_case` (E5) is untouched — the login case remains the only
  `run_case` site and the pre-pass composes `session.fill`/`session.select_option`
  directly, the same actuator boundary every other stage composes. **Load-bearing by
  construction:** `tests/test_explore_typing.py` pins each violation as its own refusal
  (READ_ONLY no, flag-off no, password-field no, determinism, bounds-bind-typing,
  deny-list-still-ON-under-TEST_ACCOUNT) plus a REAL-browser proof
  (`test_a_real_browser_types_and_submits_the_filled_form`: a genuine headless Chromium
  fills the fixture's displayname and the submit carries the synthetic value in the
  resulting GET url). Existing typing-off behaviour verified unchanged: test_explore.py +
  test_explore_safety.py + test_explore_live.py + test_crawl_coverage.py all green, and the
  default `SafetyPolicy()` keeps `synthetic_typing=False` so every pre-amendment caller and
  test is unaffected. First live use: Pathlynks stage-2 form-exploration crawl (after the
  READ_ONLY map crawl), under its own RunApproval citing both gate answers.
- 2026-10-29 · CRITICAL amendment · **X12 amended (rewritten in place) under D-118 (Approved-by
  Umesh, chat 2026-10-29; D-117 item 1 gave the go-ahead, D-118 the design and the models).** What
  changed: X12 no longer says "a model never chooses an action" absolutely. With per-project
  guidance ON, an injected `Provider` may ORDER the code-built candidate controls of one screen; it
  may not add, perform or bypass anything, and every safety/approval/bound clause runs on every
  ordered control. The guidance-off default keeps X12's original text and verify exactly. What did
  NOT change: D-015's rejection of vision-guided crawling (images) stands; X3 identity, X5-X10-b
  safety and typing, X7 host re-check, X11 bounds, X13/X14 merge discipline, and the `D-018`
  approval check are byte-unchanged. The new behaviour is judged by `qa/contracts/crawl-guidance.md`
  (G1-G12); X12 here is only the carve-out. The no-fire entry "naming screens with a model ...
  `explore_name_screen_v1` deliberately NOT built" is unchanged (guidance orders controls; it does
  not name screens). Not yet built: Units 1-5 of D-118 follow; this amendment alone authorizes none
  of them to PASS without their own checker verdict.

- 2026-10-29 · routine · /checker (unit `crawl-record-gaps`, cycle 0) · **X3 and X12 clarified**
  (no criterion removed): X12's "completes with `provider=mock`" restated as `provider=None` (the
  maker's change to `Crawl.provider`, issue gap (d)); X3 gains the one named layout-toggle exception
  the same unit shipped (gap (a)), recorded so the contract and `screen_identity.py` agree. X3's
  verify case (same-URL filter toggle = second node) still passes: `tests/test_explore_traversal.py`.

- 2026-10-29 · routine · /checker (unit `crawl-guidance`, cycle 3) · **X12 merge hunk reviewed and
  completed** (no criterion removed or loosened): the maker's merge of master `a238d406` into
  `feat/crawl-guidance` (`99dfd6b3`) took the D-118 rewrite of X12 and master's `provider=None`
  wording, which is the correct union (X12's guidance carve-out, Falsifiable line and the D-118
  amendment-log entry are intact; X3 and every other section are byte-identical to master). The one
  piece the merge dropped was master's parenthetical that a pre-2026-10-29 stored `provider="mock"`
  reads back as `None`; restored in X12 above. A maker does not edit contracts, so this was folded in
  by the checker; the maker's conflict resolution itself was otherwise right.

- 2026-11-14 · CRITICAL amendment · /checker (contract maintenance, no verdict) · **X4, X5, X10-b,
  X12 amended in place; X18(e) clarified; X19-X25 added**, under D-134 (typing on declared test
  accounts; the saturated stop), D-135 (AI-written typed values) and D-136 (crawl memory safety),
  all three `Approved-by: Umesh` (chat 2026-11-13 / 2026-11-14, verbatim quotes in the entries),
  and each naming `qa/contracts/explore.md` under `Changes-authorized` (D-134: X10 and X5; D-135:
  X4/X10/X12; D-136: new criteria). It is CRITICAL because it relaxes a safety invariant — the
  same class as the 2026-09-21 X10-b amendment — so it rests on the human approvals above and was
  not decided by the checker. **What is relaxed, and only that:** (1) X10-b condition 3 — a
  production target is no longer refused for a project that declares `crawl_typing` (X21); the
  refusal stands for every other project; (2) X10-b condition 2 and X12's "no provider" default —
  typed values may be written by the run's provider, once per form (X19), instead of only the rule
  table, which stays the fallback; repeatability now comes from the cache and per-edge record
  (X20) rather than a fixed generator. **What is NOT relaxed, each re-stated as its own test:** the
  deny-list, payment stopping at the gateway (F-108), the signed `RunApproval` (D-018), the host
  re-check after every typed action (X7), password and upload refusals, `{{SECRET:KEY}}`-only
  secrets, `READ_ONLY` never typing, and every stop/branch decision staying model-free. **Additions
  (tightening):** X20's guards (email on `autotester.invalid`, phone `0000000000` or the existing
  value, `maxlength`) run on every typed value including the rule table's; X22 `saturated`, X23
  crash location, X24 dead-browser abort, X25 `low_memory`. X1-X3, X6-X9, X11, X13-X17 and X18(a)-(d)
  are byte-unchanged. **Conflicts between the decisions and the contract, resolved here:**
  (i) D-135 and the plan say they amend "X4 (a crawl makes no model call)", but X4 is the bounds
  criterion; the no-model-call rule is X12, so the carve-out is written into X12 and judged by X19,
  and X4 is amended only for the two new `CrawlBounds` fields. (ii) X18(e)'s derivation that
  `terminal_status` only ever sees `"frontier empty"` or three bound names no longer holds once
  `saturated` and `low_memory` exist; it is restated rather than left false. (iii) the decisions name
  different subsets of X4/X5/X10/X12 (D-134: X10 and X5; D-135 Links: X4, X10, X12; D-135 Result:
  X4, X5, X10, X12); all four are amended, and X5's table changes only in its typing column. **Resolutions the decisions leave open, written as contract, for the maker to follow or
  contest by feedback:** a failed `redactor.assert_clean` falls back like a provider error
  (X19(d)); a bound beats saturation at the same check (X22(f)); a capped email never loses its
  `autotester.invalid` domain (X20(c)); the in-flight and unreached nodes stay `queued` on a
  dead-browser abort (X24). **Not pinned:** the 3000 MB figure and the Pathlynks `N = 50`, both
  provisional per the decisions. **Known gap, not written in:** the crash message in X23 is not
  required to pass `Redactor.scrub`; raise it as an issue if the maker's `crash_reason` echoes
  untrusted text. Units not yet built; this amendment authorizes none of them to PASS without a
  checker verdict.

- 2026-11-14 · routine · /checker (Mode A, unit crawl-memory-safety) · **X23 falsifier clarified**: the
  stubbed `session.goto` that raises `MemoryError()` named in the first X23 text can never reach
  `crash_reason`, because every `goto` in the walk is caught and recorded as an errored edge (X7);
  checker probe, a `goto` raising `MemoryError()` ends the crawl `completed`/`frontier empty`. The
  falsifier now names an UNCAUGHT session call (the post-action `explore_node.observe`). Nothing
  weakened: the assertions (type, file, line, function, message when present) are unchanged.
  Source: maker feedback in `qa/feedback-inbox.md`, 2026-11-14, "X23 test seam".

- 2026-11-14 · routine · /checker (contract maintenance after the closed unit `crawl-ai-values`,
  dual check PASS, cycle 0; no verdict written, no code judged) · **X19(g)-(l) added; X20(e)
  restated; X18(c)/(e), X19(a)/(b), X21(c), X22(b)/(e), X25(d) worded to the tree.** Sources: the two
  verdicts' PROPOSED-AMENDMENT / INBOX-RULING lines and `qa/feedback-inbox.md` sections 2026-11-14
  "wave 3", "wave 4" and "wave 6".
  **Tightening, nothing relaxed.** (1) X19(g)-(l): everything the typed-value call sends now passes
  `mask_pii(scrub(t))` or is not sent. Authority: D-135 (labels are product UI; its approval is for
  labels only) and Umesh's standing rule that student data never goes to an outside service without
  per-use approval; both coordinators had recorded the gap as a low PROPOSED-ISSUE, and the
  ai-engineer review of the fix round called it the most serious finding. The maker asked six points
  (a)-(f); rulings: (a) kept, with the mask defined as `mask_pii(redactor.scrub(t))` judged before any
  clip; (b) kept (title sent empty, call still happens); (c) SPLIT: a placeholder that changes is sent
  empty and its field is still asked (X19(i)), a name or label that changes drops that field alone
  (X19(j)), and the existing whole-form fallback for a text the run redactor's `scrub` itself changes
  (a declared secret) is kept as built, because the maker's whole-form reading would send no less
  and undo D-135 on every sign-up form whose placeholder shows an example address or number (the
  maker's own note and the ai-engineer review both pointed at the narrower reading); (d) kept as
  X19(k), word list widened by `counselor` and `candidate`, with the `more than 20 options` cap and
  the `mask_name_value` clause as asked; (e) kept as the positive control in X19(k); (f) kept as
  X19(l) and widened to name the short non-person select. Added by the checker, not asked: a
  dropped field must not break X20(d) (a repeat of the same form makes no second call). (2) X20(e)
  restated to what is built and pinned (`typed_values.jsonl`, `PHONE_MARKER`, the write through
  `explore_summary.scrubbed`, a failed write is an EVIDENCE issue and the action stands). The
  phrase "replayed from disk" is restated because D-135 only says "recorded per typed edge"; the
  in-memory replay (CR2) is unchanged and a cross-crawl replay is named as not built. The phone
  marker is a tightening (the field's own number is the account's data). The session's DOM
  evidence rows are named as outside this criterion.
  **Wording to the tree, behaviour unchanged (policy .4: wording is a low row, never a FAIL):**
  X18(c), X22(e), X25(d) name `explore_status.is_success(crawl)` where the text said `_STOP_TONE`,
  a table that does not exist (the verdict proposal named `explore_summary` for `is_success`; the
  function is in `explore_status.py`, corrected here); X18(e) says completion is derived in
  `terminal_status` from the stop reason, not set at a call site; X19(a) says the byte-identity
  holds for every field kind except phone-named fields (X20(b), which the 2026-11-14 amendment
  already applied to the rule table); X19(b) says what "a form" is; X21(c) names the CLI command
  and the UI route and records the gitignored scratch launcher as outside the tracked source;
  X22(b) names `CrawlFrontier`.
  **Not folded, no criterion written (candidates for Umesh, listed in the return of this run):**
  a queued-screens count in a saturated crawl's summary; a PII-level scrub of `crash_reason`; a
  provider breaker for X19(e); the digit, ISO-date, URL and encoded-markup gaps in the X20 guards
  and the missing timeout on `providers/anthropic.py`; raw pre-guard values in `form_values.json`;
  a swallowed `MemoryError` in `session.goto`; `MemAvailable` on Cloud Run; a phone's own number in
  the session's fill evidence rows. **Held for a human decision, amendment not written:** whether
  X21(d)(2) ("a payment path stops at the gateway", D-134 / F-108) requires a crawler-side stop for
  a same-origin "Pay" or "Checkout" control under `ALLOW_WRITES`; both coordinators ruled that the
  criterion is met as written (X7 refuses an off-domain gateway) but rewording a safety line that
  D-134 lists as "unchanged" is not the checker's call.

- 2026-11-22 · CRITICAL amendment (X21(d)(2) is a safety line) · /checker (contract maintenance, no
  verdict, no code judged) · **X21(a) and X21(d)(2) amended; X19(l) amended, X19(m)-(n) added; X20(g)-(k)
  added; X23 note; X26 added**, under D-137 (`Approved-by: Umesh`, chat 2026-11-14, verbatim quotes in
  the entry; it names `qa/contracts/explore.md` X21(d)(2) under `Changes-authorized`, by `/checker`,
  and the new file `src/autotester/stages/synthetic_guards.py`). The amendment brief was written
  by the workflow that asked for this fold; Umesh's words are D-137's.
  **What is relaxed, and only that:** X21(d)(2), item 1 of D-137 ("Option A, dabane do: checkout ka
  pura flow test hoga, gateway page tak"): on the two Pathlynks test demo accounts (`crawl_typing`
  true), under `ALLOW_WRITES`, a crawl may press a same-origin Pay now / Checkout control; the
  crawler gets no stop of its own for it (this answers the HUMAN_GATE the 2026-11-14 fold held, and
  AT-1435). **What is NOT relaxed:** an off-domain payment gateway is still refused by X7 (F-108
  unchanged, its test stays required), `TEST_ACCOUNT` keeps the deny-list ON (X21(d)(1)), and the signed
  `RunApproval`, the host re-check, password and upload refusals are untouched.
  **Wording to the tree (policy .4, behaviour unchanged):** X21(a) now says
  `crawl_typing: bool | None = None`, `None` reads as off and is omitted on save (fix cycle 1 of
  `crawl-ai-values`; the pinned pre-G11 fixture).
  **Tightening, nothing relaxed:** (1) X19(m) the six `mask_pii` bypass forms of AT-1436, one test
  each, in `stages/synthetic_guards.py`; (2) X19(n) the per-record title rule: on a per-record
  screen the title is not sent and the route pattern is, and X19(l)'s accepted limit is narrowed to
  match; (3) X20(g)-(k) the X20 guard holes of AT-1449 (digit separators and look-alikes, the
  ISO-date exemption restricted to real dates, scheme-less and other URL forms, encoded markup),
  held in the same new module; (4) X26 a resource-exhaustion error raised inside the walk
  (AT-1447) is a crash like X23's, not an errored edge; X23's parenthetical says so.
  **Assumptions and choices the decision leaves open, written as contract for the maker to follow or
  contest by feedback:** (i) **[ASSUMPTION]** the text of "decision 3, option C" was not found in any
  repo file searched (`qa/QUEUE.md`, `qa/feedback-inbox.md`, the crawl-values-privacy and
  crawl-ai-values verdicts and manifests, the plan file), so X19(n) is written to the amendment
  brief's meaning: a record id in the URL path (a `{id}` segment of the `url_template`) or a
  person-name-shaped title marks a per-record screen; the exact name shape (two or more capitalised
  words, an optional leading Edit/View/Profile/Details/Update) is the checker's choice; (ii) the set
  of resource-exhaustion errors in X26(a) (`MemoryError`, `RecursionError`, `OSError` with errno
  `ENOMEM`/`ENOSPC`/`EMFILE`/`ENFILE`) is the checker's choice; (iii) the URL and encoded-markup
  forms of X20(i)/(j) are the checker's reading of "URL forms, encoded markup" in AT-1449 and the
  ai-engineer review quoted in `qa/feedback-inbox.md` wave 6 item 3. Units not yet built; this
  amendment authorizes none of them to PASS without their own checker verdict. Units named for
  the maker: `synthetic-guards` (X19(m), X19(n), X20(g)-(k): AT-1436, AT-1449, the title rule) and
  `d137-fixes` (X26: AT-1447); X21 needs no build.

- 2026-11-22 · routine (adds criteria and tightens; enables no outward-facing action) · /checker
  (contract maintenance, D-138 and D-139; inbox section "2026-11-22 — ERP view-only guard") ·
  **X27 added: an opt-in, per-project view-only guard for crawls**, sub-criteria (a)-(n), authorized
  by D-139 (Approved-by Umesh 2026-11-22). Rulings on the five approved parts: (1) the method stop
  is an allow-list (GET, HEAD, OPTIONS pass; anything else, including lower-case and unusual
  methods, is stopped) to every host, armed after the login case and before the crawl's first own
  action, held for popups, tabs, frames and workers, with service workers blocked and websockets
  refused (Playwright 1.62.0 in `uv.lock` has `route_web_socket`, so refusal is required, not
  optional); (2) the path limit is by whole segments, with a normalisation list and a fixed
  inside/outside table, a seed outside it refuses to start, a control with a known outside target is
  not pressed, a landing outside it is recorded and returned from with no screenshot or page text
  stored; (3) downloads are cancelled and nothing is written; (4) declared refused names add to the
  defaults and can never remove one; (5) every stop is counted by kind, shown on every surface that
  lists a crawl, and is neither an issue, a tool failure nor noise, with an issue seen on a screen
  where the guard stopped something kept and labelled. **Tightened beyond what Umesh was shown,
  nothing relaxed:** the guard is refused at load with any `write_policy` other than `read_only` (not
  only `allow_writes`) and with `crawl_typing: true`; the method test is an allow-list; the guard fails
  closed before the login case; excluded paths match case-insensitively. **Unchanged:** X5, X6, X7, X21,
  the signed approval and the D-016 deny-list. **Left to the maker's reading:** the names of the
  three declaration keys beyond `view_only_guard` itself are the checker's choice, listed so the
  maker builds to them; the cap of 200 stop groups is the checker's choice. Unit not yet built;
  this amendment authorizes it to PASS only with its own dual-check verdicts.

- 2026-11-22 · routine (tightens and adds criteria; enables no outward-facing action) · /checker
  (contract maintenance, D-140; inbox section "2026-11-22 — ERP view-only guard, follow-up (D-140)") ·
  **X27 amended for two points Umesh approved ("haan teeno, bana do")**: (o) added: on a project that
  declares the guard an ordinary case run is refused at every entry point (UI Run, queue start, Test
  button, scheduler, CLI and its dry run, MCP, and the orchestrate EXECUTE stage, which the maker's
  list lacked) before any other gate, with one named reason, as a refusal and never a product or tool
  failure; lifted only by removing the declaration; no case exempt; the crawl's login case unaffected
  and tested in the same test; a caller-inventory test stops a new entry point slipping past. (p)
  added: a request for a page outside the limit is stopped at the network, armed with the method stop
  and part of the fail-closed install: every request under an excluded path (including the Next.js
  `_rsc` data fetch and API paths under an excluded prefix), and documents and page-data requests
  outside the allowed paths; sub-resources and plain fetches elsewhere pass; redirect hops are
  requests; judged by the fixture server's own per-path count. (j)(3) kept as the second layer, with
  a pushState case that proves it alone. Amended in place: header and X27 intro (scope), (a), (d), (h),
  (i) tail, (j)(3), (m)(1), (m)(3), (m)(4), (m)(5), (n). The no-fire entry "a case run on a guarded
  project is not made view-only by X27" is removed; it no longer holds. `team-foundation.md` TF2 gets a
  pointer line. **Left open for Umesh (not invented):** whether the ERP project's `excluded_paths`
  should also list the API prefixes that serve Admin or Finance data (needs the ERP route list); and
  whether the four public-page cases should have a way to run on the ERP project (today they are
  refused with the rest, as his words say). Rulings on the seven maker notes are in the inbox
  section's Status line. Units not yet built.

- 2026-11-22 · routine (adds to what is stopped and withheld; weakens no guard, enables no
  outward-facing action; one point left HUMAN_GATE because it would relax a guard) · /checker
  (contract maintenance; inbox section "2026-11-22 — Review findings on `synthetic-guards` and on
  `erp-view-guard` stage 1a", ten points, the maker's asks; no words of Umesh in it) · authority per
  change: **X20(l) added** (point 1: C5 in `core-invariants.md`, the Credentials section of
  `CLAUDE.md`, X10-b(4); a value a model wrote, a cache row or a replay is never resolved as a
  secret; the maker's ask adopted with two additions, the check is last on the final string and a
  cache row holding `{{` is a miss). **X20(h) clarified** (point 2: the maker's reading confirmed, a
  date is exempt only when not joined to another digit group, with a date range and a clock time
  allowed beside it). **X20(a), (g), (i) tightened** (point 3, D-137 item 4: encoded addresses
  decoded as (j) decodes; `, ; | * \ x X` join digit groups when both groups hold 2 or more digits,
  `:` left out and stated; IDN hosts and the other dots). **X20(c) tightened** (point 4, D-135's
  "over-long value": 200 characters when no `maxlength`; the non-ASCII half declined with its
  reason). **Point 5 HUMAN_GATE, not decided** (exempting a valid `15/08/2005`-style date relaxes
  a guard D-137 approved; X20(g) as written keeps zeroing it). **X19(n) widened** (point 6, D-135 and
  D-137, the standing rule that a person's name is never sent: a `Label:` prefix on a name-shaped
  title, and a slug segment whose words are all in the title; the route is sent with the slug
  as `{slug}`). **X19(m) clarified** (point 7: the contract already asked for a mutation per form,
  now says the mutation removes the module's own code with `mask_pii` as shipped). **X27(i)
  amended** (point 8, D-139 and D-140 point 3: "percent-decoded once" is replaced by a series of
  readings to a fixed point, at most 5 decodings, no fixed point is outside; trailing dots and
  spaces dropped for the excluded test only; the allowed test is applied to every reading too, a
  step beyond the maker's ask because `/erp/%252e%252e/finance` would otherwise pass; table rows
  added both ways, and the fixture is stated to decode and strip like the stack the rows suppose).
  **X27(i), (j)(2) amended** (points 9 and 10: the path test never raises; a string that is not an
  absolute `http(s)` URL or a single-slash path reads as outside, not allowed and excluded; an
  unparsable `href` is not pressed; a `javascript:`, `mailto:`, `tel:`, `data:` or `blob:` `href`
  is not a known target and is pressed as before). **X27(p)(1) amended** (point 10: the network
  stop asks only absolute `http(s)` request URLs, so `data:`, `blob:` and `about:` keep loading).
  X27(a)-(h), (k)-(o) are byte-unchanged. The 200-character figure, the separator set, the slug
  rule, the 5-decoding bound and the clock-time exception are the checker's choices, written so the
  maker builds to them or contests them by feedback. Units not yet re-checked: `synthetic-guards` and
  `erp-view-guard` stage 1a build to this text.

- 2026-11-22 · routine for (a) and (c) (they add presses the crawler makes inside what is already
  allowed and relax no guard); **(b) is gated** (one sub-part held for a human decision because it
  would re-scope D-040/PS2) · /checker (contract maintenance, **under D-141**; inbox section
  "2026-11-22 — Three crawler fixes for depth (D-141): shared controls once, submit after typing,
  overlay closed on return"; Approved-by Umesh 2026-11-22 "haan teeno theek karo", D-141) · **X28
  added** (unit `crawl-depth`), with **X10-b's last paragraph amended** to point at X28(b) (the submit
  is no longer left to the click loop; the X5 matrix and the typing gate are unchanged) and one
  no-fire line. The facts the maker quoted were re-read from the crawl files of
  `crawl_01M81MVR3DS8CDGH8MKD8854TF` (24 typed values on 13 screens, no edge for "Save Changes" or
  "Find Best Matches", 168 `bound:per_node_action_cap` holes, six `aborted_error` screens, four
  "Take a tour" presses each followed by a failed return, 40 nodes on 16 url templates, 25
  controls present on all 40 screens) and the three code limits were confirmed in
  `explore_node.py` (one shared per-screen budget, `tried + typed`), `explore_typing.py` (typing
  ends before the click loop, nothing presses a submit), `explore_traversal.py`
  (`defer_destructive` parks any name on the deny list, `submit` and `send` among them) and
  `explore_return.py` (`return_to` goes back and reloads before it ever looks at an overlay, and
  records only "a different screen"). **Rulings on the six maker notes:** (1) Submit/Send at once:
  HUMAN_GATE, not covered by D-134 or D-141 (D-134 allows submitting but lists the deny-list as
  unchanged, D-141 records that the question was not answered, and PS2 is `[D-040 verbatim]` and
  needs a superseding decision), so X28(b)(5) is written to be buildable and safe until he
  answers: a submit whose name is on the destructive list takes today's path and its form is
  recorded `deferred_destructive`; any other name is pressed at once; the exact question is in
  X28(b)(5). (2) The 22 Nov facts: COVERED, verified as above, used as the regression anchors in
  the header of X28. (3) No mark for a submit: AMEND, X28(b)(4) (a mark of its own on the edge) and
  X28(b)(6) (one record per filled form, submitted or with exactly one reason, and the books
  `forms_filled == forms_submitted + forms_not_submitted`); the other half of the note, a link from
  a network row to the press, is not written (the mark plus the per-form record say which form was
  submitted and when; "no data was sent" cannot be claimed from either and the criterion does not
  claim it, X28(f)). (4) `return_to` records only "a different screen": AMEND, X28(c)(7), the
  templated path and the screen id of the landing. (5) The per-screen limit has no command-line
  switch: DECLINED for this unit (not one of the three approved fixes, D-141 allows `cli_crawl.py`
  only where the limit itself is touched, the default stays 25, nothing waits on it); an optional
  question for Umesh when he next looks at the crawl flags. (6) The saturation stop counts node
  ids and never fires with overlay states counted as screens: DECLINED for this unit (X22 is not
  touched by D-141; counting only new page routes would change what D-134 rule 2 means by "same thing
  repeating" and is Umesh's call if he wants it; X28(f) says it is not claimed). **Choices beyond
  the inbox item, written so the maker builds to them or contests them by feedback:** the chrome
  test (header, nav, aside, or role banner, navigation, complementary) and the control identity
  (role, name, link target, no selector) in X28(a)(1); that a chrome control never spends any screen's
  limit, the screen of its first press included (Umesh's second sentence, "tab 25 ki had page ke apne
  button par lagegi", read in full, wider than the maker's "another screen's"); that a try that
  ended `errored` does not make a control shared; that a shared control is counted once in
  `controls_discovered` and `controls_exercised` (this reads `coverage.md` V7(a) for chrome; the
  V7 pointer line is a follow-up, this fold being limited to `explore.md`); the closed reason set
  of X28(b)(6); that a form with no submit control, or whose typed fields sit in no form, is
  recorded `no_submit_control`; the overlay test and the close-control name set (skip, skip tour, skip
  the tour, close, close tour, close dialog, dismiss, dismiss tour, aria-label Close, whole-name
  match) in X28(c); that the close press is an action under X4 and costs none of the screen's
  limit; at most one close press per return; the record names (`is_submit`, `forms.jsonl`,
  `forms_filled`, `forms_submitted`, `forms_not_submitted`, `shared_skipped`, `overlays_closed`,
  the reason text `overlay closed on return`). **Left open:** the HUMAN_GATE above; whether the
  UI crawl page and the workbook should show the new numbers (not required, X28(d)). **Scope
  note for the maker:** D-141 `Changes-authorized` names `explore_return.py`, `explore_typing.py`,
  `explore_node.py`, `explore_traversal.py`, and `schema/crawl.py` and `cli_crawl.py` only where
  the limit is touched; X28 also needs an edge mark (`schema/screen_graph.py`), the crawl counts
  (`schema/crawl.py`), the shared list in the coverage record (`stages/crawl_coverage.py`), a
  header/nav/aside signal from the page (`browser/enumerate.js` and `ElementRef`), and a store write
  for `forms.jsonl`: none is named by D-141, so the maker asks Umesh to widen it by a DECISIONS
  entry before editing them, or builds to a narrower reading and files it. Unit not yet built;
  this amendment authorizes it to PASS only with its own checker verdict.
- 2026-11-23 · routine (tightens X19(n) and clarifies X19(c), (k) and X20(a), (g); weakens no guard, enables no outward-facing action) · /checker (contract maintenance; inbox section "2026-11-23 — Two reviews of the `wave/synthetic-guards` fix round (code `38818873`)", six points and four "being fixed" notes, the maker's asks; owner rule D-134/D-135 quoted there, no new words of Umesh) · authority per change: **X19(n) amended** (item 1, confirmed in `stages/synthetic_guards.py::slug_route` and `screen_label`: only the last segment is rewritten, only when every word is in the title, and a per-record screen otherwise sends its route whole, so `/students/priya-sharma-42` and `/students/priya-sharma/edit` carry the name; D-135 and D-137 items 3 and 4: a person's name is never sent; the code review's "any last segment with a letter" is declined because it breaks the existing `/profile` row and tells the model nothing, the AI review's "any segment that shares a word with the title" is declined because it turns `/students/overview` into `/{slug}/{slug}`; the written rule is (A) two or more name words in a multi-word segment, (B) the last segment with a digit or a joiner, and nothing else). **X19(n) stated limits** (items 1 and 2: a bare one-word segment and the greeting, separator, suffix and first-name title shapes are sent, the limit D-137 item 3 accepted; the crawl-wide "two or more nodes" title rule is declined because it depends on crawl order and makes two runs differ; a wider name shape is a candidate for Umesh). **X19(c) clarified** (note 1: a title or route holding `{{` is sent empty and the call still happens). **X19(k) clarified** (note 2: any field with option texts is a select whatever its `role`). **Item 3 (wider person words) NOT amended:** it is the owner decision already queued as AT-1442, because the words cost coverage (User type, Lead source selects); the reviewers' extra words are added to that row. **X20(a) stated limit** (item 5: a spaced address in a reply is typed as written; and note 3: a digit-only local part in an email field is not asked to be zeroed, `(a)` keeps the local part). **X20(g) stated limits** (item 6: the Z-suffix date-time zeroed is conformant; `+`, `#`, `[` and percent or entity digit codes are not covered). **Item 4 (model-call time limit for every provider) is not in this contract** (outside the unit's files; AT-1455, queued as a candidate). **Note 4** (two tests green with the `{{` gate deleted; a file-level `noqa`): X20(l) already requires each listed case to go red with the gate deleted, so a test that does not is not one of them, and nothing forbids it existing; the `noqa` is ruff's and `doctor`'s to judge, no criterion speaks of it. The segment rule, its word split and the two-word minimum are the checker's choices, written so the maker builds to them or contests them by feedback. Unit not re-checked by this amendment; `synthetic-guards` keeps its own checker verdict.
- 2026-11-23 · routine (adds a unit's criteria, tightens; a new stop reason added to two closed lists, nothing weakened; one no-fire line removed because the thing is now built) · /checker (contract maintenance; inbox section "2026-11-23 — New unit `crawl-runner`: a crawl started on the deployed site runs in the background and can be stopped (D-142)", ten points; owner words D-134 rule 2 and "hnn" to the ask for `ui/crawl_runner.py`, recorded as D-142) · authority per change: **X29 added** (sub-points (a)-(k), the whole unit; it lives in `explore.md` because X4's stop reasons, X22/X25 and the crawl-route criteria X16/X17/X27/X28 are here and no UI contract covers the explore route). **X4 amended** (inbox point 3: `stopped_by_user` is a stop reason read at the same points; a stop, not a bound firing, not a completion; a counter bound or `low_memory` at the same check is the one named). **X18(e) amended** (the set of stop reasons reaching `terminal_status` gains `stopped_by_user`, `completed=False`; a stop on a wall still ends `LOGIN_WALL`/`LOGIN_FAILED`; the appended clause reads "stopped by the user", not "bound fired"). **`_STOP_CODES` (`stages/explore_summary.py:30-38`) amended** in X29(g)(3) and (h)(4): `stopped_by_user` and `server_restart` are added codes (the list is first-match-wins; the matching substrings are `stopped_by_user` (the stop reason is that exact string) and `not resumed` (the text X29(h)(4) fixes), and the maker keeps the aborted text free of every earlier substring, e.g. "crawl error" and "login case"); the coverage hole reason `bound:stopped_by_user` needs no list change (`bound:` prefix already allowed, `stages/crawl_coverage.py`); `explore_runtime.LATCHED_BOUNDS` (`:136`) does NOT gain it (a stop is not latched: nothing re-asks after it, and it is not a limit). **No-fire list**: the line "background/async crawling from the UI (synchronous ...)" is removed (now built, X29); "resuming an interrupted crawl ... not built, not claimed" stays. Rulings on the ten points, as in the inbox: 1 ADOPT (X29(a), (c)); 2 ADOPT the one-at-a-time rule (X29(b)(1), (2)) and carry the case-run refusal as DEFAULT PENDING OWNER (X29(b)(3)); 3 ADOPT with the flag per crawl id and the unreadable-flag default as DEFAULT PENDING OWNER (X29(f), (g)); 4 ADOPT, lease numbers are the checker's choice, no takeover of a live same-process thread (X29(h)(3), (4)); 5 CHANGE (D-134 rule 2 conflict: a fixed 3600 s default is a time cap and is declined; empty field = the approval's allowance; clamp to `expires_at`; a crawl never runs past its approval, X29(d); defaults 50 and 500 are DEFAULT PENDING OWNER, X29(e)(2); the 30/200/6 form caps are Umesh's, not changed here, X29(e)(3)); 6 ADOPT, tightened (X29(h)(5), (i)); 7 ADOPT as written, DEFAULT PENDING OWNER (X29(f)(3)); 8 the checker's words (X29(h)(1), (2)); 9 NOT IN THIS UNIT (X29(j)(2): no criterion may claim a crawl over 300 s completes on live Cloud Run); 10 dual check held. **Dual check: yes.** Floor recomputed with `tick.mjs --route` on the planned paths: `{"floor":"L","dual":true,"rules_fired":[{"id":"auth-secrets","path":"src/autotester/auth/policy.py","dual_kind":"auth"}]}`; the expected manifest line is `dual-trigger: auth src/autotester/auth/policy.py:118` (the `_RUN` class that holds `/explore`, to which the new stop route is added; the maker re-cites the line after its edit). The consent gate's new call site and the state-changing route are what make it a security unit; the .10-7 small-security waiver does not apply (the unit adds a route and a thread, not one condition). **Owner decisions left open, none adopted as Umesh's words:** (1) refuse a start while a case run is RUNNING (X29(b)(3)); (2) the form defaults 50 and 500 (X29(e)(2)); (3) an unreadable stop flag is ignored (X29(g)(5)); (4) an approval revoked mid-run does not stop the crawl (X29(j)(4)); (5) Stop identity in the audit log only (X29(f)(3)); (6) the 30/200/6 form caps against D-134 rule 2 (X29(e)(3)). **Not established, said plainly:** whether the free-memory reading reflects the 4 GiB container limit; what a flag read per action costs; which existing tests post to the explore route with a store other than `ProjectStore`; that a crawl over 300 s works on the live service. **Build-map claims checked against code, none contradicted:** the route at `ui/routes_crawls.py:226-272` runs the crawl inline; `_RUN` is `auth/policy.py:118`; `explore.py:260` calls `require_consent`; `LATCHED_BOUNDS` `explore_runtime.py:136`; the `bounded` set `explore_status.py:164`; `_STOP_CODES` `explore_summary.py:30-38`. Unit not built; this amendment authorizes it to PASS only with its own checker verdict. The lease and request-wait numbers (15 s, 90 s, 15 s), the audit action name and the page words are the checker's choices, written so the maker builds to them or contests them by feedback.
- 2026-11-25 · routine except one point decided by the owner (adds criteria and tightens; the one removal is X29(e)(3), a sentence that left the form's four defaults "for Umesh to decide" and that Umesh has now decided, D-155; no safety invariant is weakened: the stops of X30(b), X25(f) and the naming of leftovers replace the removed caps) · /checker (contract maintenance; inbox section "2026-11-25 — Owner direction: crawl stop rule, mail check, deferred benchmarks (D-155)", plus the coordinator's note on the container memory reading) · **X30 added; X22(h)-(i) and X25(f) added; X4, X25(b), X29(e)(2)-(3), (j)(3), (k) and the no-fire list amended in place.** Rulings, each citing D-155 (Approved-by Umesh, chat 2026-11-25: "screen cap, time cap --- ye cap mat lgaao, iska rule tho yeh thaa naa repetation naa ho bss"): (1) the start form has no pre-filled screen, action, depth or wall-clock number; empty screens and depth mean no limit, empty actions and wall clock mean the covering approval's own maximum (X30(a)). (2) N for `stop_after_no_new` is 50, the maker's proposal accepted as `DEFAULT PENDING OWNER` (X22(h)): it must be above 0 and defined once; nothing measured picks it. (3) The only ends of a crawl from the site are the empty frontier, `saturated`, the Stop button, the approval's expiry and action ceiling (reported as bounds), `low_memory`, a dead browser or crash, and a lost process (X30(b)). (4) Schema or form: only the form's defaults change; the `CrawlBounds` and command-line defaults stay, because other callers and the byte-identity of X4 rely on them. The one schema change is that `max_screens` and `max_depth` accept `None` for no limit; `0` is refused for that (it already means "seed only") and so is a very large number (a hidden cap) (X30(c)); the maker confirms D-141 covers the edit of `schema/crawl.py` or asks first. (5) A crawl that stops early still names every unvisited screen (X22(i), X30(d), D-040). (6) The Linux memory guard reads the cgroup v2 `memory.max` and `memory.current` when a limit exists and `MemAvailable` only where none does; a guard that is on and cannot read says "memory guard unavailable" once and never silently falls back to the host figure (X25(f)); judged on fixtures, the live service is unmeasured, and in-memory files and reclaimable cache count against the limit as the cgroup counts them. Not decided by D-155 and left as is: `per_node_action_cap`. The criteria do not assume the crawl runs on a thread of the web process or in a Cloud Run job. Unit not built; this amendment authorizes it to PASS only with its own checker verdict. **Links:** D-155; D-134; D-136; D-040; X22; X25; X29.

- 2026-11-25 · routine for the new criterion; the default change X22(h) is an owner-decided reversal of a pin, not a softening to pass an artifact (it removes "the form's default is above 0", a stop that D-155 added on the maker's proposal; no code was failing it, the owner chose) · /checker (contract maintenance; inbox section "2026-11-25 (evening) — Owner answers: stop count, per-screen limit, roles, intake egress, video, AT-668 (D-157)", item 1; and "2026-11-25 (later)", the loop question) · **X22(h), X29(e)(2), X30(a), X30(b), X30(f) amended in place; X22(j) added.** Owner words (Umesh, chat 2026-11-25, verbatim): on loops, "happen when there is a loop? Like what will happen in that case? Let's suppose A takes to B, B takes to C, C takes to D, and D takes to A ... So when the A again comes, so it should be marked that okay, this page is already visited ... then I think it is a really good thing, and we can even take n equals to 10 also, or 20 also."; on the default, he quoted the maker's suggestion back, "Suggested: 0, yaani pehle crawl me yeh rule band ...", with no objection, which D-157 item 1 records as accepted (the checker notes that this is the maker's reading of a quoted suggestion, not a typed number from Umesh, and writes it as the owner's default because D-157 carries `Approved-by: Umesh`; a different number from him amends X22(h) only). Rulings: (1) the nothing-new stop count defaults to off (0) for the form and the command line; a typed N above 0 turns it on; the crawl then ends on the other stops of X30(b); "defined once" is kept (one named constant read by the form, its text and the test). (2) What makes off safe is already pinned elsewhere: an already-known screen is never queued again (`stages/explore_node.py:105`), and termination holds through the approval's finite actions and wall clock (X30(b)(4)). (3) X22(j): the crawl summary reports the longest nothing-new streak that was followed by a new screen (the open tail does not count; none = 0; a pre-field crawl says "not recorded"), so N can be chosen from data. (4) The per-screen action limit of 25 stays as it is (D-157 item 2; no contract change). Unit not built; this amendment authorizes it to PASS only with its own checker verdict. **Links:** D-157; D-155; D-134; X22; X29; X30.
