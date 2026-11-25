# Spec — AutoTester

**Purpose:** the requirements (R1-R118) mapped to the outcomes they serve and the contract that judges each one, plus the navigation flow per user type.
**Open me when:** deriving a contract criterion, picking a unit, or deciding which user types a persona walk must cover.

<!-- PLAN phase step 3, BACKFILL. Requirements below are derived from docs/intent.md and from the
     criteria already living in qa/contracts/ (checker-owned). Where a contract already states a
     rule, this file points at it rather than restating it — one concept, one place. -->

**Intent:** docs/intent.md (backfill, 2026-09-27; Team loop O8-O15 added 2026-10-07) · **Status:** draft — R1-R31 awaiting approval; R32-R65 (Group 10) await `qa/gates/plan-approved-g10.md`; R66-R89 (Group 11, multi-role) added 2026-10-18 under D-105, T-207 built, the rest planned; R90-R105 (Group 12, report parity) and R106-R118 (Group 13, error capture) added 2026-11-25 under D-137 item 6 and D-155, nothing built

## Requirements

| id | requirement | serves | priority | contract |
|---|---|---|---|---|
| R1 | Onboard a product from one form: URL, credential refs, evals, conditions, use cases, sources | O1 | must | `ui.md`, `pathlynks-onboarding.md` ✅ |
| R2 | Learn flows from teaching material (video, audio, doc, email, Drive, text) into one evidence model | O1 | must | `ingest.md`, `source-adapters.md`, `video-learning.md` ✅ |
| R3 | Discover flows without teaching material, by bounded crawl from URL + credentials | O1 | must | `explore.md` ✅, `crawl-traversal.md` 🎯 |
| R4 | Nothing drives off an unreviewed FlowSpec — a human review gate stands between learning and testing | O3 | must | `review-gate.md` ✅ |
| R5 | Keep a durable per-product model across runs, with change detection and dated history | O1 | must | `portal-persona.md` ✅ |
| R6 | Maintain the exploration frontier: every action from a state is exercised or explicitly accounted for as pending / blocked / unsafe / unsupported / skipped — never silently dropped | O4 | must | `crawl-traversal.md` 🎯 |
| R7 | Generate best / worst / edge cases per applicable CaseClass, with source traceability | O2 | must | `expand.md` ✅, eval compiler 🎯 |
| R8 | Say which case classes are runnable, which are blocked, and the one action that unblocks each | O4 | must | `catalog.md` 🎯 |
| R9 | Execute in a real visible browser; the executor only observes, it never grades | O2, O3 | must | `execute.md`, `run-case-pipeline.md` ✅ |
| R10 | Grade with an independent stateless judge that sees the screenshots and rejects a fake pass | O3 | must | `grade.md` ✅ |
| R11 | Capture first-party API/network traffic as evidence; a test may assert expected calls | O3 | must | `network-assertions.md` ✅ |
| R12 | Report every failure with its criterion, judge reason, fix_hint and repro steps, in HTML and Excel | O3 | must | `report-export.md`, `ui-report.md` ✅ |
| R13 | Coverage reports exercised-vs-discovered and keeps untested branches visible | O4 | must | `coverage.md` ✅ |
| R14 | Raise a VideoRequest when a screen is not understood, instead of guessing | O5 | must | `coverage.md` ✅ |
| R15 | A known bug becomes a pinned regression case that runs every time and cannot be deleted | O2 | must | `execute.md` ✅ |
| R16 | Credential boundary: SecretRef only, fill-time substitution inside allowed domains, masked in screenshots/logs/video/prompts | O7 | must | `browser-and-secrets.md` ✅ |
| R17 | Consent: writes and crawls of a real product need a RunApproval; no approval means zero requests, asserted at the transport | O7 | must | `consent.md` ✅ |
| R18 | Resumable pipeline: durable per-stage checkpoints, a crash resumes at the first non-done stage | O2 | must | `orchestrator.md` ✅ |
| R19 | Redacted per-run trace (stage + LLM spans: model, tokens, latency, cost) | O3 | must | `run-trace.md` ✅ |
| R20 | Parallel case execution in isolated browser contexts, bounded by measured RAM/CPU | O2 | should | `parallel-run.md` ✅ |
| R21 | Commit/release-triggered regression against the last trusted baseline, with consent and resumable retries | O2 | must | 🎯 T-167 |
| R22 | One unified damage-control report: regression diff, API failures, workflows, screenshots, Excel | O3 | must | 🎯 T-168 |
| R23 | Persist and replay a generated script with semantic locators and declared test-id priority | O2 | should | 🎯 T-176 |
| R24 | Atomic failure bundle + case priority p0–p3 + human pruning before LLM spend | O3 | should | 🎯 T-178 |
| R25 | CLI contract (`--output json`, documented exit codes, `--dry-run`) + MCP server | O2 | should | 🎯 T-174 |
| R26 | Agent layer: a lead tester plus subagents over deterministic stage tools; guards live in the tools, not the model; kept only on measured gain | O2 | should | `agent-layer.md` 🎯 |
| R27 | Permission-surface coverage: every reachable control exercised or listed blocked-with-reason | O4 | must | 🎯 T-171 |
| R28 | Advisory UX findings with a UserPersona, severity-scored, that NEVER change PASS/FAIL | O3 | should | `persona-ux-advisory.md` 🎯 |
| R29 | Run video on FAIL/INCONCLUSIVE only, last 20 kept, secrets masked exactly as in screenshots | O3 | should | `run-video.md` 🎯 |
| R30 | Below-the-UI AI-target checks: read-only discovery, deterministic signals, a check registry, behavioural checks graded by the existing judge | O3 | should | 🎯 T-150–T-153 |
| R30a | One AI test report per project, grouped by tier (static, behavioural, adversarial) with every tier shown even at 0; a blocked check shown as BLOCKED with its reason and action, never as a pass; each judged row carries the judge's own reason strings; refused adversarial attempts listed; no secret in any cell (D-017, goal T-155; R30 extended to T-155; T-154 still has no row, ISS-t150-1) | O3, O4 | should | `ai-target.md` AI9-AI14 🎯 T-155 |
| R31 | Two-mode acceptance measured against a human on bugs / false positives / coverage / time | O6 | must | `bench.md` ✅ engine, 🎯 numbers |
| R32 | Accept a pointer file or form per video: approximate timestamps (`12:30`, `1:02:03`, `~12:30`, `12:30-14:00`) and 2-3 free-text pointers. A line that does not parse is returned with its line number and reason, never dropped | O8 | must | `team-video-review.md` TV1 (proposed) |
| R33 | Return a typed review: flow summary plus a confirm-list of at most 5 items, each `time / screen / seen / suggestion / severity`, each citing a second inside the recording and the source id | O8, O3 | must | TV3, TV4 |
| R34 | Pointers prioritise and never exclude: the whole recording is analysed at base depth, pointer windows at higher density, and a `not_reviewed` list names every span with no analysed frames | O8, O4 | must | TV2 |
| R35 | Each item carries a provenance label (`pointer`, `narration`, `visual`, `suspected`). Narration items quote the transcript verbatim, else they are downgraded to `suspected`. Silence or an unreadable transcript is never reported as "nothing said" | O3 | must | TV5, TV6 |
| R36 | Redaction before egress: blackout/mute windows are applied before any frame or audio reaches an external model, a recorded per-use approval exists for (project, provider), and the unredacted original is never passed | O7 | must | TV7 |
| R37 | Video-derived flows enter the FlowSpec as DRAFT that never blocks case generation (D-070 part 2). Every flow is kept: ideal, narrated, variant. Reconciliation against the product KG belongs to T-166; this unit keeps narrated intent and provenance | O8, O9 | must | TV9 |
| R38 | Persist the review as a typed artifact with a content-derived id (same source, pointers and transcript gives the same id); viewable on the video page, exportable as Markdown and HTML | O8 | should | TV10 |
| R39 | Zip intake: expand in a staging directory with member-count, per-file, total-uncompressed and ratio caps. Refuse traversal, absolute and drive-letter paths, symlinks, device entries and nested archives, under both Windows and Ubuntu path rules. One source per video; non-video members listed as skipped with a reason | O9 | must | `team-intake.md` TI1-TI5 |
| R40 | Google Drive link: the user pastes a Drive file, folder or zip link (or id) and the system fetches it through the existing `gws` auth: stage under the working directory, verify size and md5, copy to a stable project path, register. A zip goes through R39 | O9 | must | TI7, TI8 |
| R41 | Uploads are bounded while streaming: an over-limit body is refused with 413 before it is buffered and temp files are removed on abort. The limit is an **admin setting, default 2 GB per video** (zip limits likewise), read from the server settings that T-203 owns | O9 | must | TI9 |
| R42 | Every source records who supplied it, when and from where (zip member or Drive id). Intake routes require a signed-in member with `video.upload` on that project | O9, O15 | must | TI10, TI11 |
| R43 | Bug key is stable: derived from project plus the failing case/criterion (or the video issue fingerprint), never from run id, time or screenshot. The same failure across runs is one bug | O10 | must | `team-bug-loop.md` TB1 |
| R44 | Lifecycle: `open` on first FAIL; re-fail updates last-seen and count; N consecutive PASS verdicts set `fixed`; a FAIL after `fixed` is `reopened`; blocked/inconclusive/not-run never changes state | O10 | must | TB2, TB3 |
| R45 | In-product tracker page: bugs with status, severity, screen, assignee, first/last seen, count and evidence links; filters; assignee is a project member or free text. Visible per `report.view` and project scope | O10, O15 | must | TB7 |
| R46 | The bug loop reads graded verdicts only (replayed runs included, D-072) and is idempotent per run id | O10, O3 | must | TB3, TB6 |
| R47 | Tracker binding for any project: the user supplies a sheet; AutoTester reads only the header row, proposes a column mapping, marks ambiguous or missing columns `unmapped` with candidates, and activates nothing until a named user holding `project.edit` on the project confirms. A moved or renamed header makes the mapping `stale` | O11 | must | TB8, TB14 |
| R48 | First live write is previewed as exact cells and confirmed by a named user, bound to the plan hash. Later writes only append or update rows carrying our bug key; never delete, never touch unmapped columns, never overwrite a cell a human edited since our last write (flag a conflict) | O11 | must | TB9, TB10, TB11 |
| R49 | A sheet failure degrades, it does not fail: the in-product tracker stays authoritative, sync status and last error are visible, retries converge, no run fails because the sheet is down | O11 | must | TB12 |
| R50 | Anything written to a sheet passes `Redactor.scrub`; screenshot links are authenticated product URLs, never public links | O7, O11 | must | TB13 |
| R51 | Per-project schedule with three modes (D-072 item 9; `qa/contracts/hosting.md` HO22): **manual** (button only, the default), **fixed** (one daily `HH:MM`) and **custom** (a time the user selects: a one-off date-time, or a weekly set of weekdays plus `HH:MM`). IANA timezone per schedule (default `AUTOTESTER_TIMEZONE`, else UTC), DST-correct. Invalid input (25:00, unknown zone, past one-off, empty weekday set) is refused and stores nothing. Needs `schedule.manage` on the project | O12 | must | `hosting.md` HO22 + `team-schedule.md` TS1 (proposed) |
| R52 | A slot fires exactly once even with two concurrent ticks; a slot missed while the server was down fires at most one catch-up inside a grace window (default 60 minutes), otherwise it is recorded `missed`, never backfilled; a slot that finds the previous run still going is recorded `skipped_overlap`. The marker is atomic on Windows and Ubuntu | O12 | must | TS2, TS3, TS4 |
| R53 | A scheduled run proceeds only on a credential-derived approval (D-068). Without a declared credential pair it is recorded `blocked_no_credentials`, sends zero requests and notifies the schedule owner | O12, O7 | must | TS5 |
| R54 | A scheduled run uses the same launcher as a manual run and as the Test button, and records its trigger plus slot key. No second runner exists. It enters the **T-203 run queue**; it does not start browsers itself | O12 | must | TS6 |
| R55 | A scheduler that has not ticked for two intervals is shown as stale; a crashed scheduled run is reported failed with its cause, never absent | O12, O4 | must | TS7 |
| R56 | Test button on the project page: a signed-in member with `project.run` on that project enqueues a `RunRequest` attributed to them and returns at once; the status page shows queued, running, finished, failed, blocked | O13, O15 | must | `team-test-button.md` TT1-TT3 |
| R57 | Group 10 only **enqueues**. One active run per project, the server-wide concurrency cap (an admin setting, default 2) and the queue are T-203's; this group shows the queue position and returns the existing request when the same project is already queued or running | O13 | must | TT5 (seam on T-203's queue contract) |
| R58 | The report is shown on the website (project report and "My reports"), and also emailed to the identity that pressed the button (or to the schedule owner and subscribers) **only if that user ticked their email preference** (profile checkbox, default off). A recipient field in the request is ignored. Blocked, failed and low-coverage runs are delivered with that label | O13, O4 | must | TT7, TT8 |
| R59 | Delivery failure is recorded and visible and never changes the run's verdict; no message carries a secret or a link that works without sign-in | O13, O7 | must | TT9 |
| R60 | The Test button is gated exactly like a schedule: credential-derived approval, refusal text names the state, no run directory on refusal; the approval's own bounds cap each run | O13, O7 | must | TT6 |
| R61 | Video page inside a project with a non-guessable share link that still requires sign-in. A person without access sees "request access"; the request goes to those who may approve it: the video's uploader, a sub-admin of the project, or an admin | O14 | should | `team-intake.md` TP1, TP3, TP5 |
| R62 | Timestamped comments (second offset, text, author), visible to everyone with access; edit/delete own; a comment can be promoted to a pointer. Needs `comment.create` | O14 | should | TP2, TP6 |
| R63 | Group 10 uses the permission keys and scopes in `qa/contracts/auth.md` (closed catalogue, scopes `all`, `assigned`, `own`, `shared`) and requests no new keys; it enforces them server-side on every route through T-204's engine. The UI hiding a button is not enforcement. A route needing an unlisted key is a contract gap to raise with the checker | O15 | must | `auth.md` AU11-AU14 + TP4 (proposed) |
| R64 | Every Group 10 page and state-changing route requires a signed-in member. T-204 is the mechanism; Group 10 consumes its identity and permission interface and implements no login, session, group editor or sign-up | O15, O7 | must | TT1, TI10 |
| R65 | New modules run on Windows (development) and Ubuntu (production): no POSIX-only calls, path-safety tests cover both separators and drive letters, atomic file markers use portable primitives. T-203's deploy check runs the Group 10 tests on Ubuntu | O9, O12 | must | cross-cutting criterion in each contract |
| R66 | A `Platform` (id, name, base URL, allowed domains, `include_subdomains`, login case) and a `PlatformLink` (redirect, sso, shared_account or handoff) are closed shapes; a link naming an undeclared platform fails validation (`schema/platform.py`, `schema/platform_link.py`) | O16 | must | `multi-role-platform.md` MP1 ✅ (T-207) |
| R67 | A `RoleAccount` and a `MailboxRef` hold secret KEYS matching `^[A-Z][A-Z0-9_]*$`, never values; a value-shaped string in a key field is rejected (`schema/role_account.py`, `schema/mailbox_ref.py`) | O17, O7 | must | `multi-role-platform.md` MP2 ✅ (T-207) |
| R68 | An old project (one `base_url`, no `platforms`) loads as exactly one implicit platform (`Project.effective_platforms`) and writes back byte-identical | O16 | must | `multi-role-platform.md` MP3 ✅ (T-207) |
| R69 | A new project accepts at least 8 role accounts across 3 platforms in one submission; keys go to the repo-root `.env` through the existing env editor; the saved project lists role, platform and tenant label | O17 | must | `multi-role-platform.md` MP4 🎯 (T-208) |
| R70 | A role account whose credential scope admits a host outside its own platform (including the suffix-match case of `browser/secrets.py::_host_matches`) is refused with a message naming account, platform and the wider host | O17, O7 | must | `multi-role-platform.md` MP5 🎯 (T-208) |
| R71 | The role-account form and POST need a signed-in member and add no new permission key: `project.create` for a new project, `project.edit` plus `credentials.edit` for a value written to `.env` (checker ruling on MP6) | O17, O7 | must | `multi-role-platform.md` MP6 🎯 (T-208) |
| R72 | A finding of class data-leak or privilege-escalation is always P0, with no model input and no override | O19 | must | `multi-role-platform.md` MP7 🎯 (T-209) |
| R73 | When any P0 leak or privilege finding exists, the first block of the report is a release-blocking banner with the count and a link to each repro; with none, no banner | O19 | must | `multi-role-platform.md` MP8 🎯 (T-209) |
| R74 | Leak evidence is a count, field names, at most 5 per-project HMAC-SHA256 ids, a masked screenshot and a URL template; no third-party personal data reaches any file, log or prompt, and a leak-flagged page never goes to a model | O19, O7 | must | `multi-role-platform.md` MP9, MPI1 🎯 (T-209) |
| R75 | Each P0 finding carries role, platform, URL template, ordered steps and the count, enough to reproduce it after masking | O19, O3 | must | `multi-role-platform.md` MP10 🎯 (T-209) |
| R76 | One isolated browser context per role account: no shared cookies, storage or profile directory; signing one out leaves the other in | O18 | must | `multi-role-platform.md` MP11 🎯 (T-210) |
| R77 | Every declared platform link is reported followed, failed (with reason) or not reached; a hop landing outside every declared platform stops and becomes a finding | O16, O4 | must | `multi-role-platform.md` MP12 🎯 (T-210) |
| R78 | A cross-role scenario step names the role account that performs it; an assertion names the observer role, channel (`ui`, `mailbox`, `api`), `present` or `absent`, and `within_s`; the runner polls and records the observed time | O18 | must | `multi-role-platform.md` MP13 🎯 (T-211) |
| R79 | An `absent` assertion passes only after the full window with no match; a `present` that never matched fails with the window and the last observation | O18, O3 | must | `multi-role-platform.md` MP14 🎯 (T-211) |
| R80 | The oracle registry lists every G11 oracle by module name; an unbuilt one is reported `not built`, never omitted | O20, O4 | must | `multi-role-platform.md` MP15 🎯 (T-211) |
| R81 | The mailbox reader is read-only (IMAP `EXAMINE` and `BODY.PEEK` only), bounded by since-time, recipient and message cap, and scrubbed; a credential-shaped token in a body is recorded as present, never its value. The live read against a real mailbox is gated on Umesh's IMAP host and keys | O18, O7 | must | `multi-role-platform.md` MP16, MP17 🎯 (T-212); MP34 [GATED] |
| R82 | Cross-tenant, vertical-privilege and role-assign probes count foreign rows and report them P0 with leak evidence; they are bounded (3 id-swap reads per endpoint, 1 list page per list view, a per-platform request cap), covered by a signed `RunApproval`, make no provider call, and a successful escalation is reverted in the same run | O19 | must | `multi-role-platform.md` MP18-MP20, MPI4 🎯 (T-213) |
| R83 | A first-party 4xx/5xx behind a UI success becomes a finding; requests per screen and the minimum polling interval are measured against the project's declared budget | O20, O3 | should | `multi-role-platform.md` MP21, MP22 🎯 (T-214) |
| R84 | An entity read as each role is compared field by field (value classes, not raw personal values); an answer-key fixture from product docs must yield its documented score | O20, O21 | should | `multi-role-platform.md` MP23, MP24 🎯 (T-215) |
| R85 | Declared copy, branding and timezone lint rules run over visible text and mail bodies; each visited screen is swept at the declared viewports for overflow and off-screen controls | O20 | should | `multi-role-platform.md` MP25, MP26 🎯 (T-216) |
| R86 | Account-create and reset flows are probed for weak-password acceptance and credentials in plain mail (the rule broken is recorded, never the value); each declared paid path is checked as far as the gateway page and never charged | O20, O19 | should | `multi-role-platform.md` MP27, MP28 🎯 (T-217) |
| R87 | The input cases `expand` already produces (empty, boundary, unicode/oversize, double submit) run once per role account whose permitted surface reaches the form, so a rule enforced for one role and missing for another is caught | O20 | should | `multi-role-platform.md` MP32 🎯 (T-219) |
| R88 | A `StateProbe` reads a counter, list or status before an action, after it and after a reload, as each named reader role; a missing, wrong-sized or non-persistent change is a finding | O18, O20 | should | `multi-role-platform.md` MP33 🎯 (T-220) |
| R89 | AutoTester is scored against the CEO benchmark by the existing bench scorer (recall overall and per priority, FP over adjudicated findings, wall time), one recall line per detection technique naming its owner unit; the atomic list stays private and only counts and its sha256 are committed; the list's hash and commit time precede the run. The live run is gated | O21, O6 | must | `multi-role-platform.md` MP29-MP31 🎯 (T-218); MP35 [GATED] |
| R90 | One reader-side report row, filled by small adapters from the existing finding families (crawl issue, run failure, multi-role finding, video review); stored shapes do not change. Fields: role and platform, screen, steps, on-screen text, expected, actual, suggestion, severity, evidence, count, first seen, last seen, label | O22 | must | `report-parity.md` (checker writes) 🎯 (T-221) |
| R91 | Role and platform come from the project's declared account; the screen is its name plus URL pattern from the crawl graph or the case step; steps are the recorded path (crawl edges or case steps), numbered | O22, O3 | must | `report-parity.md` 🎯 (T-221) |
| R92 | On-screen text is the visible message captured when the problem was seen, at most 300 characters, scrubbed, emails and phones masked. A row whose quoted text is not found in its stored evidence, or that has no evidence, is held back and the held-back count is shown | O22, O3 | must | `report-parity.md` 🎯 (T-223) |
| R93 | Expected, actual and suggestion are one fixed sentence per problem class. Severity P0, P1 or P2 comes from a written rule table; a leak or privilege finding is always P0 with no model input (R72) | O22, O24 | must | `report-parity.md` 🎯 (T-221) |
| R94 | Repeats group under one stable key (R43) with count, first seen and last seen; the existing crawl-issue converter is extended in place (D-106); the crawler's own navigation and overlay rows move to the tool-failure sheet. Target: the 191 raw rows of the 13 Nov crawls become about 12-15 | O22, O31 | must | `report-parity.md` 🎯 (T-222) |
| R95 | The unified report shows the P0 banner first, then every P1 and P2 row (today only P0 reaches the banner and nothing else is shown), filterable by role, each row labelled with what found it | O23 | must | `report-parity.md` 🎯 (T-224) |
| R96 | Export to xlsx and CSV in the team's column order, with the same row count as the page; nothing is written to the team's real Tracker sheet (D-090); no student name, email or phone appears | O23, O7 | must | `report-parity.md` 🎯 (T-224) |
| R97 | A model may write only the title, the suggestion and a proposed severity, from that finding's own evidence, on the test demo accounts only, through `providers.base.Provider` with the prompt in a file and `assert_no_raw_secrets` before the call. It never sees a leak-flagged or secret page, another finding or the team's list; any failure falls back to the fixed sentences; a proposed severity never lowers a security finding | O24, O7 | must | `report-parity.md` 🎯 (T-226) |
| R98 | AI-written text is judged by a grader that is not the writer: rule checks on every row (quote found in evidence, required fields present) plus a one-time set of 50 of our own findings marked by a person, with the error rate stated. Until that set exists the text is labelled "AI-written, not reviewed" | O24, O3 | must | `report-parity.md` 🎯 (T-226) |
| R99 | A dated human issue list loads through optional fields on `SeededBug` (raised on, reported by, role, area, priority, status when loaded, source). The list stays private (`.work/`); only its count and hash are committed (MPI6, D-128), both recorded before a run | O25 | must | `report-parity.md` 🎯 (T-227) |
| R100 | The existing scorer alone compares (`stages/acceptance_comparison.py::build_comparison`, matcher `stages/similarity_score.py`), one to one. Each team issue gets exactly one status: still open, not seen (the run reached that screen with a check of that kind) or not checked (never counted as fixed). A finding with no match is new and shown as not reviewed | O25, O4 | must | `report-parity.md` 🎯 (T-227) |
| R101 | Fixed is said only by a re-check written for that issue; those re-checks are labelled as derived from the team's list and left out of the recall number. Recall and the confirmed share are labelled "team-reported, AI-assisted, not independent" (D-094); T-136 stays open (D-155). The team's issue text never goes to a model | O25, O7 | must | `report-parity.md` 🎯 (T-227) |
| R102 | A loader for scenario and declaration files, one CLI command and one UI button start the cross-role checks that exist (G11 `run_scenario`, which has no caller today), behind a signed approval check like the crawl's; with no approval the start is refused with a named reason and zero requests | O26, O7 | must | `report-parity.md`, `multi-role-platform.md` 🎯 (T-225) |
| R103 | Pathlynks is declared as platforms with its two provided role accounts (key names only, never values). While the two accounts sit in different environments a cross-role result is reported "not run: accounts in different environments", never as a pass | O26, O4 | must | `report-parity.md` 🎯 (T-225) |
| R104 | A scheduled run's report appears in "My reports" for the person it belongs to, as it already does in project history (D-145) | O27 | must | `report-parity.md` 🎯 (T-228) |
| R105 | After the 409 fix on saving the report-email preference, one real report email is sent to Umesh's address; arrival is checked afterwards through the `gws` CLI, read-only, after a dry run and an explicit yes, and the result is recorded. AutoTester itself reads no mailbox (D-155) | O27 | must | `report-parity.md` 🎯 (T-228) |
| R106 | Case runs attach the same page observer a crawl uses: the two `BrowserSession(...)` sites of `ui/run_execution.py` pass one in, console lines are stored as `EvidenceKind.CONSOLE`, and network rows reach evidence through the executor's existing drain | O28 | must | `error-capture.md` (checker writes) 🎯 (T-229) |
| R107 | Uncaught JavaScript exceptions (`pageerror`) and page crashes (`crash`) are captured on crawls and case runs, each with its own issue kind | O28 | must | `error-capture.md` 🎯 (T-230) |
| R108 | CSP and mixed-content violations and WebSocket errors are captured and classified, on both paths | O28 | should | `error-capture.md` 🎯 (T-230) |
| R109 | A navigation timeout, a step timeout and an errored edge (`TimeoutError`, lost-return) become issues with their reason, not only edge rows | O28, O4 | must | `error-capture.md` 🎯 (T-234) |
| R110 | Every API call is stored with method, URL, status, time and the screen it happened on; failures are kept, not only successes; 4xx and 5xx are separated by documents, API calls and assets; 401 and 403 are findings except the login-API 401 that already stops a crawl; a slow response is flagged against a stated threshold | O29 | must | `error-capture.md` 🎯 (T-231) |
| R111 | A 5xx body, a 200 whose JSON body carries an error, and a leaked stack trace or internal detail are detected from a bounded, scrubbed read of the response body; only the class and a short scrubbed excerpt are stored, never a secret-shaped or personal value | O29, O7 | must | `error-capture.md` 🎯 (T-232) |
| R112 | Hosts the product itself owns outside `allowed_domains` (its S3 bucket, a third-party API it calls) are declared per project for observation only: failures to them become issues instead of noise counts. Declaring one never admits navigation, typing or a secret fill there (`browser/secrets.py::_host_matches` stays exact-host) | O29, O7 | should | `error-capture.md` 🎯 (T-233) |
| R113 | The per-screen record is filled: `ScreenNode.console_errors` and the failed-request count are written, a crawl issue carries status, method and a screenshot reference, and the console and network rows for one failure merge into one defect | O31 | must | `error-capture.md` 🎯 (T-235) |
| R114 | Visible error text (messages, toasts, alerts, validation text) is recorded during a crawl through the existing `browser/error_text.py`, and the DOM row is rendered in the run and crawl reports instead of only stored | O30 | must | `error-capture.md` 🎯 (T-236) |
| R115 | A blank page or error boundary, a spinner that does not clear within a stated wait, an image that failed to load (natural width zero), a control that does nothing and a link that does not resolve are each recorded with their own issue kind, bounded per screen | O30 | should | `error-capture.md` 🎯 (T-237) |
| R116 | Layout overflow on a visited screen is reported through the G11 responsive oracle once R102 can start it; the oracle's own "did it run" line (R80) covers a path that never ran it | O30, O20 | should | `report-parity.md` 🎯 (T-225) |
| R117 | There is one error list per crawl and per run: every error, per screen, with screenshot, console text, request URL and status. A signal a path cannot observe is listed "not observed", never zero. The list is the input to the R94 grouping | O31, O4 | must | `error-capture.md` 🎯 (T-238) |
| R118 | Every signal in R106-R115 ships with a fixture page or endpoint that produces it and a test that proves the stored row and the report row; a signal proven only by a mock is labelled so | O28, O29, O30, O3 | must | `error-capture.md` 🎯 (every Group 13 unit) |

