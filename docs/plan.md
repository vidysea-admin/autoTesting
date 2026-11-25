# Plan — AutoTester, remaining units

**Purpose:** the 3 remaining tasks (refreshed 2026-10-16 from `.goal/goal.json`: 89 of 92 tasks done, 3 pending: T-136, T-169, T-206) in dependency order — files touched, how each is tested, criticality, persona walk — and the tasks held on a human gate. Group 12 (T-221..T-228, report parity) and Group 13 (T-229..T-238, error capture), planned 2026-11-25 under D-137 item 6 and D-155 and not yet built, have sections after Group 11's (T-207..T-220, added 2026-10-18 under D-105).
**Open me when:** picking the next unit or wave, or asking what is deliberately not being built right now.

<!-- PLAN phase step 4, BACKFILL. Covers only what is NOT yet shipped; M0–M6 units are already
     checker-PASSed and live in docs/FEATURES.jsonl. Rows become qa/QUEUE.md TODO rows.
     2026-10-07 refresh (AT-744..756 drift): the 2026-09-27 list said "26 units"; nine of them have
     since closed (T-195, T-185, AT-335, T-186, T-189, T-191, T-192, T-150, T-171) and group 10 + the
     D-071 tasks were added. The count happens to be 26 again, but it is a different 26. -->

**Status 2026-10-14:** T-200 done. T-145, T-169, T-206: code done, live runs in progress under Umesh's production approvals. T-136: deferred until the human tester list arrives. Hosted Ubuntu check: deferred until host details arrive. TV9 clause 2 is decided by D-097.

**Spec:** docs/spec.md (backfill, 2026-09-27; Group 10 R32-R65 added 2026-10-07; Group 11 R66-R89 added 2026-10-18; Groups 12 and 13 R90-R118 added 2026-11-25) · **Status:** draft; Group 10 units T-197..T-201 are done (see `docs/features/team-loop/intent.md`); Group 11 (T-207..T-220, multi-role) is building: T-207 done, T-208..T-220 pending (see "Group 11 build units")

**Scope decisions (Umesh, 2026-09-27):** build order = everything, max parallel, bounded only by
measured RAM. Track C is built through C3 only; T-154 (adversarial pass) and T-155 (its report)
are **held for a separate approval** — no probe traffic in this push.

**What D-070 (Umesh, 2026-10-07) changed in this plan:**
- **T-125 and T-165 are unblocked.** The native-egress sandbox precondition is dropped: AutoTester
  runs a local visible browser and the full suite directly on whatever machine it is installed on,
  against any product given by URL plus supplied credentials (not Pathlynks-specific). The gate files
  carry `Answered: 2026-10-07`. T-125 cycle 4 and AT-113 cycle 4 (T-165) are the next runs. T-165 is
  **not done**: AT-113 cycle 3 FAILed/STALLED and cycle 4 is pending.
- **The FlowSpec review gate no longer blocks.** Video flows are reconciled by the system (each video's
  own knowledge graph is re-mapped onto the crawl's product KG; every flow kept, differences
  highlighted for developers). The DRAFT status stays as a label only and never blocks case
  generation from reconciled flows. This lands inside T-166; contract text comes through the
  checker's inbox fold-in, not this file.
- **Group 10 "Team loop" (T-197..T-201) is the top priority**, ahead of groups 5-9. Its scope widens
  to an in-product developer portal (T-198, grill in progress).
- **The tracker loop (T-199) is a parked must-have:** an in-product tracker with auto-validation and a
  Test button anyone can press. It is parked, not dropped, and not allowed to fall off the plan.
- **Push on checker PASS** (D-007 restated): everything built and validated is committed and pushed.

**What D-072 (Umesh, 2026-10-07) changed in this plan:** every Group 10 answer is in. Login is email and
password with open sign-up and admin moderation (T-204); access is AWS-IAM-style groups with checkbox
permissions, defaults CEO/Admin, Sub-admin, Developer, Tester; reports go on the website plus email by a
per-user checkbox; a schedule starts on a button, a fixed time or a custom time; the upload limit is an admin
setting (default 2 GB) and a Google Drive link is accepted; concurrency is a server setting (default 2);
production is Ubuntu, development stays on Windows; replay is still graded; new modules for T-176, T-202,
T-203, T-204 and Group 10 are authorized. Rows 1-5 below are now summaries; the build units are G1-G10 in
"Group 10 build units".

## Units (in dependency order; independent rows run in the same wave)

Group 10 first (top priority). Every group-10 unit goes through the maker PLAN gate first
(`docs/intent.md` → `/grill` → spec → plan → `qa/gates/plan-approved.md`); slugs here are proposed.

