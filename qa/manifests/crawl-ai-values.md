# Manifest - crawl-ai-values (D-134, D-135, D-136; X4, X5, X10-b, X12, X18(e), X19-X22, X24, X25)

## Status: ready-for-check
**Fix cycle:** 0
**Contract:** qa/contracts/explore.md X19, X20, X21, X22 (new) and X4, X5, X10-b, X12, X18(e) (amended in place, 2026-11-14) at commit 68e44899 on master, plus the review fixes under X24 and X25 (D-136; their unit PASSed as crawl-memory-safety). Umesh, 2026-11-13: D-134 (typing on declared test demo accounts, stop when nothing new), D-135 (AI-written form values), D-136 (memory safety). Unit brief: crawl-ai-values wave, units 1 to 3, the review fixes and the entry points.
Criteria: `x4-bounds-amended`, `x5-typing-column`, `x10b-conditions`, `x12-second-carveout`, `x18e-saturated-not-a-bound`, `x19a-optin`, `x19b-one-call`, `x19c-payload`, `x19d-redactor-gate`, `x19e-fallback`, `x19f-model-free`, `x20a-email`, `x20b-phone`, `x20c-length`, `x20d-cache`, `x20e-per-edge-record`, `x20f-unchanged`, `x21a-declaration`, `x21b-consent-rule`, `x21c-entry-points`, `x21d-nothing-else-widens`, `x21e-bounded`, `x22a-bound-field`, `x22b-counter`, `x22c-fires`, `x22d-zero-never-fires`, `x22e-completed`, `x22f-bound-beats-saturation`, `x22g-model-free`, `x24-dead-browser-review-fixes`, `x25-low-memory-review-fixes`
**Issues addressed:** none
**Dual check:** required
dual-trigger: security src/autotester/stages/explore_consent.py:171
**Persona walk:** skip (no screen, flow or navigation changes: `ui/routes_crawls.py` gains one keyword argument on an existing POST route and no page markup; the CLI gains two flags)
**Executor:** claude-sonnet-subagent (four builders in one wave: consent, values, engine, entry points)
**Base SHA:** 52f1d54e (master merge-base, worktree .worktrees/crawl-ai-values--engine, branch wave/crawl-ai-values--engine)
**Code SHA:** f80a0f1e

## Criteria (acceptance criteria, verbatim from qa/contracts/explore.md at 68e44899)

### X4 — Bounds fire, and name themselves
`max_screens`, `max_actions`, `wall_clock_s` and `max_depth` each actually end the crawl, and the
one that fired is named in `Crawl.stop_reason`. Bounds are checked before every node and before
every action, so a bound cannot be overshot by a whole node. A crawl always terminates and always
records why. **Amended 2026-11-14 (D-134, D-136):** `CrawlBounds` has two further fields, both
`0` = off so every existing caller is unchanged: `min_free_memory_mb` fires as a bound (X25,
reported as a bound, never as completed), and `stop_after_no_new` ends the crawl as a COMPLETED
`saturated` stop (X22) — it is the one `CrawlBounds` field whose firing is NOT a bound firing, and
it never reads as one. Both are checked at the same points as every other bound (before every node
and before every action). When a stop reason is a crash, it names where (X23).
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

### X10-b (excerpt)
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
form's submit is exercised under the same X5 matrix as before. The verify grep's exception is
exactly `explore_typing.py` — no other module may import or re-implement the typing behaviour
(one concept, one place).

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

### X18(e) (excerpt)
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
  bound clause appended on a wall as for any bound). The single production call site must set
  `completed` true for `saturated` as it does for `"frontier empty"`; "never an unrelated value"
  stays true. Pinned by the tests named in X22 and X25.
  **Known structural gap, tracked not waived:** `max_screens` cannot itself be the bound named on a
  `LOGIN_WALL` crawl — `_enqueue` (`stages/explore_node.py:104-115`) only declines a new node once
  `screens_found` has ALREADY reached the cap from an earlier enqueue in the same crawl step, so the
  node whose own discovery pushed the count to the cap (and any node still queued behind it) is left
  `queued`, never visited, and therefore never carries its own `DENIED_POLICY` edge; `is_login_wall`
  requires every discovered node to be walled, so it returns `False` the instant `max_screens` is the
  bound that fires. Such a crawl correctly reads `STOPPED_BOUND`/`max_screens` instead, which is
  already X4-honest on its own — not a false claim, the honest boundary of this mechanism. Pinned
  live by `test_max_screens_on_a_would_be_wall_correctly_stays_a_plain_bound`.

### X19 — The typed-value call: one model call per form, a narrow payload, every failure a fallback
(D-135, Approved-by Umesh 2026-11-13; this is the "no model call in a crawl" rule D-135 calls X4,
which lives in X12 — see the amendment log.) A crawl makes no model call EXCEPT this one. Judged
with a stubbed `Provider` and a stubbed session; no live browser, key or network.
- **(a) Opt-in, default unchanged.** The provider is an optional argument of `run_crawl` and
  `ExploreRuntime`, default `None`. With `None`, or whenever typing is off (X10-b), no provider
  method is ever called and the typed values are the rule table's, byte-identical to before.
- **(b) One call per form.** Per form typed (the field set `type_form` fills in one pass), at most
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
  crawl's edges contains an address on another domain.
- **(b) Phone.** A phone field (type `tel`, or a name/label naming phone or mobile) is typed with
  the field's own existing value when it has one, else `0000000000` — never a model value and never
  any other number. The existing value is the account's own data (D-134) and is NOT sent to the model
  (X19(c)). **Falsifiable:** a stub reply `9876543210` for an empty phone field is typed
  `0000000000`; a field holding `9123456789` is typed `9123456789`.
- **(c) Length.** Every typed value is at most the field's declared `maxlength`. The cap never
  breaks (a): a capped email still ends on `autotester.invalid` (the local part is shortened), and
  if the cap leaves no room for one the field is skipped rather than typed with another domain.
- **(d) Cache.** Values are cached per form, keyed by a hash of the field set (the same fields X19(c)
  sends, not the values), in the crawl directory under `projects/<slug>/crawl/<crawl_id>/`. The
  second occurrence of the same form in one crawl types identical values and makes no provider call.
  A different field set is a different key.
- **(e) Per-edge record.** Each typed edge records the post-guard values it typed through
  `explore_replay.record`, so the typed crawl can be read back and replayed from disk; recorded
  values are the guarded ones, never the raw reply.
- **(f) Unchanged.** Password-named fields are still never typed, uploads never performed, and
  secrets are filled only through `{{SECRET:KEY}}` at `fill` time (X10-b condition 4).
