# AutoTester — architecture

**Purpose:** the current state of the system — pipeline, concept→file map, data model, execution and security model, generated directory map and schema summary.
**Open me when:** you need to find where a concept lives or how the stages fit together. Prose changes only under a `docs/DECISIONS.md` entry; the generated sections come from `autotester map`.

Read this file, then `src/autotester/schema/`. That is the whole system.

## What it does

Onboard any web product in one form (URL, scoped credentials, optional evals/rules/use cases/sources).
AutoTester learns its flows screen-by-screen, generates **best / worst / edge** cases, and runs in a
**real visible browser** after every dev cycle — so a new feature cannot silently break an old one.
When it meets a screen it does not know, it asks the human for a video instead of guessing.

North star: an expert human tester and AutoTester get the same material and the same build;
AutoTester wins on bugs found, false positives, and time (`schema/bench.py` computes that scorecard).

## Pipeline

Two entry paths converge on one reviewed model as a resumable run — `stages/orchestrate.py::run_or_resume`, per-stage `RunState` checkpoints over the filestore artifacts, no new DB (D-036):

```
{INGEST | DISCOVER} ─► MODEL ─► EXPAND ─► EXECUTE ─► GRADE ─► REPORT + COVERAGE ─► BENCH
 teach  | explore     FlowSpec  Case      RawResult  Verdict  gaps/requests   scorecard
   └───────────────────────── new material ◄──────────────────────────────┘
```

Teaching Sources pick INGEST (learn); credentials-only picks DISCOVER (bounded BFS). Both PROPOSE into a DRAFT FlowSpec that MODEL folds via `merge_flowspec` (never overwriting APPROVED truth), then stop at the review gate. Each stage is a pure `run(input, ctx) -> output` in `stages/` reading only the previous artifact, never another stage's internals; a crash resumes at the first non-done stage.

## Concept → file (one concept, one place)

