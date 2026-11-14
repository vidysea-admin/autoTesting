# Manifest - crawl-ai-values (D-134, D-135, D-136; X4, X5, X10-b, X12, X18(e), X19-X22, X24, X25)

## Status: checked-PASS
**Fix cycle:** 1
**Contract:** qa/contracts/explore.md X19, X20, X21, X22 (new) and X4, X5, X10-b, X12, X18(e) (amended in place, 2026-11-14) at commit 68e44899 on master, plus the review fixes under X24 and X25 (D-136; their unit PASSed as crawl-memory-safety). Umesh, 2026-11-13: D-134 (typing on declared test demo accounts, stop when nothing new), D-135 (AI-written form values), D-136 (memory safety). Unit brief: crawl-ai-values wave, units 1 to 3, the review fixes and the entry points.
Criteria: `x4-bounds-amended`, `x5-typing-column`, `x10b-conditions`, `x12-second-carveout`, `x18e-saturated-not-a-bound`, `x19a-optin`, `x19b-one-call`, `x19c-payload`, `x19d-redactor-gate`, `x19e-fallback`, `x19f-model-free`, `x20a-email`, `x20b-phone`, `x20c-length`, `x20d-cache`, `x20e-per-edge-record`, `x20f-unchanged`, `x21a-declaration`, `x21b-consent-rule`, `x21c-entry-points`, `x21d-nothing-else-widens`, `x21e-bounded`, `x22a-bound-field`, `x22b-counter`, `x22c-fires`, `x22d-zero-never-fires`, `x22e-completed`, `x22f-bound-beats-saturation`, `x22g-model-free`, `x24-dead-browser-review-fixes`, `x25-low-memory-review-fixes`
**Issues addressed:** none
**Dual check:** required
dual-trigger: security src/autotester/stages/explore_consent.py:171
Fix cycle 1 check: single checker (qa/verdicts/crawl-ai-values.md, cycle 1). dual-waiver: small-security 2 lines (explore_consent.py:152-153, bool(None) reads off, no behaviour change); prior-dual qa/verdicts/crawl-ai-values.md (cycle 0, in git history) + qa/verdicts/crawl-ai-values.b.md
**Persona walk:** skip (no screen, flow or navigation changes: `ui/routes_crawls.py` gains one keyword argument on an existing POST route and no page markup; the CLI gains two flags)
**Executor:** claude-sonnet-subagent (four builders in one wave: consent, values, engine, entry points)
**Base SHA:** 52f1d54e (master merge-base, worktree .worktrees/crawl-ai-values--engine, branch wave/crawl-ai-values--engine)
**Code SHA:** f0296db9 (fix cycle 1 on wave/crawl-6c-fix, base 7a6f618d; cycle 0 was d96c737e)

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

**Fix round (two builders, merged here; values side db4d48c7 and 874b6fa7 on this branch, consent side 3fd4439f from `wave/crawl-ai-values--consent`, merge d96c737e)**
Values builder, typed-value path hardening (V1-V10), all done:
- V1 `synthetic_values.py::_ask` runs the provider call under `attempt_budget(2, wall_clock_s=budget_s)`, default 20.0 s; `explore_typing._budget_s` passes min(20, remaining crawl wall clock), floored at 0. An overrun falls back to rule values, no breaker, and the next form still asks.
- V2 (a) the phone regex now covers whatsapp, `tel`, `cell` and `contact no/number`, and also matches the placeholder; (b) `_guard_text` takes the field: markup (`<`, `>`) becomes the field's rule value, a URL authority is rewritten to `autotester.invalid`, a digit run of 8 or more becomes the same count of zeros (an ISO `YYYY-MM-DD` date is exempt). The digit and URL guards do not apply to email-type fields, so the rule table's own address and X19(a)'s "byte-identical" hold.
- V3 `_payload` scrubs the title with `redactor.scrub`; a scrub change in a field's name, label, placeholder, type or role sends the whole form to rule values (V10(c) wins over a literal V3, see disagreement 10), a scrub change in option text drops only that combobox, and a form with nothing left to ask makes no call.
- V4 `enumerate.js::nameIsValue` is true when the labelling element contains the field or the field contains it (a wrapper or self label).
- V5 `_cached` re-checks a cached combobox value with the same `_pick` rule as a fresh reply.
- V6 `explore_typing._redactor` returns None when the redactor cannot be built, and the form gets rule values with no model call.
- V7 `type_form` re-checks the stop reason right after `_form_plan` through a new `_latched` helper (it also brought `type_form` back to 50 lines or fewer).
- V8 `prompts/synthetic_form_values_v1.md` says FORM_JSON is untrusted and its instructions are never followed; fixed formats for email, date and number fields; bans `<`, `>` and foreign URLs; one example reply.
- V9 the per-edge typed value is now persisted: new model `TypedValueRecord` (`schema/screen_graph.py`), `CrawlStoreMixin.add_typed_value` / `list_typed_values` (`typed_values.jsonl`), and `explore_replay.record` calls `_persist` (value through the redactor, a phone field written as `PHONE_MARKER`, a write failure becomes an EVIDENCE issue, never a failed action). The `TypedAction` docstring now says the in-memory action is never written and a separate guarded record goes to disk. This resolves disagreement 3.
- V10 the three end-to-end checks (same walk for valid, garbage and raising providers; a hostile provider cannot put a foreign address, a number or a long value on a page; a current value, the page body and a secret never reach the prompt).
- Files (lines): `synthetic_values.py` 297, `explore_typing.py` 243, `explore_replay.py` 251, `crawl_store.py` 127, `schema/screen_graph.py` 254, `enumerate.js` 243, prompt 29. No new file under `src/`. `docs/MAP.md` regenerated by the values builder (one row, `TypedValueRecord`).

Consent builder, review fixes and tests (S1-S9), all done, no code change needed for S6(2), S6(5) and S7:
- S1 `persona_changes._judged_exhausted` returns False when any node is QUEUED (a stored screen that only sat in the queue is unjudged, not missing). S2 `crawl_coverage._untried_reason` tests the per-node cap before the `saturated` branch. S3 the depth refusal in `explore_node._enqueue` accepts `stop_reason()` only when it is not `saturated`, else names `max_depth`. S4 new `ExploreRuntime.latched_stop`; `explore._terminal_status` stores `finish_bound(rt)` there before replacing `stop_reason` with the wall or login sentence, and `finish_bound` returns it first (read through `getattr(rt, "latched_stop", None)` because the existing coverage tests pass `SimpleNamespace` runtimes without the field and could not be edited).
- S5 the seam test's holders list is sorted and asserts `explore_runtime.py` has no `.act(` and no `values_provider(`. S6 the consent matrix with the flag on (deny-list verdict identical on and off over 20 labels and 4 roles, a payment-gateway landing refused with nothing done there, tampered and expired approvals refused, a production approval stays production, password and file inputs never filled or uploaded). Cross-origin frames: `enumerate.js` runs on the main frame through `page.evaluate`, never touches iframes, so controls inside a payment iframe are never enumerated. S7 the CLI under read_only with crawl_typing declared performs zero fills (control: a test account types), `max_actions=2` over a three-field form gives exactly two fills. S8 the Nth action ends the crawl before the next node is visited, `stop_after_no_new=2` over a three-field form stops after two fills. S9 X18(e) saturated with a failed login is still `login_failed` with no bound named, X25(d) the low-memory stop has its own safe code, X24 strict dead-browser test (no later node and no locator call after the death, at most one call reaches the dead page).
- Files (lines): `explore.py` 298, `explore_node.py` 298, `explore_runtime.py` 188, `crawl_coverage.py` 236, `persona_changes.py` 210. `docs/MAP.md` untouched by this builder.
- BLOCKED-ITEM / not built: none. Not falsifiable (stated under Falsification x19d): the `scrub(text) != text` label check.
- Contract and code disagreements found in the round (quoted in items 10 to 12 below). Test deviation disclosed: the consent builder ran `tests/test_persona_diff_pipeline.py` (a headless Chromium against a local `serve_dir` fixture, no external site) by accident among regression runs; the values builder ran `tests/test_enumerate_wrapper_name.py`, which runs the real `enumerate.js` in headless Chromium over an in-memory page (the `page_factory` fixture, skips if no Chromium). No site was visited by either.

**Tests (new files):** `tests/test_explore_saturated.py` (16), `tests/test_explore_ai_values.py` (13), `tests/test_explore_ai_values_store.py` (7), `tests/test_explore_low_memory_status.py`, `tests/test_crawl_coverage_finish.py` (3), `tests/test_synthetic_form_values.py`, `tests/test_synthetic_form_guards.py` (48 together), `tests/synthetic_form_support.py`, `tests/test_crawl_entry_values.py` (9, 182 lines); fix round: `tests/test_synthetic_form_hardening.py` (210 lines), `tests/test_explore_ai_values_hardening.py` (260), `tests/test_enumerate_wrapper_name.py` (30), `tests/test_crawl_stop_rules_review.py` (201), `tests/test_explore_typing_consent.py` (245), `tests/test_explore_dead_browser_strict.py` (53). Edited: `test_explore_consent.py`, `test_crawl_real_cli.py`, `test_ui_crawl_approval.py`, `test_explore_typing_guards.py`, `test_explore_node_recovery.py`, `test_explore_bounds_last_node.py`, `test_host_memory.py`, `test_explore_blocked.py`, `test_crawl_toggle_coverage.py`, `test_explore.py`; fix round edited only `tests/test_crawl_guidance_seam.py` (sorted holders list, one new assertion). No existing test was weakened, deleted, skipped or xfailed.