| # | unit slug | task | requirements | files it touches | how it is tested | criticality | persona walk | depends on |
|---|---|---|---|---|---|---|---|---|
| 1 | `t197-video-ingest-pointers` | T-197 | R32-R38 | see unit G2 | oracle `.work/pathlynks-dev-videos-oracle-2026-10-07.md` over the three Navnit sources; flow summary + 4-5 point confirm-list | high | required (admin) | G1 |
| 2 | `t198-developer-video-intake` | T-198 | R39-R42, R61-R63 | units G3 (zip, Drive link) and G9 (portal: share, access requests, comments) | safe zip expansion, one source per video, Drive link fetched by the system, admin-set limit; portal route table | high | required (dev, tester) | G1; T-204 |
| 3 | `t200-scheduled-autotest` | T-200 | R51-R55 | unit G5 | manual / fixed / custom; must respect the credential-derived approval (D-068); enqueues on T-203's queue | critical | required (subadmin) | G1, G4 |
| 4 | `t199-bug-loop-tracker` | T-199 | R43-R50 | units G6 (in-product) and G8 (sheet sync) | stable bug key; re-test updates, pass closes; mapping proposed then user-confirmed; first live write shown and confirmed (HUMAN_GATE) | high | required (dev, subadmin) | 1 |
| 5 | `t201-team-test-button` | T-201 | R56-R60 | units G4 (report delivery) and G7 (Test button) | report on the website, plus email if the user ticked it; AT-570 re-verified in G1 | critical | required (dev) | 3; T-204; T-203 queue |
| 6 | `t125-catalog` | T-125 | R8 | catalog module + schema | cycle 4 under D-051; pytest; blocked entries name their one unblocking action; CT6 amended to tier ordering + reporting (D-071) | low | skip (backend) | — |
| 7 | `t165-crawl-completion-c4` | T-165 | R3, R6 | `stages/explore.py` + crawl schema (`at113-crawl-completion`) | cycle 4: frontier exhaustion proven on a live crawl; every bound names what it left unreached | critical | skip (crawl engine) | — |
| 8 | `t151-track-c1-discovery` | T-151 | R30 | Track C discovery module | one narrow extra cycle (D-071: one scan-path deadline test, repair checker B only); every Signal cites a real `file:line`; no model chooses which checks run | high | skip (read-only discovery) | — |
| 9 | `t196-l10-citation-subject` | T-196 | governance | doctor rule L10 | a citing line's subject must match the cited entry's `What:`; still BUILDING | critical | skip (governance) | — |
| 10 | `at518-grandchild-pid-flake` | AT-518 | infra | probe process teardown | probe kill proven, not argued | medium | skip (infra) | — |
| 11 | `t190-persona-ux-advisory` | T-190 | R28 | `schema/user_persona.py`, grade/report surfaces | pytest: a UX finding can never change a PASS/FAIL; severity scored | high | required (lead, tester) | mini-grill first |
| 12 | `t202-any-model-provider` | T-202 | D-071 | LiteLLM-backed `Provider` behind `providers.base.Provider` | Gemini / Claude / OpenAI / Ollama / OpenAI-compatible chosen by config; `litellm` authorized in this unit only | high | skip (provider) | — |
| 13 | `t204-team-login` | T-204 | D-072 | email+password sign-up, session, groups with checkbox permissions, `require_permission` with scopes (`all`, `assigned`, `own`, `shared`), `credentials.view` (admin only by default), admin screens for users, groups, assignment; Group 10 consumes it, builds none of it | unauthenticated request to any page or state-changing route refused; new account has no access until in a group; first account becomes admin only in local dev, while on the hosted server only the `AUTOTESTER_FIRST_ADMIN_EMAIL` account is promoted and an unset variable promotes nobody (CLI bootstrap) (amended D-074, 2026-10-07); admin can disable, delete and change any account; saved credential values visible only with `credentials.view`; sessions never in logs | high | required (dev, tester) | G1 (router list) |
| 14 | `t174-cli-mcp` | T-174 | R25 | CLI modules + new MCP entry point | documented exit codes asserted; `--dry-run` sends nothing; MCP tools answer; `mcp` SDK authorized (D-071) | high | skip (CLI/MCP) | 6 |
| 15 | `t178-failure-bundle` | T-178 | R24 | `schema/` bundle model, report surfaces | bundle is atomic and replayable; pruning happens before LLM spend | high | required (dev) | 6 |
| 16 | `t179-deep-agents-lead` | T-179 | R26 | new `agents/` package wrapping existing stages as tools | guards proven to live in the tools, not the model; skills loaded via `skills=` | high | skip (agent layer) | — |
| 17 | `t176-script-replay` | T-176 | R23 | `Script` / `case.script_ref`, locator layer | a replayed script reproduces the run; semantic locators preferred over CSS | high | skip (engine) | 7 |
| 18 | `t166-eval-compiler-kg` | T-166 | R7 | `stages/expand.py`, new KG artifact; video KG reconciled onto the product KG (D-070) | every generated eval traces to its source; component PASS cannot hide workflow failure; every flow kept, differences highlighted | high | skip (engine) | 6, 7 |
| 19 | `t180-subagents` | T-180 | R26 | `agents/` | the grader subagent holds no action tools (C7); judge vendor named, warned when it matches | high | skip (agent layer) | 16 |
| 20 | `t152-track-c2-registry` | T-152 | R30 | check registry reusing T-125's Catalog | kind→checks is a literal table a checker can re-derive | low | skip | 6, 8 |
| 21 | `t177-browser-use-fallback` | T-177 | R23 | actuator + revived `agent_loop.run_with_fallback` | an unknown screen is driven with typed outputs; AT-253 dead code is alive | high | skip (actuator) | 17 |
| 22 | `t167-langgraph-regression` | T-167 | R21 | `stages/orchestrate.py` → LangGraph 1.x | a release trigger runs the approved suite; consent via `interrupt()`; resumes after a crash | critical | required (release-manager) | 18 |
| 23 | `t181-agent-gain-measured` | T-181 | R26 | `agents/` + bench | measured gain vs the plain pipeline on a fixture; per-run token/cost budget enforced | high | skip (measurement) | 19 |
| 24 | `t153-track-c3-behavioural` | T-153 | R30 | behavioural checks over a captured run | the capturer never grades (C7); every capture scrubbed before a judge sees it | high | skip | 20 |
| 25 | `t168-damage-control-report` | T-168 | R22 | report layer | blocked/unvisited never renders as pass; one operator-readable report | high | required (lead) | 7, 22 |
| 26 | `t203-hosted-website` | T-203 | D-071, D-072 | Docker image and Ubuntu deploy guide (dev stays on Windows; code runs on both), HTTPS, persistent store, Host allow-list (AT-758) with `AUTOTESTER_ALLOWED_ORIGINS`/`_HOSTS`, **run queue** (one run per project, server-wide concurrency setting default 2), **server settings and admin Settings page** (upload limit default 2 GB, zip caps), tick timer unit; domain comes later | UI runs on Ubuntu for the Vidysea teams; Group 10 tests pass on Ubuntu; no secret baked into the image; queue obeys the setting; server host and DNS remain a HUMAN_GATE before first deploy | critical | required (dev) | 13, G1 |

Closed since the 2026-09-27 list (no longer in this plan): T-195, T-185, AT-335, T-186, T-189,
T-191, T-192, T-150, T-171 (all checker-PASS or fixed; see `docs/FEATURES.jsonl`).

## Landed 2026-10-16 (checker PASS)

- docker-deploy-hardening: Cloud Run deploy self-diagnoses exit 126 (preflight + smoke RUN) — `qa/verdicts/docker-deploy-hardening.md`
- dockerfile-merge-fix: non-root USER and exec in diagnostics wrapper restored after devops merge — `qa/verdicts/dockerfile-merge-fix.md`
- ledger-tick-integrity: atomic `.last-tick` writes, lock sidecar, retry (AT-644, AT-645, AT-676) — `qa/verdicts/ledger-tick-integrity.md`
- flowplan-writer (AT-898): REPORT persists one FlowPlan per fully graded flow — `qa/verdicts/flowplan-writer.md`
- xlsx-formula-guard: `clean_cell` neutralises leading `= + - @` in exported cells (AT-925, AT-582) — `qa/verdicts/xlsx-formula-guard.md`

## Held / blocked (not in this plan's waves) - rewritten 2026-10-10 (D-080, D-081)