✅ = shipped and checker-verified · 🎯 = target. R31's numbers are gated on Umesh (credentials
plus the trainer truth sheet). R32-R65 are the Group 10 "Team loop" requirements
(contract names are proposals the checker folds in; none exists yet). R66-R89 are the Group 11
"multi-role, multi-platform" requirements; their contract is `qa/contracts/multi-role-platform.md`
(MP1-MP35, MPI1-MPI6, active 2026-10-18), whose criteria are the authority and which this table points at.
Only R66-R68 (T-207) are shipped; every other G11 row is a target.
R90-R105 are the Group 12 "report parity" requirements (D-137 item 6; the approved text is lines 165-240 of `C:/Users/Lenovo/.claude/plans/check-like-what-all-glittery-moth.md`). R106-R118 are the Group 13 "error capture" requirements (D-155 priority 3; the survey of what is captured today is `.work/plan-d155/error-capture-inventory.md`, private scratch). Both groups are targets: no unit is built, and the contracts `report-parity.md` and `error-capture.md` are written by `/checker`, not by this file. Group 12 keeps the blind rule of `docs/features/multi-role-platform/intent.md`: a check is designed from a technique category, never from one reported issue.

### New files these requirements may need (names for a second look; none exists yet)

Group 12 (named in the plan Umesh approved on 14 Nov, D-137 item 6): `src/autotester/prompts/report_wording_v1.md` and `src/autotester/stages/report_wording.py` (R97); `src/autotester/cli_crosscheck.py` and `src/autotester/stages/scenario_loader.py` (R102; `cli.py` is at 300 lines). Everything else in R90-R105 is an in-place edit: `schema/unified_report.py`, `stages/unified_report_findings.py`, `stages/unified_report_render.py`, `stages/crawl_report.py`, `stages/report_export.py`, `ui/routes_report.py`, `ui/routes_unified_report.py`, `ui/routes_issues.py`, `ui/routes_tracker.py`, `schema/bench.py`, `stages/known_bugs.py`, `stages/acceptance_comparison.py`. Several of these sit at or near the 300-line cap; a unit that would pass it stops and proposes the target file to Umesh by name.