**Verify (grep over a stubbed crawl's typed edges):** no email outside `autotester.invalid`, no
dialable number, no value longer than its field's `maxlength`.

### X21 — Typing under a production approval needs the project's `crawl_typing` declaration
(D-134 rule 1, Approved-by Umesh 2026-11-13. This amends D-029's dev-only condition and the last
sentence of D-088 item 3 for the projects that declare it — today `pathlynks` and
`pathlynks-counsellor`, whose demo accounts Umesh provisioned; D-053: the supplied account is the
scope.) Judged by `tests/test_explore_consent.py` and the entry-point tests, no live browser.
- **(a) The declaration.** `Project.crawl_typing: bool = False`, one field, in
  `schema/project.py`. The default is `False`; no existing project file changes behaviour.
- **(b) The consent rule.** `explore_consent.require_consent` refuses a typing crawl
  (`synthetic_typing` true) under a `RunApproval` with `production: true` unless
  `project.crawl_typing` is true; with it true, that crawl is NOT refused on this ground. A
  non-production approval needs no declaration (unchanged). Flag off: the refusal and its message
  are as before. **Falsifiable (both directions):** flag false + production approval + typing →
  refused; flag true → allowed; flag true + typing off → allowed and types nothing.
- **(c) Entry points.** The CLI crawl command, the UI Explore route and the scratch launcher
  `deep_crawl.py::build_policy` each set `synthetic_typing` from `project.crawl_typing` and nothing
  else; no entry point hard-codes it on. With `crawl_typing` true under `READ_ONLY` nothing is typed
  (X10-b condition 1).
- **(d) Typing and submit are allowed on a declaring project, and nothing else widens.** Each of
  these is its own test and each stays required:
  1. the destructive-action deny-list (D-016, D-029) stays ON under `TEST_ACCOUNT` and its
     matching behaviour is byte-unchanged;
  2. a payment path stops at the gateway (F-108): a control leading to a payment gateway is not
     submitted past it;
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
- **(b) The counter.** `Frontier.actions_since_new: int = 0` counts consecutive actions that count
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
  X18(a)/(b) apply to it identically), `_STOP_TONE` reads it positive like `frontier_exhausted`, and
  no surface calls it a bound or appends the `-- the <bound> bound fired` clause (X18(e)). Nodes
  still queued at the stop remain recorded `queued` in `nodes.jsonl` (X11) — none relabelled
  visited.
- **(f) A bound beats saturation.** If a `CrawlBounds` bound is reached at the same check, the bound
  is the named stop reason, so a bound is never reported as a completion.
- **(g) Model-free.** The rule reads only the counter and the bound (X19(f)).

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
  as if the bound were `0`, with no stop and no error.
- **(c) When it is checked.** Before the first action and at every step (X4's cadence: before every
  node and every action). **Falsifiable:** a reader stubbed below the bound stops a crawl having
  performed 0 actions; a reader that drops below after k actions stops it with `actions_used == k`.
  The comparison is strict: free memory equal to the bound does not stop the crawl.
- **(d) What stopping means.** The crawl closes the browser (the session's close is called, so no
  browser is left running) and ends with `stop_reason` naming `low_memory`. It is reported as a
  bound that fired and names what it left unreached (D-040), the same way `max_actions` does: status
  `STOPPED_BOUND`, never `COMPLETED`, `explore_summary._STOP_CODES` gains `low_memory`, `_STOP_TONE`
  does not colour it positive, and on a wall (X18(e)) it is a named bound. Nothing written before
  the stop is lost (X11).
- **(e) Model-free** (X19(f)), and no number is pinned by this contract: 3000 MB in the Pathlynks
  runs is provisional until a measured crawl names the process that grows (D-136).

## What changed
One feature, four builders, on branch `wave/crawl-ai-values--engine` (base 52f1d54e). Commits, oldest first: 73d58b21 (unit 1), 3d999585 (unit 3, value side), 439e3408 (merge of the consent branch), 7151eb89 (unit 2), 44bc94cd (unit 4 review fixes), 45840d29 (unit 3, crawl side), 849fb548 (test stub fix), 4c5ce64d (entry points). The unit-4 code (9a1f436b, 4cb23883) PASSed earlier as `crawl-memory-safety` and is not re-judged here, except for the review fixes below.

**Unit 1, typing consent (X21, X5, X10-b condition 3)**
- `src/autotester/schema/project.py`: `Project.crawl_typing: bool = False`. `projects/pathlynks/project.json` and `projects/pathlynks-counsellor/project.json` declare it `true` (the two projects whose demo accounts Umesh provisioned).
- `src/autotester/stages/explore_consent.py`: `crawl_policy(project)` builds the run's `SafetyPolicy` (typing from `crawl_typing` only); `require_consent` refuses a typing crawl under a production approval unless `project.crawl_typing` (line 169-175; the refusal `raise` is the dual-trigger line). 201 lines.
- `src/autotester/cli_crawl.py` and `src/autotester/ui/routes_crawls.py`: both entry points build the policy through `crawl_policy` and pass it to the pre-flight and to `run_crawl`.

**Unit 2, saturated stop (X22, X4, X18(e))**
- `src/autotester/schema/crawl.py:CrawlBounds`: `stop_after_no_new: int = 0` (299 lines). `src/autotester/schema/screen_graph.py:CrawlFrontier`: `actions_since_new`, `spend_action()`, `found_screen()`.
- `src/autotester/stages/explore_runtime.py`: `stop_reason` returns `saturated` only when no bound is reached at the same check; `finish_bound`. `explore_status.terminal_status` reads `saturated` as COMPLETED (login-wall and wall rules apply unchanged); `explore_summary._STOP_CODES` and `crawl_coverage` know it; the call sites in `explore_node.py`, `explore_replay.py`, `explore_traversal.py`, `explore.py` move to the frontier methods.

**Unit 3, AI form values (X19, X20, X10-b condition 2, X12 second carve-out)**
- Value side (3d999585): `src/autotester/stages/synthetic_values.py` (`form_values`, `form_key`, `guard_value`), `src/autotester/schema/screen_graph.py` (`FormField`, `SyntheticFormValues`), `src/autotester/prompts/synthetic_form_values_v1.md`.
- Crawl side (45840d29): `src/autotester/browser/enumerate.js` reports `placeholder`, `maxlength`, `options`, `name_is_value` (no current value); `src/autotester/browser/evidence.py:field_value` (phone-like fields only, never a password or a secret locator); `src/autotester/store/crawl_store.py:save_form_values/load_form_values` (plain JSON in the crawl directory, redactor-scrubbed); `src/autotester/stages/explore_typing.py` (`_form_plan` once per screen after the stop checks, `None` entries skipped with no edge and no action, the post-guard value recorded through `explore_replay.record`); `src/autotester/stages/explore.py:run_crawl(values_provider=)`, landing on `ExploreRuntime.values_provider`.

**Unit 4 review fixes (X24, X25)** (44bc94cd): `explore_return.py` ends the crawl `aborted` at once on a crashed renderer ("Page crashed", "Target crashed"); no dead probe on a persistent context's browser; `crawl_coverage` finish reads no host (a late memory dip never relabels a finished crawl; a latched `low_memory` is still named); `terminal_status` returns STOPPED_BOUND for `low_memory`; `tests/fixtures/crawl_guidance/baseline_crawl.json` gains the two new bound defaults (the guidance seam test was red on the baseline since unit 4).

