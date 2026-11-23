# Manifest - synthetic-guards (D-137 item 4)

**Status:** checked-PASS
**Fix cycle:** 2
**Contract:** qa/contracts/explore.md (X19(c), X19(g), X19(k), X19(l), X19(m), X19(n), X20(a), X20(c), X20(g), X20(h), X20(i), X20(j), X20(k), X20(l))
**Criteria:** X19(c), X19(g), X19(k), X19(l), X19(m), X19(n), X20(a), X20(c), X20(g), X20(h), X20(i), X20(j), X20(k), X20(l)
**Goal task:** none (unit named by D-137 item 4)
**Date:** 2026-11-22
**Authority:** D-137 item 4 (Umesh 2026-11-14 answers; `stages/synthetic_guards.py` is the one approved new source file)
**Dual check:** required
dual-trigger: security src/autotester/stages/synthetic_values.py:195 (the outbound mask decides what student-adjacent text a model call may carry; the same file's guard_value decides what is typed into a real form)
**Persona walk:** skip (backend-only: a pure-function guard module, two call-site edits and tests; no route, template, screen or flow changed)
**Issues addressed:** AT-1436, AT-1449
**Executor:** claude-sonnet-subagent
**Executor rationale:** one coupled guard module with its call sites; nothing external was worthy
**Base SHA:** a480abbc1f025c0d7e5b975c02bc9594a5e1edb2 (branch wave/synthetic-guards)
**Code SHA:** b0d41eba

## Criteria (quoted verbatim from the contract)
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
  receives; one mutation per form (remove its pattern, the test goes red). The check lives in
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
  application), recognised by EITHER (1) a record id in the screen's URL path, which in this
  system is a `{id}` segment in the node's `url_template` (X3: `/students/42` is
  `/students/{id}`), OR (2) a person-name-shaped title: two or more words, each starting with a
  capital letter and containing only letters, apostrophes or hyphens, optionally led by one of
  `Edit`, `View`, `Profile`, `Details`, `Update` (`Priya Sharma`, `Edit Priya Sharma`). On such a
  screen the title is not sent to the model, not even when (g) leaves it unchanged, and the
  screen's route pattern (the node's `url_template`, for example `/students/{id}`) is sent in its
  place, passed through the same `outbound` mask; the call still happens and every other part of
  the payload is as before. On every other screen (h) applies unchanged. **Falsifiable (stub
  provider):** a form on `/students/42` titled `Priya Sharma` sends a prompt that contains
  `/students/{id}` and not `Priya Sharma`; the same form on `/students/42` titled `Student profile`
  also omits that title (the URL alone is enough); the same form on `/profile` titled `Priya Sharma`
  omits the title and sends `/profile` (the name shape alone is enough); a form on `/students`
  titled `Students` still sends `Students` (the other direction); a form on `/students/{id}` whose
  route pattern itself changes under (g) sends neither. This replaces the accepted-limit sentence
  of (l) for per-record screens only: a name in an aria-derived label, or in a short select's
  options, is still not covered.
- **Out of scope here:** guidance ordering (`crawl-guidance.md`) is a separate provider use; X19 does
  not widen it and each run uses its own provider chain.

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

