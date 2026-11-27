"""The crawl's consent pre-flight (D-018 gate 2) — split from `explore.py`
for the 300-line cap (AT-507/AT-460: the stage was at its line budget).

One job: answer "may this crawl start" BEFORE a browser opens, and raise
`ApprovalRequired` naming exactly what is missing. `run_crawl` and both
production pre-flights (CLI, UI) call `require_consent`; nothing else decides
consent. X10-b condition 3 (AT-535) lives here too: a synthetic-typing run
against an approval that says `production: true` is refused before the
browser opens — D-029's four conditions are enforced where the run begins,
not discovered mid-crawl.
"""

from __future__ import annotations

import os
from collections.abc import Callable

from autotester.browser.secrets import SecretStore, parse_env
from autotester.core.consent import (
    ACCOUNT_KINDS,
    ApprovalRequired,
    account_probe_budget,
    is_account_derived,
    prepare_account_grant,
    require_approval,
    require_project_approval,
    validate_account_bounds,
    validate_account_scope,
)
from autotester.core.ids import APPROVAL_KEY_ENV, SigningKeyMissing, ensure_approval_key
from autotester.core.redact import placeholder_keys
from autotester.schema.approval import RunApproval
from autotester.schema.crawl import CrawlBounds, SafetyPolicy
from autotester.schema.enums import ApprovalKind
from autotester.schema.project import Project
from autotester.store.filestore import list_children
from autotester.store.project_store import ProjectStore


def covering_approval(project: Project, store: ProjectStore, bounds: CrawlBounds,
                      *, kind: ApprovalKind = ApprovalKind.CRAWL,
                      secrets: SecretStore | None = None,
                      account_keys: set[str] | None = None, probes: int = 0) -> RunApproval:
    """The RunApproval covering this run, or `ApprovalRequired`.

    `kind` defaults to `CRAWL` so every existing caller is unchanged, and the
    UI case-run preflight passes `LIVE_CASE` (AT-570). One gate, one place: a
    second `covering_approval` for cases would be C3's one-concept-two-places,
    and the enum member it checks has existed unused since D-018.

    D-068: when no human-granted row covers the run and the project declares
    credentials, provisioned credentials ARE the approval -- a signed row is minted
    (or an earlier account-derived row reused) with no human step. `account_keys`
    narrows the credentials checked to those the run references.

    AT-759: an account-derived row counts ONLY through `_credential_approval`, which
    re-validates the current .env and declaration on every run. Every other path (a
    credential removed or re-scoped, the declaration dropped, ADVERSARIAL) sees human-granted
    rows alone, so removing a credential ends coverage at once instead of at row expiry.

    `probes` is the probe floor a HUMAN-granted row must cover at preflight (the credential
    path derives its own, larger one): a row granting fewer is refused here, not mid-run."""
    rows = store.list_approvals()
    if project.production:  # D-088: a production target is covered by human-granted rows only
        return require_project_approval(
            rows, project=project, kind=kind, target=project.base_url, probes=probes,
            actions=bounds.max_actions, wall_clock_s=bounds.wall_clock_s)
    return _non_production_cover(project, store, bounds, kind, rows, secrets, account_keys,
                                 probes, _credential_approval)


def preview_non_production_cover(
    project: Project, store: ProjectStore, bounds: CrawlBounds, *, kind: ApprovalKind,
    secrets: SecretStore | None = None, account_keys: set[str] | None = None, probes: int = 0,
) -> None:
    """Read-only twin of `covering_approval` for a non-production project (a scheduler dry
    run): the same refusals -- account scope and bounds, then human-granted rows -- raised as
    `ApprovalRequired`; nothing minted, no key created. The signing key is checked apart
    (`signing_key_available`)."""
    _non_production_cover(project, store, bounds, kind, store.list_approvals(), secrets,
                          account_keys, probes, _preview_account)


