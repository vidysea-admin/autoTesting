"""The TS5 gate: a scheduled run may start only under the credential-derived approval (D-068).

`credential_state` classifies, read-only, why a project's credentials do or do not cover its
target. `credential_gate` is the `TickDeps.gate` the tick asks before it touches the queue: it
returns a refusal sentence (state value first, never a credential value) or None. It runs in
ADDITION to the owner's rights (HO24), so no role skips it (AU15). Only a provisioned state
reaches the approval check, which mints or reuses the signed audit row; every refused state
writes nothing.

TS8: the approval check asks for exactly what the manual launcher asks for over the same case
set. The launcher's own functions (`run_gates.require_live_case_approval`, `live_case_request`,
`planned_cases`, `require_declared_values`) reach the pipeline, which the scheduler side may not
import (TS6), so `run_gates` BINDS them here at import (`bind_live_case_checks`); unbound, the
gate refuses closed. The dry-run preview asks the same request read-only. A short limit or a
project with no case is refused with a sentence that starts `limits_short:` / `no_cases:`
(`scheduler.REFUSED_STATES`, recorded `refused`); a missing credential or approval keeps its own
state value (`blocked_no_credentials`).
"""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import Any, NamedTuple

from autotester.browser.secrets import SecretStore, _host_matches, host_of
from autotester.core.consent import ApprovalRequired, require_project_approval
from autotester.schema.case import Case
from autotester.schema.enums import ApprovalKind
from autotester.schema.project import Project
from autotester.schema.schedule import CredentialState
from autotester.stages.explore_consent import (
    preview_non_production_cover,
    signing_key_available,
)
from autotester.stages.scheduler import Slot
from autotester.store.project_store import ProjectStore

NO_CASES = "no_cases: this project has no cases to run; add or restore a case first"
_SHORT = re.compile(r"(actions|probes|wall clock) (\d+(?:\.\d+)?)s? > approved (\d+(?:\.\d+)?)s?")

_SAYS = {
    CredentialState.NO_SECRETREF:
        "this project declares no credentials, so a scheduled run has no approval; "
        "declare them on the Credentials page",
    CredentialState.SECRETREF_WITHOUT_VALUE:
        "a credential is declared but no value is set; set it on the Credentials page",
    CredentialState.TARGET_OUTSIDE_DOMAINS:
        "the credentials are not scoped to this project's target host or allowed domains",
}


def credential_state(project: Project, store: ProjectStore,
                     secrets: SecretStore | None = None) -> CredentialState:
    """Read-only. Reads which declared keys have a value, never the values themselves."""
    if not project.secrets:
        return CredentialState.NO_SECRETREF
    secrets = secrets or SecretStore.load(project, store.paths.env_file, strict=False)
    with_value = [ref for ref in project.secrets if secrets.has_value(ref.key)]
    if not with_value:
        return CredentialState.SECRETREF_WITHOUT_VALUE
    host = host_of(project.base_url)
    if (not host or not project.allows_domain(host) or not any(
            _host_matches(host, d, ref.include_subdomains) for ref in with_value
            for d in ref.domains)):
        return CredentialState.TARGET_OUTSIDE_DOMAINS
    return CredentialState.PROVISIONED


def refusal_for(project: Project, store: ProjectStore,
                secrets: SecretStore | None = None) -> str | None:
    """The read-only refusal, for `--dry-run` and as the gate's first step: the credential state,
    then whether the approval could be minted (a lost signing key blocks the real tick). Writes
    nothing: no approval row, no key, no lock file."""
    state = credential_state(project, store, secrets)
    if state is not CredentialState.PROVISIONED:
        return f"{state.value}: {_SAYS[state]}"
    if not signing_key_available(store):
        return "approval_required: the approval signing key is unavailable"
    return None