| task | why |
|---|---|
| T-136 | HELD on `qa/gates/t136-independent-human-list.md` (open). Scored on **Pathlynks** (D-080 item 4), not ERP; the ERP truth sheet is not on the critical path. AutoTester's Pathlynks report is delivered first (D-081 item 2), so recall is computable only from a list written without sight of that report (AT-653, `qa/contracts/bench.md` K6-K9): a tester who has not seen it, or Umesh before he opens it |
| T-169 | HELD: depends on T-136 (the same open gate) and on the finish line O6 scored on Pathlynks |

Not held any more:
- **T-122** is done on Pathlynks (`qa/verdicts/t122-first-login-run.md`, checker PASS cycle 1); ERP is the second product, parked until Pathlynks is proven (D-080 item 4).
- **T-145** runs on Pathlynks with the `PATHLYNKS_USER_*` test account under Umesh's full approval (D-081 item 3): the maker mints a signed per-run RunApproval row (D-018) for each run. Its report is delivered to Umesh first (D-081 item 2).
- **T-154 and T-155** are no longer held for a separate approval (D-081 item 3 supersedes the 2026-09-27 hold). T-154 builds after T-153 and each adversarial run still writes its own signed row naming target and scope; T-155 follows T-154.

No longer held (D-070, 2026-10-07): T-125 and T-165 (runtime egress gate answered), and the FlowSpec
review gate (status label only). Answered by D-072: the T-204 login mechanism (email and password) and the Group 10 access model.
Answered by D-081 (2026-10-10): the email sender and credentials (from d:/erp, AutoTester-prefixed keys), the Google identity for Drive links (the existing gws login), run approvals, and Pathlynks-report-first.
Group 11's credential and human gates are listed in "Group 11 build units" above (role accounts, IMAP host and keys, the CEO-list split and hash, FP adjudication, active hours); they gate T-212's live leg and T-218 only.
Still owed a human answer: the real T-203 server host and DNS (T-203 runs locally for now; this gates only the hosted check of T-206), the independent human bug list for T-136/T-169, and the first live write of T-199 (deferred by Umesh; T-199 builds a dry run only).

## Group 10 build units (G1-G10) — refreshed with Umesh's answers, 2026-10-07 (D-072)

This section replaces the single-row sketches in units 1-5 above. Spec: R32-R65. Intent: O8-O15
(`docs/features/team-loop/intent.md`). The draft contract proposals live in `.work/plan-g10/` (scratch)
and are handed to the checker through `qa/feedback-inbox.md` after approval.

**Findings that shape the units (measured on origin/master 642ab4bd, `wc -l`):**
1. **Files Group 10 would extend are at the 300-line cap:** `ui/app.py` 300, `schema/enums.py` 300,
   `store/project_store.py` 300, `ui/routes_report.py` 300, `stages/report_export.py` 299, `cli.py` 295,
   `cli_video.py` 286, `core/paths.py` 287, `stages/ingest.py` 277. Room exists in `schema/project.py` (167),
   `ui/routes_runs.py` (193), `sources/drive.py` (204), `ui/routes_sources.py` (261), `ui/helpers.py` (253).
   So the bulk of the work is new split modules. **D-072 item 2 already authorizes the Group 10 split
   modules** (each at most 300 lines with a one-job docstring, judged by the checker), so no bundled
   authorization gate is needed.
2. **`app.py` has no room for a router line.** T-203 and T-204 also add routes. G1 therefore lands first and
   moves router registration to a list in `ui/routers.py`; whoever of T-203, T-204 or G1 lands first creates it.
3. **`trigger_run` is synchronous** (`ui/routes_runs.py`, `ui-run.md` RU1: "no background job queue"). The
   async request, the queue and the concurrency cap are **T-203's**; the checker amends RU1 for that unit.
   G1 extracts the one `run_launcher.py` the queue worker, the scheduler and the button all call.
4. **AT-570 reads closed in code** (`routes_runs.py` `_require_live_case_approval`); G1 re-verifies it and the
   stale T-201 note is corrected. What still gates scheduled and button runs is the **D-068
   implementation** (credential-derived approval), owned by the `d063-grant-budget` branch.
5. **D-070 part 4 vs the T-199 goal row:** T-199 splits into an in-product tracker first (G6) and sheet
   sync second (G8). **D-070 part 3 vs D-071:** the role hierarchy question is closed by D-072: groups with
   checkbox permissions, owned by T-204.

**Contracts already written by the checker (6f351e11, per D-072):** `qa/contracts/auth.md` (T-204, permission catalogue and default groups, AU*), `qa/contracts/hosting.md` (T-203, HO1-HO21 and HO34-HO38; plus Group 10 rows HO22-HO24 schedule -> G5, HO25-HO29 report on the website and email checkbox -> G4, HO30-HO33 upload limit and Drive link -> G3). Those rows govern; the proposals in `.work/plan-g10/` keep only what they do not state (pointer review, bug loop, sheet sync, Test button, portal objects). The permission keys in the units below are `auth.md`'s.

**Ownership (spec.md "What T-204, T-203 and Group 10 each own"):** T-204 = sign-up, sessions, groups,
permissions, scope check, `credentials.view`, admin screens for users/groups/assignment. T-203 = Ubuntu
deploy and guide, run queue, concurrency setting (default 2), server settings and Settings page (upload
limit default 2 GB), Host allow-list, the tick timer unit. Group 10 builds neither; it registers
permission keys as data, calls `require_permission`, enqueues runs, and reads the limits.

