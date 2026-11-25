"""One node's worth of exploring: try each safe candidate action, record what
happened, and get back to the node before trying the next one.

Split from `explore.py` for the 300-line cap (qa/contracts/explore.md X5-X9). Every safety
decision is delegated to `explore_safety.py`; nothing here re-implements a rule.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING
from urllib.parse import urljoin

from autotester.browser.observe import observe
from autotester.browser.secrets import host_of
from autotester.browser.session import NavigationRefused, check_destination
from autotester.core.host_memory import raise_if_exhausted
from autotester.schema.crawl import CrawlIssue
from autotester.schema.enums import Action, EdgeOutcome, IssueKind, NodeStatus
from autotester.schema.screen_graph import ElementRef, ScreenEdge, ScreenNode
from autotester.stages import crawl_coverage, explore, explore_safety, explore_traversal
from autotester.stages import explore_summary as persisted
from autotester.stages.explore_replay import press_revealer
from autotester.stages.explore_return import note_revealed, return_to, why_lost
from autotester.stages.explore_safety import (
    OFF_DOMAIN_LINK_REFUSED,
    classify_request,
    deny_reason,
    link_is_safe,
    typing_allowed,
    typing_target_allowed,
)
from autotester.stages.screen_identity import is_layout_toggle, node_from, same_screen

if TYPE_CHECKING:
    from autotester.stages.explore_runtime import ExploreRuntime


def capture(rt: ExploreRuntime, node: ScreenNode) -> str | None:
    """Screenshot this node (masked, B7). Never fatal, never silent (AT-114): EVIDENCE issue."""
    try:
        return rt.session.screenshot(f"node-{node.id[-6:]}").path
    except Exception as exc:
        raise_if_exhausted(exc)  # X26: a full disk or memory is a crash, not an EVIDENCE issue
        add_issue(rt, node.id, IssueKind.EVIDENCE,
                  f"could not screenshot this screen â€” {type(exc).__name__}: {exc}")
        return None


def record_login_observe_failure(rt: ExploreRuntime, error: str | None) -> None:
    """AT-474: the login page's signature could not be observed for X18(a) â€” file it as
    an EVIDENCE issue (never a product bug, X16) so `tool_failures` counts it, instead of
    the check going silently unjudged. No node exists yet at this point in the crawl."""
    if error is not None:
        add_issue(rt, "", IssueKind.EVIDENCE, f"could not observe the login page -- {error}")


def add_issue(rt: ExploreRuntime, node_id: str, kind: IssueKind, detail: str,
              *, first_party: bool = True) -> None:
    # AT-341: `detail` is often an exception's own message, which can embed a
    # resolved secret (AT-076) â€” scrub before this reaches disk, same as evidence.
    issue = CrawlIssue(crawl_id=rt.crawl.id, project=rt.project.slug, kind=kind,
                       node_id=node_id, detail=rt.session.secrets.scrub_optional(detail) or "",
                       first_party=first_party)
    rt.store.add_crawl_issue(persisted.scrubbed(rt, issue))
    if kind is IssueKind.EVIDENCE:
        rt.tool_failures += 1  # AT-120: never inflate the product's issue total
    else:
        rt.issues += 1


MAX_REASON_CHARS = 400  # bound on an edge's cause: Playwright errors carry whole call logs


def record_edge(rt: ExploreRuntime, node: ScreenNode, el: ElementRef, action: Action,
                outcome: EdgeOutcome, reason: str | None = None,
                to_node: str | None = None, error_class: str | None = None) -> ScreenEdge:
    cause = rt.session.secrets.scrub_optional(reason)  # scrub BEFORE capping
    submit = el.is_form_submit and not (reason or "").startswith(crawl_coverage.OVERLAY_CLOSED)
    edge = ScreenEdge(crawl_id=rt.crawl.id, from_node=node.id, to_node=to_node,
                      action=action, target=el.selector, name=el.name, outcome=outcome,
                      reason=" ".join(cause.split())[:MAX_REASON_CHARS] if cause else cause,
                      error_class=error_class,  # X28(b)(4): a submit pressed, by any path
                      is_submit=True if (submit and outcome in crawl_coverage.SUBMIT_PRESSED
                                         and action in (Action.CLICK, Action.NAVIGATE)) else None)
    rt.store.add_edge(persisted.scrubbed(rt, edge))
    rt.edges += 1
    return edge


def drain(rt: ExploreRuntime, node_id: str) -> bool:
    """Fold the observer's buffer into issues and noise. Returns True when the
    dialog circuit breaker has tripped for this node (X8)."""
    console, failed, dialogs, _popups = rt.observer.drain()
    tripped = any(rt.breaker.record(node_id, event) for event in dialogs)
    for line in console:
        add_issue(rt, node_id, IssueKind.CONSOLE, line)
    for url, why in failed:
        bucket = classify_request(url, rt.project, rt.policy)
        if bucket == "first_party":
            add_issue(rt, node_id, IssueKind.NETWORK, f"{url} -> {why}")
        elif bucket == "noise":
            host = host_of(url) or "unknown"
            rt.noise[host] = rt.noise.get(host, 0) + 1
    return tripped


def _enqueue(rt: ExploreRuntime, new: ScreenNode, edge: ScreenEdge) -> None:
    if new.id in rt.nodes:
        return
    if new.depth > rt.bounds.max_depth:
        if rt.stop_reason is None:
            reached = explore.stop_reason(rt)  # X22(f): a bound beats saturation
            rt.stop_reason = reached if reached not in (None, "saturated") else "max_depth"
        return
    if rt.frontier.screens_found >= rt.bounds.max_screens:
        return
    new = new.model_copy(update={"discovered_by": edge.id, "screenshot_ref": capture(rt, new)})
    rt.nodes[new.id] = new
    rt.discovery[new.id] = edge
    rt.store.add_node(persisted.scrubbed(rt, new))
    rt.frontier.queue.append(new.id)
    rt.frontier.found_screen()


def _heartbeat_due(rt: ExploreRuntime) -> bool:
    n = rt.frontier.actions_used
    return n == 1 or n % rt.bounds.heartbeat_every_actions == 0


def heartbeat(rt: ExploreRuntime) -> None:
    """AT-483: re-persist the crawl envelope mid-BFS -- progress counts + a fresh
    `heartbeat_at`, the liveness signal `explore_status.displayed_status` checks."""
    rt.crawl = rt.crawl.model_copy(update={
        "heartbeat_at": datetime.now(UTC).isoformat(),
        "screens": len(rt.nodes), "actions": rt.frontier.actions_used,
        "edges": rt.edges, "denied": rt.denied, "issues": rt.issues,
        "tool_failures": rt.tool_failures,
    })
    persisted.save_crawl(rt, rt.crawl)


def _perform(rt: ExploreRuntime, el: ElementRef) -> Action:
    """Do the thing: navigate a safe link by URL, otherwise click. Returns the
    `Action` performed so the edge records it truthfully."""
    if el.role == "link" and el.href:
        rt.session.goto(urljoin(rt.session.current_url(), el.href))
        rt.session.settle(timeout_ms=rt.bounds.settle_ms)
        return Action.NAVIGATE
    rt.session.click(el.selector)
    rt.session.settle(timeout_ms=rt.bounds.settle_ms)
    return Action.CLICK


def try_action(rt: ExploreRuntime, node: ScreenNode, el: ElementRef) -> ScreenEdge:
    """Perform one candidate action and classify where it landed."""
    action = Action.NAVIGATE if (el.role == "link" and el.href) else Action.CLICK
    rt.take_responses(node.id)  # traffic since the last action is this screen's own load
    try:
        press_revealer(rt, node.id, el.selector)  # a revealed control needs its toggle again
        action = _perform(rt, el)
    except NavigationRefused as exc:
        return record_edge(rt, node, el, action, EdgeOutcome.OFF_DOMAIN_REFUSED, str(exc))
    except Exception as exc:
        raise_if_exhausted(exc)  # X26: a crash, never an errored edge
        return record_edge(rt, node, el, action, EdgeOutcome.ERRORED,
                           f"{type(exc).__name__}: {exc}", error_class=type(exc).__name__)
    if drain(rt, node.id):
        return record_edge(rt, node, el, action, EdgeOutcome.DIALOG, "dialog repeat limit")
    try:  # X7: the host is re-checked after EVERY action, not only on goto
        check_destination(rt.project, rt.session.current_url())
    except NavigationRefused as exc:
        add_issue(rt, node.id, IssueKind.NAVIGATION, str(exc))
        return record_edge(rt, node, el, action, EdgeOutcome.OFF_DOMAIN_REFUSED, str(exc))
    new = node_from(observe(rt.session), rt.crawl.id, rt.project.slug, node.depth + 1)
    revealed = (node.id, el.selector) in rt.revealed_by
    same = same_screen(rt.nodes.get(node.id, node), new, el, revealed=revealed)
    rt.take_responses(node.id if same else new.id)
    if same:
        if is_layout_toggle(el):
            note_revealed(rt, node, el, new)
        return record_edge(rt, node, el, action, EdgeOutcome.SAME_SCREEN, None, node.id)
    edge = record_edge(rt, node, el, action, EdgeOutcome.NAVIGATED, None, new.id)
    _enqueue(rt, new, edge)
    return edge


def _mark(rt: ExploreRuntime, node: ScreenNode, status: NodeStatus) -> None:
    """Record how this node ended, in memory and on disk (via `update_node`)."""
    updated = rt.nodes.get(node.id, node).model_copy(update={"status": status})
    rt.nodes[node.id] = updated
    rt.store.update_node(persisted.scrubbed(rt, updated))


def _candidate_denial(rt: ExploreRuntime, node: ScreenNode, el: ElementRef) -> bool:
    """Record and skip anything policy refuses. True = skipped."""
    ctx = getattr(rt.session, "destroy_ctx", None)
    reason = deny_reason(el, rt.policy, page=node.url_template + node.title, destroy_ctx=ctx)
    if reason is not None:
        outcome = (EdgeOutcome.SKIPPED_UNNAMED if reason == "unnamed control"
                   else EdgeOutcome.DENIED_POLICY)
        record_edge(rt, node, el, Action.CLICK, outcome, reason)
        rt.denied += 1
        return True
    if (el.role == "link" and el.href
            and not link_is_safe(el, rt.project, rt.session.current_url())):
        record_edge(rt, node, el, Action.NAVIGATE, EdgeOutcome.OFF_DOMAIN_REFUSED,
                    OFF_DOMAIN_LINK_REFUSED)
        add_issue(rt, node.id, IssueKind.NAVIGATION,
                  f"off-domain link refused: {el.name or el.selector}")
        rt.denied += 1
        return True
    return False


def _report_overlay(rt: ExploreRuntime, node: ScreenNode) -> None:
    """File ONE issue naming the controls this screen covered up (AT-227)."""
    covered = [el for el in node.elements if el.visible and el.enabled and el.obscured]
    if not covered:
        return
    reachable = [el.name or el.selector for el in node.elements
                 if el.visible and el.enabled and not el.obscured]
    add_issue(rt, node.id, IssueKind.OVERLAY,
              f"{len(covered)} control(s) on this screen are covered by an in-page "
              f"overlay and were not tried: {_names(covered)}. Reachable instead: "
              f"{', '.join(reachable[:8]) or 'nothing'}")


def _names(elements: list[ElementRef], limit: int = 8) -> str:
    shown = [el.name or el.selector for el in elements[:limit]]
    more = len(elements) - len(shown)
    return ", ".join(shown) + (f" (+{more} more)" if more > 0 else "")


def _click_loop(rt: ExploreRuntime, node: ScreenNode, typed: int) -> bool:
    """The click phase after the typing pre-pass (AT-533: ONE shared per-node budget).
    Returns False when the node ended ABORTED_DIALOG/ABORTED_ERROR; True otherwise."""
    tried, seen = 0, len(node.elements)
    queue = explore_traversal.ordered_candidates(rt, node)
    while queue:
        el = queue.pop(0)
        # AT-533: typing and clicking share ONE per-node budget (typed pre-pass first)
        if tried + typed >= rt.bounds.per_node_action_cap:
            break
        # AT-534: never click a form field the gate refused to type (wasted click, false coverage)
        if typing_target_allowed(el) and not typing_allowed(rt.policy):
            continue
        reached = explore.stop_reason(rt)
        if reached:  # AT-463: name the bound, or a last screen reads "frontier empty"
            rt.stop_reason = reached
            break
        if not crawl_coverage.is_candidate(el) or _candidate_denial(rt, node, el):
            continue
        if explore_traversal.shared_skip(rt, node, el):  # X28(a): chrome already tried; (b): submit
            continue
        # its toggle re-press costs one; a chrome control spends no screen's limit (X28(a)(3))
        tried += (1 + ((node.id, el.selector) in rt.revealed_by)) * (not el.chrome)
        if explore_traversal.defer_destructive(rt, node, el):  # PS2: crawl-global, drained last
            continue
        rt.frontier.spend_action()
        edge = try_action(rt, node, el)
        explore_traversal.note_tried(rt, node, el, edge.outcome)
        grown = rt.nodes.get(node.id, node).elements  # controls a layout toggle just revealed
        queue += explore_safety.destructive_last(grown[seen:], rt.policy)
        seen = len(grown)
        if _heartbeat_due(rt):
            heartbeat(rt)
        if edge.outcome is EdgeOutcome.DIALOG:
            add_issue(rt, node.id, IssueKind.DIALOG, "dialog repeat limit reached")
            _mark(rt, node, NodeStatus.ABORTED_DIALOG)
            return False
        if not return_to(rt, node):
            record_edge(rt, node, el, Action.BACK, EdgeOutcome.ERRORED,
                        f"could not return to this screen: {why_lost(rt)}",
                        error_class="ReturnLost")
            add_issue(rt, node.id, IssueKind.NAVIGATION,
                      "lost this screen mid-exploration — remaining controls not "
                      f"tried: {why_lost(rt)}")
            _mark(rt, node, NodeStatus.ABORTED_ERROR)
            return False
    _mark(rt, node, NodeStatus.EXPLORED)
    return True


def visit_node(rt: ExploreRuntime, node: ScreenNode) -> None:
    """Try every allowed candidate on `node`, bounded by the per-node cap.

    AT-534: a typing target the pre-pass was refused is never clicked afterwards and counted
    exercised (its DENIED_POLICY edge is already on disk). AT-113: a node the crawl could not get
    back to is marked ABORTED_ERROR WITH a NAVIGATION issue, mid-loop too, so a partial crawl
    never reads as a complete one and the final status matches what happened to the node.
    """
    if not return_to(rt, node):
        add_issue(rt, node.id, IssueKind.NAVIGATION,
                  "could not return to this screen before exploring it — abandoned "
                  f"unexplored: {why_lost(rt)}")
        _mark(rt, node, NodeStatus.ABORTED_ERROR)
        return
    _report_overlay(rt, node)
    from autotester.stages.explore_typing import type_form  # lazy: explore_typing imports back
    typed = type_form(rt, node)
    _click_loop(rt, node, typed)