Group 13: D-155 authorizes no code file. The files that carry the observation (`browser/observe.py`, `stages/explore_node.py`, `schema/crawl.py`, `ui/run_execution.py`, `stages/network_capture.py`, `schema/issue_kind.py`) are edited in place; three of them sit at 298-299 lines, so a unit that adds behaviour there needs a new file, and a decision entry names that file before it is created.

## Navigation flow per user type

### `dev`
- **Entry:** the run view for the run their commit triggered.
- **Main goal in ≤ 3 steps:** run view → failing case → its criterion + judge reason + repro steps.
- **Must understand without being taught:** which cases failed; why the judge said so; how to
  reproduce it locally; what was NOT covered by this run.
- **Happy path:** all cases PASS, and the run view still names the coverage that stayed unexplored.
- **Negative paths:** a case is INCONCLUSIVE (evidence too weak to judge) · the browser crashed
  mid-case and only that case is affected · no baseline exists to diff against.

### `tester`
- **Entry:** the onboarding form.
- **Main goal in ≤ 6 steps:** onboard → add sources or start a crawl → review the FlowSpec →
  review the catalog (runnable vs blocked) → prune the proposed cases → run.
- **Must understand without being taught:** that nothing runs off an unreviewed spec; which cases
  are blocked and the one action that unblocks each; which credentials are needed, and that only
  a key name is ever stored.