def limits_refusal(reason: str) -> str | None:
    """TS8(b): the covering rows' own shortfall lines ("actions N > approved M", `core.consent`)
    turned into one sentence naming each limit that fell short and by how much (against the
    widest row that lists it). None when the refusal is not a limits shortfall."""
    best: dict[str, tuple[float, float]] = {}
    for name, need, got in _SHORT.findall(reason):
        best[name] = (float(need), max(float(got), best.get(name, (0.0, 0.0))[1]))
    if not best:
        return None
    unit = {"wall clock": "s"}
    parts = [f"{name} needs {need:.10g}{unit.get(name, '')}, approved {got:.10g}"
             f"{unit.get(name, '')} (short by {need - got:.10g}{unit.get(name, '')})"
             for name, (need, got) in best.items()]
    return ("limits_short: the approved limits are below what this project's cases need: "
            + "; ".join(parts))


class LiveCaseChecks(NamedTuple):
    """The launcher's own request computation, handed over by `run_gates` (see module doc)."""

    planned_cases: Callable[[ProjectStore], list[Case]]
    declared_keys: Callable[..., set[str]]
    approve: Callable[..., object]
    request: Callable[[list[Case]], tuple[Any, int]]
    refused: type[Exception]


_CHECKS: list[LiveCaseChecks] = []


def bind_live_case_checks(checks: LiveCaseChecks) -> None:
    _CHECKS[:] = [checks]


def _preview_cover(project: Project, store: ProjectStore, cases: list[Case],
                   request: Callable[[list[Case]], tuple[Any, int]],
                   secrets: SecretStore, keys: set[str]) -> None:
    """Read-only twin of the real check: the same request, nothing minted. A production project
    is checked against its signed rows; any other through the real check's own account-scope and
    bounds validation, then its human-granted rows (`preview_non_production_cover`)."""
    bounds, probes = request(cases)
    if not project.production:
        preview_non_production_cover(project, store, bounds, kind=ApprovalKind.LIVE_CASE,
                                     secrets=secrets, account_keys=keys or None, probes=probes)
        return
    require_project_approval(
        store.list_approvals(), project=project, kind=ApprovalKind.LIVE_CASE,
        target=project.base_url, actions=bounds.max_actions, probes=probes,
        wall_clock_s=bounds.wall_clock_s)


def request_refusal(project: Project, store: ProjectStore, secrets: SecretStore | None = None,
                    *, read_only: bool = False) -> str | None:
    """TS8: the approval step of a scheduled run, after the credential state is provisioned.
    The case set, account keys and request are the manual launcher's (`prepare_run`); the real
    check calls its `require_live_case_approval`, `read_only` (the preview) only reads the rows."""
    if not _CHECKS:
        return ("approval_required: the run launcher is not loaded in this process, so the "
                "request a run needs cannot be computed")
    checks = _CHECKS[0]
    cases = checks.planned_cases(store)
    if not cases:
        return NO_CASES
    secrets = secrets or SecretStore.load(project, store.paths.env_file, strict=False)
    try:
        keys = checks.declared_keys(project, secrets, project.slug, cases)
        if read_only:
            _preview_cover(project, store, cases, checks.request, secrets, keys)
        else:
            checks.approve(project, store, cases, secrets, keys)
    except (checks.refused, ApprovalRequired) as exc:
        reason = getattr(exc, "reason", str(exc))
        if getattr(exc, "status", 403) != 403:  # a referenced credential has no value (TS5 state)
            return f"{CredentialState.SECRETREF_WITHOUT_VALUE.value}: {reason}"
        return limits_refusal(reason) or "approval_required: " + (
            reason.splitlines()[0] if read_only else reason)
    return None


def credential_gate(project: Project, store: ProjectStore, secrets: SecretStore | None = None,
                    ) -> Callable[[Slot], str | None]:
    """The `TickDeps.gate` for one project. The request is the case set's, never a constant."""
    def gate(slot: Slot) -> str | None:
        return refusal_for(project, store, secrets) or request_refusal(project, store, secrets)
    return gate
