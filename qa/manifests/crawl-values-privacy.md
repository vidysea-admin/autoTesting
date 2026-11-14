# Manifest - crawl-values-privacy (X19(g)-(l), X20(e); D-135 per-use approval and Umesh's standing rule on student data)

## Status: ready-for-check
**Fix cycle:** 0
**Contract:** qa/contracts/explore.md X19(g), X19(h), X19(i), X19(j), X19(k), X19(l) (added 2026-11-14) and X20(e) (restated 2026-11-14) at commit feb48d18 on master. The wording-only changes of that commit (X18(c), X18(e), X19(a), X19(b), X21(c), X22(b), X22(e), X25(d)) change no behaviour and are not claimed here.
Criteria: `x19g-mask`, `x19h-title`, `x19i-placeholder`, `x19j-name-label`, `x19k-selects`, `x19l-limits`, `x20e-per-edge-record`
**Issues addressed:** none
**Dual check:** required
dual-trigger: security src/autotester/stages/synthetic_values.py:206
**Persona walk:** skip (no screen, flow or navigation changes: one stage module and one replay module, no page markup, no CLI or route change)
**Executor:** claude-sonnet-subagent (first builder a07728f6, second builder: review fixes as tests and this manifest)
**Base SHA:** 62461002 (the crawl-ai-values close-out; worktree .worktrees/crawl-ai-values--engine, branch wave/crawl-ai-values--engine)
**Code SHA:** 1ff34cc1

## Criteria (acceptance criteria, verbatim from qa/contracts/explore.md at feb48d18)

### X19(g)-(l) — what the typed-value call may send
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
- **(l) Stated limits, not covered.** A pattern cannot find a person's name that has no email,
  phone or name-field shape: in a screen title, in an aria-derived name or label, or in the options
  of a short select whose label is not a person word. Those are sent as they are. The criterion
  makes no claim about them; `Redactor.scrub` plus `mask_pii` is the whole mask, with no new
  dependency.

### X20(e) — the per-edge record (restated 2026-11-14)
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

## What changed
First builder (a07728f6; the diff 62461002 to it):
- `src/autotester/stages/synthetic_values.py` (299 lines, was 297): `_sendable` judges every field by `mask_pii(scrub(t))`, `_payload` sends an empty string for a changed title or placeholder and returns the JSON string only, `_PERSON` and `MAX_OPTIONS` (20) decide a select, `_scrubber` gives the run redactor's `scrub`. The outbound body is built at line 206 (`body = {"screen_title": ..., "fields": rows}`) and the prompt is assembled and sent in `_ask` (lines 243-249, `assert_clean` then `provider.act`).
- `src/autotester/stages/explore_replay.py` (253 lines, was 251): `_persist` builds the whole `TypedValueRecord` and writes it through `explore_summary.scrubbed(rt, record)` inside the `try`; a failure is one `IssueKind.EVIDENCE` issue.
- `tests/test_crawl_values_privacy.py` (new) and one changed assertion in `tests/test_synthetic_form_hardening.py` (protected change, see below).

Second builder (1ff34cc1, the code SHA): no change under `src/`. The two reviews of a07728f6 (senior engineer: Approve; AI engineer: Warning, leaning Approve) found no criterion the code fails. Four test gaps they named, which would let a criterion be false while every test stayed green, are closed in `tests/test_crawl_values_privacy.py` (289 lines):
- `test_the_mask_is_judged_on_the_full_text_before_any_clip` (X19(g), "judged on the full text before any length clip"): an address after character 250 of a label, a placeholder and a title, and after character 120 of an option. Moving `_clip` ahead of `mask_pii` was green before; now red (mutant `gclip`).
- `test_each_person_word_alone_keeps_its_select_out` and `test_a_person_word_in_the_middle_of_a_word_does_not` (X19(k)(3)): `lead` was never hit alone (its only label also carried `owner`) and no test pinned the word-start rule. Mutants `klead` and `kword` are red.
- `test_a_declared_secret_in_a_title_or_option_and_a_pii_label_together` (X19(h), (j), (k)(1) with a redactor that has a declared secret): a title and an option holding a declared secret, plus a PII-labelled field, in one form; one call, title empty, the select and the labelled field out, the other field asked.
- `test_a_name_with_no_email_phone_or_name_field_shape_is_sent_as_it_is` (X19(l)): pins the stated limit as it is, so a later widening or narrowing shows. Mutant `l` is red.