- **(h) The ISO-date exemption is for real dates only (AT-1449).** `serves:` O7. A value of the
  shape `dddd-dd-dd` is left alone only when it is a valid calendar date (year 1900 to 2100, month
  01 to 12, a day that exists in that month); `9123-45-67` and `1234-56-78` (8 digits, dialable in
  SG and HK) are zeroed by (g)'s rule like any other 8-digit run. **Falsifiable:** `2026-11-14`
  and `2024-02-29` stay; `2026-13-40`, `2025-02-29`, `9123-45-67` and `1234-56-78` become eight
  zeros with their separators handled as (g).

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
  `photo.png`, `notes.txt`, `data.csv`) are not rewritten.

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
**Verify (grep over a stubbed crawl's typed edges):** no email outside `autotester.invalid`, no
dialable number, no value longer than its field's `maxlength`.

## What changed
- `src/autotester/stages/synthetic_guards.py` (new, 300 lines, no `noqa`, ASCII only): `extra_mask` / `mask_outbound` (six AT-1436 forms), `is_name_shaped` / `is_per_record` / `screen_label` (X19(n)), `zero_digits`, `rewrite_hosts`, `has_markup`, `decode_all` (AT-1449). Pure functions; imports `core.redact.mask_pii`, never edits it.
- `src/autotester/stages/synthetic_values.py` (297 lines): drops `_URL`, `_DIGITS`, `_zeros` and the `mask_pii` import; `_sendable` and `_payload` judge by `guards.mask_outbound`; `_payload` sends `guards.screen_label(title, url_template, scrub)`; `form_values` takes `url_template`; `_guard_text` runs `has_markup`, then `rewrite_hosts`, `zero_digits`.
- `src/autotester/stages/explore_typing.py` (246 lines): `_form_plan` passes `node.url_template` to `form_values`; fix cycle 1 (X20(l)): the FILL path replaces a planned value holding `{{` with `synthetic_value(...)`.
- `src/autotester/stages/explore_replay.py` (255 lines, fix cycle 1, X20(l)): `_issue` refuses to re-issue a recorded value holding `{{`.
- fix cycle 1 (D-137 amendments): `synthetic_guards.py` gains the ISO-date join rule (X20(h)), the extra separators `, ; | * \ x X` (X20(g)), decoded address forms `%40`, `\x40`, `&#64;`, full-width at sign (X20(a)), the 200-character cap `MAX_TYPED`/`cap_for` (X20(c)), IDN hosts and the ideographic full stop (X20(i)), the `Label: Name` title and the `{slug}` route (X19(n)); `synthetic_values.py::guard_value` has a last-step `{{` gate and `_cached` treats a row holding `{{` as a miss (X20(l)).
- `tests/test_crawl_values_privacy.py` (1 line; fix cycle 1 renames the test to `test_a_name_shaped_title_is_withheld_but_a_name_in_a_field_name_or_select_option_is_sent`, it never said what it asserted): the pinned X19(l) test now expects the name-shaped title not to be sent (`screen_title == ""`, X19(n)), which is the contract's amended X19(l).
- `tests/test_explore_ai_values_hardening.py` (1 line, 1c6a2159): the `SimpleNamespace` stand-in node gains `url_template=""` (it lacked the field the call site now reads; the real node has it).
- tests (new): `tests/test_synthetic_guards_mask.py` (257 lines: X19(m) with exact expected outputs, X19(n) label/slug/whole-word, wiring), `tests/test_synthetic_guards_values.py` (280 lines: X20(a), (c), (g)-(k)), `tests/test_synthetic_guards_secret.py` (164 lines: X20(l)), `tests/test_synthetic_guards_wire.py` (100 lines, new in cycle 2: X19(c) title/route opener, X19(g)/(k) one test per role, X20(a) local part kept, source ASCII with no noqa), `tests/test_synthetic_guards_route.py` (105 lines, new in cycle 2: X19(n) route segments, the contract's worked examples).
- `docs/MAP.md`: regenerated by `autotester map` (one row for the new module).
- cycle 2 (review of 38818873 and the 0258969f contract amendment): `synthetic_guards.py` drops its file-level `noqa: RUF001` (look-alikes are `\uXXXX` escapes), `screen_label` withholds a title or route holding `{{` (X19(c)), `route_pattern` judges the route segment by segment (X19(n): (A) two name words, (B) last segment with a letter and a digit or joiner; a `{...}` segment kept; the result still passes the outbound mask), `is_per_record` and `is_name_shaped` merged with their helpers to make room; `synthetic_values.py::_sendable` judges a field by its options, not by `role == combobox` (X19(g)/(k)); the `_ask` post-filter that rewrote a reply holding `{{` is removed so the one check is `guard_value`'s last step (X20(l)), and the test of that filter with it.
- cycle 2, reverted: the digit rule on an email reply's local part. X20(a) as amended says a reply `9876543210@gmail.com` is typed `9876543210@autotester.invalid` and keeps the local part, so `tests/test_synthetic_guards_wire.py::test_a_an_email_field_keeps_the_local_part_and_ends_on_the_fake_domain` pins that.
- cycle 2, X20(l) tests: `test_l_a_reply_that_decodes_to_an_opener_is_not_typed` passed with the gate deleted (nothing there decodes) and the email-field line of `test_l_the_check_is_last...` could not hold `{{`; both are removed, and `test_l_a_decoded_address_beside_an_opener_still_stops_at_the_gate` (4 cases where the opener only appears after decoding) replaces them. Each listed X20(l) case goes red under one deletion: reply cases and the order case under the gate (`l_gate`, `l_first`), the cache case under the cache-miss rule (`l_cache`), the replayed value under the `_issue` refusal. The crawl-level cache and reply tests are integration checks that stay green under any single deletion (two layers hold) and are labelled as such.
- falsified (unchanged): `src/autotester/core/redact.py` (X19(l): the mutation lives in a copy; the file is not in this diff)

## Verification scope
Policy-Version: proportional-verification/2026-11-22.18
Tier: L (the outbound mask and the typed-value guards are the student-data egress boundary; dual check)
Round: 7 files, 8 criteria, est 60 min - one new module, two call-site edits, two new test files, one pinned test amended
Owners: OG-GUARDS
Base / checked state: a480abbc / 1c6a2159, clean tree
Gate answers: D-137 item 4 (module approved); qa/gates/write-policy-tier.md and the X19/X20 privacy invariants held (no value is sent that the mask changes).
Affected tests / full-suite trigger: the 13 files in Pre-check[X20(k)] (the two new files plus every existing synthetic-form, explore-ai-values, explore-typing, replay and entry-values file); the builder ran no full suite. Sibling `core/redact.py::mask_pii` has other callers: not changed, byte-identical (X19(l)).
Tests[X19(l)]: tests/test_synthetic_guards_mask.py::test_m_mask_pii_itself_is_byte_unchanged_for_these_forms; tests/test_crawl_values_privacy.py::test_a_name_with_no_email_phone_or_name_field_shape_is_sent_as_it_is (pinned, amended in place to the X19(n) outcome) - `mask_pii` byte-unchanged and the name-shaped title not sent
Tests[X19(m)]: tests/test_synthetic_guards_mask.py::test_m1..test_m6 (one family per form, masked in the outbound text AND absent from the provider prompt) and ::test_m_the_other_direction_nothing_innocent_changes
Tests[X19(n)]: tests/test_synthetic_guards_mask.py::test_n_* (route pattern sent, name not; name-shaped title alone; other screens keep the title; changed pattern sends neither; no route given), tests/test_synthetic_guards_route.py::test_n_* (the contract's worked examples, the other direction, (A) and (B), the stated one-word limit, the outbound mask on the rewritten route) plus the crawl wiring test
Tests[X19(c)]: tests/test_synthetic_guards_wire.py::test_c_* (a title or route holding `{{` is sent empty and the call still happens; single braces and `{id}` are sent)
Tests[X19(g)]: tests/test_synthetic_guards_wire.py::test_k_a_select_by_role_override_follows_the_same_rules (an option the mask changes, per role)
Tests[X19(k)]: tests/test_synthetic_guards_wire.py::test_k_* (combobox, listbox, menu, textbox, button: 21 options, a masked option, person labels leave the prompt; 20 options and five Grade options stay in)
Tests[X20(g)]: tests/test_synthetic_guards_values.py::test_g_* (every separator family, Unicode digits, any grouping, the unchanged short runs, maxlength)
Tests[X20(h)]: tests/test_synthetic_guards_values.py::test_h_* (valid calendar dates stay, impossible or out-of-range ones are zeroed)
Tests[X20(i)]: tests/test_synthetic_guards_values.py::test_i_* (15 URL forms, mailto/javascript/data, the not-rewritten list)
Tests[X20(j)]: tests/test_synthetic_guards_values.py::test_j_* (12 encoded forms to the rule value, bare & and % unchanged, other guards after)
Tests[X20(a)]: tests/test_synthetic_guards_values.py::test_a_* (encoded address forms `%40`, `\x40`, `&#64;`, full-width at sign are rewritten onto autotester.invalid)
Tests[X20(c)]: tests/test_synthetic_guards_values.py::test_c_* (200-character cap when no maxlength or a larger one)
Tests[X20(l)]: tests/test_synthetic_guards_secret.py::* (model reply, per-form cache, replay and the typing seam never carry `{{`; a cache row with `{{` is a miss; the login case still fills its own secrets)
Tests[X20(k)]: tests/test_synthetic_guards_values.py::test_k_* (module size, one-job docstring, guard_value uses the module) and the wiring tests ::test_x20_* in the mask file
Sibling: src/autotester/core/redact.py:mask_pii - not affected because the extra forms live in synthetic_guards.py and the file is byte-unchanged (guarded by the X19(l) test)
Falsification[X19(l)]: copy-mutant in scratchpad/fals (outside the worktree), same node(s) before and after - core/redact.py::mask_pii gains `re.sub(r"\d{5}/\d{5}", "<phone>", text)` (a mask_pii edit): green 1 passed -> red 1 failed -> restored green 1 passed
Falsification[X19(m)]: copy-mutant in scratchpad/fals (outside the worktree), same node(s) before and after - `_mask_spaced` returns its input: green 3 passed -> red 3 failed -> restored green 3 passed; `_mask_slashed` returns its input: green 3 passed -> red 3 failed -> restored green 3 passed; `_strip_format` returns its input: green 9 passed -> red 5 failed -> restored green 9 passed; `_mask_00` returns its input: green 3 passed -> red 3 failed -> restored green 3 passed; `_join_spaced_at` returns its input: green 3 passed -> red 3 failed -> restored green 3 passed; `_unescape_entities` returns its input: green 3 passed -> red 3 failed -> restored green 3 passed
Falsification[X19(n)]: copy-mutant in scratchpad/fals (outside the worktree), same node(s) before and after - `is_per_record` returns False (title always sent): green 2 passed -> red 2 failed -> restored green 2 passed
Falsification[X20(g)]: copy-mutant in scratchpad/fals (outside the worktree), same node(s) before and after - `_SEPARATORS = frozenset("()-")` (only the old separators): green 4 passed -> red 4 failed -> restored green 4 passed
Falsification[X20(h)]: copy-mutant in scratchpad/fals (outside the worktree), same node(s) before and after - `_valid_date` returns True (every date-shaped value exempt): green 6 passed -> red 6 failed -> restored green 6 passed
Falsification[X20(i)]: copy-mutant in scratchpad/fals (outside the worktree), same node(s) before and after - `_rewrite` drops the `_DOMAIN.sub` step (bare hosts stay): green 15 passed -> red 7 failed -> restored green 15 passed
Falsification[X20(j)]: copy-mutant in scratchpad/fals (outside the worktree), same node(s) before and after - `has_markup` checks only raw `<`/`>` (decoding removed): green 12 passed -> red 10 failed -> restored green 12 passed
Falsification[X20(k)]: copy-mutant in scratchpad/fals (outside the worktree), same node(s) before and after - `_guard_text` stops calling `guards.zero_digits` (the guard no longer runs where it is wired): green 1 passed -> red 1 failed -> restored green 1 passed
Pre-check[X19(c)]: b0d41eba uv run pytest tests/test_synthetic_guards_wire.py -k test_c_ -> 9 passed, 44 deselected blobs=tests/test_synthetic_guards_wire.py:c6cec46,src/synthetic_guards.py:7ae4246,src/synthetic_values.py:44dc9c8
Pre-check[X19(g)]: b0d41eba uv run pytest tests/test_synthetic_guards_wire.py -k test_k_a_select_by_role_override -> 30 passed, 23 deselected blobs=tests/test_synthetic_guards_wire.py:c6cec46,src/synthetic_guards.py:7ae4246,src/synthetic_values.py:44dc9c8
Pre-check[X19(k)]: b0d41eba uv run pytest tests/test_synthetic_guards_wire.py -k test_k_ -> 39 passed, 14 deselected blobs=tests/test_synthetic_guards_wire.py:c6cec46,src/synthetic_guards.py:7ae4246,src/synthetic_values.py:44dc9c8
Pre-check[X19(l)]: b0d41eba uv run pytest tests/test_synthetic_guards_mask.py::test_m_mask_pii_itself_is_byte_unchanged_for_these_forms tests/test_crawl_values_privacy.py -> 42 passed blobs=tests/test_synthetic_guards_mask.py:1d81e54,tests/test_crawl_values_privacy.py:5a0f6c8,src/synthetic_guards.py:7ae4246,src/synthetic_values.py:44dc9c8
Pre-check[X19(m)]: b0d41eba uv run pytest tests/test_synthetic_guards_mask.py -k test_m -> 37 passed, 32 deselected blobs=tests/test_synthetic_guards_mask.py:1d81e54,src/synthetic_guards.py:7ae4246,src/synthetic_values.py:44dc9c8
Pre-check[X19(n)]: b0d41eba uv run pytest tests/test_synthetic_guards_mask.py tests/test_synthetic_guards_route.py -k test_n_ -> 57 passed, 39 deselected blobs=tests/test_synthetic_guards_mask.py:1d81e54,tests/test_synthetic_guards_route.py:910cc9d,src/synthetic_guards.py:7ae4246,src/synthetic_values.py:44dc9c8
Pre-check[X20(a)]: b0d41eba uv run pytest tests/test_synthetic_guards_values.py tests/test_synthetic_guards_wire.py -k test_a_ -> 24 passed, 194 deselected blobs=tests/test_synthetic_guards_values.py:3a0cde7,tests/test_synthetic_guards_wire.py:c6cec46,src/synthetic_guards.py:7ae4246,src/synthetic_values.py:44dc9c8
Pre-check[X20(c)]: b0d41eba uv run pytest tests/test_synthetic_guards_values.py -k test_c_ -> 6 passed, 159 deselected blobs=tests/test_synthetic_guards_values.py:3a0cde7,src/synthetic_guards.py:7ae4246,src/synthetic_values.py:44dc9c8
Pre-check[X20(g)]: b0d41eba uv run pytest tests/test_synthetic_guards_values.py -k test_g_ -> 49 passed, 116 deselected blobs=tests/test_synthetic_guards_values.py:3a0cde7,src/synthetic_guards.py:7ae4246,src/synthetic_values.py:44dc9c8
Pre-check[X20(h)]: b0d41eba uv run pytest tests/test_synthetic_guards_values.py -k test_h_ -> 26 passed, 139 deselected blobs=tests/test_synthetic_guards_values.py:3a0cde7,src/synthetic_guards.py:7ae4246,src/synthetic_values.py:44dc9c8
Pre-check[X20(i)]: b0d41eba uv run pytest tests/test_synthetic_guards_values.py -k test_i_ -> 43 passed, 122 deselected blobs=tests/test_synthetic_guards_values.py:3a0cde7,src/synthetic_guards.py:7ae4246,src/synthetic_values.py:44dc9c8
Pre-check[X20(j)]: b0d41eba uv run pytest tests/test_synthetic_guards_values.py -k test_j_ -> 19 passed, 146 deselected blobs=tests/test_synthetic_guards_values.py:3a0cde7,src/synthetic_guards.py:7ae4246,src/synthetic_values.py:44dc9c8
Pre-check[X20(k)]: b0d41eba uv run pytest tests/test_synthetic_guards_values.py tests/test_synthetic_guards_wire.py -k "test_k_ or ascii" -> 42 passed, 176 deselected blobs=tests/test_synthetic_guards_values.py:3a0cde7,tests/test_synthetic_guards_wire.py:c6cec46,src/synthetic_guards.py:7ae4246,src/synthetic_values.py:44dc9c8
Pre-check[X20(l)]: b0d41eba uv run pytest tests/test_synthetic_guards_secret.py -> 27 passed blobs=tests/test_synthetic_guards_secret.py:a3b8312,src/synthetic_guards.py:7ae4246,src/synthetic_values.py:44dc9c8
Pre-check[covering]: b0d41eba uv run pytest tests/test_crawl_entry_values.py tests/test_explore_ai_values.py tests/test_explore_ai_values_hardening.py tests/test_explore_ai_values_store.py tests/test_explore_replay.py tests/test_explore_typing.py tests/test_explore_typing_consent.py tests/test_explore_typing_guards.py tests/test_explore_typing_input_type.py tests/test_synthetic_form_guards.py tests/test_synthetic_form_hardening.py tests/test_synthetic_form_values.py -> 183 passed (one process, no full suite)
Pre-check[ruff]: b0d41eba uv run ruff check src tests scripts -> All checks passed!
Pre-check[doctor]: b0d41eba uv run autotester doctor -> 2 violations, both docs/SNAPSHOT.md (stale-generated and stale-committed; a generated file this unit does not touch, drifted on master); docs/MAP.md regenerated and committed
Falsification[X19(m) cycle 1]: in-memory plugin mutants (scratchpad/mut.py, nothing in the worktree), same nodes before and after - `_MASKS` without `_mask_spaced`, without `_mask_slashed`, without `_mask_00`; `_NORMALISE` without `_strip_format`, `_unescape_entities` or `_join_spaced_at`: each goes red (e.g. m3 -> 6 failed, 5 passed), restored green
Falsification[X19(n) cycle 1]: `_NAME_LEAD` reduced to Edit/View/... (label rule removed) -> red; `slug_route` returns "" -> red; restored green
Falsification[X20(g)/(a)/(c)/(i) cycle 1]: `_JOINERS = frozenset()` -> red; `decode_address` identity -> red; `MAX_TYPED = 10**6` -> red; `_DOMAIN` limited to ASCII -> red (8 failed, 1 passed); restored green
Falsification[X20(l)]: `guard_value` replaced by `_guard` (no `{{` gate) -> red; restored green
Falsification[X20(h) cycle 1]: no mutation run (the join tests were red before the fix, green after); a checker should mutate `_atom`/`_date_end`
Falsification[X20(h) cycle 2 close-out]: the gap above is closed by checker A (`qa/verdicts/synthetic-guards.md`), mutant `h20` (ISO-date check by year digits only): 26 passed -> 2 failed (test_h_anything_else_of_that_shape_is_zeroed[2026-13-40]) -> 26 passed restored
Falsification[cycle 2]: in-memory plugin mutants (scratchpad/mut.py), same nodes before and after - `screen_label` without the `{{` check (c_open): 7 failed, 2 passed; `_sendable` back to `role != combobox` (k_role): 24 failed; `route_pattern` returns the route (n_all): 14 failed, 13 passed; (A) off (n_A): 5 failed; (B) joiner off (n_B): 5 failed; `guard_value` gate deleted (l_gate): 16 failed; `_cached` accepts a `{{` row (l_cache): 1 failed; the gate run first on the raw value (l_first): 2 failed (the two cases where decoding exposes the opener); a raw look-alike character and a noqa line added to the source: the ASCII test fails (1 failed, restored 1 passed); each restored green
mutant-cap-raise: X19(m) names six independent bypass forms, each with its own guard function, so each needs its own isolating mutant (6); X19(l), X19(n) and X20(g)-(k) take one each (7): 13 in all, none redundant
Note: the first single-process run of the 13 affected files at 7b9d41b2 had one failing existing test (a stand-in node without url_template in test_explore_ai_values_hardening.py); fixed in 1c6a2159 (test-only) and that file re-run alone: 11 passed. Pre-check lines for X19(l)-(n) and X20(g)-(j) ran at 7b9d41b2; their src and test blobs are identical at 1c6a2159 (the fix touches one unrelated test file).
Note (fix cycle 2): the Pre-check lines ran at code commit b0d41eba; the manifest commit that follows touches only this file. Fix 5 of the coordinator's list (digit rule on an email local part) was reverted, see What changed. `autotester doctor`: 2 violations, both docs/SNAPSHOT.md (stale-generated and stale-committed; a generated file this unit does not touch, drifted on master); docs/MAP.md regenerated and committed.
Metrics: start=2026-11-22T08:30:00Z end=2026-11-22T14:00:00Z wall_min=330 agent_min=unavailable blocked_min=0 suite_runs=0 repeat_runs=2 mutations=13 cycle=2 resumes=0 tokens=unavailable policy=proportional-verification/2026-11-22.18 lane=normal check_s=unavailable mutants=13 defects_unit=0 defects_6c=0

## How to verify (commands + expected)
- `uv run pytest tests/test_synthetic_guards_mask.py tests/test_synthetic_guards_values.py tests/test_crawl_values_privacy.py` -> expected: all passed (see the Pre-check lines for counts).
- `uv run pytest tests/test_synthetic_form_guards.py tests/test_synthetic_form_hardening.py tests/test_synthetic_form_values.py tests/test_explore_ai_values.py tests/test_explore_ai_values_hardening.py tests/test_explore_ai_values_store.py tests/test_explore_typing.py tests/test_explore_typing_guards.py tests/test_explore_replay.py tests/test_crawl_entry_values.py` -> expected: all passed (existing synthetic-form / explore tests unchanged).
- `uv run ruff check src tests scripts` -> expected: All checks passed.
- `uv run autotester doctor` -> expected: no violations (docs/MAP.md regenerated).

## Actual outputs (from maker's own run)
- X19(l): 2 passed, 1 warning in 15.86s
- X19(m): 33 passed, 16 deselected, 1 warning in 6.25s
- X19(n): 14 passed, 35 deselected, 1 warning in 31.39s
- X20(g): 34 passed, 61 deselected, 1 warning in 32.14s
- X20(h): 10 passed, 85 deselected, 1 warning in 29.10s
- X20(i): 30 passed, 65 deselected, 1 warning in 27.29s
- X20(j): 19 passed, 76 deselected, 1 warning in 46.43s
- X20(k): 350 passed across 13 files (per-file runs)

## Capability coverage (each new claim -> its isolating falsification)
| Criterion | capability | the check that covers it | the falsifying edit | observed |
|---|---|---|---|---|
| X19(l) | mask_pii is byte-unchanged; extra forms live in the new module | tests/test_synthetic_guards_mask.py::test_m_mask_pii_itself_is_byte_unchanged_for_these_forms | core/redact.py::mask_pii gains `re.sub(r"\d{5}/\d{5}", "<phone>", text)` (a mask_pii edit) | [X19(l)] before `1 passed`, after `1 failed` (E       AssertionError: assert ('<phone>' == '98765/43210'), restored `1 passed` |
| X19(m) | six bypass forms masked in the outbound text and absent from the prompt | tests/test_synthetic_guards_mask.py::test_m1_a_phone_split_4_4_2_or_2_4_4_is_masked; tests/test_synthetic_guards_mask.py::test_m2_a_phone_with_slash_or_underscore_groups_is_masked; tests/test_synthetic_guards_mask.py::test_m3_zero_width_characters_inside_a_phone_are_masked; tests/test_synthetic_guards_mask.py::test_m3_zero_width_characters_inside_an_address_are_masked; tests/test_synthetic_guards_mask.py::test_m4_a_phone_with_a_00_prefix_is_masked_whole; tests/test_synthetic_guards_mask.py::test_m5_an_address_with_spaces_around_the_at_sign_is_masked; tests/test_synthetic_guards_mask.py::test_m6_an_address_with_an_entity_at_sign_is_masked | `_mask_spaced` returns its input; `_mask_slashed` returns its input; `_strip_format` returns its input; `_mask_00` returns its input; `_join_spaced_at` returns its input; `_unescape_entities` returns its input | [X19(m)-1] before `3 passed`, after `3 failed` (E       AssertionError: '9876 5432 10' must change under the outbound mask), restored `3 passed`; [X19(m)-2] before `3 passed`, after `3 failed` (E       AssertionError: '98765/43210' must change under the outbound mask), restored `3 passed`; [X19(m)-3] before `9 passed`, after `5 failed` (E       AssertionError: '98765\u200b43210' must change under the outbound mask), restored `9 passed`; [X19(m)-4] before `3 passed`, after `3 failed` (E       AssertionError: 0091 <phone>), restored `3 passed`; [X19(m)-5] before `3 passed`, after `3 failed` (E       AssertionError: 'priya @ gmail.com' must change under the outbound mask), restored `3 passed`; [X19(m)-6] before `3 passed`, after `3 failed` (E       AssertionError: 'priya&#64;gmail.com' must change under the outbound mask), restored `3 passed` |
| X19(n) | a per-record screen's title is not sent, its route pattern is | tests/test_synthetic_guards_mask.py::test_n_a_record_id_route_sends_the_pattern_and_not_the_name; tests/test_crawl_values_privacy.py::test_a_name_with_no_email_phone_or_name_field_shape_is_sent_as_it_is | `is_per_record` returns False (title always sent) | [X19(n)] before `2 passed`, after `2 failed` (E       AssertionError: assert 'Priya Sharma' == '/students/{id}'), restored `2 passed` |
| X20(g) | digit runs across separators and Unicode digits are zeroed | tests/test_synthetic_guards_values.py::test_g_dot_separator; tests/test_synthetic_guards_values.py::test_g_slash_and_underscore_separators | `_SEPARATORS = frozenset("()-")` (only the old separators) | [X20(g)] before `4 passed`, after `4 failed` (E       AssertionError: assert False), restored `4 passed` |
| X20(h) | only a valid calendar date (1900-2100) is exempt from zeroing | tests/test_synthetic_guards_values.py::test_h_anything_else_of_that_shape_is_zeroed | `_valid_date` returns True (every date-shaped value exempt) | [X20(h)] before `6 passed`, after `6 failed` (E       AssertionError: assert (False)), restored `6 passed` |
| X20(i) | every URL form ends on autotester.invalid | tests/test_synthetic_guards_values.py::test_i_every_url_form_ends_on_the_fake_host | `_rewrite` drops the `_DOMAIN.sub` step (bare hosts stay) | [X20(i)] before `15 passed`, after `7 failed` (E       AssertionError: ('example.com/pay', 'example.com/pay')), restored `15 passed` |
| X20(j) | encoded or raw markup yields the rule value | tests/test_synthetic_guards_values.py::test_j_encoded_or_raw_markup_yields_the_rule_value | `has_markup` checks only raw `<`/`>` (decoding removed) | [X20(j)] before `12 passed`, after `10 failed` (E       AssertionError: assert '&lt;script&g...t;/script&gt;' == 'AutoTester a...ed check ), restored `12 passed` |
| X20(k) | the guards live in synthetic_guards.py and run from guard_value | tests/test_synthetic_guards_values.py::test_k_guard_value_calls_the_module_not_a_copy | `_guard_text` stops calling `guards.zero_digits` (the guard no longer runs where it is wired) | [X20(k)] before `1 passed`, after `1 failed` (E       AssertionError: assert '98765.43210' == '0000000000'), restored `1 passed` |

## Live browser evidence
Not UI-touching - no surface changed: `src/autotester/stages/synthetic_guards.py` (pure functions), `stages/synthetic_values.py`, `stages/explore_typing.py` (one argument) and tests; no route, template or static asset.

Close-out: dual check PASS, cycle 2, code sha b0d41eba (head 0fbebdf9). Coordinator A: `qa/verdicts/synthetic-guards.md` (Cycle checked: 2); coordinator B: `qa/verdicts/synthetic-guards.b.md` (Cycle checked: 2). Both PASS, policy proportional-verification/2026-11-22.18.

## Status: checked-PASS