def _non_production_cover(project: Project, store: ProjectStore, bounds: CrawlBounds,
                          kind: ApprovalKind, rows: list[RunApproval],
                          secrets: SecretStore | None, account_keys: set[str] | None,
                          probes: int, account: Callable[..., RunApproval | None],
                          ) -> RunApproval | None:
    human = [row for row in rows if not is_account_derived(row)]  # AT-759: see covering_approval
    if kind not in ACCOUNT_KINDS or not project.secrets:
        return _require(human, project, kind, bounds, probes)
    try:
        return account(project, store, bounds, kind, rows, secrets, account_keys, probes)
    except ApprovalRequired as why:
        try:  # credentials unavailable: a human-granted row can still cover it, as before D-068
            return _require(human, project, kind, bounds, probes)
        except ApprovalRequired as human_refusal:
            raise ApprovalRequired(
                f"{human_refusal}\n(credential-derived approval unavailable: {why})") from None


def _require(rows: list[RunApproval], project: Project, kind: ApprovalKind,
             bounds: CrawlBounds, probes: int = 0) -> RunApproval:
    return require_approval(
        rows, project=project.slug, kind=kind, target=project.base_url,
        actions=bounds.max_actions, probes=probes, wall_clock_s=bounds.wall_clock_s)


def _credential_approval(
    project: Project, store: ProjectStore, bounds: CrawlBounds, kind: ApprovalKind,
    rows: list[RunApproval], secrets: SecretStore | None, account_keys: set[str] | None,
    floor: int = 0,
) -> RunApproval:
    """D-068/CN11: validate first (a refusal writes nothing), reuse any row that covers the
    run (human-granted first, and with the probes this run needs: a probe-less row would stop
    it at the first fill), else mint one new signed row. Never signs, re-signs or repairs a
    loaded row."""
    secrets, keys, probes, scope = _validated_account(
        project, store, bounds, secrets, account_keys, floor)
    try:
        # ISS-d063-grant-budget-1: an account-derived row is reusable ONLY for the exact
        # credential scope it was minted for; a human row has no scope to match here.
        usable = [r for r in rows if not is_account_derived(r) or r.scope == scope]
        return _require(sorted(usable, key=is_account_derived), project, kind, bounds, probes)
    except ApprovalRequired:
        pass
    try:
        ensure_approval_key(store.paths.env_file, lambda: _approval_history(store))
        approval = prepare_account_grant(
            project, secrets, kind=kind, account_keys=keys, actions=bounds.max_actions,
            probes=probes, wall_clock_s=bounds.wall_clock_s)
        return store.add_approval(approval)
    except (SigningKeyMissing, ValueError, OSError, TimeoutError) as exc:
        # Never echo malformed history rows, file contents or env values.
        raise ApprovalRequired(f"the approval key is unavailable ({type(exc).__name__})") from None


def _validated_account(project: Project, store: ProjectStore, bounds: CrawlBounds,
                       secrets: SecretStore | None, account_keys: set[str] | None, floor: int,
                       ) -> tuple[SecretStore, set[str], int, str]:
    """D-068 validation shared by the real check and its preview: refuses, never writes."""
    secrets = secrets or SecretStore.load(project, store.paths.env_file, strict=False)
    keys = account_keys or _default_account_keys(project, store, secrets)
    probes = max(floor, account_probe_budget(bounds.max_actions))
    scope = validate_account_scope(project, secrets, account_keys=keys)
    validate_account_bounds(bounds.max_actions, probes, bounds.wall_clock_s)
    return secrets, keys, probes, scope


def _preview_account(project: Project, store: ProjectStore, bounds: CrawlBounds,
                     _kind: ApprovalKind, _rows: list[RunApproval], secrets: SecretStore | None,
                     account_keys: set[str] | None, floor: int) -> None:
    """The preview's account step: validated like `_credential_approval`, nothing minted."""
    _validated_account(project, store, bounds, secrets, account_keys, floor)