| Concept | Lives in |
|---|---|
| All data shapes | `schema/` (one model per file) |
| Closed vocabularies (actions, case classes, results, policies); Group 11's (link kind, account origin, priority, finding class, assert channel, oracle name) | `schema/enums.py`; G11's in `schema/multi_role_enums.py` (enums.py is at its cap) |
| The edge-case taxonomy | `schema/enums.py::CaseClass` + `KIND_BY_CLASS` |
| Artifact envelope (schema_version, created_at, provenance) | `schema/base.py::Artifact` |
| Id minting, content hashing, file sha256 | `core/ids.py` |
| Secret redaction + `{{SECRET:KEY}}` placeholders | `core/redact.py` |
| The credential boundary (load `.env`, resolve per host, mask) | `browser/secrets.py::SecretStore` |
| The visible browser (persistent profile, bounded navigation, masked capture, HITL) | `browser/session.py::BrowserSession` |
| Persistence: atomic JSON/JSONL primitives + the per-project artifact facade | `store/filestore.py`, `store/project_store.py::ProjectStore` |
| Pathlynks: onboarding (login + knowledge.md) and the first real best/worst/edge run | `scripts/onboard_pathlynks.py`, `scripts/run_pathlynks_first_cases.py` |
| Model calls (vision / agent / judge) | `providers/base.py::Provider` + registry in `providers/__init__.py` |
| Design enforcement — rules over SOURCE (line caps, function length, duplicate concepts, root clutter), generated-doc freshness, router | `doctor.py`; rules over the project's RECORDS (ledger validity, qa/ handshake issue rows) in `ledger/checks.py` |
| Commands | `cli.py` |
| Feature ledger rows (`docs/FEATURES.jsonl`) — the only write path | `ledger/store.py` |
| Derived docs: generated sections of this file, `docs/SNAPSHOT.md`, decision index | `ledger/render.py` |
| Relitigation gate (retired feature coming back?) — D-004 confidence-gated | `ledger/relitigation.py` + `prompts/relitigation_v1.md` |
| Every path on disk: per-project (`ProjectPaths`) and repo-level docs (`RepoDocs`) | `core/paths.py` |
| Running a case's steps in a browser, no judgement (that's grade.py) | `stages/execute.py::run_case` |
| Judging a case's evidence against its rubric — stateless, evidence-only | `stages/grade.py::grade` |
| Read-only backend assertions (Mongo) + manual one-time login + tester report export (Excel + HTML) + generic run+grade with a self-healing default rubric | `browser/db.py::ReadOnlyCollection`, `stages/manual_login.py`, `stages/report_export.py`, `stages/run_case_pipeline.py::run_and_grade_case` |
| Agent fallback: fix one broken step, persist the corrected case (unwired — queued unit, D-031) | `stages/agent_loop.py::run_with_fallback` |
| Multi-vendor fallback (Anthropic→Gemini→Ollama→ChatGPT; no single-provider dependency) — default agent/judge (standalone `AnthropicProvider` also registered) | `providers/langchain_fallback.py::LangChainFallbackProvider` |
| Gemini provider (vision role — video understanding) | `providers/gemini.py::GeminiProvider` |
| Video → FlowSpec (screens/flows, provenance to the second) | `stages/ingest.py::ingest_video` |
| FlowSpec review gate (draft → approved; blocks case generation until reviewed) | `stages/review.py::require_reviewed` |
| FlowSpec → Case[] covering every applicable taxonomy class | `stages/expand.py::expand` |
| Self-extension: unseen route → CoverageGap → deduped VideoRequest, then a recording folded into the reviewed FlowSpec and the asks it answers closed | `stages/coverage.py::diff_coverage`, `stages/merge_flowspec.py::merge_flowspec`/`::resolve_requests` |
| Resumable learn-or-explore run: entry-path choice (teach→INGEST / creds→DISCOVER), per-stage checkpoints over filestore artifacts, both paths PROPOSE into a DRAFT then stop at the review gate (D-036) | `stages/orchestrate.py::run_or_resume` + `stages/orchestrate_runners.py`, ledger `schema/run_state.py::RunState` |
| Web UI: unified intake, masked .env editor, run/report views, shared visual theme (thin, no second store) | `ui/app.py` + `ui/env_editor.py` + `ui/theme.py::page` |
| Docker: containerized app + virtual display + noVNC live-watch view (local dev only) | `Dockerfile`, `docker/entrypoint.sh`, `docker-compose.yml` |
| Regression proof (break a fixture, confirm exactly that case FAILs) + bench (north star scorecard: seeded corpus, real trial vs human-oracle baseline) | `scripts/regression_proof.py`, `stages/bench.py::scorecard` |
| Multi-role data shapes (**built**, T-207): `Platform`, `PlatformLink` (redirect/sso/shared_account/handoff), `RoleAccount` and `MailboxRef` (secret keys only, never values); optional `Project.platforms`/`platform_links`/`role_accounts`, an old project reads as one implicit platform (`Project.effective_platforms`) | `schema/platform.py`, `schema/platform_link.py`, `schema/role_account.py`, `schema/mailbox_ref.py`, `schema/project.py` |
| Multi-role runtime (**built**, T-208..T-220; the live legs of T-212 (IMAP mailbox) and T-218 (CEO benchmark) wait on their credential and human gates, `docs/plan.md`): role onboarding form; one isolated browser context per role account; platform-link following; cross-role runner (role-tagged steps, `ui`/`mailbox`/`api` assertions within T); oracle registry (an unbuilt oracle reports `not built`); the oracles; leak evidence (counts, field names, HMAC ids, masked screenshots, never third-party data) with the P0 report banner; CEO-benchmark scoring on the existing bench scorer | `stages/role_onboarding.py` + `ui/routes_role_accounts.py` (T-208); `stages/multi_role_session.py`, `stages/platform_links.py` (T-210); `stages/cross_role_runner.py`, `stages/oracle_registry.py` (T-211); `stages/oracle_*.py` + `sources/imap_mailbox.py` (T-212..T-217, T-219, T-220); `stages/leak_evidence.py`, `stages/finding_priority.py`, `stages/report_banner.py` (T-209); `stages/ceo_benchmark.py` (T-218). Spec: `docs/features/multi-role-platform/intent.md`, `qa/contracts/multi-role-platform.md` |

Duplicating any of these is a bug — `autotester doctor` fails on a class or function defined twice.

## Data model (the core five)

- **`Project`** — slug, base URL, `allowed_domains`, `write_policy`, declared `SecretRef[]` (keys and
  scope, never values), and providers. Evals, conditions and use cases are typed `Source` rows.
- **`FlowSpec`** — the system's understanding: `Screen[]` (with `InputField[]` and their constraints)
  and `Flow[]` (ordered `Step[]`). Every `Step` carries `expected: ExpectedState` and a `SourceRef`
  back to the video second it was learned from. Conflicts between sources are **flagged, not merged**.
  A `Review` gate means a flowspec drives nothing until a human approves it.
- **`Case`** — one falsifiable claim, tagged with a `CaseClass` from the taxonomy. Content-addressed,
  so regenerating a flowspec does not duplicate the suite.
- **`RawResult`** — what the executor observed (outcome, evidence, iterations). **No judgement.**
- **`Verdict`** — what an independent grader concluded from evidence against a `Rubric`. Only the
  grader writes this; a PASS requires cited evidence.