**Protected change (the checker rules on it).** `tests/test_synthetic_form_hardening.py::test_a_title_with_a_name_and_email_is_masked_and_the_call_still_happens`: the assertion `"Welcome back" in p.prompts[0]` became `'"screen_title": ""' in p.prompts[0]`. The title there holds a declared secret and an address, so under X19(h) the whole title is sent empty and the old assertion cannot hold. The other assertions of that test (the call happens, the output, the name and address absent from the prompt) are unchanged. No skip, no xfail, no edit under qa/contracts.

**Findings not built (outside this unit, or beyond the contract as written):**
- `mask_pii` misses some spellings (digits split 4-4-2 or 2-4-4, separators `/` or `_`, zero-width characters, a `00` prefix, `priya @ gmail.com`, `priya&#64;gmail.com`): X19(g) defines the mask as `mask_pii(scrub(t))`; a stricter one needs a contract amendment.
- A select option picked for a person select that is skipped (the first option) is written to `typed_values.jsonl` unmasked by `mask_pii`: X20(e) asks for `scrubbed` (declared secrets) only.
- More person words (advisor, mentor, manager, staff, faculty, referred by) and a blanked title on a per-record URL: beyond the word list X19(k) names.
- X19(l) stated in a module docstring: `synthetic_values.py` has no room (299 of 300 lines).
- camelCase labels such as `teamLead` are not split by `_PERSON` (word start); `mask_name_value` splits camelCase for its own words only.
- A select whose label is a person word and also changed by `scrub` is dropped as one select, not by the whole-form fallback (nothing is sent either way).

**Tests (files):** `tests/test_crawl_values_privacy.py` (41 tests, new), `tests/test_synthetic_form_hardening.py` (32 tests, one assertion changed). Before the first builder's change, 27 of that file's first 31 tests were red; the 4 green were regression and positive controls.

**Contract and code disagreements:** none.

## Verification scope
Policy-Version: proportional-verification/2026-10-19.17
Tier: L (the outbound payload to the model provider is a security trigger: `synthetic_values.py` decides what text of a student-facing portal leaves the machine; plus the on-disk typed-value record)
Round: 4 files changed, 7 criteria, est 25 min - the first builder's diff 62461002..a07728f6 is 4 files (2 src edits, 1 new test file, 1 test edit); the second round adds 5 tests and no src change; the final-sha pre-check set is 4 two-file runs, 10 mutants of 2 src modules, one dual check
Owners: crawl-values-privacy (one branch, second builder repairing the first; no parallel group)
SERIAL: falsification waits on the committed code SHA; the checker waits on the manifest; tests run one pytest process at a time (machine low on memory, at most 2 files per call)
Base / checked state: 62461002 / 1ff34cc1
Gate answers: D-135 and Umesh's per-use approval cover form labels sent as product UI and nothing wider (X19(g) authority); `qa/gates/write-policy-tier.md` unchanged; Lab Protocol: no ARCHITECTURE.md or contracts edit, no enforcement path touched.
Affected tests / full-suite trigger: `tests/test_synthetic_form*.py`, `tests/test_explore_ai_values*.py`, `tests/test_explore_secret_scrubbing.py`, `tests/test_crawl_values_privacy.py` (every file that calls `synthetic_values.form_values` or `explore_replay._persist`), run in pairs; no full suite run (machine low on memory, policy .7); `tests/test_persona_diff_pipeline.py` and `tests/test_explore_completeness.py` not run, by instruction.
Metrics: start=2026-11-14T00:08:00Z end=2026-11-14T00:40:00Z wall_min=32 agent_min=unavailable blocked_min=0 suite_runs=0 repeat_runs=0 mutations=10 cycle=0 resumes=0 tokens=unavailable policy=proportional-verification/2026-10-19.17 check_s=unavailable mutants=10 defects_unit=0 defects_6c=0 tests=155 tests_min=2

