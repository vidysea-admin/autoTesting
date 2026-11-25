"""The X10-b typing pre-pass (D-029): what the crawler types, and where it
stops.

Split from `explore_node.py` for the 300-line cap. One job: fill every
eligible post-login form field with a deterministic synthetic value BEFORE the
click loop, so a submit the click phase performs sees a filled form. The gate
is `explore_safety.typing_allowed`; the values come from
`synthetic_values.py` (X19/X20: one call per screen's form, guarded, cached in
the crawl dir); nothing here invents a rule those two do not already state.
Contract: qa/contracts/explore.md X10 (amended), X19, X20.
"""

from __future__ import annotations

from typing import TYPE_CHECKING
from urllib.parse import urlparse

from autotester.browser.observe import observe
from autotester.browser.session import NavigationRefused, check_destination
from autotester.core.host_memory import raise_if_exhausted
from autotester.schema.enums import Action, EdgeOutcome, IssueKind
from autotester.schema.screen_graph import (
    ElementRef,
    FormField,
    FormValueCache,
    ScreenEdge,
    ScreenNode,
)
from autotester.stages import crawl_coverage, explore_replay
from autotester.stages.explore_node import (
    _enqueue,
    _heartbeat_due,
    add_issue,
    heartbeat,
    record_edge,
)
from autotester.stages.explore_return import return_to, why_lost
from autotester.stages.explore_safety import TYPING_DISABLED, typing_allowed, typing_target_allowed
from autotester.stages.screen_identity import node_from
from autotester.stages.synthetic_values import (
    ASK_BUDGET_S,
    form_key,
    form_values,
    is_phone,
    synthetic_value,
)

if TYPE_CHECKING:
    from autotester.core.redact import Redactor
    from autotester.stages.explore_runtime import ExploreRuntime


def _own_value(rt: ExploreRuntime, selector: str) -> str:
    """A phone field's current value (X20(b)); "" when unreadable. In memory only: it is never
    sent to the model, cached, or recorded by this module."""
    try:
        return rt.session.field_value(selector)
    except Exception as exc:
        raise_if_exhausted(exc)  # X26: a crash, never an errored edge
        return ""


def _field_of(rt: ExploreRuntime, el: ElementRef) -> FormField:
    """The `FormField` for one element. With a provider, a `name` that is the field's own
    content (`name_is_value`) is left out, so a prefilled value never reaches the prompt."""
    own = el.name_is_value and rt.values_provider is not None
    field = FormField(
        name="" if own else el.name, label=el.field_label or "", placeholder=el.placeholder,
        type=el.type, role=el.role, options=list(el.options), maxlength=el.maxlength,
        selector=el.selector)
    if is_phone(field):
        field = field.model_copy(update={"existing": _own_value(rt, el.selector)})
    return field


def _redactor(rt: ExploreRuntime) -> Redactor | None:
    """The run redactor, or None when it cannot be built (V6: then nothing is sent to a model)."""
    try:
        return rt.session.secrets.redactor()
    except Exception:
        return None


def _budget_s(rt: ExploreRuntime) -> float:
    """Seconds one form's model call may take: 20, or what the crawl's wall clock has left."""
    try:
        left = rt.bounds.wall_clock_s - (rt.clock() - rt.started)
    except Exception:
        return ASK_BUDGET_S
    return max(0.0, min(ASK_BUDGET_S, left))


def _form_plan(rt: ExploreRuntime, node: ScreenNode) -> dict[int, str | None]:
    """X19/X20: the guarded value for every typeable element of this screen's form, keyed by
    the element's index in `node.elements`; None = skip it (no edge). ONE `form_values` call
    for the whole form, bounded in time; a new cache entry is saved to the crawl dir (scrubbed).
    Never raises for a redactor, provider or save failure: all fall back to the rule values."""
    index = [i for i, el in enumerate(node.elements)
             if crawl_coverage.is_candidate(el) and typing_target_allowed(el)]
    fields = [_field_of(rt, node.elements[i]) for i in index]
    key = form_key(fields)
    fresh = key not in rt.value_cache
    red = _redactor(rt)
    values = form_values(fields, screen_title=node.title, url_template=node.url_template,
                         provider=rt.values_provider if red is not None else None,
                         redactor=red, cache=rt.value_cache, budget_s=_budget_s(rt))
    if fresh and key in rt.value_cache and red is not None:
        try:
            rt.store.save_form_values(rt.crawl.id, FormValueCache(
                entries={k: [red.scrub(v) for v in row] for k, row in rt.value_cache.items()}))
        except Exception as exc:
            raise_if_exhausted(exc)  # X26: a full disk is a crash, not an EVIDENCE issue
            add_issue(rt, node.id, IssueKind.EVIDENCE, f"form values not cached: {exc}")
    return dict(zip(index, values, strict=True))


