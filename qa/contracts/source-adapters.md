# Contract — SOURCE ADAPTERS (T-162)

**Status:** ACTIVE — finalized 2026-09-22 by /checker (D-035), authorized by the T-162 gate
interview (`qa/gates/t162-contract-approval.md`, answered **(A)** by Umesh in chat 2026-09-21).
Phase-1a (the adapter seam + TEXT + DOC) is built and checker-PASSed against this contract
(`qa/verdicts/t162-source-adapters-1a.md`); AUDIO/DRIVE/EMAIL remain unbuilt fast-follow units.
**Covers:** goal task T-162 (multi-source adapters: Google Drive, video, audio, document,
email and text into one evidence model) — **phase 1: TEXT, DOC, AUDIO** (VIDEO exists,
T-060/T-131); **phase 2 (declared, fast-follow unit): DRIVE (OAuth device flow), EMAIL
(.eml/.mbox local files only).**
**Owner:** /checker. **Criticality:** CRITICAL — T-163 (orchestrator),
T-164..T-169 all sit behind this stage.
**Depends on:** `core-invariants.md` (all), `browser-and-secrets.md` B5-B9 (credentials
never reach a model/log/screenshot), `ingest.md` (the VIDEO half this extends, never
duplicates).

## Purpose

Any project's teaching material — typed text, an uploaded document, a voice note, a
screen recording, a Drive folder, an email thread — converges on ONE evidence model
(`Source`, already shipped in `schema/project.py`) with provenance, so the learn-or-
explore orchestrator (T-163) can consume every source kind through a single seam.
Adapters CONVERT; they never decide what the product is. Content-addressed (`sha256`)
dedupe: the same file uploaded twice is ONE Source.

## Phase-1 scope (build first)