## Pre-checks and tests (final code SHA 1ff34cc1; run from the worktree root with `-p no:cacheprovider` and `--basetemp` under the scratch folder, no `-q`)
Tests[x19g-mask]: tests/test_crawl_values_privacy.py::test_an_undeclared_email_name_phone_never_reach_the_prompt, ::test_the_mask_is_judged_on_the_full_text_before_any_clip — the first is the contract's own falsifiable fixture (stub provider, redactor with no declared secrets, title, placeholder and option); the second pins "judged on the full text before any length clip".
Pre-check[x19g-mask]: 1ff34cc1 uv run pytest tests/test_crawl_values_privacy.py tests/test_synthetic_form_hardening.py -o addopts= -> 73 passed t=6 blobs=tests/test_crawl_values_privacy.py:ffbc96a,tests/test_synthetic_form_hardening.py:c587328
Tests[x19h-title]: tests/test_crawl_values_privacy.py::test_a_title_that_changes_is_sent_empty_and_the_call_still_happens, ::test_a_title_that_does_not_change_is_sent_as_it_is; tests/test_synthetic_form_hardening.py::test_a_title_with_a_name_and_email_is_masked_and_the_call_still_happens — a changed title goes out empty and the call still happens, an unchanged one goes as it is; the hardening test pins the same on a declared-secret title (the protected change).
Pre-check[x19h-title]: 1ff34cc1 uv run pytest tests/test_crawl_values_privacy.py tests/test_synthetic_form_hardening.py -o addopts= -> 73 passed t=6 blobs=tests/test_crawl_values_privacy.py:ffbc96a,tests/test_synthetic_form_hardening.py:c587328
Tests[x19i-placeholder]: tests/test_crawl_values_privacy.py::test_a_placeholder_that_changes_goes_empty_and_its_field_is_still_asked, ::test_a_phone_number_in_a_placeholder_goes_empty_too — an address or a phone number in a placeholder is sent empty, the field's index stays in the prompt and its reply is typed.
Pre-check[x19i-placeholder]: 1ff34cc1 uv run pytest tests/test_crawl_values_privacy.py tests/test_synthetic_form_hardening.py -o addopts= -> 73 passed t=6 blobs=tests/test_crawl_values_privacy.py:ffbc96a,tests/test_synthetic_form_hardening.py:c587328
Tests[x19j-name-label]: tests/test_crawl_values_privacy.py::test_a_label_with_an_email_drops_that_field_alone, ::test_a_dropped_field_does_not_break_the_per_form_cache, ::test_a_name_with_a_phone_number_drops_that_field_and_an_only_field_makes_no_call, ::test_a_label_the_run_redactor_changes_still_takes_the_whole_form_out, ::test_a_declared_secret_in_a_title_or_option_and_a_pii_label_together; tests/test_synthetic_form_hardening.py::test_a_label_equal_to_a_secret_value_keeps_the_provider_out_and_types_rule_values — the contract's falsifiable form (one call, only the second field named, the same form twice makes one call), the no-call case, and the whole-form fallback for a declared secret that the criterion says stays.
Pre-check[x19j-name-label]: 1ff34cc1 uv run pytest tests/test_crawl_values_privacy.py tests/test_synthetic_form_hardening.py -o addopts= -> 73 passed t=6 blobs=tests/test_crawl_values_privacy.py:ffbc96a,tests/test_synthetic_form_hardening.py:c587328
Tests[x19k-selects]: tests/test_crawl_values_privacy.py::test_a_select_with_an_option_that_changes_is_not_asked, ::test_a_select_with_twenty_one_options_is_not_asked_and_twenty_stay_in, ::test_a_select_labelled_for_a_person_is_not_asked, ::test_a_select_whose_name_is_the_person_word_is_not_asked, ::test_each_person_word_alone_keeps_its_select_out, ::test_a_person_word_in_the_middle_of_a_word_does_not, ::test_a_short_select_with_a_plain_label_is_still_asked — each of the three causes alone, 20 in and 21 out, every listed person word, the word-start rule, and the Grade positive control.
Pre-check[x19k-selects]: 1ff34cc1 uv run pytest tests/test_crawl_values_privacy.py tests/test_synthetic_form_hardening.py -o addopts= -> 73 passed t=6 blobs=tests/test_crawl_values_privacy.py:ffbc96a,tests/test_synthetic_form_hardening.py:c587328
Tests[x19l-limits]: tests/test_crawl_values_privacy.py::test_a_name_with_no_email_phone_or_name_field_shape_is_sent_as_it_is — the criterion makes no claim for such texts and says they are sent as they are; the test pins exactly that, so a silent change of the limit in either direction is red.
Pre-check[x19l-limits]: 1ff34cc1 uv run pytest tests/test_crawl_values_privacy.py tests/test_synthetic_form_hardening.py -o addopts= -> 73 passed t=6 blobs=tests/test_crawl_values_privacy.py:ffbc96a,tests/test_synthetic_form_hardening.py:c587328
Tests[x20e-per-edge-record]: tests/test_crawl_values_privacy.py::test_a_selector_with_a_declared_secret_is_masked_on_disk_but_typed_as_it_is, ::test_a_failing_add_typed_value_is_one_issue_and_the_typed_action_stands, ::test_a_record_that_cannot_be_built_is_the_same_issue_and_the_action_stands; tests/test_explore_ai_values_hardening.py::test_the_per_edge_record_is_on_disk_post_guard_and_reads_back — the scrub path and both halves of the failure-to-record path, plus the phone marker, the post-guard value and the read back through the store.
Pre-check[x20e-per-edge-record]: 1ff34cc1 uv run pytest tests/test_crawl_values_privacy.py tests/test_synthetic_form_hardening.py -o addopts= -> 73 passed t=6 blobs=tests/test_crawl_values_privacy.py:ffbc96a,tests/test_synthetic_form_hardening.py:c587328
Pre-check[x20e-per-edge-record]: 1ff34cc1 uv run pytest tests/test_explore_ai_values_hardening.py tests/test_explore_ai_values.py -o addopts= -> 24 passed t=51 blobs=tests/test_explore_ai_values_hardening.py:0a23a91,tests/test_explore_ai_values.py:180141a