**Entry points (this builder, 4c5ce64d; X19(a), X22(a), X25(a))**
- `src/autotester/cli_crawl.py` (299 lines, was 300): new flags `--stop-after-no-new` and `--min-free-memory-mb` feed `CrawlBounds`; `explore_cmd` passes `values_provider=values_provider(proj)`; the browser-and-run block moved into `_crawl_in_browser` (explore_cmd was 54 lines against the 50 cap), and the grant-target mismatch check moved to `explore_consent.target_mismatch_note` / `_is_under` (behaviour byte-identical, to make room). No new source file.
- `src/autotester/ui/routes_crawls.py`: `start_crawl` passes `values_provider=values_provider(project)` beside the policy.
- `src/autotester/stages/synthetic_values.py:values_provider(project)`: the one place both entry points resolve a provider: `providers.for_role(project, "agent")`, `None` on `ProviderError` or when `providers.why_unavailable` says it cannot serve a call. With `None` the crawl types the rule values, byte-identical to before. No new provider code: it reuses `for_role` and `why_unavailable` (LL2, the one factory; `routes_learn.py` resolves the same role the same way).
- Not changed: `src/autotester/cli_orchestrate.py` and `src/autotester/agents/tools.py` also build `CrawlBounds`, but the contract names only the CLI crawl command and the UI route for X19(a), X22(a), X25(a), and neither passes a `policy`, so neither types (no provider is ever consulted); both leave the new fields at 0.
- `docs/MAP.md` was regenerated by the engine builder; `docs/SNAPSHOT.md` is NOT regenerated (doctor flags it stale, pre-existing; left to the maker's close-out so it does not collide with the main checkout's uncommitted SNAPSHOT.md).

**Tests (new files):** `tests/test_explore_saturated.py` (16), `tests/test_explore_ai_values.py` (13), `tests/test_explore_ai_values_store.py` (7), `tests/test_explore_low_memory_status.py`, `tests/test_crawl_coverage_finish.py` (3), `tests/test_synthetic_form_values.py`, `tests/test_synthetic_form_guards.py` (48 together), `tests/synthetic_form_support.py`, `tests/test_crawl_entry_values.py` (9, 182 lines). Edited: `test_explore_consent.py`, `test_crawl_real_cli.py`, `test_ui_crawl_approval.py`, `test_explore_typing_guards.py`, `test_explore_node_recovery.py`, `test_explore_bounds_last_node.py`, `test_host_memory.py`, `test_explore_blocked.py`, `test_crawl_toggle_coverage.py`, `test_explore.py`.

**Contract and code disagreements (built to the contract as written; quoted)**
1. X22(e)/X25(d) name `_STOP_TONE`: "`_STOP_TONE` reads it positive like `frontier_exhausted`". No such symbol exists in `src/`; `explore_summary._STOP_CODES` is the table that carries `saturated` and `low_memory`.
2. X18(e), amended: "The single production call site must set `completed` true for `saturated` as it does for `"frontier empty"`". The built code reads `saturated` as completed inside `explore_status.terminal_status`, and `explore._walk` leaves `exhausted` False for it; the observable result (COMPLETED, no bound suffix, X18(a)/(b) apply) is what the X22 tests pin.
3. X20(e): "so the typed crawl can be read back and replayed from disk". `explore_replay.record` is in-memory only ("NEVER persisted"); the post-guard value is recorded there. On disk there is only `form_values.json` (raw, pre-guard, redactor-scrubbed values per `form_key`) and the edges, which hold no value.
4. X20(b): the rule-table value for a phone-named field is now `0000000000`, no longer the old digit string; X19(a)'s "byte-identical" holds for every other field kind.
5. X19(b): "a form" is every typeable element on one screen (node); the contract has no finer boundary. A repeat of the same field set on another screen is a cache hit.
6. X20(d): the cache stores the RAW pre-guard values per `form_key`, so a model-written non-fake email can sit in `form_values.json` (plain JSON); the guards run again at every type time. Phone fields store `""`.
7. X21(c) names "the scratch launcher `deep_crawl.py::build_policy`". No such file exists in this tree or in `scripts/`; the CLI and the UI route are the two entry points built and tested.
8. X19(a): "The provider is an optional argument of `run_crawl` and `ExploreRuntime`" names no role or factory. The provider is the project's `agent` role (see What changed), following D-135: "The crawler's typed values are written by the project's model provider ... Each run uses its own provider chain."
9. X12 / the guidance seam test: `tests/test_crawl_guidance_seam.py::test_only_the_guidance_module_touches_the_provider_seam` asserted that `explore_guidance.py` is the only `explore_*.py` naming `Provider`. X19(a) ("The provider is an optional argument of `run_crawl` and `ExploreRuntime`") requires the field on `ExploreRuntime`, so the test failed on the engine's commit. Amended in place at f80a0f1e to admit `explore_runtime.py` for exactly the import line and the `values_provider: Provider | None = None` field; the seam claim (calls stay in one module) is unchanged. Not a contract edit.