| # | unit slug | task | reqs | files it touches (E = edit in place, N = new) | how it is tested | criticality | persona walk | depends on |
|---|---|---|---|---|---|---|---|---|
| G1 | `g10-0-headroom` | T-205 (new row) | R63, R65 | E `ui/app.py` (router list out), `core/paths.py` (+helpers), `schema/project.py` (`schedule`, `tracker` optional), `ui/routes_runs.py` (launcher out); N `ui/routers.py`, `stages/run_launcher.py`, `store/team_store.py`, `schema/team_enums.py` (or split `enums.py`; checker rules) | pytest + `autotester doctor`; routers register in the same order as before; manual run and `trigger_run` call the one launcher; AT-570 test; `project.json` round-trips with and without the new fields | medium | skip | - |
| G2 | `t197-pointers-review` | T-197 | R32-R38 | E `cli_video.py` (`--pointers`, delegate), `stages/ingest.py` (hook only); N `schema/video_pointer.py`, `schema/video_review.py`, `stages/video_pointers.py`, `stages/video_review.py`, `prompts/video_review_v1.md`, `cli_video_review.py`, `ui/routes_video_review.py` | table-driven grammar tests; fake Provider records requested frame times (coverage superset proof); hallucinated seconds and fake quotes (downgrade proof); redaction proof; live acceptance on the 3 redacted Navnit videos against the 13-row oracle (per-use Gemini approval recorded 2026-10-07) | high | required (admin) | G1 |
| G3 | `t198a-zip-drive-intake` | T-198 | R39-R42, R65 | E `sources/drive.py` (link parse + `fetch_to_stable_path`), `cli_video.py` (`fetch-drive`), `ui/routes_sources.py` (zip and Drive-link branches delegate), `schema/project.py` (`Source.uploaded_by/at/origin`); N `sources/zip_intake.py` | zip-slip, symlink, device, bomb, nested-zip, crash-mid-expansion, corrupt-member fixtures with a sentinel outside staging, on Windows and Linux path rules; fake `DriveClient` per failure class; `hosting.md` HO30-HO33; streaming limit read from the settings value (2 GB default) | high | required (dev) | G1; T-204 identity (until then loopback-only stub); T-203 settings (until then a typed default) |
| G4 | `t201a-report-delivery` | T-201 | R58, R59 | N `schema/delivery.py` (`DeliveryRecord`, `NotificationPref`), `stages/report_delivery.py`, `delivery/inbox.py` (website), `delivery/email.py` (behind the email gate), `ui/routes_inbox.py` | message and page share one computed label; forged recipient ignored; `hosting.md` HO25-HO29; per-user email checkbox (default off) decides email; delivery failure leaves the verdict unchanged; no secret or sign-in-free link in a message | high | required (dev) | G1; T-204 identity; email adapter waits on the sender/credentials gate |
| G5 | `t200-schedule` | T-200 | R51-R55 | N `schema/schedule.py`, `stages/scheduler.py`, `cli_schedule.py`, `ui/routes_schedule.py`; E `schema/project.py` | `hosting.md` HO22-HO24 plus pure `due()` over manual/fixed/custom with injected clock and timezone table; two concurrent ticks fire one run; kill-and-resume catch-up; no credential gives zero requests at the transport; the tick enqueues on T-203's queue and the one launcher is used; atomic marker on both OSes | critical | required (subadmin) | G1, G4; D-068 implementation; T-203 queue for integration (pure parts start earlier) |
| G6 | `t199a-bug-loop` | T-199 | R43-R46 | E `stages/issues.py` (adapter, at most 58 lines); N `schema/tracked_bug.py`, `stages/bug_loop.py`, `ui/routes_tracker.py` | exhaustive transition table; same run processed twice; case deleted gives `stale`; INCONCLUSIVE/BLOCKED never closes; replayed runs count (D-072); three-run fixture | high | required (dev) | G1; G2 for the video-issue adapter |
| G7 | `t201b-test-button` | T-201 | R56, R57, R60, R64 | E `ui/project_view.py` (button); N `ui/routes_team_run.py`; no queue code | unauthenticated POST makes no run dir; no `project.run` gives 403 naming it; identity from session; the second press returns the existing request; blocked run still delivers; the queue is a fake with T-203's interface | critical | required (dev) | G1, G4, G5's launcher use; T-204; T-203 queue |
| G8 | `t199b-sheet-sync` | T-199 | R47-R50 | N `schema/tracker_binding.py`, `stages/tracker_mapping.py`, `stages/tracker_sheet.py`, `prompts/tracker_mapping_v1.md`, `ui/routes_tracker_binding.py`, `cli_tracker.py` | fake `SheetClient` with two header layouts; zero writes before confirmation; plan-hash change forces re-confirm; human-edited cell survives; outage leaves the tracker correct; mapping payload is header cells only | critical | required (subadmin) | G6; the live first write to the real Pathlynks Tracker is a HUMAN_GATE |
| G9 | `t198b-dev-portal` | T-198 | R61-R63 | N `schema/video_share.py` (`Share`, `AccessRequest`, `VideoComment`), `stages/video_access.py`, `ui/routes_video_portal.py`, `ui/routes_access_requests.py`; E `ui/routes_video.py` | route-by-route permission table with the UI ignored; non-member gets request-access and never the bytes; `access.approve` scoped `own` for a developer, `assigned` for a sub-admin, `all` for admin; comment offsets validated; share link needs sign-in | high | required (dev, tester) | G3; T-204 |
| G10 | `g10-acceptance` | T-206 (new row) | O8-O15, O6 | none; evidence only | end to end on Pathlynks: redacted videos, reviews, bugs, a schedule tick, a Test press, reports on the website and by email for a user who ticked it; review recall against the oracle as numbers; persona walks in a live browser; Ubuntu run once T-203 deploys | critical | required (dev, admin) | G2-G9; T-203 for the hosted check |

**Waves:** after G1, run G2, G3 and G4 in parallel. Then G5, G6 and G7 (G5 and G7 integrate with T-203's queue,
so their pure parts start first). Then G8 and G9 in parallel, then G10. **Slices:** S5 = G1-G4, S6 = G5-G7,
S7 = G8-G10. Until T-204 lands, units that need identity run on a loopback-only single-user stub that
refuses to start on a non-loopback host.

**HUMAN_GATEs inside the group (status after D-081, 2026-10-10):** (1) email sender address and credentials:
ANSWERED (from d:/erp, AutoTester-prefixed keys; `qa/gates/email-sender-credentials.md`); (2) the Google identity the
server uses for Drive links: ANSWERED (the existing gws CLI login; `qa/gates/drive-identity.md`); (3) the first live
write to the real Pathlynks Tracker: OPEN, deferred by Umesh ("vo in future hogaa abhi nhi"), so G8 builds and proves a
dry run on a fake sheet only (`qa/gates/t199-first-live-write.md`); (4) T-203's server host and DNS: PARTIAL, T-203 is a
local deployment on the dev machine for now and the real host and DNS stay open, gating only G10's hosted check
(`qa/gates/t203-host-and-dns.md`).

**Group 10 risks:** (1) review quality (O8) is measured against a human; a poor recall is reported as a
number, not patched into a pass. (2) Zip and upload handling on a hosted server is an attack surface;
senior-software-engineer review is mandatory on G3 and on G9's route table. (3) A schedule that fires against a
product nobody watches: mitigated by credential-derived approval, single-flight and the stale-scheduler marker.
(4) Sheet writes are outward-facing; confirmed mapping, plan-hash first write, append/update only. (5) Two
sessions building T-203/T-204 and Group 10 at once will collide on `ui/app.py`; G1 first, then everyone registers
through `ui/routers.py`.

## Group 11 build units (T-207..T-220) — multi-role, multi-platform (D-104 start, D-105 docs, 2026-10-18)