- **Happy path:** a freshly onboarded product reaches its first real run without touching a CLI.
- **Negative paths:** a domain outside `allowed_domains` · a crawl refused for want of consent ·
  a screen the model does not know → VideoRequest · a credential pasted into a case step (refused).

### `lead`
- **Entry:** the home dashboard.
- **Main goal in ≤ 2 steps:** dashboard → the damage-control report for the latest run.
- **Must understand without being taught:** what broke since the last trusted baseline; what was
  never explored; the confidence label on each finding; the trust number against a human.
- **Negative paths:** a report whose coverage is low must not read as green.

### `trainer`
- **Entry:** the sources page for a product, or a VideoRequest link.
- **Main goal in ≤ 3 steps:** open the request → see which screen is missing → upload the recording.
- **Must understand without being taught:** exactly which screen or flow is missing, and why.
- **Negative paths:** an unreadable or silent recording is reported as unreadable, never as an
  empty-but-verified transcript.

### `release-manager`
- **Entry:** the release/regression trigger.
- **Main goal in ≤ 2 steps:** trigger the approved suite → approve the consent gate → verdict.
- **Must understand without being taught:** which product and account the run touches; that
  `write_policy` bounds what it may do; that the run resumes rather than restarting after a crash.
- **Negative paths:** approval absent or expired → zero requests sent · run interrupted → resumes
  at the first non-done stage.