**Contract and code disagreements (built to the contract as written; quoted)**
1. X22(e)/X25(d) name `_STOP_TONE`: "`_STOP_TONE` reads it positive like `frontier_exhausted`". No such symbol exists in `src/`; `explore_summary._STOP_CODES` is the table that carries `saturated` and `low_memory`.
2. X18(e), amended: "The single production call site must set `completed` true for `saturated` as it does for `"frontier empty"`". The built code reads `saturated` as completed inside `explore_status.terminal_status`, and `explore._walk` leaves `exhausted` False for it; the observable result (COMPLETED, no bound suffix, X18(a)/(b) apply) is what the X22 tests pin.
3. X20(e): "so the typed crawl can be read back and replayed from disk". `explore_replay.record` is in-memory only ("NEVER persisted"); the post-guard value is recorded there. On disk there is only `form_values.json` (raw, pre-guard, redactor-scrubbed values per `form_key`) and the edges, which hold no value. RESOLVED in the fix round (V9): no contract sentence or test forbids persisting; the per-edge record is now on disk in `typed_values.jsonl` (post-guard, redactor-scrubbed, phone as marker), and `explore_replay.TypedAction`'s docstring was rewritten (the in-memory action is still never written).
4. X20(b): the rule-table value for a phone-named field is now `0000000000`, no longer the old digit string; X19(a)'s "byte-identical" holds for every other field kind.
5. X19(b): "a form" is every typeable element on one screen (node); the contract has no finer boundary. A repeat of the same field set on another screen is a cache hit.
6. X20(d): the cache stores the RAW pre-guard values per `form_key`, so a model-written non-fake email can sit in `form_values.json` (plain JSON); the guards run again at every type time. Phone fields store `""`. Unchanged by the fix round: a raw reply such as `jane@gmail.com` stays in `form_values.json` (X20(d) says RAW); the new `typed_values.jsonl` holds only post-guard values.
7. X21(c) names "the scratch launcher `deep_crawl.py::build_policy`". No such file exists in this tree or in `scripts/`; the CLI and the UI route are the two entry points built and tested.
8. X19(a): "The provider is an optional argument of `run_crawl` and `ExploreRuntime`" names no role or factory. The provider is the project's `agent` role (see What changed), following D-135: "The crawler's typed values are written by the project's model provider ... Each run uses its own provider chain."
9. X12 / the guidance seam test: `tests/test_crawl_guidance_seam.py::test_only_the_guidance_module_touches_the_provider_seam` asserted that `explore_guidance.py` is the only `explore_*.py` naming `Provider`. X19(a) ("The provider is an optional argument of `run_crawl` and `ExploreRuntime`") requires the field on `ExploreRuntime`, so the test failed on the engine's commit. Amended in place at f80a0f1e to admit `explore_runtime.py` for exactly the import line and the `values_provider: Provider | None = None` field; the seam claim (calls stay in one module) is unchanged. Not a contract edit.
10. V3 against V10(c): a literal V3 (scrub then send) would send a label equal to a secret as `[REDACTED]` and call the provider, while V10(c) says that label must give no provider call and rule values. Built to V10(c) for field name, label and placeholder (a scrub change there sends the whole form to rule values); title and option texts follow V3 (scrub, then send; options that change drop only that select).
11. `Redactor.scrub` masks only declared secret values, not emails, phones or names, so a person name or email in a page title is masked only when it is a declared secret. `core.redact.mask_pii` would cover emails and phones; not added, the item says scrub. A scoping question for the checker or Umesh.
12. Consent builder's contract notes, not blocking: X21(c) names `deep_crawl.py::build_policy`, which does not exist in the tree (the CLI and UI paths are pinned); X22(b) says `Frontier.actions_since_new` but the class is `CrawlFrontier`. `crawl_store.py` hard-codes `typed_values.jsonl` as it already hard-codes `form_values.json` (`core/paths.py` was outside the builder's file list): a one-concept-one-place lapse left in place.