Spec: R66-R89. Intent: O16-O21 (`docs/features/multi-role-platform/intent.md`). Contract:
`qa/contracts/multi-role-platform.md` (MP1-MP35, MPI1-MPI6; criteria are the authority, this table only orders the work).
Wave detail and per-unit briefs: `.work/g11-wave-plan.md` (private scratch). D-104 (Umesh, 2026-10-17) started the
build before real role credentials exist: a unit that needs a live account builds to green fixtures and then stops at
a **credential gate**, not a build gate, and the gated leg is a separate open criterion (MP34, MP35).

**State on int/1017 (2026-10-18):** T-207 is built and checker-PASSed (`qa/verdicts/t207-multirole-schema.md`); T-208..T-220
are pending in `.goal/goal.json`. Everything below the T-207 row is planned, not built.

| G | unit (task) | reqs / criteria | files (N = new, E = edit in place) | tier | depends on | gate |
|---|---|---|---|---|---|---|
| W1 | `t207-multirole-schema` (T-207) **done** | R66-R68 / MP1-MP3 | N `schema/multi_role_enums.py`, `platform.py`, `platform_link.py`, `role_account.py`, `mailbox_ref.py`; E `schema/project.py` | M | — | none |
| W2 | T-208 role onboarding | R69-R71 / MP4-MP6 | N `stages/role_onboarding.py`, `ui/routes_role_accounts.py`, `ui/role_accounts_view.py`; E `ui/routers.py` | L (auth, credential write; dual check) | T-207 | persona walk as `onboarder` needs no product credential |
| W2 | T-209 finding, leak evidence, P0 banner | R72-R75 / MP7-MP10 | N `schema/multi_role_finding.py`, `schema/leak_evidence.py`, `stages/finding_priority.py`, `stages/leak_evidence.py`, `stages/report_banner.py`; E `stages/unified_report_render.py` (`unified_report.py` not edited) | L (security; dual check) | T-207 | none |
| W3 | T-210 multi-role session, link following | R76-R77 / MP11-MP12 | N `stages/multi_role_session.py`, `stages/platform_links.py` (reads `browser/session.py`, `stages/parallel_run.py`) | L (concurrency) | T-207, T-209 | none |
| W4 | T-211 cross-role runner, oracle registry | R78-R80 / MP13-MP15 | N `schema/cross_role_scenario.py`, `role_step.py`, `cross_role_assertion.py`, `oracle_context.py`, `stages/cross_role_runner.py`, `stages/oracle_registry.py` | L (timing) | T-210 | none |
| W5 | T-212 mailbox oracle | R81 / MP16-MP17 | N `sources/imap_mailbox.py`, `stages/oracle_mailbox.py`, `schema/mail_observation.py` | M | T-211 | **credential gate**: IMAP host and per-role mailbox keys gate the live read (MP34) only; the fake-server build is not gated |
| W5 | T-213 authz oracles | R82 / MP18-MP20 | N `stages/oracle_tenant.py`, `stages/oracle_privilege.py` (models its bounded pass on `stages/adversarial.py`) | L (tenancy; dual check) | T-211, T-209 | a live probe needs a signed `RunApproval` (D-018, D-096) |
| W5 | T-214 network oracles | R83 / MP21-MP22 | N `stages/oracle_api_error.py`, `stages/oracle_request_budget.py`, `schema/request_budget.py` | M | T-211 | none |
| W5 | T-215 consistency, answer key | R84 / MP23-MP24 | N `stages/oracle_consistency.py`, `stages/oracle_answer_key.py`, `schema/entity_reading.py`, `schema/answer_key.py` | M | T-211 | none |
| W5 | T-216 copy lint, responsive sweep | R85 / MP25-MP26 | N `stages/oracle_copy_lint.py`, `stages/oracle_responsive.py`, `schema/lint_rule.py` | M | T-211 | none |
| W5 | T-219 negative input per role | R87 / MP32 | N `stages/oracle_negative_input.py` (reads `stages/expand.py`, not edited) | M | T-211 | none |
| W5 | T-220 state after action | R88 / MP33 | N `stages/oracle_state_after.py`, `schema/state_probe.py` | M | T-211 | none |
| W6 | T-217 credential policy, payment presence | R86 / MP27-MP28 | N `stages/oracle_credential_policy.py`, `stages/oracle_payment.py` | M | T-211, T-212 | live mail checks wait on the T-212 credential gate (MP34) |
| W7 | T-218 CEO-benchmark acceptance | R89 / MP29-MP31, MP35 | N `stages/ceo_benchmark.py` (reuses `stages/bench.py`, `stages/acceptance_comparison.py`) | L (live production run) | T-208, T-212..T-217, T-219, T-220 | **credential gate + three human gates** (below) |

**Waves:** W1 alone; W2 runs T-208 and T-209 in parallel (disjoint files); W3 needs T-209; W4 follows T-210; W5 opens seven
units at once (T-212, T-213, T-214, T-215, T-216, T-219, T-220: no two share a file), bounded by RAM like every wave here;
W6 (T-217) starts the moment T-212 PASSes; W7 is last. T-207 is the only unit with no dependency.

**File ownership (no two parallel builders share a file):** `schema/multi_role_enums.py` is created and edited by T-207
only (MPI3); a later unit that needs a new enum defines it in its own schema file. `ui/routers.py` is edited by T-208
only in this group (Group 10 units also register there, so T-208 rebases on whatever master holds). `stages/oracle_registry.py`
names every oracle module up front (T-211), so the oracle units never edit it. `docs/MAP.md` and `docs/SNAPSHOT.md` are
regenerated by whoever merges, not hand-edited by builders.

**Credential and human gates (Group 11):**
1. Real role accounts (8 roles across 3 platforms) and their per-project keys in the repo-root `.env`: Umesh supplies them
   later (D-104). Gates the live legs only: MP34 (live mailbox), MP35 (live acceptance). Build criteria pass on fixtures.
2. IMAP host and per-role mailbox keys (T-212 live leg, T-217 live mail checks, the inbox technique in T-218).
3. T-218 only: the atomic split of the CEO list confirmed by Umesh with its sha256 pinned before the run; adjudication of
   AutoTester-only findings (the FP rate); the CEO's active hours for the time number (until then time reads `unknown`).
4. Mailboxes for accounts created inside a run (the admin creates counsellors and students).
5. A signed `RunApproval` for any live run (D-018, D-096); a real-money charge is never completed; an escalation probe that
   succeeds is reverted in the same run.
A builder who reaches green fixtures writes `credential-gate: <what is missing>` in the manifest and stops; the build is not
asked for again (D-104).