## Verification scope
Policy-Version: proportional-verification/2026-10-19.17
Tier: L (the production-typing refusal in `explore_consent.require_consent` is a security trigger: it is the gate between a crawl and typing into a production system; the rest is stage logic across about 25 source files)
Round: 49 files changed, 31 criteria, est 150 min - diff of 22 src edits (one prompt file, no new .py under src/), 9 new test files, 20 distinct pre-check runs (19 two-file, 1 single-file), one falsification pass of 33 mutants, one dual check
slow-plan: one builder per branch unit (consent, values, engine, entry points) ran serially because each unit's files overlap the next (`explore_typing.py`, `explore_runtime.py`, `schema/screen_graph.py`, `cli_crawl.py`); the machine is low on memory, so tests run at most 2 files per call, one call at a time
mutant-cap-raise: 31 criteria across four units, and X19/X20/X21/X22 each make several separate claims (one call per form, the guards, the cache, the consent rule, the counter, the completion reading); each mutant runs 1 to 2 test files of at most 25 s, so the extra mutants cost seconds, not minutes
Owners: crawl-ai-values (consent, values, engine and entry-point builders, one branch; no parallel group)
SERIAL: the entry-point builder waits on the engine builder's commit (`run_crawl(values_provider=)` and the two bound fields); falsification waits on the committed code SHA; the checker waits on the manifest
Base / checked state: 52f1d54e / f80a0f1e
Gate answers: `qa/gates/write-policy-tier.md` and D-053 (the supplied account is the scope); D-134 and D-135 Approved-by Umesh 2026-11-13 (production typing on declared test demo accounts, AI-written values; this message is Umesh's per-use approval for sending form labels to the provider); D-136 for X24/X25. Lab Protocol: no ARCHITECTURE.md or contracts edit by any builder, no enforcement path touched.
Affected tests / full-suite trigger: every file under `tests/test_explore*.py`, `tests/test_crawl*.py`, `tests/test_synthetic*.py`, `tests/test_host_memory.py`, `tests/test_run_bounds_stop.py`, `tests/test_store_crawl*.py`, `tests/test_ui_crawl*.py`, `tests/test_approve_cli*.py`, `tests/test_cli_orchestrate*.py`, `tests/test_cli_advice_resolves.py` (every file that calls the changed stage modules, the bounds set, the crawl status surfaces, or the two CLI/UI entry points), run in pairs; `cli_crawl.py` moved one helper out (`target_mismatch_note`), so the approve-command tests are in the set; no full suite run (machine low on memory, policy .7).
Tests[x4-bounds-amended]: tests/test_explore_saturated.py::test_zero_never_fires_even_after_two_thousand_actions_with_nothing_new, ::test_with_the_bound_off_the_same_site_ends_by_draining_its_frontier, ::test_an_old_crawl_json_and_an_old_frontier_file_still_load, ::test_a_bound_at_the_same_check_is_the_named_stop; tests/test_explore_bounds_last_node.py (low_memory at 0 off, strict, 0 actions, k actions); the CLI flags that feed both new fields are tested under x22a — they pin the two new bound fields (off at 0, strict at N, old files load) and that a bound named at the same check wins.
Pre-check[x4-bounds-amended]: f80a0f1e uv run pytest tests/test_explore_bounds_last_node.py tests/test_explore_saturated.py -o addopts= -> 26 passed t=9 blobs=tests/test_explore_bounds_last_node.py:78be925,tests/test_explore_saturated.py:4157bf0
Tests[x5-typing-column]: tests/test_ui_crawl_approval.py::test_crawl_typing_under_read_only_types_nothing, ::test_the_ui_route_sets_synthetic_typing_from_crawl_typing; tests/test_explore_consent.py::test_a_production_approval_allows_typing_when_the_project_declares_it, ::test_typing_is_refused_against_a_production_approval, ::test_the_deny_list_and_never_click_still_hold_with_the_flag_on - the production clause is the only change to the table; the deny-list column is pinned unchanged — they pin that typing follows the project declaration only and the deny-list column is unchanged.
Pre-check[x5-typing-column]: f80a0f1e uv run pytest tests/test_ui_crawl_approval.py tests/test_explore_consent.py -o addopts= -> 23 passed t=9 blobs=tests/test_ui_crawl_approval.py:50f4ce3,tests/test_explore_consent.py:e5bed99
Tests[x10b-conditions]: tests/test_explore_consent.py (condition 3: production refused without the declaration, allowed with it, dev unchanged); tests/test_explore_ai_values.py::test_no_provider_types_the_rule_values_byte_for_byte, ::test_one_provider_call_per_form_and_its_values_are_typed (condition 2: rule table with no provider, the X19 call with one) — they pin condition 3 (production refused without the declaration) and condition 2 (rule table with no provider, the X19 call with one).
Pre-check[x10b-conditions]: f80a0f1e uv run pytest tests/test_explore_consent.py tests/test_explore_ai_values.py -o addopts= -> 25 passed t=28 blobs=tests/test_explore_consent.py:e5bed99,tests/test_explore_ai_values.py:180141a
Tests[x12-second-carveout]: tests/test_explore_ai_values.py::test_the_bounds_a_crawl_with_a_provider_still_respects, ::test_typing_off_never_calls_the_provider; tests/test_crawl_guidance_seam.py (guidance off: the crawl byte-identical to the baseline, refreshed only for the two new bound defaults) — they pin that a provider never changes the node set or bounds, and that typing off never calls it.
Pre-check[x12-second-carveout]: f80a0f1e uv run pytest tests/test_explore_ai_values.py tests/test_crawl_guidance_seam.py -o addopts= -> 34 passed t=95 blobs=tests/test_explore_ai_values.py:180141a,tests/test_crawl_guidance_seam.py:c014c4e
Tests[x18e-saturated-not-a-bound]: tests/test_explore_saturated.py::test_a_saturated_crawl_is_completed_and_no_surface_calls_it_a_bound, ::test_the_untried_controls_of_a_saturated_crawl_are_not_labelled_a_bound, ::test_terminal_status_reads_saturated_like_a_drained_frontier, ::test_a_saturated_crawl_on_a_login_wall_is_still_a_login_wall; tests/test_crawl_status_surfaces.py (the X18 surfaces unchanged) — they pin that a saturated crawl reads COMPLETED and no surface calls it a bound.
Pre-check[x18e-saturated-not-a-bound]: f80a0f1e uv run pytest tests/test_explore_saturated.py tests/test_crawl_status_surfaces.py -o addopts= -> 29 passed t=10 blobs=tests/test_explore_saturated.py:4157bf0,tests/test_crawl_status_surfaces.py:012139b
Tests[x19a-optin]: tests/test_explore_ai_values.py::test_no_provider_types_the_rule_values_byte_for_byte, ::test_typing_off_never_calls_the_provider; tests/test_crawl_entry_values.py::test_the_cli_hands_run_crawl_the_projects_agent_provider_and_the_policy, ::test_the_ui_route_hands_run_crawl_the_projects_agent_provider_and_the_policy, ::test_with_no_usable_provider_the_cli_crawl_still_starts, ::test_with_no_usable_provider_the_ui_crawl_still_starts, ::test_values_provider_is_the_one_helper_both_entry_points_use — they pin that no provider means byte-identical rule values, typing off never calls it, and both entry points hand run_crawl the project's provider.
Pre-check[x19a-optin]: f80a0f1e uv run pytest tests/test_explore_ai_values.py tests/test_crawl_entry_values.py -o addopts= -> 22 passed t=28 blobs=tests/test_explore_ai_values.py:180141a,tests/test_crawl_entry_values.py:b261370
Tests[x19b-one-call]: tests/test_synthetic_form_values.py::test_one_call_per_form_never_per_field, ::test_prompt_is_a_file_not_an_inline_string, ::test_form_with_no_typeable_field_makes_no_call; tests/test_explore_ai_values.py::test_one_provider_call_per_form_and_its_values_are_typed — they pin one provider call per form, never per field, from a prompt file.
Pre-check[x19b-one-call]: f80a0f1e uv run pytest tests/test_synthetic_form_values.py tests/test_explore_ai_values.py -o addopts= -> 36 passed t=28 blobs=tests/test_synthetic_form_values.py:c47c622,tests/test_explore_ai_values.py:180141a
Tests[x19c-payload]: tests/test_synthetic_form_values.py::test_payload_carries_only_the_allowed_attributes; tests/test_explore_ai_values_store.py::test_the_form_field_is_built_from_the_element_and_a_value_named_field_is_not_sent, ::test_enumerate_js_reports_the_new_field_attributes_and_no_current_value, ::test_the_element_model_carries_the_field_attributes_in_memory_only — they pin the narrow payload: only the allowed attributes, no current value, a value-named field is not sent.
Pre-check[x19c-payload]: f80a0f1e uv run pytest tests/test_synthetic_form_values.py tests/test_explore_ai_values_store.py -o addopts= -> 30 passed t=5 blobs=tests/test_synthetic_form_values.py:c47c622,tests/test_explore_ai_values_store.py:0cf63a9
Tests[x19d-redactor-gate]: tests/test_synthetic_form_values.py::test_redactor_gate_runs_before_the_call_and_falls_back, ::test_redactor_assert_clean_sees_the_full_prompt — they pin that the redactor gate runs on the whole prompt before the call and falls back.
Pre-check[x19d-redactor-gate]: f80a0f1e uv run pytest tests/test_synthetic_form_values.py tests/test_explore_ai_values_store.py -o addopts= -> 30 passed t=5 blobs=tests/test_synthetic_form_values.py:c47c622,tests/test_explore_ai_values_store.py:0cf63a9
Tests[x19e-fallback]: tests/test_synthetic_form_values.py::test_invalid_reply_gives_rule_values_for_the_whole_form, ::test_provider_error_gives_rule_values_and_never_raises; tests/test_explore_ai_values.py::test_a_provider_error_still_types_the_rule_values_and_never_stops_the_crawl — they pin that an invalid reply or a provider error types the rule values and never stops the crawl.
Pre-check[x19e-fallback]: f80a0f1e uv run pytest tests/test_synthetic_form_values.py tests/test_explore_ai_values.py -o addopts= -> 36 passed t=28 blobs=tests/test_synthetic_form_values.py:c47c622,tests/test_explore_ai_values.py:180141a
Tests[x19f-model-free]: tests/test_explore_ai_values.py::test_the_bounds_a_crawl_with_a_provider_still_respects (valid, garbage and raising providers: same node set, refused set, bounds and stop reason); tests/test_synthetic_form_values.py::test_schema_forbids_extras — they pin that no reply field reaches a stop or a branch (same nodes, refused set, bounds and stop reason for valid, garbage and raising providers).
Pre-check[x19f-model-free]: f80a0f1e uv run pytest tests/test_synthetic_form_values.py tests/test_explore_ai_values.py -o addopts= -> 36 passed t=28 blobs=tests/test_synthetic_form_values.py:c47c622,tests/test_explore_ai_values.py:180141a
Tests[x20a-email]: tests/test_synthetic_form_guards.py::test_email_reply_is_rewritten_onto_the_fake_domain_keeping_the_local_part, ::test_non_address_in_an_email_field_becomes_an_address_on_the_fake_domain, ::test_every_address_inside_free_text_is_rewritten, ::test_rule_table_values_are_guarded_too, ::test_guards_apply_on_the_fallback_path; tests/test_explore_ai_values.py::test_the_per_edge_record_holds_the_post_guard_value_never_the_raw_reply — they pin that every address is rewritten onto the fake domain, on the model path, the rule path and the fallback.
Pre-check[x20a-email]: f80a0f1e uv run pytest tests/test_synthetic_form_guards.py tests/test_explore_ai_values.py -o addopts= -> 38 passed t=28 blobs=tests/test_synthetic_form_guards.py:0801b05,tests/test_explore_ai_values.py:180141a
Tests[x20b-phone]: tests/test_synthetic_form_guards.py::test_phone_field_gets_zeros_never_the_model_value, ::test_phone_field_keeps_its_own_existing_value, ::test_phone_rule_table_value_is_not_dialable, ::test_phone_existing_value_is_not_sent_to_the_model; tests/test_explore_ai_values.py::test_a_phone_field_keeps_its_own_value_and_that_value_never_leaves_memory, ::test_a_phone_field_with_no_value_is_typed_zeros — they pin that a phone field is zeros or its own value and that value is never sent.
Pre-check[x20b-phone]: f80a0f1e uv run pytest tests/test_synthetic_form_guards.py tests/test_explore_ai_values.py -o addopts= -> 38 passed t=28 blobs=tests/test_synthetic_form_guards.py:0801b05,tests/test_explore_ai_values.py:180141a
Tests[x20c-length]: tests/test_synthetic_form_guards.py::test_value_is_capped_to_maxlength, ::test_capped_email_still_ends_on_the_fake_domain, ::test_email_field_is_skipped_when_the_cap_leaves_no_room, ::test_maxlength_zero_skips_the_field; tests/test_explore_ai_values.py::test_a_none_field_is_not_typed_and_records_no_edge — they pin the maxlength cap and the skip when the cap leaves no room.
Pre-check[x20c-length]: f80a0f1e uv run pytest tests/test_synthetic_form_guards.py tests/test_explore_ai_values.py -o addopts= -> 38 passed t=28 blobs=tests/test_synthetic_form_guards.py:0801b05,tests/test_explore_ai_values.py:180141a
Tests[x20d-cache]: tests/test_explore_ai_values.py::test_a_repeated_form_makes_no_second_call_and_the_cache_is_plain_json_on_disk, ::test_a_cache_file_from_an_earlier_run_of_the_crawl_makes_the_next_visit_call_free, ::test_a_damaged_cache_file_is_ignored_not_fatal; tests/test_explore_ai_values_store.py::test_form_values_round_trip_and_a_missing_or_broken_file_is_empty, ::test_a_failed_cache_save_is_an_issue_not_a_stop — they pin that a repeated form makes no second call and the cache is plain JSON on disk, with a damaged file ignored.
Pre-check[x20d-cache]: f80a0f1e uv run pytest tests/test_explore_ai_values.py tests/test_explore_ai_values_store.py -o addopts= -> 20 passed t=29 blobs=tests/test_explore_ai_values.py:180141a,tests/test_explore_ai_values_store.py:0cf63a9
Tests[x20e-per-edge-record]: tests/test_explore_ai_values.py::test_the_per_edge_record_holds_the_post_guard_value_never_the_raw_reply — they pin that the per-edge record holds the post-guard value, never the raw reply.
Pre-check[x20e-per-edge-record]: f80a0f1e uv run pytest tests/test_explore_ai_values.py tests/test_explore_ai_values_store.py -o addopts= -> 20 passed t=29 blobs=tests/test_explore_ai_values.py:180141a,tests/test_explore_ai_values_store.py:0cf63a9
Tests[x20f-unchanged]: tests/test_synthetic_form_guards.py::test_password_field_is_never_typed; tests/test_explore_typing_guards.py (password, upload, secret locator, unchanged) — they pin that password and upload fields stay refused.
Pre-check[x20f-unchanged]: f80a0f1e uv run pytest tests/test_synthetic_form_guards.py tests/test_explore_typing_guards.py -o addopts= -> 49 passed t=25 blobs=tests/test_synthetic_form_guards.py:0801b05,tests/test_explore_typing_guards.py:be23104
Tests[x21a-declaration]: tests/test_explore_consent.py::test_crawl_typing_defaults_false_and_a_file_without_it_loads — they pin that crawl_typing defaults false and an old project file loads.
Pre-check[x21a-declaration]: f80a0f1e uv run pytest tests/test_explore_consent.py -o addopts= -> 12 passed t=3 blobs=tests/test_explore_consent.py:e5bed99
Tests[x21b-consent-rule]: tests/test_explore_consent.py::test_typing_is_refused_against_a_production_approval, ::test_a_production_approval_allows_typing_when_the_project_declares_it, ::test_flag_on_with_typing_off_is_allowed_and_types_nothing, ::test_typing_runs_against_a_dev_approval — they pin the production-refusal rule: refused without the declaration, allowed with it, dev unchanged.
Pre-check[x21b-consent-rule]: f80a0f1e uv run pytest tests/test_explore_consent.py -o addopts= -> 12 passed t=3 blobs=tests/test_explore_consent.py:e5bed99
Tests[x21c-entry-points]: tests/test_crawl_real_cli.py::test_the_cli_sets_synthetic_typing_from_crawl_typing; tests/test_ui_crawl_approval.py::test_the_ui_route_sets_synthetic_typing_from_crawl_typing, ::test_crawl_typing_under_read_only_types_nothing. the scratch launcher the contract names is not in this tree (disagreement 7) — they pin that the CLI and the UI route take typing from the declaration only.
Pre-check[x21c-entry-points]: f80a0f1e uv run pytest tests/test_crawl_real_cli.py tests/test_ui_crawl_approval.py -o addopts= -> 20 passed t=9 blobs=tests/test_crawl_real_cli.py:30ac5a4,tests/test_ui_crawl_approval.py:50f4ce3
Tests[x21d-nothing-else-widens]: tests/test_explore_consent.py::test_the_deny_list_and_never_click_still_hold_with_the_flag_on[4 labels], ::test_the_flag_never_makes_an_unsigned_approval_acceptable, ::test_the_flag_never_flips_the_production_target_check; tests/test_explore_typing_guards.py::test_the_host_recheck_after_a_typed_fill_holds_with_crawl_typing_on — they pin that the deny-list, never-click, signed approval, target check and X7 re-check hold with the flag on.
Pre-check[x21d-nothing-else-widens]: f80a0f1e uv run pytest tests/test_explore_consent.py tests/test_explore_typing_guards.py -o addopts= -> 36 passed t=26 blobs=tests/test_explore_consent.py:e5bed99,tests/test_explore_typing_guards.py:be23104
Tests[x21e-bounded]: tests/test_explore_typing_guards.py (per-node cap and max_actions bind typing); tests/test_explore_ai_values.py::test_the_bounds_a_crawl_with_a_provider_still_respects — they pin that the per-node cap and max_actions still bind typing.
Pre-check[x21e-bounded]: f80a0f1e uv run pytest tests/test_explore_typing_guards.py tests/test_explore_ai_values.py -o addopts= -> 37 passed t=50 blobs=tests/test_explore_typing_guards.py:be23104,tests/test_explore_ai_values.py:180141a
Tests[x22a-bound-field]: tests/test_explore_saturated.py::test_an_old_crawl_json_and_an_old_frontier_file_still_load; tests/test_crawl_entry_values.py::test_both_new_flags_reach_the_crawl_bounds, ::test_the_two_flags_default_to_off — they pin the new field's default, the CLI flag that feeds it and the old-file load.
Pre-check[x22a-bound-field]: f80a0f1e uv run pytest tests/test_explore_saturated.py tests/test_crawl_entry_values.py -o addopts= -> 25 passed t=9 blobs=tests/test_explore_saturated.py:4157bf0,tests/test_crawl_entry_values.py:b261370
Tests[x22b-counter]: tests/test_explore_saturated.py::test_the_counter_counts_actions_and_a_new_screen_resets_it, ::test_the_seed_screen_counts_as_new — they pin that the counter counts actions and a new screen resets it, the seed counting as new.
Pre-check[x22b-counter]: f80a0f1e uv run pytest tests/test_explore_saturated.py tests/test_crawl_coverage_finish.py -o addopts= -> 19 passed t=13 blobs=tests/test_explore_saturated.py:4157bf0,tests/test_crawl_coverage_finish.py:1869bf0
Tests[x22c-fires]: tests/test_explore_saturated.py::test_n_actions_with_nothing_new_stop_the_crawl_saturated, ::test_a_new_screen_resets_the_counter_and_the_crawl_ends_later — they pin that N actions with nothing new stop the crawl `saturated` and a new screen delays it.
Pre-check[x22c-fires]: f80a0f1e uv run pytest tests/test_explore_saturated.py tests/test_crawl_coverage_finish.py -o addopts= -> 19 passed t=13 blobs=tests/test_explore_saturated.py:4157bf0,tests/test_crawl_coverage_finish.py:1869bf0
Tests[x22d-zero-never-fires]: tests/test_explore_saturated.py::test_zero_never_fires_even_after_two_thousand_actions_with_nothing_new, ::test_with_the_bound_off_the_same_site_ends_by_draining_its_frontier — they pin that 0 is off even after 2000 no-new actions.
Pre-check[x22d-zero-never-fires]: f80a0f1e uv run pytest tests/test_explore_saturated.py tests/test_crawl_coverage_finish.py -o addopts= -> 19 passed t=13 blobs=tests/test_explore_saturated.py:4157bf0,tests/test_crawl_coverage_finish.py:1869bf0
Tests[x22e-completed]: tests/test_explore_saturated.py::test_a_saturated_crawl_is_completed_and_no_surface_calls_it_a_bound, ::test_the_summary_still_names_what_was_left_unreached, ::test_the_untried_controls_of_a_saturated_crawl_are_not_labelled_a_bound, ::test_the_stop_code_table_knows_saturated, ::test_terminal_status_reads_saturated_like_a_drained_frontier, ::test_a_saturated_crawl_on_a_login_wall_is_still_a_login_wall — they pin that saturated is COMPLETED, still names what was left unreached, and is not called a bound.
Pre-check[x22e-completed]: f80a0f1e uv run pytest tests/test_explore_saturated.py tests/test_crawl_status_surfaces.py -o addopts= -> 29 passed t=10 blobs=tests/test_explore_saturated.py:4157bf0,tests/test_crawl_status_surfaces.py:012139b
Tests[x22f-bound-beats-saturation]: tests/test_explore_saturated.py::test_a_bound_at_the_same_check_is_the_named_stop, ::test_stop_reason_names_the_bound_before_saturation — they pin that a bound at the same check is the named stop.
Pre-check[x22f-bound-beats-saturation]: f80a0f1e uv run pytest tests/test_explore_saturated.py tests/test_crawl_coverage_finish.py -o addopts= -> 19 passed t=13 blobs=tests/test_explore_saturated.py:4157bf0,tests/test_crawl_coverage_finish.py:1869bf0
Tests[x22g-model-free]: tests/test_explore_saturated.py::test_stop_reason_names_the_bound_before_saturation (no provider is built; the rule reads the bounds and the frontier only, in `stop_reason`) — they pin that the rule has no provider input.
Pre-check[x22g-model-free]: f80a0f1e uv run pytest tests/test_explore_saturated.py tests/test_crawl_coverage_finish.py -o addopts= -> 19 passed t=13 blobs=tests/test_explore_saturated.py:4157bf0,tests/test_crawl_coverage_finish.py:1869bf0
Tests[x24-dead-browser-review-fixes]: tests/test_explore_node_recovery.py (a crashed renderer, "Page crashed" and "Target crashed", ends the crawl `aborted` at once; no dead probe on a persistent context's browser); the unit-4 criteria themselves PASSed under the earlier manifest — they pin that a crashed renderer ends the crawl aborted at once with no dead probe.
Pre-check[x24-dead-browser-review-fixes]: f80a0f1e uv run pytest tests/test_explore_node_recovery.py tests/test_explore_blocked.py -o addopts= -> 51 passed t=47 blobs=tests/test_explore_node_recovery.py:26992ec,tests/test_explore_blocked.py:cdb03ff
Tests[x25-low-memory-review-fixes]: tests/test_crawl_coverage_finish.py::test_a_crawl_that_drained_its_frontier_is_never_labelled_low_memory_after_a_late_dip, ::test_the_finish_path_does_not_call_the_memory_reader_at_all, ::test_a_crawl_that_stopped_for_low_memory_keeps_naming_it; tests/test_explore_low_memory_status.py (`terminal_status` returns STOPPED_BOUND for low_memory; a bound on a login wall is named); the host-memory reader tests (Windows int>0, Linux /proc) run under Affected-run — they pin that finish never re-reads the host and a latched low_memory stays named.
Pre-check[x25-low-memory-review-fixes]: f80a0f1e uv run pytest tests/test_crawl_coverage_finish.py tests/test_explore_low_memory_status.py -o addopts= -> 18 passed t=8 blobs=tests/test_crawl_coverage_finish.py:1869bf0,tests/test_explore_low_memory_status.py:a75c73e
Falsification[x4-bounds-amended]: (engine) in a copy, `>=` became `>` in `stop_reason`: 4 failed of 16, restored 16 passed; (entry) in a copy `stop_after_no_new=stop_after_no_new` removed from the CLI's CrawlBounds: 1 failed of 9, `min_free_memory_mb=min_free_memory_mb` removed: 1 failed of 9, restored 9 passed.
Falsification[x5-typing-column]: (mine) `explore_consent.crawl_policy` hard-coded `synthetic_typing=True`: 2 failed of 20 (CLI and UI policy tests), restored 20 passed.
Falsification[x10b-conditions]: (mine) consent rule `and not project.crawl_typing` replaced by `and True`: 1 failed of 12, restored 12 passed; (engine) see x19b and x20d.
Falsification[x12-second-carveout]: (mine) `_form_plan` called before the typing gate, so a typing-off crawl consults the provider: 1 failed of 13 (`test_typing_off_never_calls_the_provider`), restored 13 passed. Found in the pre-check, not a mutant: `tests/test_crawl_guidance_seam.py::test_only_the_guidance_module_touches_the_provider_seam` failed (1 failed, 33 passed) because the engine's X19(a) field `ExploreRuntime.values_provider: Provider | None` put the word `Provider` in `explore_runtime.py`; the test was amended in place (f80a0f1e) to admit exactly that import and field line and nothing else there, then 21 passed.
Falsification[x18e-saturated-not-a-bound]: (engine) `completed = completed or ...saturated` made `pass`: 3 failed of 16, restored 16 passed.
Falsification[x19a-optin]: (mine, entry) in a copy: the CLI's `values_provider=` dropped: 1 failed of 9; the UI's dropped: 1 failed; the unavailable-provider check removed from `values_provider`: 2 failed; the `ProviderError` catch removed: 2 failed; role `agent` swapped for `judge`: 3 failed; restored 9 passed each time. (mine) typing-off provider call: see x12.
Falsification[x19b-one-call]: (values) a second `provider.act` per form: 14 failed of 48, restored 48 passed; (engine) the plan recomputed per element with the cache off: 5 failed of 13, restored 13 passed.
Falsification[x19c-payload]: (values) the payload adding `existing`: 1 failed of 48, restored; (engine) `name_is_value` ignored: 1 failed of 7, restored 7 passed.
Falsification[x19d-redactor-gate]: (values) `assert_clean` removed: 2 failed of 48, restored 48 passed.
Falsification[x19e-fallback]: (values) the provider exception no longer caught: 4 failed of 48, restored 48 passed.
Falsification[x19f-model-free]: none run for this criterion: it is a negative property of code no mutant can isolate (no reply field reaches a stop or a branch); the schema's `extra="forbid"` is pinned by `test_schema_forbids_extras`.
Falsification[x20a-email]: (values) the email rewrite removed: 1 failed of 48, restored 48 passed.
Falsification[x20b-phone]: (values) the phone guard removed: 7 failed of 48; (engine) `field_value` read returns "": 1 failed of 13; both restored green.
Falsification[x20c-length]: (values) the cap removed: 5 failed of 48; (engine) the None skip removed: 1 failed of 13; restored green.
Falsification[x20d-cache]: (engine) `cache=None`: 2 failed of 13; the save skipped: 2 failed of 13; both restored 13 passed.
Falsification[x20e-per-edge-record]: (engine) the record writes `RAW`: 1 failed of 13, restored 13 passed.
Falsification[x20f-unchanged]: none run: the password and upload refusals are code this feature did not change; their tests are the existing ones.
Falsification[x21a-declaration]: (mine) the default flipped to `True`: 2 failed of 12, restored 12 passed.
Falsification[x21b-consent-rule]: (mine) `and not project.crawl_typing` replaced by `and True`: 1 failed of 12, restored 12 passed.
Falsification[x21c-entry-points]: (mine) `crawl_policy` hard-coded `synthetic_typing=True`: 2 failed of 20, restored 20 passed.
Falsification[x21d-nothing-else-widens]: none run: these pin code this feature did not change (deny-list, signed-approval check, X7 re-check).
Falsification[x21e-bounded]: none run: the budget code is the existing pre-pass (AT-533); the engine moved the counting into `CrawlFrontier.spend_action`, which the saturated tests (x22b) falsify.
Falsification[x22a-bound-field]: (mine) the CLI's `stop_after_no_new=` dropped from CrawlBounds: 1 failed of 9, restored 9 passed.
Falsification[x22b-counter]: (engine) `>=` became `>` in `stop_reason`: 4 failed of 16, restored 16 passed.
Falsification[x22c-fires]: (engine) `>=` became `>`: 4 failed of 16, restored 16 passed.
Falsification[x22d-zero-never-fires]: (mine) the `n > 0 and` guard removed from the saturated rule: 2 failed of 16, restored 16 passed.
Falsification[x22e-completed]: (engine) `completed = completed or ...saturated` made `pass`: 3 failed of 16, restored 16 passed.
Falsification[x22f-bound-beats-saturation]: (mine) the saturated rule moved ahead of the bounds in `stop_reason`: 2 failed of 16, restored 16 passed.
Falsification[x22g-model-free]: none run: structural (the rule has no provider input to remove).
Falsification[x24-dead-browser-review-fixes]: (engine) `_crashed_error(exc) or` removed in `_recover`: 3 failed of 10, restored 10 passed.
Falsification[x25-low-memory-review-fixes]: (engine) `finish_bound(rt)` replaced by `explore.stop_reason(rt)`: 3 failed of 3; `"low_memory"` removed from `bounded`: 2 failed of 15; both restored green.
Affected-run: f80a0f1e 31 two-file runs over the 62 affected test files (every file matching tests/test_explore*, test_crawl*, test_synthetic*, test_host_memory, test_run_bounds_stop, test_store_crawl*, test_ui_crawl*, test_approve_cli*, test_cli_orchestrate*, test_cli_advice_resolves), each `uv run pytest <a> <b> -o addopts=` -> all 31 exit 0, 823 passed, 0 failed (per-run results in the builder's scratch affected.json); never the full suite.
Lint: f80a0f1e `uv run ruff check src tests scripts` -> All checks passed!; `uv run autotester doctor` -> 2 violations, both docs/SNAPSHOT.md stale-generated and stale-committed (pre-existing, not regenerated here so it does not collide with the main checkout's uncommitted SNAPSHOT.md; left to the maker's close-out); no line-cap, function-length, docstring, duplicate or MAP finding
Lint-manifest: `node C:/Users/Lenovo/.claude/skills/maker/tools/tick.mjs --lint-manifest qa/manifests/crawl-ai-values.md` -> no output, exit 0 (run on this file at the manifest commit).

Metrics: start=2026-11-13T21:44:00Z end=2026-11-13T22:36:53Z wall_min=52 agent_min=unavailable blocked_min=0 suite_runs=0 repeat_runs=0 mutations=33 cycle=0 resumes=0 tokens=unavailable policy=proportional-verification/2026-10-19.17 check_s=unavailable mutants=33 defects_unit=0 defects_6c=0 tests=270 tests_min=8

## Capability coverage (each new claim -> its isolating falsification)

| Criterion | the check that covers it | the falsifying edit | observed (runner output, same node id) |
|---|---|---|---|
| x21b-consent-rule | production typing is refused unless the project declares it | `tests/test_explore_consent.py::test_a_production_approval_allows_typing_when_the_project_declares_it` | `explore_consent.py:require_consent` `and not project.crawl_typing` becomes `and True` | before `12 passed`; after `1 failed, 11 passed`; restored `12 passed` |
| x21a-declaration | `crawl_typing` defaults to false | `tests/test_explore_consent.py::test_crawl_typing_defaults_false_and_a_file_without_it_loads` | `schema/project.py` default `False` becomes `True` | before `12 passed`; after `2 failed, 10 passed`; restored `12 passed` |
| x21c-entry-points | both entry points take typing from the declaration only | `tests/test_crawl_real_cli.py::test_the_cli_sets_synthetic_typing_from_crawl_typing` | `explore_consent.crawl_policy` hard-codes `synthetic_typing=True` | before `20 passed`; after `2 failed, 18 passed`; restored `20 passed` |
| x22b-counter | the counter fires at exactly N | `tests/test_explore_saturated.py::test_n_actions_with_nothing_new_stop_the_crawl_saturated` | `explore_runtime.py:stop_reason` `>=` becomes `>` | before `16 passed`; after `4 failed`; restored `16 passed` |
| x22d-zero-never-fires | 0 is off after 2000 no-new actions | `tests/test_explore_saturated.py::test_zero_never_fires_even_after_two_thousand_actions_with_nothing_new` | the `n > 0 and` guard removed | before `16 passed`; after `2 failed, 14 passed`; restored `16 passed` |
| x22e-completed | a saturated crawl reads COMPLETED, never a bound | `tests/test_explore_saturated.py::test_a_saturated_crawl_is_completed_and_no_surface_calls_it_a_bound` | `explore_status.py` `completed = completed or ...saturated` made `pass` | before `16 passed`; after `3 failed`; restored `16 passed` |
| x22f-bound-beats-saturation | a bound at the same check is the named stop | `tests/test_explore_saturated.py::test_a_bound_at_the_same_check_is_the_named_stop` | the saturated rule moved ahead of the bounds | before `16 passed`; after `2 failed, 14 passed`; restored `16 passed` |
| x19a-optin | typing off never calls the provider | `tests/test_explore_ai_values.py::test_typing_off_never_calls_the_provider` | `explore_typing.py:type_form` calls `_form_plan` before the typing gate | before `13 passed`; after `1 failed, 12 passed`; restored `13 passed` |
| x19a-optin | the entry points hand `run_crawl` the provider | `tests/test_crawl_entry_values.py::test_the_cli_hands_run_crawl_the_projects_agent_provider_and_the_policy` | `values_provider=` dropped from the CLI call | before `9 passed`; after `1 failed, 8 passed`; restored `9 passed` |
| x19b-one-call | one provider call per form | `tests/test_explore_ai_values.py::test_one_provider_call_per_form_and_its_values_are_typed` | the plan recomputed per element, cache off | before `13 passed`; after `5 failed`; restored `13 passed` |
| x20d-cache | a repeated form makes no second call; the cache is on disk | `tests/test_explore_ai_values.py::test_a_repeated_form_makes_no_second_call_and_the_cache_is_plain_json_on_disk` | `cache=None` / the save skipped | before `13 passed`; after `2 failed` (each); restored `13 passed` |
| x20e-per-edge-record | the record holds the post-guard value | `tests/test_explore_ai_values.py::test_the_per_edge_record_holds_the_post_guard_value_never_the_raw_reply` | `explore_replay.record(..., 'RAW')` | before `13 passed`; after `1 failed`; restored `13 passed` |
| x20b-phone | a phone field keeps its own value, never sent | `tests/test_explore_ai_values.py::test_a_phone_field_keeps_its_own_value_and_that_value_never_leaves_memory` | `field_value` read returns `""` | before `13 passed`; after `1 failed`; restored `13 passed` |
| x24-dead-browser-review-fixes | a crashed renderer ends the crawl aborted at once | `tests/test_explore_node_recovery.py` (crash cases) | `_crashed_error(exc) or` removed in `_recover` | before `10 passed`; after `3 failed`; restored `10 passed` |
| x25-low-memory-review-fixes | finish never re-reads the host | `tests/test_crawl_coverage_finish.py::test_the_finish_path_does_not_call_the_memory_reader_at_all` | `finish_bound(rt)` replaced by `explore.stop_reason(rt)` | before `3 passed`; after `3 failed`; restored `3 passed` |

## Live browser evidence
None (stub-proven: every criterion is judged with a stubbed session and a fake provider, no key, no network). The live proof is the measured Pathlynks crawl the maker runs after merge, under D-134 and the standing approval; nothing here ran a browser or touched a site.

## How to verify (commands + expected; run from the worktree root, two test files per call, never the full suite)
- `uv run pytest tests/test_explore_consent.py -o addopts=` -> 12 passed (X21 a, b).
- `uv run pytest tests/test_crawl_real_cli.py tests/test_ui_crawl_approval.py -o addopts=` -> all passed (X21 c, the CLI and the UI policy).
- `uv run pytest tests/test_explore_saturated.py tests/test_crawl_coverage_finish.py -o addopts=` -> all passed (X22, X25 finish).
- `uv run pytest tests/test_explore_ai_values.py tests/test_explore_ai_values_store.py -o addopts=` -> all passed (X19, X20 crawl side).
- `uv run pytest tests/test_synthetic_form_values.py tests/test_synthetic_form_guards.py -o addopts=` -> 48 passed (X19, X20 value side).
- `uv run pytest tests/test_crawl_entry_values.py tests/test_crawl_guidance_seam.py -o addopts=` -> all passed (X19(a), X22(a), X25(a) entry points; X12 baseline).
- `uv run pytest tests/test_explore_node_recovery.py tests/test_explore_low_memory_status.py -o addopts=` -> all passed (X24, X25).
- `uv run ruff check src tests scripts` -> All checks passed!
- `uv run autotester doctor` -> only the SNAPSHOT.md drift (stale-generated, stale-committed) and advisories.
- `node C:/Users/Lenovo/.claude/skills/maker/tools/tick.mjs --lint-manifest qa/manifests/crawl-ai-values.md` -> no output, exit 0.