def _type_one(rt: ExploreRuntime, node: ScreenNode, el: object,
              planned: str | None = None) -> ScreenEdge:
    """Type one planned value (X10-b, X19). Returns the edge recorded. `planned` is the
    post-guard value from `_form_plan` ("" = pick a select's first option).

    AT-532 (X7): a typed action is a first-class crawl action, so the host is
    re-checked after it exactly as `try_action` re-checks after every click —
    a fill whose `onchange` auto-submits to another domain must never become an
    explored off-domain node."""
    action = Action.SELECT if el.role == "combobox" else Action.FILL  # type: ignore[attr-defined]
    try:
        if action is Action.SELECT:
            value = planned or rt.session.first_option(el.selector)  # type: ignore[attr-defined]
            if not value:
                return record_edge(rt, node, el, action, EdgeOutcome.ERRORED,
                                   "no selectable option found")
            rt.session.select_option(el.selector, value)  # type: ignore[attr-defined]
        else:
            value = planned or ""
            if "{{" in value:  # X20(l): whatever planned it, a secret placeholder is never typed
                value = synthetic_value(el.name, el.selector, el.role)  # type: ignore[attr-defined]
            rt.session.fill(el.selector, value)  # type: ignore[attr-defined]
        # CR2: remember what was really typed, so `explore_return` can re-issue
        # it when it needs this screen back. Recorded only AFTER the browser
        # accepted it -- a value that raised was never typed and must never be
        # replayed as if it had been.
        explore_replay.record(rt, node.id, el, action, value)  # type: ignore[arg-type]
    except NavigationRefused as exc:
        return record_edge(rt, node, el, action, EdgeOutcome.OFF_DOMAIN_REFUSED, str(exc))
    except Exception as exc:
        raise_if_exhausted(exc)  # X26: a crash, never an errored edge
        return record_edge(rt, node, el, action, EdgeOutcome.ERRORED,
                           f"{type(exc).__name__}: {exc}")
    rt.session.settle(timeout_ms=rt.bounds.settle_ms)
    landed = rt.session.current_url()
    try:  # X7: the host is re-checked after EVERY action, typing included
        check_destination(rt.project, landed)
    except NavigationRefused as exc:
        add_issue(rt, node.id, IssueKind.NAVIGATION, str(exc))
        return record_edge(rt, node, el, action, EdgeOutcome.OFF_DOMAIN_REFUSED, str(exc))
    if urlparse(landed).path != urlparse(node.url_example).path:
        new = node_from(observe(rt.session), rt.crawl.id, rt.project.slug, node.depth + 1)
        if new.id != node.id and new.id not in rt.nodes:
            edge = record_edge(rt, node, el, action, EdgeOutcome.NAVIGATED, None, new.id)
            _enqueue(rt, new, edge)  # type: ignore[arg-type]
            return edge
        if new.id != node.id:
            return record_edge(rt, node, el, action, EdgeOutcome.NAVIGATED, None, new.id)
    return record_edge(rt, node, el, action, EdgeOutcome.SAME_SCREEN, None, node.id)


def _attempt(rt: ExploreRuntime, node: ScreenNode, el: ElementRef, planned: str | None) -> None:
    """Type one planned field; any failure is an errored edge, never an exception."""
    try:
        _type_one(rt, node, el, planned)
    except Exception as exc:
        raise_if_exhausted(exc)  # X26: a crash, never an errored edge
        record_edge(rt, node, el, Action.SELECT if el.role == "combobox" else Action.FILL,
                    EdgeOutcome.ERRORED, f"{type(exc).__name__}: {exc}")


def _latched(rt: ExploreRuntime) -> bool:
    """X4: True when any bound has latched (recorded as the crawl's stop reason)."""
    from autotester.stages import explore

    reason = explore.stop_reason(rt)
    if reason:
        rt.stop_reason = reason
    return bool(reason)


def type_form(rt: ExploreRuntime, node: ScreenNode) -> int:
    """X10-b: synthetic eligible-field typing before clicks; return typed count.

    Recheck policy/targets (never passwords/uploads). Refusals retain AT-534
    policy edges. Typing/clicks share AT-533's per-node and X4 action budgets;
    every named bound stops subsequent typing, heartbeat and restoration.
    """
    if not typing_allowed(rt.policy):
        return _record_typing_denials(rt, node)
    typed = 0
    plan: dict[int, str | None] | None = None
    for position, el in enumerate(node.elements):
        if _latched(rt):
            return typed
        # AT-533: the pre-pass itself consumes the per-node budget — typing
        # stops when THIS node's shared cap is reached, before the click loop.
        if typed >= rt.bounds.per_node_action_cap:
            return typed
        if not crawl_coverage.is_candidate(el) or not typing_target_allowed(el):
            continue
        if not typing_allowed(rt.policy):  # re-check: the gate cannot be outlived
            return typed
        if _latched(rt):  # X4: no FILL once any bound latched
            return typed
        if plan is None:  # X19: one model call per form, after every stop check
            plan = _form_plan(rt, node)
            if _latched(rt):  # X4: the call may have outlasted a bound
                return typed
        if plan.get(position) is None:  # X20: a field the guards skip is no action, no edge
            continue
        typed += 1
        rt.frontier.spend_action()
        _attempt(rt, node, el, plan[position])
        if _latched(rt):
            return typed
        if _heartbeat_due(rt):  # AT-483: typing shares the click loop's action budget,
            heartbeat(rt)       # so it must share the liveness heartbeat too
        if _latched(rt):
            return typed
        if not return_to(rt, node):
            add_issue(rt, node.id, IssueKind.NAVIGATION,
                      "could not return to this screen after typing — remaining "
                      f"fields not typed: {why_lost(rt)}")
            return typed
    return typed


def _record_denial(rt: ExploreRuntime, node: ScreenNode, el: object) -> None:
    """AT-534: one skip the gate refused, as a first-class policy refusal."""
    action = Action.SELECT if el.role == "combobox" else Action.FILL  # type: ignore[attr-defined]
    record_edge(rt, node, el, action, EdgeOutcome.DENIED_POLICY, TYPING_DISABLED)
    rt.denied += 1


def _record_typing_denials(rt: ExploreRuntime, node: ScreenNode) -> int:
    """AT-534: typing refused by the gate — every eligible field is recorded as
    skipped (never silently CLICKED by the click loop and counted exercised)."""
    skipped = 0
    for el in node.elements:
        if (crawl_coverage.is_candidate(el) and typing_target_allowed(el)
                and el.role != "search"):  # search stays click-only (gate option (c))
            _record_denial(rt, node, el)
            skipped += 1
    return skipped