## Group 10 — user types, permissions and navigation (2026-10-07)

Audience stays `internal-tool`, so persona walks cover 1-2 user types per unit. `lead` (confirmed) holds
the Admin group in practice. `admin` and `subadmin` are Umesh's default group names; `dev` and `tester`
are confirmed types.

### What T-204, T-203 and Group 10 each own (so nothing is built twice)

| concern | owner | Group 10 does |
|---|---|---|
| email+password sign-up, session, logout; first admin is the `AUTOTESTER_FIRST_ADMIN_EMAIL` account on a hosted server and the first account only in local dev (`auth.md` AU7); admin can disable/delete/change any account | **T-204** | consumes an `authenticated_user()` dependency returning `{id, email, display_name}` |
| groups, ticking permissions, adding users to groups, assigning users to projects, the permission engine (a key plus a `ResourceRef`, scopes `all`, `assigned`, `own`, `shared`), the `credentials.view` permission | **T-204** | uses the keys below; calls the engine on every route |
| the admin screens for users, groups and project assignment | **T-204** | none |
| Docker/Ubuntu deploy, deploy guide, HTTPS, persistent store, Host allow-list (AT-758) | **T-203** | none |
| run queue, one-active-run-per-project, server-wide concurrency setting (default 2), the async run request and status | **T-203** | enqueues; shows position; unit G1 extracts the one `run_launcher.py` that T-203's queue worker calls |
| server settings store and admin Settings page: upload limit (default 2 GB), zip caps, concurrency | **T-203** | reads the upload and zip limits; registers their keys |
| the scheduler tick driver (systemd timer on Ubuntu; Task Scheduler or manual on Windows) | **T-203** ships the timer unit | owns `autotester schedule tick` and the schedule screen |
| video intake, review, bugs, tracker, sheet sync, schedule, Test button, report delivery (website + email preference), video share / access requests / comments | **Group 10** | everything else in R32-R65 |