def signing_key_available(store: ProjectStore) -> bool:
    """Read-only twin of `ensure_approval_key`'s refusal, so a preview can agree with the real
    gate without writing: False only when no key is configured AND signed approval history
    exists (a lost key is never re-minted). Writes nothing, creates no lock file."""
    if os.environ.get(APPROVAL_KEY_ENV):
        return True
    try:
        env = store.paths.env_file
        if env.is_file() and parse_env(env.read_text(encoding="utf-8")).get(APPROVAL_KEY_ENV):
            return True
        return not any(row.signature for row in _approval_history(store))
    except (OSError, ValueError):
        return False


def _default_account_keys(project: Project, store: ProjectStore, secrets: SecretStore) -> set[str]:
    """The login case's referenced keys, else every provisioned declared key."""
    case = store.get_case(project.login_case_id) if project.login_case_id else None
    referenced = {key for step in (case.steps if case else [])
                  for text in (step.target, step.value or "") for key in placeholder_keys(text)}
    return referenced or {ref.key for ref in project.secrets if secrets.has_value(ref.key)}


def _approval_history(store: ProjectStore) -> list[RunApproval]:
    """Repository-wide typed history, read only inside key creation's lock."""
    return [row for name in list_children(store.paths.dir.parent)
            for row in ProjectStore(name, store.paths.root).list_approvals()]


def crawl_policy(project: Project) -> SafetyPolicy:
    """X21(c): the run's policy, built the same way by the CLI and the UI. `synthetic_typing`
    comes from the project's own `crawl_typing` declaration and from nothing else."""
    return SafetyPolicy(write_policy=project.write_policy,
                        synthetic_typing=bool(project.crawl_typing))


def require_consent(project: Project, store: ProjectStore, bounds: CrawlBounds,
                    policy: SafetyPolicy | None = None) -> RunApproval:
    """D-018 gate 2, plus X10-b condition 3 (AT-535): a synthetic-typing crawl
    must be covered by an approval whose target is NOT production — typing on
    a production system is the one thing D-029's four conditions exist to
    prevent, unless the project declares `crawl_typing` (D-134 rule 1, X21: a
    test demo account, its permissions are the scope). Raises `ApprovalRequired`
    naming the approval's id.

    `policy` is optional so every existing caller stays valid; `run_crawl`
    always passes the run's policy, so the runtime seam holds even when a
    pre-flight caller forgets to. Returns the approval that gated the run, so the caller
    can record it."""
    approval = covering_approval(project, store, bounds)
    if (policy is not None and policy.synthetic_typing and approval.production
            and not project.crawl_typing):  # D-134 rule 1 / X21: a declared test account may type
        raise ApprovalRequired(
            f"{approval.id}: synthetic typing (X10-b) is refused against a "
            "production target — grant a dev-environment approval "
            "(production: false) instead"
        )
    return approval


def _is_under(path: str, base: str) -> bool:
    """Is `path` the same as, or genuinely beneath, `base`? (AT-149) A bare
    `startswith` accepts `/apple` under `/app`; a prefix must end at a separator."""
    if ".." in path.split("/"):
        # AT-152: `/app/../evil` reads as contained but resolves to `/evil`.
        return False
    stem = base.rstrip("/")
    return path in (stem, base) or path.startswith(stem + "/")


def target_mismatch_note(target: str, proj: Project | None) -> str | None:
    """The warning for a grant target this project will never ask about (AT-145): CN5 matches
    exactly at consent time, so say it at grant time. AT-148: host equality first, then
    the path prefix -- a naive `startswith` reads `demo.test.evil.com` as a match."""
    from urllib.parse import urlparse

    if proj is None or not proj.base_url or "://" not in target:   # a provider id is no URL
        return None
    base, want = urlparse(target), urlparse(proj.base_url)
    if (base.scheme, base.netloc) == (want.scheme, want.netloc) and _is_under(base.path, want.path):
        return None
    return (f"note: {target} does not match this project's base_url "
            f"({proj.base_url}) — a crawl of it will not match this approval")