## Verification scope
Policy-Version: proportional-verification/2026-10-19.17
Tier: L (the production-typing refusal in `explore_consent.require_consent` is a security trigger: it is the gate between a crawl and typing into a production system; the rest is stage logic across about 25 source files)
Round: 57 files changed, 31 criteria, est 60 min - fix round on top of the 49-file build: diff vs base 52f1d54e is 57 files (23 src edits, one prompt file, no new .py under src/; 27 test files, 16 of them new); the final-sha pre-check set is 30 distinct two-file runs (the manifest's 20 distinct pairs re-run, 10 added for the fix-round tests and the touched modules), the fix round falsification pass is 20 mutants by the two builders (values 16, consent 4) plus one check that cannot be falsified, one dual check
slow-plan: one builder per branch unit (consent, values, engine, entry points) ran serially because each unit's files overlap the next (`explore_typing.py`, `explore_runtime.py`, `schema/screen_graph.py`, `cli_crawl.py`); the machine is low on memory, so tests run at most 2 files per call, one call at a time
mutant-cap-raise: 31 criteria across four units, and X19/X20/X21/X22 each make several separate claims (one call per form, the guards, the cache, the consent rule, the counter, the completion reading); each mutant runs 1 to 2 test files of at most 25 s, so the extra mutants cost seconds, not minutes
Owners: crawl-ai-values (consent, values, engine and entry-point builders, one branch; no parallel group)
SERIAL: the entry-point builder waits on the engine builder's commit (`run_crawl(values_provider=)` and the two bound fields); falsification waits on the committed code SHA; the checker waits on the manifest
Base / checked state: 52f1d54e / d96c737e
Gate answers: `qa/gates/write-policy-tier.md` and D-053 (the supplied account is the scope); D-134 and D-135 Approved-by Umesh 2026-11-13 (production typing on declared test demo accounts, AI-written values; this message is Umesh's per-use approval for sending form labels to the provider); D-136 for X24/X25. Lab Protocol: no ARCHITECTURE.md or contracts edit by any builder, no enforcement path touched.
Affected tests / full-suite trigger: every file under `tests/test_explore*.py`, `tests/test_crawl*.py`, `tests/test_synthetic*.py`, `tests/test_host_memory.py`, `tests/test_run_bounds_stop.py`, `tests/test_store_crawl*.py`, `tests/test_ui_crawl*.py`, `tests/test_approve_cli*.py`, `tests/test_cli_orchestrate*.py`, `tests/test_cli_advice_resolves.py` (every file that calls the changed stage modules, the bounds set, the crawl status surfaces, or the two CLI/UI entry points), run in pairs; `cli_crawl.py` moved one helper out (`target_mismatch_note`), so the approve-command tests are in the set; no full suite run (machine low on memory, policy .7).
Tests[x4-bounds-amended]: tests/test_explore_saturated.py::test_zero_never_fires_even_after_two_thousand_actions_with_nothing_new, ::test_with_the_bound_off_the_same_site_ends_by_draining_its_frontier, ::test_an_old_crawl_json_and_an_old_frontier_file_still_load, ::test_a_bound_at_the_same_check_is_the_named_stop; tests/test_explore_bounds_last_node.py (low_memory at 0 off, strict, 0 actions, k actions); the CLI flags that feed both new fields are tested under x22a — they pin the two new bound fields (off at 0, strict at N, old files load) and that a bound named at the same check wins.
Pre-check[x4-bounds-amended]: d96c737e uv run pytest tests/test_explore_bounds_last_node.py tests/test_explore_saturated.py -o addopts= -> 26 passed t=9 blobs=tests/test_explore_bounds_last_node.py:78be925,tests/test_explore_saturated.py:4157bf0
Tests[x4-bounds-amended]: tests/test_crawl_stop_rules_review.py::test_the_nth_action_ends_the_crawl_before_the_next_node_is_visited; tests/test_explore_typing_consent.py::test_max_actions_two_over_a_three_field_form_gives_exactly_two_fills — fix round: they pin that the Nth action ends the crawl before the next node is visited and that max_actions 2 over a three-field form types exactly two.
Pre-check[x4-bounds-amended]: d96c737e uv run pytest tests/test_enumerate_wrapper_name.py tests/test_crawl_stop_rules_review.py -o addopts= -> 10 passed t=5 blobs=tests/test_enumerate_wrapper_name.py:7c714d1,tests/test_crawl_stop_rules_review.py:d17a6de
Pre-check[x4-bounds-amended]: d96c737e uv run pytest tests/test_explore_typing_consent.py tests/test_explore_dead_browser_strict.py -o addopts= -> 11 passed t=9 blobs=tests/test_explore_typing_consent.py:0bd6e0c,tests/test_explore_dead_browser_strict.py:27b81e5
Tests[x5-typing-column]: tests/test_ui_crawl_approval.py::test_crawl_typing_under_read_only_types_nothing, ::test_the_ui_route_sets_synthetic_typing_from_crawl_typing; tests/test_explore_consent.py::test_a_production_approval_allows_typing_when_the_project_declares_it, ::test_typing_is_refused_against_a_production_approval, ::test_the_deny_list_and_never_click_still_hold_with_the_flag_on - the production clause is the only change to the table; the deny-list column is pinned unchanged — they pin that typing follows the project declaration only and the deny-list column is unchanged.
Pre-check[x5-typing-column]: d96c737e uv run pytest tests/test_ui_crawl_approval.py tests/test_explore_consent.py -o addopts= -> 23 passed t=10 blobs=tests/test_ui_crawl_approval.py:50f4ce3,tests/test_explore_consent.py:e5bed99
Tests[x5-typing-column]: tests/test_explore_typing_consent.py::test_the_deny_list_verdict_is_identical_with_the_flag_on_and_off; tests/test_explore_typing_consent.py::test_the_cli_with_crawl_typing_under_read_only_performs_zero_fills; tests/test_explore_typing_consent.py::test_the_same_cli_run_under_test_account_does_type — fix round: they pin that the deny-list verdict (20 labels over 4 roles) is identical with the flag on and off, and that a real CLI crawl under read_only performs zero fills while the same run under a test account types.
Pre-check[x5-typing-column]: d96c737e uv run pytest tests/test_explore_typing_consent.py tests/test_explore_dead_browser_strict.py -o addopts= -> 11 passed t=9 blobs=tests/test_explore_typing_consent.py:0bd6e0c,tests/test_explore_dead_browser_strict.py:27b81e5
Tests[x10b-conditions]: tests/test_explore_consent.py (condition 3: production refused without the declaration, allowed with it, dev unchanged); tests/test_explore_ai_values.py::test_no_provider_types_the_rule_values_byte_for_byte, ::test_one_provider_call_per_form_and_its_values_are_typed (condition 2: rule table with no provider, the X19 call with one) — they pin condition 3 (production refused without the declaration) and condition 2 (rule table with no provider, the X19 call with one).
Pre-check[x10b-conditions]: d96c737e uv run pytest tests/test_explore_consent.py tests/test_explore_ai_values.py -o addopts= -> 25 passed t=27 blobs=tests/test_explore_consent.py:e5bed99,tests/test_explore_ai_values.py:180141a
Tests[x10b-conditions]: tests/test_explore_typing_consent.py::test_a_production_approval_stays_production_when_the_flag_lets_the_crawl_type — fix round: they pin that the flag lets a crawl type but never turns a production approval into a dev one.
Pre-check[x10b-conditions]: d96c737e uv run pytest tests/test_explore_typing_consent.py tests/test_explore_dead_browser_strict.py -o addopts= -> 11 passed t=9 blobs=tests/test_explore_typing_consent.py:0bd6e0c,tests/test_explore_dead_browser_strict.py:27b81e5
Tests[x12-second-carveout]: tests/test_explore_ai_values.py::test_the_bounds_a_crawl_with_a_provider_still_respects, ::test_typing_off_never_calls_the_provider; tests/test_crawl_guidance_seam.py (guidance off: the crawl byte-identical to the baseline, refreshed only for the two new bound defaults) — they pin that a provider never changes the node set or bounds, and that typing off never calls it.
Pre-check[x12-second-carveout]: d96c737e uv run pytest tests/test_explore_ai_values.py tests/test_crawl_guidance_seam.py -o addopts= -> 34 passed t=94 blobs=tests/test_explore_ai_values.py:180141a,tests/test_crawl_guidance_seam.py:29beb34
Tests[x12-second-carveout]: tests/test_explore_ai_values_hardening.py::test_the_same_walk_with_a_valid_garbage_or_raising_provider_reaches_the_same_places; tests/test_crawl_guidance_seam.py (the holders list is sorted; the runtime module is asserted to have no `.act(` and no `values_provider(` call) — fix round: they pin that a valid, garbage or raising provider reaches the same places and that the runtime field is never called from the runtime module.
Pre-check[x12-second-carveout]: d96c737e uv run pytest tests/test_synthetic_form_hardening.py tests/test_explore_ai_values_hardening.py -o addopts= -> 43 passed t=29 blobs=tests/test_synthetic_form_hardening.py:66980ac,tests/test_explore_ai_values_hardening.py:0a23a91
Pre-check[x12-second-carveout]: d96c737e uv run pytest tests/test_explore_typing_consent.py tests/test_crawl_guidance_seam.py -o addopts= -> 31 passed t=74 blobs=tests/test_explore_typing_consent.py:0bd6e0c,tests/test_crawl_guidance_seam.py:29beb34
Tests[x18e-saturated-not-a-bound]: tests/test_explore_saturated.py::test_a_saturated_crawl_is_completed_and_no_surface_calls_it_a_bound, ::test_the_untried_controls_of_a_saturated_crawl_are_not_labelled_a_bound, ::test_terminal_status_reads_saturated_like_a_drained_frontier, ::test_a_saturated_crawl_on_a_login_wall_is_still_a_login_wall; tests/test_crawl_status_surfaces.py (the X18 surfaces unchanged) — they pin that a saturated crawl reads COMPLETED and no surface calls it a bound.
Pre-check[x18e-saturated-not-a-bound]: d96c737e uv run pytest tests/test_explore_saturated.py tests/test_crawl_status_surfaces.py -o addopts= -> 29 passed t=10 blobs=tests/test_explore_saturated.py:4157bf0,tests/test_crawl_status_surfaces.py:012139b
Tests[x18e-saturated-not-a-bound]: tests/test_crawl_stop_rules_review.py::test_a_stored_screen_that_only_sat_in_the_queue_is_unjudged_not_missing; tests/test_crawl_stop_rules_review.py::test_the_judged_check_refuses_a_queued_node_even_on_a_drained_status; tests/test_crawl_stop_rules_review.py::test_a_control_its_own_screen_could_not_try_reads_the_per_node_cap_not_saturated; tests/test_crawl_stop_rules_review.py::test_a_depth_refusal_at_the_saturated_moment_names_max_depth; tests/test_crawl_stop_rules_review.py::test_a_saturated_login_wall_reads_its_untried_controls_saturated; tests/test_crawl_stop_rules_review.py::test_saturated_together_with_a_failed_login_is_still_login_failed_and_names_no_bound — fix round: they pin that a saturated crawl never relabels a queued screen as missing, a per-node-cap control as saturated, or a depth refusal as anything but max_depth, and that a failed login stays login_failed with no bound named.
Pre-check[x18e-saturated-not-a-bound]: d96c737e uv run pytest tests/test_enumerate_wrapper_name.py tests/test_crawl_stop_rules_review.py -o addopts= -> 10 passed t=5 blobs=tests/test_enumerate_wrapper_name.py:7c714d1,tests/test_crawl_stop_rules_review.py:d17a6de
Tests[x19a-optin]: tests/test_explore_ai_values.py::test_no_provider_types_the_rule_values_byte_for_byte, ::test_typing_off_never_calls_the_provider; tests/test_crawl_entry_values.py::test_the_cli_hands_run_crawl_the_projects_agent_provider_and_the_policy, ::test_the_ui_route_hands_run_crawl_the_projects_agent_provider_and_the_policy, ::test_with_no_usable_provider_the_cli_crawl_still_starts, ::test_with_no_usable_provider_the_ui_crawl_still_starts, ::test_values_provider_is_the_one_helper_both_entry_points_use — they pin that no provider means byte-identical rule values, typing off never calls it, and both entry points hand run_crawl the project's provider.
Pre-check[x19a-optin]: d96c737e uv run pytest tests/test_explore_ai_values.py tests/test_crawl_entry_values.py -o addopts= -> 22 passed t=28 blobs=tests/test_explore_ai_values.py:180141a,tests/test_crawl_entry_values.py:b261370
Tests[x19b-one-call]: tests/test_synthetic_form_values.py::test_one_call_per_form_never_per_field, ::test_prompt_is_a_file_not_an_inline_string, ::test_form_with_no_typeable_field_makes_no_call; tests/test_explore_ai_values.py::test_one_provider_call_per_form_and_its_values_are_typed — they pin one provider call per form, never per field, from a prompt file.
Pre-check[x19b-one-call]: d96c737e uv run pytest tests/test_synthetic_form_values.py tests/test_explore_ai_values.py -o addopts= -> 36 passed t=28 blobs=tests/test_synthetic_form_values.py:c47c622,tests/test_explore_ai_values.py:180141a
Tests[x19b-one-call]: tests/test_synthetic_form_hardening.py::test_the_prompt_file_states_the_trust_and_format_rules_and_has_an_example; tests/test_synthetic_form_hardening.py::test_a_form_with_only_such_a_select_makes_no_call — fix round: they pin the prompt file's trust and format rules with its one example, and that a form with nothing left to ask makes no call.
Pre-check[x19b-one-call]: d96c737e uv run pytest tests/test_synthetic_form_hardening.py tests/test_explore_ai_values_hardening.py -o addopts= -> 43 passed t=29 blobs=tests/test_synthetic_form_hardening.py:66980ac,tests/test_explore_ai_values_hardening.py:0a23a91
Tests[x19c-payload]: tests/test_synthetic_form_values.py::test_payload_carries_only_the_allowed_attributes; tests/test_explore_ai_values_store.py::test_the_form_field_is_built_from_the_element_and_a_value_named_field_is_not_sent, ::test_enumerate_js_reports_the_new_field_attributes_and_no_current_value, ::test_the_element_model_carries_the_field_attributes_in_memory_only — they pin the narrow payload: only the allowed attributes, no current value, a value-named field is not sent.
Pre-check[x19c-payload]: d96c737e uv run pytest tests/test_synthetic_form_values.py tests/test_explore_ai_values_store.py -o addopts= -> 30 passed t=5 blobs=tests/test_synthetic_form_values.py:c47c622,tests/test_explore_ai_values_store.py:0cf63a9
Tests[x19c-payload]: tests/test_synthetic_form_hardening.py::test_a_title_with_a_name_and_email_is_masked_and_the_call_still_happens; tests/test_synthetic_form_hardening.py::test_a_select_whose_options_scrub_differently_is_not_asked_about; tests/test_enumerate_wrapper_name.py::test_a_wrapper_or_self_label_is_name_is_value_and_a_real_label_is_not; tests/test_explore_ai_values_hardening.py::test_a_current_value_the_page_body_and_a_secret_never_reach_the_prompt — fix round: they pin that the title is scrubbed, an option text that scrubs differently drops only that select, a wrapper or self label counts as a value-named field (the real enumerate.js over an in-memory page in headless Chromium, no site), and that no current value, page body or secret reaches the prompt.
Pre-check[x19c-payload]: d96c737e uv run pytest tests/test_synthetic_form_hardening.py tests/test_explore_ai_values_hardening.py -o addopts= -> 43 passed t=29 blobs=tests/test_synthetic_form_hardening.py:66980ac,tests/test_explore_ai_values_hardening.py:0a23a91
Pre-check[x19c-payload]: d96c737e uv run pytest tests/test_enumerate_wrapper_name.py tests/test_crawl_stop_rules_review.py -o addopts= -> 10 passed t=5 blobs=tests/test_enumerate_wrapper_name.py:7c714d1,tests/test_crawl_stop_rules_review.py:d17a6de
Tests[x19d-redactor-gate]: tests/test_synthetic_form_values.py::test_redactor_gate_runs_before_the_call_and_falls_back, ::test_redactor_assert_clean_sees_the_full_prompt — they pin that the redactor gate runs on the whole prompt before the call and falls back.
Pre-check[x19d-redactor-gate]: d96c737e uv run pytest tests/test_synthetic_form_values.py tests/test_explore_ai_values_store.py -o addopts= -> 30 passed t=5 blobs=tests/test_synthetic_form_values.py:c47c622,tests/test_explore_ai_values_store.py:0cf63a9
Tests[x19d-redactor-gate]: tests/test_synthetic_form_hardening.py::test_a_label_equal_to_a_secret_value_keeps_the_provider_out_and_types_rule_values; tests/test_synthetic_form_hardening.py::test_a_label_that_matches_a_secret_in_another_case_keeps_the_model_out; tests/test_explore_ai_values_hardening.py::test_a_redactor_that_cannot_be_built_means_rule_values_and_no_model_call; tests/test_explore_ai_values_hardening.py::test_a_label_equal_to_a_resolved_secret_keeps_the_model_out_and_types_rule_values — fix round: they pin that a label equal to a secret (in any case) or a redactor that cannot be built keeps the provider out and types the rule values.
Pre-check[x19d-redactor-gate]: d96c737e uv run pytest tests/test_synthetic_form_hardening.py tests/test_explore_ai_values_hardening.py -o addopts= -> 43 passed t=29 blobs=tests/test_synthetic_form_hardening.py:66980ac,tests/test_explore_ai_values_hardening.py:0a23a91
Tests[x19e-fallback]: tests/test_synthetic_form_values.py::test_invalid_reply_gives_rule_values_for_the_whole_form, ::test_provider_error_gives_rule_values_and_never_raises; tests/test_explore_ai_values.py::test_a_provider_error_still_types_the_rule_values_and_never_stops_the_crawl — they pin that an invalid reply or a provider error types the rule values and never stops the crawl.
Pre-check[x19e-fallback]: d96c737e uv run pytest tests/test_synthetic_form_values.py tests/test_explore_ai_values.py -o addopts= -> 36 passed t=28 blobs=tests/test_synthetic_form_values.py:c47c622,tests/test_explore_ai_values.py:180141a
Tests[x19e-fallback]: tests/test_synthetic_form_hardening.py::test_a_provider_that_outlives_its_budget_gives_rule_values_and_the_next_form_still_asks; tests/test_synthetic_form_hardening.py::test_the_budget_error_is_a_provider_failure_not_a_crash; tests/test_synthetic_form_hardening.py::test_the_call_runs_under_a_twenty_second_budget_by_default; tests/test_explore_ai_values_hardening.py::test_the_model_call_gets_twenty_seconds_or_what_the_wall_clock_has_left — fix round: they pin that the call runs under a budget of 20 s or what the wall clock has left, that an overrun falls back to rule values with no breaker, and that the next form still asks.
Pre-check[x19e-fallback]: d96c737e uv run pytest tests/test_synthetic_form_hardening.py tests/test_explore_ai_values_hardening.py -o addopts= -> 43 passed t=29 blobs=tests/test_synthetic_form_hardening.py:66980ac,tests/test_explore_ai_values_hardening.py:0a23a91
Tests[x19f-model-free]: tests/test_explore_ai_values.py::test_the_bounds_a_crawl_with_a_provider_still_respects (valid, garbage and raising providers: same node set, refused set, bounds and stop reason); tests/test_synthetic_form_values.py::test_schema_forbids_extras — they pin that no reply field reaches a stop or a branch (same nodes, refused set, bounds and stop reason for valid, garbage and raising providers).
Pre-check[x19f-model-free]: d96c737e uv run pytest tests/test_synthetic_form_values.py tests/test_explore_ai_values.py -o addopts= -> 36 passed t=28 blobs=tests/test_synthetic_form_values.py:c47c622,tests/test_explore_ai_values.py:180141a
Tests[x19f-model-free]: tests/test_explore_ai_values_hardening.py::test_the_same_walk_with_a_valid_garbage_or_raising_provider_reaches_the_same_places — fix round: they pin the same places and stop reason for a valid, garbage and raising provider.
Pre-check[x19f-model-free]: d96c737e uv run pytest tests/test_synthetic_form_hardening.py tests/test_explore_ai_values_hardening.py -o addopts= -> 43 passed t=29 blobs=tests/test_synthetic_form_hardening.py:66980ac,tests/test_explore_ai_values_hardening.py:0a23a91
Tests[x20a-email]: tests/test_synthetic_form_guards.py::test_email_reply_is_rewritten_onto_the_fake_domain_keeping_the_local_part, ::test_non_address_in_an_email_field_becomes_an_address_on_the_fake_domain, ::test_every_address_inside_free_text_is_rewritten, ::test_rule_table_values_are_guarded_too, ::test_guards_apply_on_the_fallback_path; tests/test_explore_ai_values.py::test_the_per_edge_record_holds_the_post_guard_value_never_the_raw_reply — they pin that every address is rewritten onto the fake domain, on the model path, the rule path and the fallback.
Pre-check[x20a-email]: d96c737e uv run pytest tests/test_synthetic_form_guards.py tests/test_explore_ai_values.py -o addopts= -> 38 passed t=27 blobs=tests/test_synthetic_form_guards.py:0801b05,tests/test_explore_ai_values.py:180141a
Tests[x20a-email]: tests/test_synthetic_form_hardening.py::test_an_http_url_in_a_website_field_lands_on_the_fake_host; tests/test_synthetic_form_hardening.py::test_a_script_tag_in_free_text_becomes_the_rule_value; tests/test_synthetic_form_hardening.py::test_the_guards_also_hold_on_the_rule_table_path; tests/test_explore_ai_values_hardening.py::test_a_hostile_provider_cannot_put_a_foreign_address_a_number_or_a_long_value_on_a_page — fix round: they pin that a foreign URL lands on the fake host, markup becomes the rule value, and a hostile provider puts no foreign address on a page (fills and per-edge records).
Pre-check[x20a-email]: d96c737e uv run pytest tests/test_synthetic_form_hardening.py tests/test_explore_ai_values_hardening.py -o addopts= -> 43 passed t=29 blobs=tests/test_synthetic_form_hardening.py:66980ac,tests/test_explore_ai_values_hardening.py:0a23a91
Tests[x20b-phone]: tests/test_synthetic_form_guards.py::test_phone_field_gets_zeros_never_the_model_value, ::test_phone_field_keeps_its_own_existing_value, ::test_phone_rule_table_value_is_not_dialable, ::test_phone_existing_value_is_not_sent_to_the_model; tests/test_explore_ai_values.py::test_a_phone_field_keeps_its_own_value_and_that_value_never_leaves_memory, ::test_a_phone_field_with_no_value_is_typed_zeros — they pin that a phone field is zeros or its own value and that value is never sent.
Pre-check[x20b-phone]: d96c737e uv run pytest tests/test_synthetic_form_guards.py tests/test_explore_ai_values.py -o addopts= -> 38 passed t=27 blobs=tests/test_synthetic_form_guards.py:0801b05,tests/test_explore_ai_values.py:180141a
Tests[x20b-phone]: tests/test_synthetic_form_hardening.py::test_more_phone_fields_are_phone_fields; tests/test_synthetic_form_hardening.py::test_a_near_miss_label_is_not_a_phone_field; tests/test_synthetic_form_hardening.py::test_a_ten_digit_reply_in_a_whatsapp_field_is_zeros; tests/test_synthetic_form_hardening.py::test_a_plus_91_number_inside_free_text_is_zeroed; tests/test_synthetic_form_hardening.py::test_an_iso_date_and_short_numbers_survive_the_digit_guard; tests/test_synthetic_form_hardening.py::test_no_digit_run_of_eight_survives_in_a_text_field — fix round: they pin the wider phone field names (whatsapp, tel, cell, contact no), the zeroing of any digit run of 8 or more in a text field, and that an ISO date and short numbers survive.
Pre-check[x20b-phone]: d96c737e uv run pytest tests/test_synthetic_form_hardening.py tests/test_explore_ai_values_hardening.py -o addopts= -> 43 passed t=29 blobs=tests/test_synthetic_form_hardening.py:66980ac,tests/test_explore_ai_values_hardening.py:0a23a91
Tests[x20c-length]: tests/test_synthetic_form_guards.py::test_value_is_capped_to_maxlength, ::test_capped_email_still_ends_on_the_fake_domain, ::test_email_field_is_skipped_when_the_cap_leaves_no_room, ::test_maxlength_zero_skips_the_field; tests/test_explore_ai_values.py::test_a_none_field_is_not_typed_and_records_no_edge — they pin the maxlength cap and the skip when the cap leaves no room.
Pre-check[x20c-length]: d96c737e uv run pytest tests/test_synthetic_form_guards.py tests/test_explore_ai_values.py -o addopts= -> 38 passed t=27 blobs=tests/test_synthetic_form_guards.py:0801b05,tests/test_explore_ai_values.py:180141a
Tests[x20c-length]: tests/test_explore_ai_values_hardening.py::test_a_hostile_provider_cannot_put_a_foreign_address_a_number_or_a_long_value_on_a_page — fix round: they pin that a long hostile value is capped on the page and in the per-edge record.
Pre-check[x20c-length]: d96c737e uv run pytest tests/test_synthetic_form_hardening.py tests/test_explore_ai_values_hardening.py -o addopts= -> 43 passed t=29 blobs=tests/test_synthetic_form_hardening.py:66980ac,tests/test_explore_ai_values_hardening.py:0a23a91
Tests[x20d-cache]: tests/test_explore_ai_values.py::test_a_repeated_form_makes_no_second_call_and_the_cache_is_plain_json_on_disk, ::test_a_cache_file_from_an_earlier_run_of_the_crawl_makes_the_next_visit_call_free, ::test_a_damaged_cache_file_is_ignored_not_fatal; tests/test_explore_ai_values_store.py::test_form_values_round_trip_and_a_missing_or_broken_file_is_empty, ::test_a_failed_cache_save_is_an_issue_not_a_stop — they pin that a repeated form makes no second call and the cache is plain JSON on disk, with a damaged file ignored.
Pre-check[x20d-cache]: d96c737e uv run pytest tests/test_explore_ai_values.py tests/test_explore_ai_values_store.py -o addopts= -> 20 passed t=29 blobs=tests/test_explore_ai_values.py:180141a,tests/test_explore_ai_values_store.py:0cf63a9
Tests[x20d-cache]: tests/test_synthetic_form_hardening.py::test_a_cached_select_value_that_is_not_an_option_means_pick_the_first — fix round: they pin that a cached select value that is not an option is re-checked like a fresh reply.
Pre-check[x20d-cache]: d96c737e uv run pytest tests/test_synthetic_form_hardening.py tests/test_explore_ai_values_hardening.py -o addopts= -> 43 passed t=29 blobs=tests/test_synthetic_form_hardening.py:66980ac,tests/test_explore_ai_values_hardening.py:0a23a91
Tests[x20e-per-edge-record]: tests/test_explore_ai_values.py::test_the_per_edge_record_holds_the_post_guard_value_never_the_raw_reply — they pin that the per-edge record holds the post-guard value, never the raw reply.
Pre-check[x20e-per-edge-record]: d96c737e uv run pytest tests/test_explore_ai_values.py tests/test_explore_ai_values_store.py -o addopts= -> 20 passed t=29 blobs=tests/test_explore_ai_values.py:180141a,tests/test_explore_ai_values_store.py:0cf63a9
Tests[x20e-per-edge-record]: tests/test_explore_ai_values_hardening.py::test_the_per_edge_record_is_on_disk_post_guard_and_reads_back; tests/test_explore_ai_values_hardening.py::test_a_select_is_recorded_with_the_option_that_was_picked; tests/test_explore_ai_values_hardening.py::test_a_crawl_that_typed_nothing_has_no_record_to_load — fix round: they pin the on-disk per-edge record (`typed_values.jsonl`): the post-guard value, the picked option for a select, and no record when nothing was typed.
Pre-check[x20e-per-edge-record]: d96c737e uv run pytest tests/test_synthetic_form_hardening.py tests/test_explore_ai_values_hardening.py -o addopts= -> 43 passed t=29 blobs=tests/test_synthetic_form_hardening.py:66980ac,tests/test_explore_ai_values_hardening.py:0a23a91
Tests[x20f-unchanged]: tests/test_synthetic_form_guards.py::test_password_field_is_never_typed; tests/test_explore_typing.py::test_a_password_field_is_never_typed; tests/test_explore_typing_input_type.py::test_a_password_or_file_input_is_refused_even_when_its_name_looks_harmless — they pin that password and upload fields stay refused (corrected in the fix round: the earlier line cited `tests/test_explore_typing_guards.py` for password and upload tests, and that file has none; it holds the host re-check, secret-locator and per-node-cap tests).
Pre-check[x20f-unchanged]: d96c737e uv run pytest tests/test_synthetic_form_guards.py tests/test_explore_typing_guards.py -o addopts= -> 49 passed t=25 blobs=tests/test_synthetic_form_guards.py:0801b05,tests/test_explore_typing_guards.py:be23104
Tests[x20f-unchanged]: tests/test_explore_typing_consent.py::test_a_password_input_and_a_file_input_are_never_filled_or_uploaded — fix round: they pin that a password input and a file input are never filled or uploaded while typing is live (zero fills on them, zero set_input_files, neither Delete account nor Log out clicked).
Pre-check[x20f-unchanged]: d96c737e uv run pytest tests/test_explore_typing_consent.py tests/test_explore_dead_browser_strict.py -o addopts= -> 11 passed t=9 blobs=tests/test_explore_typing_consent.py:0bd6e0c,tests/test_explore_dead_browser_strict.py:27b81e5
Pre-check[x20f-unchanged]: d96c737e uv run pytest tests/test_explore_typing.py tests/test_explore_typing_input_type.py -o addopts= -> 18 passed t=76 blobs=tests/test_explore_typing.py:0c2240c,tests/test_explore_typing_input_type.py:0b10027
Tests[x21a-declaration]: tests/test_explore_consent.py::test_crawl_typing_defaults_false_and_a_file_without_it_loads — they pin that crawl_typing defaults false and an old project file loads.
Pre-check[x21a-declaration]: d96c737e uv run pytest tests/test_explore_consent.py -o addopts= -> 12 passed t=3 blobs=tests/test_explore_consent.py:e5bed99
Tests[x21b-consent-rule]: tests/test_explore_consent.py::test_typing_is_refused_against_a_production_approval, ::test_a_production_approval_allows_typing_when_the_project_declares_it, ::test_flag_on_with_typing_off_is_allowed_and_types_nothing, ::test_typing_runs_against_a_dev_approval — they pin the production-refusal rule: refused without the declaration, allowed with it, dev unchanged.
Pre-check[x21b-consent-rule]: d96c737e uv run pytest tests/test_explore_consent.py -o addopts= -> 12 passed t=3 blobs=tests/test_explore_consent.py:e5bed99
Tests[x21c-entry-points]: tests/test_crawl_real_cli.py::test_the_cli_sets_synthetic_typing_from_crawl_typing; tests/test_ui_crawl_approval.py::test_the_ui_route_sets_synthetic_typing_from_crawl_typing, ::test_crawl_typing_under_read_only_types_nothing. the scratch launcher the contract names is not in this tree (disagreement 7) — they pin that the CLI and the UI route take typing from the declaration only.
Pre-check[x21c-entry-points]: d96c737e uv run pytest tests/test_crawl_real_cli.py tests/test_ui_crawl_approval.py -o addopts= -> 20 passed t=9 blobs=tests/test_crawl_real_cli.py:30ac5a4,tests/test_ui_crawl_approval.py:50f4ce3
Tests[x21c-entry-points]: tests/test_explore_typing_consent.py::test_the_cli_with_crawl_typing_under_read_only_performs_zero_fills; tests/test_explore_typing_consent.py::test_the_same_cli_run_under_test_account_does_type — fix round: they pin that `autotester explore` under read_only performs zero fills even with crawl_typing declared and that the same run under a test account does fill (positive control).
Pre-check[x21c-entry-points]: d96c737e uv run pytest tests/test_explore_typing_consent.py tests/test_explore_dead_browser_strict.py -o addopts= -> 11 passed t=9 blobs=tests/test_explore_typing_consent.py:0bd6e0c,tests/test_explore_dead_browser_strict.py:27b81e5
Tests[x21d-nothing-else-widens]: tests/test_explore_consent.py::test_the_deny_list_and_never_click_still_hold_with_the_flag_on[4 labels], ::test_the_flag_never_makes_an_unsigned_approval_acceptable, ::test_the_flag_never_flips_the_production_target_check; tests/test_explore_typing_guards.py::test_the_host_recheck_after_a_typed_fill_holds_with_crawl_typing_on — they pin that the deny-list, never-click, signed approval, target check and X7 re-check hold with the flag on.
Pre-check[x21d-nothing-else-widens]: d96c737e uv run pytest tests/test_explore_consent.py tests/test_explore_typing_guards.py -o addopts= -> 36 passed t=25 blobs=tests/test_explore_consent.py:e5bed99,tests/test_explore_typing_guards.py:be23104
Tests[x21d-nothing-else-widens]: tests/test_explore_typing_consent.py::test_the_deny_list_verdict_is_identical_with_the_flag_on_and_off; tests/test_explore_typing_consent.py::test_a_control_that_lands_on_a_payment_gateway_is_refused_and_nothing_is_done_there; tests/test_explore_typing_consent.py::test_a_tampered_signature_is_refused_with_the_flag_on; tests/test_explore_typing_consent.py::test_an_expired_approval_is_refused_with_the_flag_on; tests/test_explore_typing_consent.py::test_a_production_approval_stays_production_when_the_flag_lets_the_crawl_type; tests/test_explore_typing_consent.py::test_a_password_input_and_a_file_input_are_never_filled_or_uploaded — fix round: they pin that with the flag on the deny-list verdict is unchanged, a control landing on a payment gateway is refused with nothing done there, a tampered or expired approval is refused, a production approval stays production, and password and file inputs are never touched (cross-origin frames are never enumerated: enumerate.js runs on the main frame only).
Pre-check[x21d-nothing-else-widens]: d96c737e uv run pytest tests/test_explore_typing_consent.py tests/test_explore_dead_browser_strict.py -o addopts= -> 11 passed t=9 blobs=tests/test_explore_typing_consent.py:0bd6e0c,tests/test_explore_dead_browser_strict.py:27b81e5
Tests[x21e-bounded]: tests/test_explore_typing_guards.py (per-node cap and max_actions bind typing); tests/test_explore_ai_values.py::test_the_bounds_a_crawl_with_a_provider_still_respects — they pin that the per-node cap and max_actions still bind typing.
Pre-check[x21e-bounded]: d96c737e uv run pytest tests/test_explore_typing_guards.py tests/test_explore_ai_values.py -o addopts= -> 37 passed t=50 blobs=tests/test_explore_typing_guards.py:be23104,tests/test_explore_ai_values.py:180141a
Tests[x21e-bounded]: tests/test_explore_typing_consent.py::test_max_actions_two_over_a_three_field_form_gives_exactly_two_fills; tests/test_explore_typing_consent.py::test_stop_after_no_new_two_over_a_three_field_form_stops_after_two_fills; tests/test_explore_ai_values_hardening.py::test_no_fill_fires_when_the_wall_clock_ran_out_during_the_model_call — fix round: they pin that max_actions and stop_after_no_new bind typing inside one form and that no fill fires after the wall clock ran out during the model call.
Pre-check[x21e-bounded]: d96c737e uv run pytest tests/test_synthetic_form_hardening.py tests/test_explore_ai_values_hardening.py -o addopts= -> 43 passed t=29 blobs=tests/test_synthetic_form_hardening.py:66980ac,tests/test_explore_ai_values_hardening.py:0a23a91
Pre-check[x21e-bounded]: d96c737e uv run pytest tests/test_explore_typing_consent.py tests/test_explore_dead_browser_strict.py -o addopts= -> 11 passed t=9 blobs=tests/test_explore_typing_consent.py:0bd6e0c,tests/test_explore_dead_browser_strict.py:27b81e5
Tests[x22a-bound-field]: tests/test_explore_saturated.py::test_an_old_crawl_json_and_an_old_frontier_file_still_load; tests/test_crawl_entry_values.py::test_both_new_flags_reach_the_crawl_bounds, ::test_the_two_flags_default_to_off — they pin the new field's default, the CLI flag that feeds it and the old-file load.
Pre-check[x22a-bound-field]: d96c737e uv run pytest tests/test_explore_saturated.py tests/test_crawl_entry_values.py -o addopts= -> 25 passed t=9 blobs=tests/test_explore_saturated.py:4157bf0,tests/test_crawl_entry_values.py:b261370
Tests[x22b-counter]: tests/test_explore_saturated.py::test_the_counter_counts_actions_and_a_new_screen_resets_it, ::test_the_seed_screen_counts_as_new — they pin that the counter counts actions and a new screen resets it, the seed counting as new.
Pre-check[x22b-counter]: d96c737e uv run pytest tests/test_explore_saturated.py tests/test_crawl_coverage_finish.py -o addopts= -> 19 passed t=13 blobs=tests/test_explore_saturated.py:4157bf0,tests/test_crawl_coverage_finish.py:1869bf0
Tests[x22c-fires]: tests/test_explore_saturated.py::test_n_actions_with_nothing_new_stop_the_crawl_saturated, ::test_a_new_screen_resets_the_counter_and_the_crawl_ends_later — they pin that N actions with nothing new stop the crawl `saturated` and a new screen delays it.
Pre-check[x22c-fires]: d96c737e uv run pytest tests/test_explore_saturated.py tests/test_crawl_coverage_finish.py -o addopts= -> 19 passed t=13 blobs=tests/test_explore_saturated.py:4157bf0,tests/test_crawl_coverage_finish.py:1869bf0
Tests[x22c-fires]: tests/test_crawl_stop_rules_review.py::test_the_nth_action_ends_the_crawl_before_the_next_node_is_visited; tests/test_explore_typing_consent.py::test_stop_after_no_new_two_over_a_three_field_form_stops_after_two_fills — fix round: they pin that the Nth no-new action ends the crawl before the next node is visited and inside a three-field form.
Pre-check[x22c-fires]: d96c737e uv run pytest tests/test_enumerate_wrapper_name.py tests/test_crawl_stop_rules_review.py -o addopts= -> 10 passed t=5 blobs=tests/test_enumerate_wrapper_name.py:7c714d1,tests/test_crawl_stop_rules_review.py:d17a6de
Pre-check[x22c-fires]: d96c737e uv run pytest tests/test_explore_typing_consent.py tests/test_explore_dead_browser_strict.py -o addopts= -> 11 passed t=9 blobs=tests/test_explore_typing_consent.py:0bd6e0c,tests/test_explore_dead_browser_strict.py:27b81e5
Tests[x22d-zero-never-fires]: tests/test_explore_saturated.py::test_zero_never_fires_even_after_two_thousand_actions_with_nothing_new, ::test_with_the_bound_off_the_same_site_ends_by_draining_its_frontier — they pin that 0 is off even after 2000 no-new actions.
Pre-check[x22d-zero-never-fires]: d96c737e uv run pytest tests/test_explore_saturated.py tests/test_crawl_coverage_finish.py -o addopts= -> 19 passed t=13 blobs=tests/test_explore_saturated.py:4157bf0,tests/test_crawl_coverage_finish.py:1869bf0
Tests[x22e-completed]: tests/test_explore_saturated.py::test_a_saturated_crawl_is_completed_and_no_surface_calls_it_a_bound, ::test_the_summary_still_names_what_was_left_unreached, ::test_the_untried_controls_of_a_saturated_crawl_are_not_labelled_a_bound, ::test_the_stop_code_table_knows_saturated, ::test_terminal_status_reads_saturated_like_a_drained_frontier, ::test_a_saturated_crawl_on_a_login_wall_is_still_a_login_wall — they pin that saturated is COMPLETED, still names what was left unreached, and is not called a bound.
Pre-check[x22e-completed]: d96c737e uv run pytest tests/test_explore_saturated.py tests/test_crawl_status_surfaces.py -o addopts= -> 29 passed t=10 blobs=tests/test_explore_saturated.py:4157bf0,tests/test_crawl_status_surfaces.py:012139b
Tests[x22e-completed]: tests/test_crawl_stop_rules_review.py::test_a_stored_screen_that_only_sat_in_the_queue_is_unjudged_not_missing; tests/test_crawl_stop_rules_review.py::test_a_control_its_own_screen_could_not_try_reads_the_per_node_cap_not_saturated; tests/test_crawl_stop_rules_review.py::test_a_depth_refusal_at_the_saturated_moment_names_max_depth; tests/test_crawl_stop_rules_review.py::test_saturated_together_with_a_failed_login_is_still_login_failed_and_names_no_bound — fix round: they pin that a saturated crawl's coverage reading never invents a missing screen, a saturated reason or a bound.
Pre-check[x22e-completed]: d96c737e uv run pytest tests/test_enumerate_wrapper_name.py tests/test_crawl_stop_rules_review.py -o addopts= -> 10 passed t=5 blobs=tests/test_enumerate_wrapper_name.py:7c714d1,tests/test_crawl_stop_rules_review.py:d17a6de
Tests[x22f-bound-beats-saturation]: tests/test_explore_saturated.py::test_a_bound_at_the_same_check_is_the_named_stop, ::test_stop_reason_names_the_bound_before_saturation — they pin that a bound at the same check is the named stop.
Pre-check[x22f-bound-beats-saturation]: d96c737e uv run pytest tests/test_explore_saturated.py tests/test_crawl_coverage_finish.py -o addopts= -> 19 passed t=13 blobs=tests/test_explore_saturated.py:4157bf0,tests/test_crawl_coverage_finish.py:1869bf0
Tests[x22g-model-free]: tests/test_explore_saturated.py::test_stop_reason_names_the_bound_before_saturation (no provider is built; the rule reads the bounds and the frontier only, in `stop_reason`) — they pin that the rule has no provider input.
Pre-check[x22g-model-free]: d96c737e uv run pytest tests/test_explore_saturated.py tests/test_crawl_coverage_finish.py -o addopts= -> 19 passed t=13 blobs=tests/test_explore_saturated.py:4157bf0,tests/test_crawl_coverage_finish.py:1869bf0
Tests[x24-dead-browser-review-fixes]: tests/test_explore_node_recovery.py (a crashed renderer, "Page crashed" and "Target crashed", ends the crawl `aborted` at once; no dead probe on a persistent context's browser); the unit-4 criteria themselves PASSed under the earlier manifest — they pin that a crashed renderer ends the crawl aborted at once with no dead probe.
Pre-check[x24-dead-browser-review-fixes]: d96c737e uv run pytest tests/test_explore_node_recovery.py tests/test_explore_blocked.py -o addopts= -> 51 passed t=47 blobs=tests/test_explore_node_recovery.py:26992ec,tests/test_explore_blocked.py:cdb03ff
Tests[x24-dead-browser-review-fixes]: tests/test_explore_dead_browser_strict.py::test_no_navigation_or_action_call_reaches_a_later_node_after_the_death — fix round: they pin that after a renderer death no later node and no locator call is touched and at most one call reaches the dead page (the old `<= 2` test is unchanged).
Pre-check[x24-dead-browser-review-fixes]: d96c737e uv run pytest tests/test_explore_typing_consent.py tests/test_explore_dead_browser_strict.py -o addopts= -> 11 passed t=9 blobs=tests/test_explore_typing_consent.py:0bd6e0c,tests/test_explore_dead_browser_strict.py:27b81e5
Tests[x25-low-memory-review-fixes]: tests/test_crawl_coverage_finish.py::test_a_crawl_that_drained_its_frontier_is_never_labelled_low_memory_after_a_late_dip, ::test_the_finish_path_does_not_call_the_memory_reader_at_all, ::test_a_crawl_that_stopped_for_low_memory_keeps_naming_it; tests/test_explore_low_memory_status.py (`terminal_status` returns STOPPED_BOUND for low_memory; a bound on a login wall is named); the host-memory reader tests (Windows int>0, Linux /proc) run under Affected-run — they pin that finish never re-reads the host and a latched low_memory stays named.
Pre-check[x25-low-memory-review-fixes]: d96c737e uv run pytest tests/test_crawl_coverage_finish.py tests/test_explore_low_memory_status.py -o addopts= -> 18 passed t=8 blobs=tests/test_crawl_coverage_finish.py:1869bf0,tests/test_explore_low_memory_status.py:a75c73e
Tests[x25-low-memory-review-fixes]: tests/test_crawl_stop_rules_review.py::test_a_low_memory_login_wall_reads_its_untried_controls_low_memory; tests/test_crawl_stop_rules_review.py::test_the_low_memory_stop_has_its_own_safe_code — fix round: they pin that a low-memory stop on a login wall names low_memory for its untried controls and keeps its own safe stop code.
Pre-check[x25-low-memory-review-fixes]: d96c737e uv run pytest tests/test_enumerate_wrapper_name.py tests/test_crawl_stop_rules_review.py -o addopts= -> 10 passed t=5 blobs=tests/test_enumerate_wrapper_name.py:7c714d1,tests/test_crawl_stop_rules_review.py:d17a6de
Falsification[x4-bounds-amended]: (engine) in a copy, `>=` became `>` in `stop_reason`: 4 failed of 16, restored 16 passed; (entry) in a copy `stop_after_no_new=stop_after_no_new` removed from the CLI's CrawlBounds: 1 failed of 9, `min_free_memory_mb=min_free_memory_mb` removed: 1 failed of 9, restored 9 passed.
Falsification[x5-typing-column]: (mine) `explore_consent.crawl_policy` hard-coded `synthetic_typing=True`: 2 failed of 20 (CLI and UI policy tests), restored 20 passed.
Falsification[x10b-conditions]: (mine) consent rule `and not project.crawl_typing` replaced by `and True`: 1 failed of 12, restored 12 passed; (engine) see x19b and x20d.
Falsification[x12-second-carveout]: (mine) `_form_plan` called before the typing gate, so a typing-off crawl consults the provider: 1 failed of 13 (`test_typing_off_never_calls_the_provider`), restored 13 passed. Found in the pre-check, not a mutant: `tests/test_crawl_guidance_seam.py::test_only_the_guidance_module_touches_the_provider_seam` failed (1 failed, 33 passed) because the engine's X19(a) field `ExploreRuntime.values_provider: Provider | None` put the word `Provider` in `explore_runtime.py`; the test was amended in place (f80a0f1e) to admit exactly that import and field line and nothing else there, then 21 passed.
Falsification[x12-second-carveout]: (fix round, values) V10a a walk that stops on a provider failure: 1 failed (the raising case); restored green. (fix round, consent) S5 the new `.act(` / `values_provider(` assertion is a structural pin, no mutant run.
Falsification[x18e-saturated-not-a-bound]: (engine) `completed = completed or ...saturated` made `pass`: 3 failed of 16, restored 16 passed.
Falsification[x18e-saturated-not-a-bound]: (fix round, consent) S1 drop QUEUED from `persona_changes._judged_exhausted`: 2 failed; S2 `saturated` branch back before the per-node-cap test in `crawl_coverage._untried_reason`: 1 failed; S3 `reached or "max_depth"` in `explore_node._enqueue`: 1 failed; S4 `finish_bound` ignoring `latched_stop`: 2 failed; each reverted alone in a copy, restored green, the other tests in the file stay green on each revert.
Falsification[x19a-optin]: (mine, entry) in a copy: the CLI's `values_provider=` dropped: 1 failed of 9; the UI's dropped: 1 failed; the unavailable-provider check removed from `values_provider`: 2 failed; the `ProviderError` catch removed: 2 failed; role `agent` swapped for `judge`: 3 failed; restored 9 passed each time. (mine) typing-off provider call: see x12.
Falsification[x19b-one-call]: (values) a second `provider.act` per form: 14 failed of 48, restored 48 passed; (engine) the plan recomputed per element with the cache off: 5 failed of 13, restored 13 passed.
Falsification[x19b-one-call]: (fix round, values) V8 the "untrusted page text" sentence removed from the prompt: 1 failed; restored green.
Falsification[x19c-payload]: (values) the payload adding `existing`: 1 failed of 48, restored; (engine) `name_is_value` ignored: 1 failed of 7, restored 7 passed.
Falsification[x19c-payload]: (fix round, values) V3 title not scrubbed: 1 failed; select-options drop off: 1 failed; V4 wrapper clause of `nameIsValue` off: 1 failed; restored green.
Falsification[x19d-redactor-gate]: (values) `assert_clean` removed: 2 failed of 48, restored 48 passed.
Falsification[x19d-redactor-gate]: (fix round, values) V6 redactor try/except neutered: 1 failed, restored green. NOT falsifiable (honest gap): removing the `scrub(text) != text` label check leaves every test green because `assert_clean` already trips on every spelling the scrub catches (case, percent, entity), so that check is defence in depth only and the label case is pinned by the gate.
Falsification[x19e-fallback]: (values) the provider exception no longer caught: 4 failed of 48, restored 48 passed.
Falsification[x19e-fallback]: (fix round, values) V1 no budget around `provider.act`: 2 failed; restored green.
Falsification[x19f-model-free]: none run for this criterion: it is a negative property of code no mutant can isolate (no reply field reaches a stop or a branch); the schema's `extra="forbid"` is pinned by `test_schema_forbids_extras`.
Falsification[x20a-email]: (values) the email rewrite removed: 1 failed of 48, restored 48 passed.
Falsification[x20a-email]: (fix round, values) V2 URL rewrite off: 2 failed; markup replacement off: 2 failed; V10b free-text guard off: 1 failed; restored green.
Falsification[x20b-phone]: (values) the phone guard removed: 7 failed of 48; (engine) `field_value` read returns "": 1 failed of 13; both restored green.
Falsification[x20b-phone]: (fix round, values) V2 `_PHONEY` back to `phone|mobile`: 7 failed; digit zeroing off: 3 failed; restored green.
Falsification[x20c-length]: (values) the cap removed: 5 failed of 48; (engine) the None skip removed: 1 failed of 13; restored green.
Falsification[x20d-cache]: (engine) `cache=None`: 2 failed of 13; the save skipped: 2 failed of 13; both restored 13 passed.
Falsification[x20d-cache]: (fix round, values) V5 cached select re-check off: 1 failed; restored green.
Falsification[x20e-per-edge-record]: (engine) the record writes `RAW`: 1 failed of 13, restored 13 passed.
Falsification[x20e-per-edge-record]: (fix round, values) V9 `_persist` call removed from `explore_replay.record`: 2 failed; phone marker removed: 1 failed; restored green.
Falsification[x20f-unchanged]: none run: the password and upload refusals are code this feature did not change; their tests are the existing ones.
Falsification[x21a-declaration]: (mine) the default flipped to `True`: 2 failed of 12, restored 12 passed.
Falsification[x21b-consent-rule]: (mine) `and not project.crawl_typing` replaced by `and True`: 1 failed of 12, restored 12 passed.
Falsification[x21c-entry-points]: (mine) `crawl_policy` hard-coded `synthetic_typing=True`: 2 failed of 20, restored 20 passed.
Falsification[x21d-nothing-else-widens]: none run: these pin code this feature did not change (deny-list, signed-approval check, X7 re-check).
Falsification[x21e-bounded]: none run: the budget code is the existing pre-pass (AT-533); the engine moved the counting into `CrawlFrontier.spend_action`, which the saturated tests (x22b) falsify.
Falsification[x21e-bounded]: (fix round, values) V7 stop check after `_form_plan` removed: 1 failed; restored green.
Falsification[x22a-bound-field]: (mine) the CLI's `stop_after_no_new=` dropped from CrawlBounds: 1 failed of 9, restored 9 passed.
Falsification[x22b-counter]: (engine) `>=` became `>` in `stop_reason`: 4 failed of 16, restored 16 passed.
Falsification[x22c-fires]: (engine) `>=` became `>`: 4 failed of 16, restored 16 passed.
Falsification[x22d-zero-never-fires]: (mine) the `n > 0 and` guard removed from the saturated rule: 2 failed of 16, restored 16 passed.
Falsification[x22e-completed]: (engine) `completed = completed or ...saturated` made `pass`: 3 failed of 16, restored 16 passed.
Falsification[x22f-bound-beats-saturation]: (mine) the saturated rule moved ahead of the bounds in `stop_reason`: 2 failed of 16, restored 16 passed.
Falsification[x22g-model-free]: none run: structural (the rule has no provider input to remove).
Falsification[x24-dead-browser-review-fixes]: (engine) `_crashed_error(exc) or` removed in `_recover`: 3 failed of 10, restored 10 passed.
Falsification[x25-low-memory-review-fixes]: (engine) `finish_bound(rt)` replaced by `explore.stop_reason(rt)`: 3 failed of 3; `"low_memory"` removed from `bounded`: 2 failed of 15; both restored green.
Falsification[x25-low-memory-review-fixes]: (fix round, consent) S4 `finish_bound` ignoring `latched_stop`: the low-memory login-wall test failed; restored green.
Affected-run: d96c737e (merged fix round) 30 two-file runs (29 two-file, 1 single-file), each `uv run pytest <a> <b> -o addopts= -p no:cacheprovider --basetemp <scratch>/pt`, all exit 0, 0 failed, one run per Pre-check pair above plus `tests/test_explore_replay.py tests/test_store_crawl.py` (20 passed), `tests/test_persona_changes.py tests/test_crawl_coverage_bounds.py` (35), `tests/test_explore_typing.py tests/test_explore_typing_input_type.py` (18), `tests/test_explore_login_wall_bounds.py tests/test_crawl_coverage.py` (21), `tests/test_schema.py tests/test_doctor.py` (64), `tests/test_explore_typing_consent.py tests/test_crawl_guidance_seam.py` (31). Not re-run on this sha: the remaining files of the earlier 62-file affected set (the earlier f80a0f1e pass of 31 runs, 823 passed, stands for files the fix round did not touch; the two fix-round builders each re-ran their regression sets on their own branches, all green); never the full suite; `tests/test_persona_diff_pipeline.py` and `tests/test_explore_completeness.py` (local-fixture headless Chromium, slow) not run here.
Lint: d96c737e `uv run ruff check src tests scripts` -> All checks passed!; `uv run autotester doctor` -> 2 violations, both docs/SNAPSHOT.md stale-generated and stale-committed (known, not regenerated here; left to the maker's close-out), plus non-blocking decision-citation advisories; no line-cap, function-length, docstring, duplicate or MAP finding (MAP.md was regenerated by the values builder with the `TypedValueRecord` row and is not stale)
Lint-manifest: `node C:/Users/Lenovo/.claude/skills/maker/tools/tick.mjs --lint-manifest qa/manifests/crawl-ai-values.md` -> no output, exit 0 (run on this file at the manifest commit, exit 0 after the fix-round edit).

Metrics: start=2026-11-13T21:44:00Z end=2026-11-13T22:36:53Z wall_min=52 agent_min=unavailable blocked_min=0 suite_runs=0 repeat_runs=0 mutations=33 cycle=0 resumes=0 tokens=unavailable policy=proportional-verification/2026-10-19.17 check_s=unavailable mutants=33 defects_unit=0 defects_6c=3 tests=270 tests_min=8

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

## Fix cycle 1

Trigger: the step 6c pre-push full suite on master 7a6f618d went RED with three reds owned by this feature (green on origin/master c1621bc1). Issue AT-1454. Code SHA f0296db9 on wave/crawl-6c-fix (base 7a6f618d). No contract file touched.

**Red 1 and 2** (`tests/test_coverage_wiring.py::test_a_crawl_that_finds_an_unknown_screen_asks_for_a_video`, `::test_a_screen_the_crawl_never_reached_is_never_a_video_request`)
- Cause: `ui/routes_crawls.py::start_crawl` now passes `policy=` and `values_provider=` to `explore_stage.run_crawl`; the test's `fake_run_crawl` (tests/test_coverage_wiring.py:181) still had the pre-feature keyword list, so it raised `TypeError ... unexpected keyword argument 'policy'`.
- Change: the fake now takes the real `stages/explore.py::run_crawl` keyword parameters (`observer, bounds, policy, login_case, crawl_id, clock, strategy, incremental, guide, values_provider`). No assertion touched.
- Other fakes of `run_crawl` checked: `test_crawl_entry_values.py:70`, `test_crawl_real_cli.py:221` and the four in `test_ui_crawl_approval.py` take `**kwargs`; `test_agent_tools.py:79` and `test_credential_run_approval.py:259` are `lambda *a, **k`. None needs the fix. `tests/crawl_fake.py` and `crawl_live.py` call the real `run_crawl`.

**Red 3** (`tests/test_multi_role_schema.py::test_pre_g11_fixture_is_byte_identical_after_round_trip`)
- Cause: `Project.crawl_typing: bool = False` (schema/project.py:189) is serialized at its default, so a round-tripped pre-G11 project.json gained `"crawl_typing": false` and differed from the pinned fixture at byte 298.
- Mechanism found: the G11 fields (`platforms`, `platform_links`, `role_accounts`) and `crawl_guidance` default to `None`, and `store/filestore.py::write_json` dumps with `exclude_none=True`, so an unset field is never written.
- Change: `crawl_typing: bool | None = None` (same line count; project.py stays 297 lines), so unset is omitted and `true` is still written; `stages/explore_consent.py::crawl_policy` passes `synthetic_typing=bool(project.crawl_typing)` (None reads as off). The pinned fixture and the byte-identity test are untouched.
- New test: `tests/test_multi_role_schema.py::test_a_declared_crawl_typing_true_loads_and_round_trips_as_true` (parametrized on projects/pathlynks and projects/pathlynks-counsellor): loads true, writes `"crawl_typing": true`, reloads true.
- Test edited: `tests/test_explore_consent.py::test_crawl_typing_defaults_false_and_a_file_without_it_loads` now asserts `not project.crawl_typing` where it asserted `is False` (the default is now None, which reads as off); the legacy-file half still loads without the key.
- For the checker to decide: contract X21(a) says `Project.crawl_typing: bool = False`, "the default is False". Runtime behaviour is identical (unset reads as off, no existing project changes behaviour), but the declared type is `bool | None`. The X21(a) literal type and the pre-G11 byte identity of MP3 cannot both hold with a `bool = False` field written at its default; the maker took the byte-identity fix named in the task and did not edit the contract.

Falsification[x21a-declaration]: (mine, fix cycle 1) in a copy under the scratch folder (src + tests/golden + the test file + the two committed project dirs): with the fix, tests/test_multi_role_schema.py 65 passed; with the field reverted to `crawl_typing: bool = False`, 1 failed (`test_pre_g11_fixture_is_byte_identical_after_round_trip`, tests/test_multi_role_schema.py:200) and 64 passed. The worktree itself was never changed, so the restored state is the fixed one (the three-file run below).

Tests[x21a-declaration]: tests/test_explore_consent.py::test_crawl_typing_defaults_false_and_a_file_without_it_loads; tests/test_multi_role_schema.py::test_pre_g11_fixture_is_byte_identical_after_round_trip, ::test_a_declared_crawl_typing_true_loads_and_round_trips_as_true
Pre-check[x21a-declaration]: f0296db9 uv run pytest tests/test_explore_consent.py tests/test_multi_role_schema.py tests/test_project_schema_team.py -o addopts= -p no:cacheprovider -> 90 passed t=3 blobs=tests/test_explore_consent.py:0371099f,tests/test_multi_role_schema.py:6c836c35,tests/test_project_schema_team.py:6b90e17b
Tests[x21c-entry-points]: tests/test_coverage_wiring.py::test_a_crawl_that_finds_an_unknown_screen_asks_for_a_video, ::test_a_screen_the_crawl_never_reached_is_never_a_video_request (the UI route reaches the fake with policy= and values_provider=); the existing entry-point tests
Pre-check[x21c-entry-points]: f0296db9 uv run pytest tests/test_crawl_real_cli.py tests/test_ui_crawl_approval.py tests/test_coverage_wiring.py -o addopts= -p no:cacheprovider -> 28 passed t=10 blobs=tests/test_crawl_real_cli.py:30ac5a4f,tests/test_ui_crawl_approval.py:50f4ce3a,tests/test_coverage_wiring.py:029ef52c
Tests[x19a-optin]: tests/test_crawl_entry_values.py (the entry points hand run_crawl the provider); tests/test_ui_crawls.py and tests/test_schema.py (the route and the Project schema still load and serialize)
Pre-check[x19a-optin]: f0296db9 uv run pytest tests/test_crawl_entry_values.py tests/test_ui_crawls.py tests/test_schema.py -o addopts= -p no:cacheprovider -> 49 passed t=6 blobs=tests/test_crawl_entry_values.py:b2613701,tests/test_ui_crawls.py:aaf42087,tests/test_schema.py:3db8c233

Also run on f0296db9 (no criterion of their own): tests/test_explore_typing_consent.py with tests/test_crawl_real_cli.py and tests/test_ui_crawl_login.py (29 passed), tests/test_schema.py with tests/test_project_schema_team.py and tests/test_crawl_guidance_schema.py (47 passed). `uv run ruff check src tests scripts` -> All checks passed. `uv run autotester doctor` -> clean (the decision-citation advisory lines are non-blocking). `node C:/Users/Lenovo/.claude/skills/maker/tools/tick.mjs --lint-manifest qa/manifests/crawl-ai-values.md` -> exit 0.