**Group 11 risks:** (1) a leak oracle that stores or prompts a model with another tenant's data would itself be the leak;
MPI1 and the canary sweep in MP9 are the guard, and T-209 and T-213 get a dual check. (2) The CEO benchmark is easy to game
by writing scenarios from its findings; the contamination rule (MP30, MPI2) labels and excludes any such scenario.
(3) Seven parallel oracle units share one RAM budget and one registry contract; a registry change is a T-211 change.

## Group 12 build units (T-221..T-228) — report parity (D-137 item 6 approved 14 Nov, D-155 priority 2, 2026-11-25)

Spec: R90-R105. Intent: O22-O27. Contract: `qa/contracts/report-parity.md`, written by `/checker` (not yet). Approved text: lines 165-240 of
`C:/Users/Lenovo/.claude/plans/check-like-what-all-glittery-moth.md`. Gate: `qa/gates/plan-approved-g12.md`. Task ids T-221..T-228 are reserved here;
the maker adds the rows to `.goal/goal.json` when the contract exists. Nothing in this group is built.

**Feeds in from outside the group:** the crawl runner (D-142, contract X29, Lane 1) so crawls run on the deployed site and produce a crawl to report on;
the Phase 0 merge of `202f7c2f` (report-email 409, stored verdicts not displaying); and Group 13 (error capture), whose one error list per crawl and
per run (T-238) is the input of the grouping unit T-222.

| G | unit (task) | reqs | files (N = new, E = edit in place) | tier | depends on | gate |
|---|---|---|---|---|---|---|
| R1 | `report-row` (T-221) the row model, adapters, severity table, fixed sentences | R90, R91, R93 | E `schema/unified_report.py` (125), `stages/unified_report_findings.py` (29) | M | none | `/checker` writes `report-parity.md` first |
| R2 | `report-evidence-check` (T-223) quote must be in stored evidence, else the row is held back and counted | R92 | E `stages/unified_report_findings.py` or, if it passes 300 lines, a file proposed to Umesh by name | M | T-221 | none |
| R3 | `report-render-export` (T-224) P0 banner then every P1 and P2 row, role filter, xlsx and CSV in the team's column order | R95, R96 | E `stages/unified_report_render.py` (180), `ui/routes_unified_report.py` (36), `stages/report_export.py` (297, at cap), `ui/routes_report.py` (288) | M | T-221, T-223 | none |
| R4 | `report-grouping` (T-222) repeats under one key with counts; navigation and overlay rows to the tool-failure sheet; 191 raw rows to about 12-15 | R94 | E `stages/crawl_report.py` (234), `ui/routes_issues.py`, `ui/routes_tracker.py` (read only unless a column changes), the crawl-issue converter of D-106 (the contract pins the file) | L | T-221, T-238 (error list), D-142 crawl runner | Umesh sees the 13 Nov before/after counts |
| R5 | `report-wording` (T-226) model-written title, suggestion, proposed severity, with grader and the 50-row set | R97, R98 | N `prompts/report_wording_v1.md`, `stages/report_wording.py` (named in D-137 item 6); E `stages/unified_report_findings.py` | L (secrets before a model call; `ai-engineer` review) | T-221, T-223 | **human set**: a person marks 50 of our own findings (error rate stated); until then text is labelled "AI-written, not reviewed" |
| R6 | `known-bug-compare` (T-227) dated team list, one-to-one comparison, labelled re-checks | R99, R100, R101 | E `schema/bench.py` (211), `stages/known_bugs.py` (36), `scripts/known_bugs_corpus.py`, `stages/acceptance_comparison.py` (169), `schema/acceptance.py` | M | T-221 | the list itself is private; count and hash recorded before a run; T-136 stays open |
| R7 | `crosscheck-start` (T-225) scenario loader, CLI command, UI button, signed approval, Pathlynks declared as two role accounts | R102, R103, R116 | N `cli_crosscheck.py`, `stages/scenario_loader.py` (named in D-137 item 6); E `cli.py` (300, at cap: one registration line only), `projects/pathlynks/project.json` (key names only) | L (consent and secrets; dual check) | none (reads `stages/cross_role_runner.py`) | a signed approval before any live start; the two accounts sit in different environments, so a live cross-role result is "not run" until Umesh supplies linked accounts (D-155) |
| R8 | `scheduled-report-and-mail` (T-228) scheduled run's report in "My reports"; one real report email; arrival check afterwards | R104, R105 | E the files the diagnosis names (the scheduler and "My reports" path; `stages/run_launcher.py` (298, at cap) is read-only unless named); no mailbox reader in AutoTester | M | Phase 0 (409 fix merged); diagnosis first | the `gws` read of Umesh's mailbox gets its own dry run and yes (D-155) |

**Waves (D-155 table):** Wave 2 builds T-221, then T-223, then T-224 as one builder's chain (all on `unified_report*` files, so one owner, in sequence).
Wave 3 builds T-226, T-227 then T-225 (one builder; no shared file, so they split if RAM allows), and T-228 beside the Group 13 DOM lane. T-222 waits for
T-238 and runs in Wave 4. D-155 caps builders at 4 at once and one release per wave.

**Not in this group (held on accounts, D-155, owner direction 25 Nov):** waves 2c and 2d of the approved text (checks that do not exist yet; cross-role journeys
that need a student and a counsellor in the same environment); data leaking between schools, a lower role granting a higher one, emails reaching the right person,
predictable default passwords. Wave 2b needs no new code beyond T-225: the G11 oracles for copy, layout, invalid input, API errors, payment path and score key
already exist and T-225 only gives them a caller. Project `vidysea.com Further Studies` (decision 5 of the approved text) is a separate project onboarding and is
not planned here.

**Group 12 risks:** (1) AI-written wording is the one place this group sends screen text to a model; R97 limits it to test demo accounts and R98's grader is a different
agent from the writer. (2) The report row is easy to over-build; it stays reader-side, so stored shapes do not change (R90). (3) Several of the files named are at 288-300
lines: a unit that cannot stay under the cap stops and asks for a named new file rather than creating one.

## Group 13 build units (T-229..T-238) — error capture (D-155 priority 3, 2026-11-25)

Spec: R106-R118. Intent: O28-O31. Contract: `qa/contracts/error-capture.md`, written by `/checker` (not yet). Survey: `.work/plan-d155/error-capture-inventory.md`
(private scratch; read at commit `a42eaf0e`). Gate: `qa/gates/plan-approved-g13.md`. Task ids T-229..T-238 are reserved here. Nothing in this group is built. D-155 authorizes
no code file: every unit edits in place, and a unit that cannot (most files below are at 298-299 lines) stops and asks for a decision entry that names the new file.