Same SHA, not tagged to a criterion: `uv run pytest tests/test_synthetic_form_values.py tests/test_synthetic_form_guards.py -o addopts=` -> 48 passed; `uv run pytest tests/test_explore_ai_values_store.py tests/test_explore_secret_scrubbing.py -o addopts=` -> 10 passed; `uv run ruff check src tests scripts` -> All checks passed; `uv run autotester doctor` -> only the two docs/SNAPSHOT.md violations (stale-generated, stale-committed), not this unit's.

## Capability coverage (each criterion -> its isolating falsification; each mutant is a copy of `src/autotester` under the scratch folder `bld-w7b/mut/<name>/`, run with PYTHONPATH on it and the mutated module's `__file__` printed before and after, never in the worktree)

| Criterion | the check that covers it | the falsifying edit | observed (runner output, same node id) |
|---|---|---|---|
| x19g-mask | `test_an_undeclared_email_name_phone_never_reach_the_prompt` | mutant `g`: `mask_pii` made the identity in `synthetic_values.py` | before `73 passed`; after `10 failed, 63 passed`, including this node id; restored `73 passed` |
| x19g-mask | `test_the_mask_is_judged_on_the_full_text_before_any_clip` | mutant `gclip`: `_payload` tests `mask_pii(_clip(text))` | before `41 passed` (the file); after `1 failed, 40 passed`, this node id; restored `41 passed` |
| x19h-title | `test_a_title_that_changes_is_sent_empty_and_the_call_still_happens` | mutant `h`: a changed title sent as `scrub(title)` instead of empty | before `73 passed`; after `5 failed, 68 passed`, including this node id and the hardening title test; restored `73 passed` |
| x19i-placeholder | `test_a_placeholder_that_changes_goes_empty_and_its_field_is_still_asked` | mutant `i`: `_sendable` also judges the placeholder, so the field is dropped | before `73 passed`; after `4 failed, 69 passed`, including this node id; restored `73 passed` |
| x19j-name-label | `test_a_label_with_an_email_drops_that_field_alone` | mutant `j`: the name and label drop in `_sendable` replaced by `False` | before `73 passed`; after `5 failed, 68 passed`, including this node id and the cache test; restored `73 passed` |
| x19k-selects | `test_a_select_with_an_option_that_changes_is_not_asked` | mutant `k1`: the option check in `_sendable` replaced by `True` | before `73 passed`; after `5 failed, 68 passed`, including this node id; restored `73 passed` |
| x19k-selects | `test_a_select_with_twenty_one_options_is_not_asked_and_twenty_stay_in` | `MAX_OPTIONS` 20 becomes 50 (first builder's mutant, `src/` unchanged since, run at a07728f6) | before `63 passed`; after `1 failed`, this node id; restored `63 passed` |
| x19k-selects | `test_each_person_word_alone_keeps_its_select_out[Lead source]` | mutant `klead`: `lead` removed from `_PERSON` | before `73 passed`; after `1 failed, 72 passed`, this node id; restored `73 passed` |
| x19k-selects | `test_a_person_word_in_the_middle_of_a_word_does_not` | mutant `kword`: the word-start lookbehind removed from `_PERSON` | before `73 passed`; after `3 failed, 70 passed`, this node id with three parameters; restored `73 passed` |
| x19l-limits | `test_a_name_with_no_email_phone_or_name_field_shape_is_sent_as_it_is` | mutant `l`: a title of two capitalised words blanked (the limit narrowed) | before `73 passed`; after `1 failed, 72 passed`, this node id; restored `73 passed` |
| x20e-per-edge-record | `test_a_selector_with_a_declared_secret_is_masked_on_disk_but_typed_as_it_is` | mutant `es`: `_persist` writes the record without `explore_summary.scrubbed` | before `73 passed`; after `2 failed, 71 passed`, this node id and the cannot-be-built test; restored `73 passed` |
| x20e-per-edge-record | `test_a_failing_add_typed_value_is_one_issue_and_the_typed_action_stands` | `_persist`'s `except Exception` becomes `except KeyError` (first builder's mutant, `explore_replay.py` unchanged since, run at a07728f6) | before `63 passed`; after `2 failed`, this node id; restored `63 passed` |