`Script` records a durable Playwright script for a case; `CoverageGap`/`VideoRequest` drive the
self-extension loop; `BenchCorpus`/`BenchTrial` run the human-vs-AI comparison.

## Execution model

Per case: `run_case` performs exactly the case's steps in a real browser and produces a
`RawResult` (outcome, evidence, iterations). Judgement belongs entirely to the independent
grader (`stages/grade.py`), which sees evidence only — the executor never grades itself.
Deterministic assertions (D-032) are evidence, not judgement: `browser/assertions.py` records each expectation's `met|unmet` fact; the grader alone still owns every verdict.

**Not yet built (queued wiring unit, D-031):** durable script-first replay and the agent
fallback are scaffolding only — `Script` and `case.script_ref` exist in the schema and
`agent_loop.run_with_fallback` is implemented but has zero production callers. A stable suite
does NOT yet cost ~zero tokens to re-run; every re-run is a fresh run. Wiring this is the
queued unit's goal, not a shipped fact.

Browser is **headed by default** (`Project.headed`), driven against a persistent profile in
`profiles/<slug>/` so login happens once. OTP/2FA puts the run in `blocked_hitl` and asks the human.

## Security (non-negotiable)

1. Values live in the **repo-root `.env`** (gitignored; keys namespaced per project, declared in each project's `SecretRef[]`;
   it holds the **key** and domain scope, never the value). With the `credentials` store area on `mongo` (D-122), UI-entered
   values and `storage_state` sessions live instead in `secrets` / `browser_sessions`, stored plain (D-123) behind the IP
   allowlist, the write fence, `browser/db.py` refusing the store database and redaction. The Mongo URI, `AUTOTESTER_APPROVAL_KEY` and provider keys never enter it.
2. Prompts carry `{{SECRET:KEY}}`. Substitution happens at `page.fill()` time only, scoped to the
   `SecretRef`'s `domains`; parser-ambiguous destinations fail closed. `core/redact.assert_no_raw_secrets`
   is the hard gate before any call; undeclared `.env` values are masked too, never usable.
3. Screenshots mask secret inputs; every log and artifact passes `Redactor.scrub`.
4. `write_policy` defaults to `read_only`; writing to a target app is an explicit, per-run decision. A loopback DevTools port is OFF by default; a run opts in with `expose_cdp=True`, which launches Chromium with `--remote-debugging-port=0` (loopback only, Chromium picks the port) and takes `BrowserSession.cdp_url` only from the profile's `DevToolsActivePort` after an identity check (the listener must answer `/json/version` with that file's own browser path and must not accept beyond loopback); the port is closed at teardown (`browser/launch.py`, D-086 item 3, extending D-075). Residuals: a same-user process that rewrites the port file, and the bind of headed Chrome is unverified.

## Storage

Default (`file` backend): plain files under the data root that a human can open, edit, or delete: `.env`, `projects/<slug>/`
(project.json, sources/, cases.jsonl, rubrics/, runs/<run_id>/, knowledge.md), `profiles/<slug>/` (browser profile, ignored), `.work/` (scratch).

`AUTOTESTER_STORE=mongo` and `AUTOTESTER_STORE_AREAS=<area>=<backend>,…` route a state area (`store/mongo_routes.py::AREAS`)
to one MongoDB database named in `pyproject.toml` `[tool.autotester.store]` (D-120, D-121); `auth` moves only by its own
`auth=mongo` entry. Only `store/mongo_guard.py` opens it (allowlist-of-one write fence, D-122); evidence blobs go to GridFS.
An unreachable store fails closed with no file fallback. Flipping an area is a human gate (G1). The UI is a viewer/editor
over this state, not a second source of truth.

## Design rules (enforced by `autotester doctor`)

- File ≤ 300 lines · function ≤ 50 lines · module docstring states its one job.
- No `*_v2.py` / `*_new.py` — edit in place.
- No new top-level entries outside the layout; scratch goes to `.work/`.
- No concept defined twice.
- `pydantic` models use `extra="forbid"`, so a typo'd key fails loudly instead of vanishing.

These exist because the previous project lost human control when files, duplicated concepts, and
root-level scratch grew unchecked. The rules are cheap now and unaffordable later.

## Directory map and schema summary

Generated from module and model docstrings into `docs/MAP.md` by `autotester map`; not kept here so this file stays inside its 150-line budget.

## Commands

```bash
uv run autotester doctor       # design rules
uv run autotester providers    # which model providers have credentials
uv run pytest ; uv run ruff check src tests   # test suite ; lint
uv run autotester map ; snapshot   # regenerate docs/MAP.md ; docs/SNAPSHOT.md
uv run autotester ledger add … # append a feature event (see docs/FEATURES.jsonl)
```