Each unit's unit of work is the same: capture the signal in the per-screen observation step, store it in a schema model, show it as a report row with evidence, and ship a
fixture page that produces it with a test that proves the row (R118).

| G | unit (task) | reqs | files (E = edit in place) | tier | depends on | gate |
|---|---|---|---|---|---|---|
| E1 | `case-run-observer` (T-229) the case-run path gets the crawl's page observer | R106 | E `ui/run_execution.py` (299, at cap), `stages/execute.py` (288), `browser/observe.py` (192) | L (touches the run path for every case) | none | none |
| E2 | `frontend-signals` (T-230) `pageerror`, page `crash`, CSP and mixed-content, WebSocket | R107, R108 | E `browser/observe.py`, `schema/issue_kind.py` (28) | M | T-229 (same file, sequential) | none |
| E3 | `api-call-record` (T-231) method, URL, status, time and screen per call; failures kept; documents, API calls and assets separated; 401 and 403; slow responses | R110 | E `stages/network_capture.py` (93), `browser/observe.py`, `schema/crawl.py` (299, at cap) | L | T-230 (same file) | none |
| E4 | `body-errors` (T-232) 5xx bodies, 200 with an error in the JSON body, leaked stack traces, from a bounded scrubbed body read | R111 | E `browser/observe.py`; scrub through `core/redact.py` | L (reads response bodies: secrets and personal data; dual check) | T-231 (same file) | the stored value is a class plus a short scrubbed excerpt, never raw body text |
| E5 | `owned-hosts` (T-233) product-owned hosts outside `allowed_domains` observed as issues, not dropped | R112 | E `stages/explore_safety.py` (207, `classify_request`), `schema/project.py` for the per-project declaration | M (touches the crawl guard; checker decides on dual) | none | which hosts a project may declare is Umesh's call: Pathlynks's S3 bucket and `countriesnow.space` are the two seen so far |
| E6 | `errored-edges` (T-234) timeouts and lost-return edges become issues with their reason | R109 | E `stages/explore_node.py` (298, at cap), `stages/execute.py` | M | T-229 | after the crawl-depth merge (both edit explore files, D-141, D-142) |
| E7 | `screen-evidence-link` (T-235) fill `ScreenNode.console_errors` and the failed-request count; issue carries status, method, screenshot ref; console and network rows of one failure merge | R113 | E `stages/explore_node.py`, `schema/crawl.py`, `schema/screen_graph.py` (254), `stages/crawl_report.py` | L | T-234, T-231; Lane 1 stop-rule amendment (edits `schema/crawl.py:66-69`, so this waits for it) | none |
| E8 | `visible-error-text` (T-236) record visible error text during a crawl; render the DOM row in the run and crawl reports | R114 | E `stages/explore_node.py`, `browser/error_text.py` (84), `stages/report_export.py` (297, at cap), `ui/routes_report.py` | M | T-235 | none |
| E9 | `screen-health` (T-237) blank page, endless spinner, failed images, dead controls, unresolved links, each bounded per screen | R115 | E `browser/evidence.py` (211), `stages/explore_node.py`, `schema/issue_kind.py` | M | T-236 | thresholds (spinner wait, link budget per screen) are proposals in the contract; Umesh sets them if he wants other values |
| E10 | `error-list` (T-238) one list per crawl and per run, per screen, merged, "not observed" where a path cannot see a signal | R117 | E `stages/crawl_report.py`, `stages/report_export.py`, `ui/routes_report.py`, `stages/unified_report_findings.py` (the adapter T-222 reads) | L | T-229..T-237 | the live crawl's list shows console, request and visible errors with evidence (checked in D-155 Phase V) |

**Order and ownership.** Three chains, because no two parallel builders may share a file: **lane A** `observe.py` and the run path, in sequence T-229, T-230, T-231, T-232
(Wave 2, beside the crawl runner); **lane B** `explore_node.py` and the crawl schema, in sequence T-234, T-235, T-236, T-237 (Wave 3, once the crawl-depth and
stop-rule edits have merged); **lane C** T-233 alone (`explore_safety.py`). T-238 closes the group after lanes A and B. D-155 says if the crawl runner and the error-capture
unit turn out to edit the same file, error capture moves to Wave 3 and the report unit moves up; the runner's list (`routes_crawls.py`, `crawl_view.py`, `app.py`,
`explore_runtime.py`, `explore_status.py`, `explore_summary.py`, `crawl_store.py`) shares no file with lane A, but the stop-rule amendment edits `schema/crawl.py`, which T-231 and T-235 also edit, so those two are the ones that move.