Ten mutants were run by this builder (`g`, `gclip`, `h`, `i`, `j`, `k1`, `klead`, `kword`, `l`, `es`); two rows reuse the first builder's lines because neither the mutated module nor the test changed after them.

## Live browser evidence
None (stub-proven: a stub provider, a stub or empty redactor and the fake site, no key, no network, no browser).

## How to verify (commands + expected; from the worktree root, two test files per call, never the full suite)
- `uv run pytest tests/test_crawl_values_privacy.py tests/test_synthetic_form_hardening.py -o addopts=` -> 73 passed (X19(g)-(l), X20(e)).
- `uv run pytest tests/test_explore_ai_values_hardening.py tests/test_explore_ai_values.py -o addopts=` -> 24 passed (X20(e) phone marker, read back).
- `uv run pytest tests/test_synthetic_form_values.py tests/test_synthetic_form_guards.py -o addopts=` -> 48 passed.
- `uv run pytest tests/test_explore_ai_values_store.py tests/test_explore_secret_scrubbing.py -o addopts=` -> 10 passed.
- `uv run ruff check src tests scripts` -> All checks passed.
- `uv run autotester doctor` -> only the SNAPSHOT.md drift.
- `node C:/Users/Lenovo/.claude/skills/maker/tools/tick.mjs --lint-manifest qa/manifests/crawl-values-privacy.md` -> no output, exit 0.