| Kind | Input | Extraction path |
|---|---|---|
| `TEXT` | inline body / pasted text | stored verbatim on `Source.text`; no model call to register |
| `DOC` | .pdf/.docx/.md/.txt upload | text extraction (host-side, deterministic); Gemini only if pages are scanned images |
| `AUDIO` | .mp3/.wav/.m4a/.ogg/.opus | **Gemini-first** via the Provider seam (`providers/base.py`, Umesh's Gemini key; no new vendor); Track A3's `media/` probe+chunk reused; `media/transcribe.py` (Whisper) survives only as the no-API fallback |

## Criteria (checker to finalize wording at intake)

- **SA1 — One evidence model, no second store.** Every adapter converges on the existing
  `Source` model + `sources.jsonl` (C1/C3). New `SourceKind` values (`DRIVE`, `EMAIL`,
  plus `AUDIO` if absent at build time) are added to the enum in `schema/`, nowhere else.
- **SA2 — Content-addressed dedupe.** The same bytes registered twice is ONE Source
  (sha256); the UI says "already registered" instead of creating a duplicate row.
- **SA3 — Credentials never reach a model, log, or screenshot.** Drive OAuth refresh
  tokens are `SecretRef`s in the project `.env` (phase 2); email requires NO mailbox
  credentials in phase 1 (.eml/.mbox are local files). `assert_no_raw_secrets` gates any
  model call on extracted content.
- **SA4 — Extraction is provenance-tracked.** What the orchestrator later reads cites
  the Source id (and, for audio, the transcript segment) — same discipline as VIDEO's
  per-second SourceRefs.
- **SA5 — Degradation is honest, never silent.** No Gemini key -> audio falls back to
  Whisper with a note on the Source; an unreadable doc registers as a Source with an
  `extraction_error` note, never silently as empty text.
- **SA6 — A model may NAME, never DECIDE (D-017 boundary).** A model may summarise what
  a document says for the human; it may not choose which checks run or alter stored text.

## Phase-2 scope (declared now, built as a fast-follow unit)

- `DRIVE`: OAuth **device flow** (Umesh's answer #2) — interactive consent once, refresh
  token stored as a `SecretRef`; folder-scoped listing; every fetched file becomes a
  content-addressed DOC/VIDEO/AUDIO Source with its Drive id in `Source.url`.
- `EMAIL`: **.eml/.mbox local files only** (Umesh's answer #4); attachments extracted as
  DOC/VIDEO children; no IMAP/mailbox credential surface in this contract.

## Explicit no-fire list (do not raise these as findings)

- No IMAP/SMTP fetch, no mailbox credentials — phase 1 is local files only (gate answer #4).
- No service-account Drive auth — declined by Umesh (device flow chosen, answer #2).
- No Whisper replacement of Gemini for audio — Gemini-first is the recorded decision
  (answer #3); Whisper is the fallback, not a second competing path.
- The orchestrator (T-163) is NOT this contract — adapters produce Sources; what runs
  because of them is T-163's.

## Open questions for Umesh (blocking nothing else)

1. DOC text extraction library preference (pure-python vs a binary like pandoc) —
   default: stdlib-first (.md/.txt/.docx via zip+xml), no new heavyweight dependency.
2. Max upload size per Source (proposed: 200 MB; larger -> chunked like video already is).
3. Should TEXT sources be reviewable/editable in the UI before the orchestrator reads
   them (proposed: yes — the FlowSpec Review gate discipline, applied to Sources).

## Amendment log (append-only; git history is the version)

- 2026-09-22 · init · contract finalized from gate-A-approved DRAFT to ACTIVE (D-035), on the
  cycle-1 checker-PASS of `t162-source-adapters-1a` (the adapter seam + TEXT + DOC). No wording
  changed from the draft. AUDIO/DRIVE/EMAIL remain declared-but-unbuilt phase-2 scope. Verdict:
  `qa/verdicts/t162-source-adapters-1a.md`.
## 2026-10-15 completion amendment (D-099)

Owner authorization: Umesh approved the complete Ollama-first plan in chat
2026-10-15 and requested implementation through checker PASS. The clauses
below take precedence only on the named behavior; other criteria remain.

### SA7 — Complete registered-source dispatch and PDF evidence
All registered teaching material is dispatched by source type through the existing
Source/store seam: video, extracted document, text, local email content and existing
audio transcripts. Mixed inputs retain source provenance and never overwrite
APPROVED truth. Duplicate bytes remain idempotent under SA2. A registered but
unsupported/unreadable source must be reported, never silently omitted.
Searchable PDFs use host-side extraction; scanned pages use local OCR. Extracted
evidence retains page number, extraction method and available confidence, with
unknown confidence represented honestly. Corrupt/encrypted/unreadable inputs carry
explicit extraction errors; partial extraction identifies unprocessed pages.
The old DOC scanned-page Gemini requirement is replaced by local OCR. Existing
audio transcript/no-API fallback remains supported; this amendment does not require
an Ollama transcription endpoint or a replacement transcription engine. Any model
call uses the approved Provider/default policy; the old Gemini-first/no-Whisper-
replacement statements do not compel a non-Ollama call in the default application.
SA6 still holds: extraction does not autonomously decide which product checks run.
Verify text, scanned and mixed-page PDFs, explicit extraction failures, mixed-source
dispatch, provenance, dedupe and approved-spec protection using synthetic fixtures.

## 2026-10-15 provider policy amendment (D-101)

### SA8 — Supplied narration first, bounded Gemini audio fallback (D-101)
Use a supplied transcript first. If none is supplied and Ollama has no audio
capability, extract audio locally under explicit finite resource/time limits,
then use guarded Gemini audio transcription with the configured existing key.
Never auto-download a local ASR engine/model or silently invoke local ASR as this
fallback. Supplied transcript content remains authoritative evidence; generated
transcripts retain source/segment provenance and actual provider attribution.
Privacy refusal or global budget exhaustion stops the path without provider
fallback. Missing Gemini credentials, failed audio extraction, unsupported audio
or exhausted transcription produce explicit unavailable/incomplete narration,
never silent-content claims. Every physical request/retry is bounded and counted;
unknown usage remains unknown. SA7 PDF/local OCR and mixed-source rules are unchanged.
Verify supplied-transcript zero-call behavior, missing audio capability, bounded
extraction/transcription, missing key, no download/local-ASR invocation, sanitized
transport, provenance and prohibited privacy/global-budget fallback using fakes.

## 2026-10-18 read-only mailbox amendment (D-104, Group 11)

Owner authorization: D-104 (Umesh, 2026-10-17) opened the Group 11 build, and `docs/features/multi-role-platform/intent.md` records Umesh's
requirement that role mailboxes are read (answer 2 and the "Mailbox access is read-only" safety line). This clause takes precedence only on
the named behaviour: the Phase-2 EMAIL scope and the no-fire line "No IMAP/SMTP fetch, no mailbox credentials" describe the *EMAIL source
adapter* (local .eml/.mbox files) and stay true for it. The Group 11 mailbox oracle is a different consumer, not a `SourceKind`, and it
may read a mailbox over IMAP under SA9. SA3 is unchanged and is restated below as a floor.

### SA9 — Read-only IMAP mailbox access (Group 11, T-212)
- **Read-only.** The reader sends `EXAMINE` and `FETCH ... BODY.PEEK` only. It never sends `SELECT`, `STORE`, `COPY`, `MOVE`, `EXPUNGE`,
  `APPEND` or `DELETE`, and no message is marked read, moved or deleted. No SMTP and no sending of any kind.
- **Keys by name only, never a value.** The host, user and password are named by `SecretRef`-shaped keys (`^[A-Z][A-Z0-9_]*$`) resolved from the
  repo-root `.env` through `core/env.py::load_repo_env` at connect time. The key is declared in the project's `SecretRef[]`; a project resolves
  only the keys it declares. A value never appears in a model, `project.json`, a log, an exception message, a screenshot or any file under the
  run directory (SA3, core-invariants C5, `core.redact.assert_no_raw_secrets`).
- **Bounded.** Every fetch is bounded by a since-time, a recipient and a message cap, and by a connect/read timeout. Bodies pass `Redactor.scrub`
  before they are stored or compared; a credential-shaped token in a body is recorded as "present", never as its value.
- **Honest failure.** A missing key, a refused login, a timeout or an unreachable host is reported as `unavailable` with the reason; it is never
  read as "no message arrived" (an absent message is evidence only after a successful read of the whole window).
- Criteria for the oracle itself are MP16, MP17 and the gated live leg MP34 in `multi-role-platform.md`. Verify the command restriction with a
  fake IMAP server that records every command line; verify key handling by planting a canary value in a fixture `.env` and grepping the run
  directory and logs for it (empty).

Amendment-log line: 2026-10-18 · routine (add; strengthens SA3 for a new consumer, weakens nothing) · SA9 added · why: wave plan blocker "no IMAP in
source-adapters"; T-212 needs a contract anchor for read-only mailbox access. Not a CRITICAL amendment: it adds no write or outward-facing action
(read-only commands, no SMTP), keeps credentials key-only, and widens nothing in SA3.

## 2026-11-25 intake amendment (D-157, T-206): registered text and documents to the human review page

**Covers:** the production caller that SA7 left deferred. A registered TEXT or DOC source (a pasted briefing, an uploaded document) is taught
through the existing path to a run-specific DRAFT proposal a human reviews, from the web Sources page and from the CLI. Plan of record:
`.work/student-document-learning/.work/student-intake-plan.md` (sha256 `05049ff89b65cc0d134360a0a8f14defd8fdb8ad4385b2fd57ad677c96517ce9`, the
r4-revised text; D-157 cites the earlier hash `c7cb4c65...`, the text was revised after the entry was written). **Authority:** D-157 items 4 and 6
(Umesh, chat 2026-11-25), serving T-206 and T-165. **Criticality:** HIGH; **SA12 and SA15 are CRITICAL** (an operator upload and the secret guard on
pasted text; weakening either is a CRITICAL amendment). Tier L for the units that touch the upload route, the policy table or the secret guard
(security trigger, dual check). Judged on file-backed and fake-Mongo stores, stub providers and the FastAPI `TestClient`; SA18 is a visible-Chrome
acceptance on a loopback model. **Hosted acceptance is T-206's and is not claimed here; whether a background thread keeps CPU on Cloud Run after the
response is not claimed.** "Failing today" means failing at serving commit `33a27f8a`, which the plan measured.

- **SA10 — Text and documents reach MODEL through the existing teaching path, from the CLI and the web alike.** INGEST runs `teach_registered_sources`
  (SA7's dispatcher) on every registered teachable source and writes `teaching.json`; a TEXT or DOC source never goes to video ingest. Models come from
  `providers.for_teaching_group` by source kind and role; an omitted `--provider` stays distinct from an explicit override, an explicit singleton video
  override and the recording-specific Analyze control keep their outputs, and a video source still uses its ordered members. CLI and web call one
  function (`orchestrate_runners.learn_runners`). **Verify:** `tests/test_cli_orchestrate.py::test_learn_text_source_reaches_model_through_the_cli`
  and `::test_learn_document_source_reaches_model_through_the_cli` (today `_learn_runners` picks one entry source and `make_ingest_runner` calls
  `ingest_video`, so a TEXT source raises "has no path to watch" and a DOC reaches a provider that "does not support video understanding"; after: INGEST
  and MODEL are done, `teaching.json` exists and a DRAFT proposal is returned); a test that patches `learn_runners` with a spy and drives the CLI
  entry and the web job to prove each reaches it (name set by the maker, the checker pins the two-entry spy). **Falsification:** restoring the
  single-entry-source pick turns the two CLI tests red.
- **SA11 — Partial outcomes are kept, and an empty result is never "learned".** A fresh or cached outcome with zero screens and zero flows is
  `partial` with a specific reason, with no second model call for the cached case; a screen-only proposal reports "no workflow was learned" and may
  contribute that screen; no usable source writes no canonical spec; mixed material yields a draft of the evidenced rows plus named gaps; no selector,
  click, route or timestamp is invented. Every registered source is reported (unsupported, unavailable, declared-only and duplicate included); a
  declaration-only Sources list reports "no teachable material" and starts neither discovery nor a provider. A provider that cannot be resolved gives a
  `failed` outcome naming the error type (never a key, prompt or endpoint) and **never leaves a `running` receipt**; an uncertain `running` receipt is
  never re-issued. **Verify:** `tests/test_teach_sources.py::test_zero_screen_zero_flow_response_is_partial_with_reason`,
  `::test_cached_learned_empty_is_reclassified_without_a_second_call` (both fail today: `_source_outcome` returns "learned" for any proposal) and
  `::test_unresolvable_provider_writes_no_running_receipt` (records every status written for the source and asserts `running` is absent); a mixed-set
  test of document, text, duplicate and an unavailable video reporting each. **Falsification:** deleting the empty-classification branch turns the first
  two red; writing the receipt before the provider is resolved turns the third red.
- **SA12 — A document upload is committed to managed storage, extracted there, and taught only from there (CRITICAL).** `POST /projects/{slug}/sources/document`
  runs the access gate before any body read, accepts only `DOC_SUFFIXES`, applies the admin size limit and private staging with cleanup in `finally`,
  and uses the permission of the existing upload form (the `K.VIDEO_UPLOAD` tuple in `auth/policy.py`; no new permission key). The file is placed at
  `sources/<id>/original<suffix>` (`<id>` content-derived) and `register_document` runs on that managed path, so the stored `path` and the extraction
  receipt point at the managed copy, never at staging; the same bytes twice return the original source ("already registered as DOC id"); a failed
  commit removes the file; `sweep_orphans` covers the `original.` stem. Registration of a server path by the onboarding form and `autotester ingest
  register` is unchanged. **At Learn time only**, the web Learn passes `managed_only=True`: a document whose path is outside the project's sources
  directory is not read and the review says "document is not an uploaded file of this project; upload it on the Sources page or paste its text"; the CLI
  keeps the default. A cold read of the receipt bytes without the host file (Mongo) yields the same citation and fingerprint as the first read. **Verify:**
  `tests/test_ui_sources.py::test_document_upload_survives_staging_cleanup_and_is_taught` (HTML form, real bytes, registration, receipt, explicit
  Learn, review); `tests/test_teach_sources.py::test_web_learn_refuses_a_document_path_outside_project_storage` (fails today: the file is read);
  `tests/test_ui_project_intake.py::test_rich_intake_persists_refs_sources_and_secrets_only_in_env` and `::test_one_form_exposes_every_intake_input`
  stay green untouched; `tests/test_media_sources_logical.py::test_teaching_material_of_a_gridfs_only_video_and_document_is_available` gains a
  managed-only assertion; the new policy row is in `tests/test_ui_auth_policy_table.py` EXPECTED; an anonymous, a viewer and a foreign-origin POST
  are refused before any body is read; a video or ZIP upload behaves as before. **Falsification:** registering from the staging path turns the
  survival test red; removing `managed_only` turns the refusal test red.
- **SA13 — One learn run per project at a time, with a lease that frees itself after a crash.** A `LearningClaim` (project, run id, attempt id, input
  fingerprint, base digest, ordered provider labels, state claimed/finished/failed, reason, heartbeat, superseded run id) is stored by
  `stages/teach_claim.py` under the project directory with `create_exclusive_path`; every transition is `put_if_path`. The same project, input fingerprint
  and provider selection **joins** the existing run (two submissions, one run); any other active claim returns a conflict naming it; changed input
  during an unfinished attempt keeps that attempt and reports that a distinct run is required; after `freeze_teaching_inputs` the job re-checks the
  frozen fingerprint equals the claimed one, else the claim is finished as failed ("inputs changed while starting; start a new run"). `LEASE_S` is 15
  minutes, a constant in that module. The job refreshes the heartbeat at each source boundary and every 60 s while a model call is in flight (stopped in
  `finally`); on a compare failure the heartbeat re-reads and retries a few times and stops only when the attempt id no longer matches. `admit` treats a
  `claimed` record whose heartbeat is older than `LEASE_S` as dead and takes over with one conditional write (one winner), with a new attempt id and run
  id and `superseded_run_id` set; `finish` is itself conditional on its own attempt id, so a slow worker that was superseded writes nothing. The old
  run is shown "interrupted: the provider outcome is unknown". **Verify:** `tests/test_teach_claim.py::test_two_submissions_one_run`, plus three
  behaviours the checker pins in the same file (names set by the maker): a stale heartbeat is taken over, a live heartbeat joins, a late finish by the
  superseded attempt writes nothing; a race of two threads released by a barrier through the Mongo double (`tests/fake_mongo.py`) asserts one winner and
  the winner's bytes (it proves the contract as used, not the server's atomicity). **Falsification:** replacing the conditional take-over with an
  unconditional write turns the one-winner test red; a lease of `0` turns the live-join test red.
- **SA14 — The Learn POST runs in the background and is polled; it never teaches inline.** `POST /projects/{slug}/sources/learn` (project.edit, normal
  Host/Origin check, an explicit row in the existing edit group of `auth/policy.py`) validates ids, refuses an empty or declaration-only selection
  before any discovery, provider or browser action, computes the fingerprint, writes the claim (SA13), starts one thread through `_thread_spawn`
  (`ui/run_queue.py:52`, exposed under the public alias `spawn_background`), and answers `303` to `/projects/{slug}/flowspec?run=<run_id>` in seconds
  whatever the model does. The claim exists before the redirect; if the thread cannot start the claim is finished as failed and the POST answers `503`
  with a plain page. A matching completed receipt returns the same redirect and makes no model call. The run view (`GET /projects/{slug}/flowspec`
  with a validated `run`, project-view gate, paths derived only from `run_dir(run_id)`) polls with a 3 s meta refresh while the claim is `claimed`,
  shows each source's receipt status, and on finish shows the candidate and links; an invalid `run` is refused. The recording-specific Analyze
  button and its outputs stay. **Verify:** `tests/test_ui_sources.py::test_sources_page_offers_one_learn_action_and_keeps_analyze` (fails today: the
  page has two items and no Learn button) and `tests/test_ui_auth_policy_table.py::test_au14_every_policy_row_requires_exactly_its_pinned_key`
  with the three new rows in EXPECTED; a stub spawner that never runs the job: the POST still returns `303` and the page shows `claimed` with the
  refresh header; a spawner that raises: `503` and a `failed` claim; empty and declaration-only selections return the refusal with a zero provider
  call counter. **Falsification:** running the job inline makes the never-runs spawner test red.
- **SA15 — Pasted text is capped at 64 KiB and guarded for secrets before it is stored (CRITICAL).** `POST /projects/{slug}/sources/text` (project.edit)
  refuses a missing or over-128 KiB `Content-Length` with `413` before reading the body, then a text field over `MAX_PASTED_TEXT_BYTES = 64 * 1024`
  (UTF-8 length) with `413` through `refusal_page(..., status=413)`, then runs `_refuse_unsafe_submission` over the text and the label and
  `redactor.assert_clean(text)` (`core.redact.assert_no_raw_secrets`); a paste carrying a stored credential is refused and never stored. The Learn
  path keeps its own gate (`redactor.assert_clean(prompt)` before every provider call, `teach_text.py:89`). The 64 KiB boundary: 65536 bytes is
  accepted, 65537 is refused. **Verify:** `tests/test_ui_sources.py::test_pasted_text_over_the_cap_is_413_and_unstored` and
  `::test_pasted_text_with_a_stored_secret_is_refused` (both fail today: the route does not exist); a canary secret in the paste is absent from
  `sources.jsonl`, the run directory and every log. **Falsification:** raising the cap by one byte turns the boundary test red; skipping `assert_clean`
  turns the secret test red.
- **SA16 — Review forms carry a digest; a stale form is rejected; a digest-less form is defined; a run proposal never overwrites approved truth.** The run
  writes its merged result to the run's own `model.flowspec.json` (DRAFT; routed as a run document, skipped by `load_results`), and writes the
  canonical spec only when none exists, by `create_exclusive_path`; approved canonical bytes are byte-identical after MODEL and the page links the
  run-specific read-only candidate. Approve and request-edit use `review.save_if_unchanged` (one `put_if_path` keyed on the digest). The forms of
  `ui/flowspec_view.py` carry the digest of the revision rendered as a hidden `digest` input. **Present and equal:** the write proceeds. **Present and
  different:** `409`, the conflict page with a refresh link, nothing written. **Absent:** the handler takes the stored digest and the parsed spec from
  one read and still writes conditionally (so a writer landing between its read and write conflicts); a digest-less caller loses only the render-to-
  submit protection (existing scripts and tests). CLI approve and request-edit use the digest of the spec they just read, with no new option. The
  signed APPROVED to NEEDS_EDIT transition and the original allowed source statuses are preserved. The conflict page and every new message contain no
  `autotester <cmd>` string. **Verify:** `tests/test_ui_learn_stale.py::test_stale_digest_approve_returns_conflict_and_writes_nothing`,
  `::test_stale_digest_request_edit_returns_conflict`, `::test_approved_to_needs_edit_with_the_displayed_digest_still_works`,
  `::test_review_forms_carry_the_digest` (all new); `tests/test_ui_learn.py:131, :158` (with :164) and `:183` and
  `tests/test_acceptance_isolation.py:44` stay green, untouched; `tests/test_orchestrate_runners.py::test_orchestrated_run_never_overwrites_approved_truth`
  with edited assertions (approved bytes identical after MODEL; the DRAFT read from the run's artifact; it fails today because the merged settings land
  in the canonical file); `tests/test_review.py` gains the file-backend two-process race and the Mongo-double barrier race (one winner); the
  `RUN_AUX_FILES` loop at `tests/test_generic_acceptance.py:219` gains `model.flowspec.json`. **Falsification:** an unconditional save in the approve
  handler turns the stale tests red.
- **SA17 — The run view shows which provider each source went to.** Each source row lists its provider label, taken from the effective provider
  already written to the outcome (`Provenance.note`); a source with no provider call (declared-only, unavailable, cached) says so rather than
  showing a label. This is visibility, not a gate. **Verify:**
  `tests/test_ui_learn_stale.py::test_run_view_lists_each_sources_provider_label` (new; fails today: no run view). **Falsification:** dropping the
  label from the row turns it red.
- **SA18 — Pass bar, for each intake kind: 5 of 5 propositions and zero unsupported claims.** Judged separately for **pasted text** and for the
  **document**, on the same synthetic brief, by an independent visible-Chrome run from the normal intake entry: register the brief, verify the source is
  visible on the Sources page, press Learn, reload the run view, inspect. The five propositions are the four named dashboard areas of the brief and
  "changing the subject selection changes the careers shown"; one dashboard screen that carries the four areas counts for all four. A kind PASSES only
  when (i) **zero unsupported claims**: every screen, step action, expected outcome and control label on the review page traces through its evidence
  locator to a sentence of the brief, and one unsupported claim fails the kind; (ii) all five propositions are covered; (iii) nothing is written to the
  canonical spec when all material was empty. Four of five, or any unsupported claim, is a recorded functional miss and the acceptance is not passed. A
  precise control label or a specific career list is never assumed. If the local model still returns empty, the SA11 empty-handling check passes and SA18
  does not; **a lower bar is Umesh's to set, never the maker's or the checker's.** The run also confirms no target browser session, no outbound email and
  no target data modification occurred, and that a withheld approval still stops before case execution. **Verify:** a scorecard under `.work/` with, per
  kind, the five propositions (covered yes/no with the locator), every unsupported claim listed (count), the canonical-spec write check, and the
  visible-Chrome evidence path; the checker re-runs the Learn step itself and never reuses the maker's scorecard. Failing today (the plan's baseline,
  `.work/visible-validation-20261124/`): the Sources page has two items and no Learn button; Qwen3 8B returned an empty "learned" result; Granite 3.3 8B
  proposed a subject-selection flow with no populated expected-result check.

No-fire for this section: D-157 item 4 (Umesh, verbatim: "dot stop anything let the data go for now") approves teaching text and documents going to the
configured provider chain (Ollama Cloud, then DeepSeek, then Gemini) for this feature, so this section has **no egress-refusal criterion** and an
absent one is not a finding; it does not extend that approval to registered student records or V3.3 data. The secret guard (SA3, SA15) and provider
visibility (SA17) stay. Video behaviour is unchanged (D-157 item 5). The Cloud Run request-timeout question is a deployment step, not this contract.

Amendment-log line: 2026-11-25 · routine (adds criteria; weakens nothing; no criterion removed, SA7-SA9 unchanged) · SA10-SA18 added from the intake plan
(r4) under D-157 items 4 and 6; the plan's egress gate was dropped by the owner and is deliberately not written as a criterion; stale-form protection is
cross-referenced from `review-gate.md` R6 · /checker (contract maintenance; inbox sections "2026-11-25 — Registered student briefing cannot reach review
from text or document intake" and "2026-11-25 (evening)", intake egress point; owner words D-157 item 4, quoted above). Unit not built; this
amendment authorizes it to PASS only with its own checker verdict. **Links:** D-157; D-155; D-150; T-206; T-165; SA7; SA3; R2; R3.