**Held, not in the approved list (scope freeze, D-155):** accessibility checks (no signal in the approved plan's table); layout overflow other than through the existing G11
oracle (T-225 gives it a caller); full response capture for non-first-party hosts.

**Group 13 risks:** (1) T-232 reads response bodies and could itself store a student's data; the stored value is a class and a short scrubbed excerpt, a body flagged as a
leak is never sent to a model, and the unit gets a dual check. (2) T-229 changes the run path for every case, so its fixture proof includes a case with no error to show the
observer adds no failure. (3) Most observation files sit at the 300-line cap; the contract's honest fallback is a named new file by decision entry, not an overlong file.
(4) A crawl runs alone on the laptop (memory): fixture proofs run on fixture pages, live proofs run on the deployed site.

## Mongo-store build units (U1-U12, G1) — AutoTester state in one Mongo database (D-120, D-121, D-122, 2026-10-29)

Contract: `qa/contracts/mongo-store.md` (M1-M48; criteria are the authority, this table only orders the work). Design read:
`.work/mongo-store-design.md`. Unit ids are registered in `.goal/goal.json` at build time. **Dual** = two independent fresh checkers.

| unit | what | tier | depends on | gate |
|---|---|---|---|---|
| U1 | `schema/store_config.py`, `store/mongo_guard.py`, fake client, fence tests (M1-M12) | CRITICAL, dual | — | none |
| U2 | `store/filestore.py` Protocol + `FileBackend` (M13-M15, M17) | M | — | none |
| U3a-c | bypass sweep onto the store seam, doctor rule (M16) | M | U2 | none |
| U4 | `store/mongo_backend.py`, `store/mongo_routes.py` (M15, M17-M22) | CRITICAL, dual | U1, U2 | none |
| U5a-b | `store/blobs.py` GridFS, write-through, `materialize` (M23-M25) | L | U1, U2 (U5b: U3, U5a) | none |
| U6a-c | `auth/store.py`, `store_sqlite.py`, `store_mongo.py`, video tables (M29, M30) | CRITICAL, dual (U6a, U6b) | U0 (U6b: U1, U4, U6a) | none |
| U7 | claims, CAS, run-queue `rev` (M19, M20) | CRITICAL, dual | U3c, U4 | none |
| U9 | area routing, startup ping, 503, readiness (M26, M27) | L | U4 | none |
| **U11** | **credential store**: sealed `secrets`, HKDF from `AUTOTESTER_APPROVAL_KEY` (M31-M37, M46) | **CRITICAL, dual** | U1, U3b, U4, U9 | a new module beyond D-122's list needs a D-entry |
| **U12** | **browser session store**: sealed `storage_state` per role account (M38-M40) | **CRITICAL, dual** | U11 | none |
| U8 | `cli_store.py` migrate/verify (M41-M46) | CRITICAL, dual | U4, U5a, U6b, U7, U11 | none |
| U10 | DEPLOY.md, entrypoint, ARCHITECTURE/CLAUDE.md prose, C5/C6 amendment (M28, M48) | L | U9, U11, U12 | none |
| G1 | first `migrate --apply` and each area flip | — | U8, U9, U10 | **HUMAN_GATE** (Umesh) |

Waves: W1 U1, U2, U6a · W2 U3a-c, U4, U5a, U6b · W3 U5b, U6c, U7, U9 · W4 U11 then U12 · W5 U8, U10 · W6 G1. Cloud Run stays
`--max-instances 1` until U7 is switched on.

## Persona walk rule

Required when a unit adds or changes a screen, a navigation path or a user-facing flow, or touches
onboarding/sign-in/payment. High criticality alone does not trigger one — the unit must also touch
a UI surface. Audience is `internal-tool`, so a required walk covers 1–2 user types, not all of them.

## Release slices

- **S0** — units 1–5 = Group 10 "Team loop", top priority, built as G1-G10 (slices S5 = G1-G4, S6 = G5-G7,
  S7 = G8-G10). It builds on T-204 (row 13) and T-203 (row 26) and does not duplicate them.
- **S1** — units 6–10: the unblocked spine (T-125 cycle 4, AT-113 cycle 4 for T-165), T-151's narrow
  extra cycle, T-196, AT-518. These run beside S0, not after it.
- **S2** — units 11–16: UX advisory, any-model provider, team login, the CLI/MCP surface, the failure
  bundle, the agent-layer skeleton.
- **S3** — units 17–21: script replay, the eval compiler + KG (with video-KG reconciliation),
  subagents, Track C2, the browser-use fallback.
- **S4** — units 22–26: LangGraph regression, the measured agent gain, Track C3, the unified
  damage-control report, and the hosted website go-live.
- **S8** — Group 11 (T-207..T-220, multi-role), after D-104: runs beside the other slices as its waves open. T-207 is
  done; the live legs (MP34, MP35) wait on credentials, not on the build.

## Risks

1. **RAM is the binding parallelism ceiling** (3.9 GB free of 23.7 measured 2026-09-27) — waves get
   trimmed to what fits, so "max parallel" is bounded by the machine, not by the plan. Noticed in
   each tick's `concurrent peak=` line.
2. **T-165 is still the spine, and it is not done** — units 17, 18 and (through them) 22 and 25 sit
   behind it, and AT-113 has already FAILed three cycles. A stall there stalls S3 and S4. Noticed as a
   STALLED stamp with a `qa/debug/` report; AT-745 records that cycle 3 has no diagnosis file.
3. **The buildable queue can spin without closing a unit** (AT-755: three sweeps ended EXHAUSTED with
   the same top three). Group 10 as top priority is the answer; if no S0 unit closes in two sweeps,
   that is a HUMAN_GATE, not another tick.
4. **The agent layer may not earn its place** — T-181 measures it against the plain pipeline, and a
   negative result means it is removed, not patched. Noticed in T-181's own bench numbers.
5. **The tracker loop (T-199) writes to a team sheet** — outward-facing; first live write is confirmed
   by a human. Parked must-have means it is not dropped, not that it ships unreviewed.

## T-190 concrete PLAN proposal — 2026-10-06

Status: proposed, not implementation-approved or shipped. This supplements unit10/R28;
it does not replace the canonical goal dependencies or turn an advisory finding into a
functional verdict. Product direction is already answered A in
`qa/gates/meeting-user-persona-ux-judging.md`; do not ask that question again.
The implementation/count preview and review receipts live in the existing
`qa/manifests/t190-plan-preparation.md`.

The contract's five required plan choices are:

1. Use the project's configured functional judge through the existing Provider registry,
   with a separate UX prompt/output schema. Preserve vendor/model/fallback order; the UI's
   currently hardcoded provider is not evidence of correct configuration resolution.
2. Proposed opt-in default:20 physical call attempts per run, serial across eligible cases,
   failed attempts and retries spent. This is not a money/token ceiling. Enforce the shared
   budget below retry/redirect/fallback dispatch; unsupported transport/output-limit
   capabilities refuse before a call with a typed reason. Record exhausted remaining cases
   as advisory skipped_budget; functional results remain unchanged. The numeric limit,
   payload/output limits and complete installed-adapter wiring still need plan approval.
3. Persist one typed `projects/<slug>/runs/<run_id>/ux_report.json`, separately from result
   and verdict files. Include per-case findings, exact evidence path/step, severity, effective
   conditions and safe error/skip status. Absent, malformed and incomplete are distinct;
   exports must never turn a failed UX load into a completed empty report.
4. Store typed personas in `projects/<slug>/user_personas.jsonl`; attach optional refs on
   both Project and Case, case override first. Validate project-local ids, guard complete
   snapshot values before persistence, and preserve refs during fixed-step construction.
5. `ux_enabled=False` by default. Explicit opt-in snapshots run inputs, then performs one
   read-only UX pass after functional results/verdicts persist, in stable case order. No
   rerun of product actions; advisory failure must not abort functional reporting.

Condition claims are evidence-local:measure each successful screenshot's capture interval,
not merely equal start/end samples for the case. Unknown/unsupported locale or device
conditions cannot support persona findings. Keep Verdict/Judgment and functional rubric
construction untouched; require byte-identical functional verdicts with and without UX.

Exact creation approval was requested once for the six proposed schema/stage/store/prompt/test
paths listed in the manifest. It remains pending; no file is created by this proposal.
The remaining implementation gate is a complete independently approved candidate patch/count
proof plus installed-provider budget fidelity. These engineering obligations, full-suite,
falsification, export/browser checks and final independent acceptance remain mandatory.
No paid run, live write, contract change, architecture change or product PASS is authorized here.