### Permission keys Group 10 uses (the closed catalogue and the default groups are `qa/contracts/auth.md`, which governs)

Group 10 requests no new keys. Scopes: `all`; `assigned` (the user is in the project's assignees); `own` (the user created the
project or video); `shared` (the user is in the resource's `shared_with`). Defaults, per `auth.md`: **Admin/CEO** has every key at
`@all`; **Sub-admin** the project, report, video, access, comment and schedule keys at `@assigned`; **Developer** the same at
`@own` plus view, report, video and comment at `@shared`; **Tester** `project.view`, `report.view`, `video.view` and
`comment.create` at `@shared` only. An admin can tick any box for any group.

| Group 10 action | key | notes |
|---|---|---|
| open a project, its runs and library | `project.view` | a project the user may not view answers 404 |
| watch a video | `video.view` | |
| upload a file or zip, or paste a Drive link | `video.upload` | |
| add or remove `shared_with` on a video or project | `video.share` | the share link needs sign-in |
| approve an access request | `access.approve` | a developer approves only requests on their own videos (`@own`); a sub-admin in assigned projects; admin anyone |
| comment at a timestamp | `comment.create` | |
| press Test | `project.run` | the credential-derived approval still applies (D-068) |
| set the schedule | `schedule.manage` | |
| read a run report and the tracker | `report.view` | the tracker is a view of run reports |
| run a pointer review; bind a tracker sheet | `project.edit` (plus `video.view` for review) | a tester holds neither, so cannot spend model cost or write a sheet |
| email me reports | none (own profile) | recipient must still hold `report.view` at send time (`hosting.md` HO26) |

Owned elsewhere: `users.manage`, `groups.manage`, `project.assign`, `credentials.view` and `credentials.edit` (T-204); `settings.manage`,
`live.view` (T-204 grants, T-203 serves) . A new account with no group sees only the sign-in and "waiting for access" screens.

### `dev` (Developer group)
- **Entry:** project Videos page ("Add videos"), or the report link for a run they pressed.
- **Main goal in <= 3 steps:** Add videos -> choose file, zip, or paste a Drive link -> one row per video with its outcome.
- **Test goal in <= 3 steps:** project page -> Test -> status page -> report (failing case, criterion, judge reason, repro).
- **Must understand without being taught:** which zip member was skipped and why; that a Drive link needs sharing granted to the server's Google account; what the report did NOT cover; where to tick "email me reports".
- **Negative paths:** over the upload limit (413 naming the limit) - member is not a video - Drive permission denied - no credentials declared (names the Credentials page) - Test pressed while this project is already queued (shows the existing request) - someone asks for access to their video (they approve it).

### `tester` (Tester group)
- **Entry:** a video share link in an email, or "Shared with me".
- **Main goal in <= 3 steps:** open the link (sign in) -> watch -> comment at a second.
- **Must understand without being taught:** they see only what was shared; a comment jumps to its second for everyone.
- **Negative paths:** no access (request-access page, says who will be asked) - signed up but in no group (waiting-for-access page) - a project that was not shared is simply absent, not "forbidden".

### `subadmin` (Sub-admin group)
- **Entry:** project page, Schedule card, or Access requests.
- **Main goal in <= 3 steps:** Schedule -> pick manual / fixed / custom and the time -> see the next three fire times in the project's timezone -> Save.
- **Second goal in <= 5 steps:** bind the tracker sheet: paste link -> review mapping -> fix `unmapped` -> see the exact first write -> confirm.
- **Must understand without being taught:** a skipped or blocked slot shows with its reason; nothing is written to the sheet before the preview is confirmed; a human edit in the sheet is never overwritten.
- **Negative paths:** no credential pair (schedule saves, slots show `blocked_no_credentials`) - previous run still going (`skipped_overlap`) - scheduler stale - header changed in the sheet (mapping `stale`) - a project they are not assigned to is absent.

### `admin` (CEO / Admin group; `lead` in practice)
- **Entry:** a video share link, the dashboard, or Access requests.
- **Review goal in <= 4 steps:** open the video -> type 2-3 pointers with timestamps -> Review -> read the summary and the 4-5 confirm-list rows.
- **Approve goal in <= 2 steps:** Access requests -> approve, for any video in any project.
- **Must understand without being taught:** each row jumps to its second; the page names the stretches nobody looked at; narration quotes are verbatim; who ran what and why a schedule did not fire.
- **Negative paths:** a pointer past the end of the video (reported, not clamped) - a transcript that could not be read (stated, not silent) - a change that would leave the system with no admin (refused by T-204).

## Group 10 screens and flows

| id | screen | who | flows |
|---|---|---|---|
| G1 | Project Videos (library; Add videos: file, zip, Drive link; outcome table) | dev, subadmin, admin | F1 |
| G2 | Video page (player, pointers box, review, comments, share link) | all with access | F2, F7 |
| G3 | Review result (summary, confirm-list, not-reviewed spans, provenance chips) | admin, dev | F2 |
| G4 | Tracker (bugs, filters, evidence, sync status) | per `report.view` | F3 |
| G5 | Tracker settings (sheet link, mapping proposal, first-write preview) | subadmin, admin | F4 |
| G6 | Schedule card and history (manual / fixed / custom) | subadmin, admin | F5 |
| G7 | Project page with Test button and run status | dev, subadmin, admin | F6 |
| G8 | My reports (website inbox) with the "email me reports" checkbox | all | F6 |
| G9 | Access requests (approve or decline, per `access.approve`) | dev (own), subadmin, admin | F7 |

Users, groups and project assignment (T-204) and Settings (T-203) are those units' screens, not G-screens.

- **F1 intake:** G1 -> pick file / zip / Drive link -> staged and validated against the admin limit -> per-member outcome table -> sources registered -> ingested into the product KG.
- **F2 review:** G2 -> pointers -> per-use approval check for the model provider (recorded once per project and provider) -> review job -> G3.
- **F3 bug loop:** run finishes -> verdicts -> bug loop -> G4 updates -> (if bound and confirmed) sheet sync.
- **F4 bind a sheet:** G5 paste link -> header read -> mapping proposed -> user edits and confirms -> write plan shown -> confirm -> first write -> later syncs automatic.
- **F5 schedule:** G6 save -> tick fires slot -> approval check -> enqueue on the T-203 queue -> run via the shared launcher -> report on the website and email to those who ticked; failure paths recorded in history.
- **F6 test on demand:** G7 Test -> RunRequest (identity from session) -> queue -> run -> report in G8, and email if the clicker ticked it.
- **F7 share and comment:** G2 share link -> sign-in -> allowed? view : "request access" -> approver acts on G9 -> comments.

## Group 11 — multi-role, multi-platform: user types and flows (2026-10-18)

Audience stays `internal-tool`. The AutoTester user types below come from Umesh's 2026-10-16 answers
(`docs/features/multi-role-platform/intent.md`); `lead` and `dev` are the types confirmed earlier. The
product roles a tester types in at onboarding (school admin, counsellor, parent, ...) are
`RoleAccount.role` values, **not** AutoTester user types, and no code names one.

| id | who | goal | patience | confirmed |
|---|---|---|---|---|
| `onboarder` | whoever starts a new project (tester, lead or dev) | hand over N platforms and their role accounts once and have every role tested | 3 | answer 4, 2026-10-16; fields drafted |
| `lead` | Umesh / product lead | see at the top whether the build leaks data or lets a role escalate; decide ship / no-ship | 1 | answer 3, 2026-10-16 |
| `dev` | the developer who must fix a P0 | reproduce the leak from the steps without seeing anyone's data | 2 | confirmed 2026-09-27 |
| `benchmark-owner` | Umesh as author of the CEO list | see recall, FP and time against his own list | 2 | answer 1, 2026-10-16 |

### `onboarder`
- **Entry:** the new-project form (T-208 extends it with a role-accounts block).
- **Main goal in <= 4 steps:** declare each platform (URL, allowed domains) and its links -> add each role account (role, platform, credential KEYS, tenant label, optional mailbox keys) -> save -> read the saved project listing every account.
- **Must understand without being taught:** a key is a name, the value goes in the masked `.env` editor; why an account was refused (the message names account, platform and the wider host).
- **Negative paths:** a key whose scope is wider than its own platform (refused with the reason) - a value typed into a key field (rejected) - a form that can only take one login (the failure this group removes).

### `lead`
- **Entry:** the unified report. **Main goal in <= 1 step:** read the P0 banner first (count, link to each repro), then the per-oracle table.
- **Must understand without being taught:** a leak is P0 and release-blocking whatever the evidence; an oracle that did not run reads `not built` or `not run` by name, never as clean.
- **Negative paths:** a clean report from a run that never probed (forbidden by R80) - a leak buried below the fold (forbidden by R73).

`dev` reads a finding's repro (role, platform, URL template, steps, count); `benchmark-owner` reads the scorecard (one recall line per technique, `not run` where the owner unit did not run).

### Group 11 screens and flows

| id | screen | who | flows |
|---|---|---|---|
| M1 | New project: platforms, links, role accounts | onboarder | F8 |
| M2 | Report header: P0 leak and privilege banner | lead, dev | F9 |
| M3 | Run summary: per-oracle ran / not built / not run table, per-link outcome | lead, dev | F9 |
| M4 | Benchmark scorecard (per-technique recall, FP over adjudicated, time) | benchmark-owner, lead | F10 |

- **F8 onboard:** M1 -> declare platforms and links -> add role accounts (keys only; values through the `.env` editor) -> scope check -> save (needs `project.create`; a value write needs `credentials.edit`).
- **F9 multi-role run:** a signed `RunApproval` -> one isolated context per role account -> platform links followed and reported -> cross-role scenario steps and timed assertions -> oracles (mailbox, tenant, privilege, API error, request budget, consistency, answer key, lint, responsive, credential policy, payment, negative input, state after action) -> findings with priority -> M2 banner first, then M3.
- **F10 benchmark:** the private atomic list is hashed and its time recorded before the run -> the run -> the existing bench scorer -> M4 (human gates: the atomic split, FP adjudication, the CEO's active hours).

## Flow → user types map

| flow | user types |
|---|---|
| onboarding + intake | tester |
| teaching / sources / VideoRequest | trainer, tester |
| crawl + consent | tester, release-manager |
| FlowSpec review gate | tester |
| catalog + case pruning | tester |
| run trigger + run view | dev, release-manager |
| report + coverage + damage control | lead, dev |
| settings / providers / .env editor | tester |
| video intake (file, zip, Drive link) | dev, subadmin, admin |
| review with pointers | admin, dev |
| bug loop + tracker | dev, subadmin, admin; tester (shared) |
| bind a sheet | subadmin, admin |
| schedule | subadmin, admin |
| test on demand + reports | dev, subadmin, admin |
| share, access requests, comments | dev, tester, subadmin, admin |
| onboard N role accounts across M platforms | onboarder |
| multi-role run + P0 leak banner | lead, dev |
| CEO-benchmark scorecard | benchmark-owner, lead |

## Out of scope (now)

- T-154 bounded adversarial pass and T-155 its tiered report — held pending a separate approval
  (Umesh, 2026-09-27). No probe traffic is sent in this push.
Decision claim D-041: "**Refused:** \"regenerate tests instead of maintaining them\" (docs/research/testsprite-2026-09.md §6)." <!-- decision-claim: {"id":"D-041","what":"**Refused:** \"regenerate tests instead of maintaining them\" (docs/research/testsprite-2026-09.md §6)."} -->
Decision claim D-041: "**Deferred to Umesh:** the differential base-vs-head oracle (research item E). It needs two deployable builds of the app under test." <!-- decision-claim: {"id":"D-041","what":"**Deferred to Umesh:** the differential base-vs-head oracle (research item E). It needs two deployable builds of the app under test."} -->
- Any run against a live user's credentials, or any write to production Mongo.
- **Group 10:** the company org-chart hierarchy beyond the four default groups (CEO > ... > sub-admin as a
  tree); Slack delivery and two-way chat; sheet providers other than Google Sheets (the binding interface
  is provider-agnostic); auto-fix of bugs, auto-assignment by code ownership, in-browser video editing;
  external (non-Vidysea) teams; multi-company `org_id` (PARKED). Reconciliation of video flows against the
  crawled KG is T-166, the any-model provider T-202, hosting and the run queue T-203, login and groups
  T-204: each is its own task and Group 10 consumes their seams.
- **Group 11:** phone, SMS and WhatsApp channels; joining a live video meeting; completing a real payment;
  any action the supplied account may not take outside an escalation probe; storing or sending to a model
  any third-party personal data a leak probe saw; product-specific code (no PathLynks role, URL or label
  in `src/`); re-deciding write policy (D-018, D-053) or the T-136 ordering rule.

## Seeds

- `qa/adapter.json` `personas` ← one entry per user type above (seeded by T-190).
- `qa/scenarios/<feature>.csv` ← one row per happy/negative path above.
