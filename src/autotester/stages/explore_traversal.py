"""Which screen the crawl visits next — the frontier's ORDER, and nothing else.

Contract: qa/contracts/crawl-traversal.md CR1 (strategy), CR6 (deterministic,
no provider). A new module rather than more lines in `explore_node.py` or
`explore.py`, both of which sit exactly at the C2 300-line cap; the contract's
"How a unit is verified" section names that split explicitly.

**`bfs` is byte-identical to the original behaviour** — `queue.pop(0)`, FIFO,
the same frontier `explore.py::_bfs` always walked.

**`hybrid` is the Crawljax depth-first candidate ORDERING, ported as fresh
Python** (`docs/research/crawl-reuse-2026-09.md` §1: Apache-2.0, read
permission, idea only — no code is copied and Crawljax is not a dependency).
BFS still maps the portal: every discovered screen is still enqueued exactly as
before, by `explore_node._enqueue`, and nothing is ever dropped from the queue
by this module. What changes is only WHICH queued screen comes off next: having
just entered a workflow, the crawl descends into the screen that workflow led
to, before returning to breadth order. That is why this is not D-023's rejected
single happy-path DFS — D-023 rejected depth-first as the ONLY traversal, a
single line through the portal that never maps it. Here the whole frontier is
still mapped and still drained; only its order differs.

**Termination (X4, `explore.md`, unamended).** `next_node_id` removes exactly
one id from `queue` per call and adds none, on every strategy and every branch.
Ids enter the queue only through `_enqueue`, which is bounded by `max_screens`
and `max_depth`. So the same argument that terminates `bfs` terminates `hybrid`
unchanged, and `hybrid` introduces no bound of its own — X4's four bounds are
the only ones, exactly as CR1 requires.

**Destructive-last, crawl-global (PS2, `permission-surface.md`, D-040 verbatim).**
The second half of this module is the ORDER of a control across the whole crawl,
not across one screen: a control the crawl would press that is destructive by name
is parked by `defer_destructive` instead of pressed, and `drain_deferred` presses
the parked ones only once the non-destructive frontier is exhausted. So every
destructive press comes after every non-destructive one in the exercise sequence.
A screen first reached BY a destructive press is recorded but not explored —
exploring it would put a non-destructive action after a destructive one — and the
crawl says so in `stop_reason` rather than reading "complete". Bounded like any
other action: `drain_deferred` obeys `explore.stop_reason` and adds no bound.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import TYPE_CHECKING

from autotester.browser.observe import observe
from autotester.schema.enums import Action, EdgeOutcome, IssueKind, TraversalStrategy
from autotester.schema.screen_graph import (
    ElementRef,
    FormRecord,
    ScreenEdge,
    ScreenNode,
    SharedSkip,
)
from autotester.stages import crawl_coverage, explore_runtime
from autotester.stages.explore_safety import (
    deny_reason,
    destructive_last,
    is_destructive,
    normalise_label,
)

if TYPE_CHECKING:
    from autotester.stages.explore_runtime import ExploreRuntime


def next_node_id(
    *,
    queue: list[str],
    nodes: dict[str, ScreenNode],
    discovery: dict[str, ScreenEdge],
    strategy: TraversalStrategy,
    last_visited: str | None,
) -> str | None:
    """Pop and return the next screen id to visit, or None when the frontier is
    empty. **Mutates `queue`** — exactly one id is removed per call.

    Pure apart from that pop: the decision is a function of frontier state alone
    (CR6). No provider, no clock, no randomness — two crawls over the same graph
    make the same choices in the same order.
    """
    if not queue:
        return None
    if strategy is not TraversalStrategy.HYBRID or last_visited is None:
        return queue.pop(0)
    descend = _descendant_of(last_visited, queue=queue, nodes=nodes, discovery=discovery)
    if descend is None:
        return queue.pop(0)
    queue.remove(descend)
    return descend


def _descendant_of(
    parent_id: str,
    *,
    queue: list[str],
    nodes: dict[str, ScreenNode],
    discovery: dict[str, ScreenEdge],
) -> str | None:
    """The queued screen this workflow just led to: the deepest queued node whose
    discovering edge came FROM `parent_id`. None when the workflow has no
    unvisited continuation, which is what makes the descent backtrack into
    breadth order instead of stalling.

    Ties break on the node id so the order is total and reproducible (CR6) —
    `max()` on depth alone would depend on dict insertion order.
    """
    children = [
        node_id for node_id in queue
        if node_id in nodes
        and (edge := discovery.get(node_id)) is not None
        and edge.from_node == parent_id
    ]
    if not children:
        return None
    return max(children, key=lambda node_id: (nodes[node_id].depth, node_id))


def ordered_candidates(rt: ExploreRuntime, node: ScreenNode) -> list[ElementRef]:
    """The order `_click_loop` tries a screen's controls in (D-040, crawl-guidance G1/G9).

    Guidance off (`rt.guidance is None`): `destructive_last` verbatim, today's order. Guidance on:
    only the ORDINARY, pressable half is handed to the model; unpressable controls and the whole
    destructive tail keep their rule position, so no destructive control is ever placed ahead of
    an ordinary one, and nothing is added, dropped or made pressable by the model."""
    rule = destructive_last(node.elements, rt.policy)
    if rt.guidance is None:
        return rule
    split = sum(1 for el in node.elements if not is_destructive(el, rt.policy))
    ordinary, destructive = rule[:split], rule[split:]
    ready = [el for el in ordinary if crawl_coverage.is_candidate(el)]
    rest = [el for el in ordinary if not crawl_coverage.is_candidate(el)]
    return [*rt.guidance.order(rt, node, ready), *rest, *destructive]


def defer_destructive(rt: ExploreRuntime, node: ScreenNode, el: ElementRef) -> bool:
    """Park `el` for the end-of-crawl pass when it is destructive by name. True = parked.

    Called only for a control policy already ALLOWED (a denied one is recorded in place —
    a refusal is not an exercise, so it does not have to wait)."""
    if not is_destructive(el, rt.policy):
        return False
    if el.chrome:  # X28(a)(5): a destructive chrome control is parked once in the whole crawl
        rt.chrome_tried.setdefault(crawl_coverage.chrome_key(el, node.url_example), node.id)
    rt.deferred.append((node.id, el))
    return True


def shared_skip(rt: ExploreRuntime, node: ScreenNode, el: ElementRef) -> bool:
    """X28(a): True when `el` need not be pressed on this screen. A submit already pressed right
    after typing (X28(b)) is done; a page-chrome control the crawl already tried is SHARED and its
    skipped appearance is recorded (never a hole, never a `bound:`)."""
    if (node.id, el.selector) in rt.pressed_submits:
        return True
    tried_on = (rt.chrome_tried.get(crawl_coverage.chrome_key(el, node.url_example))
                if el.chrome else None)
    if tried_on is None:
        return False
    if tried_on == node.id:  # tried on THIS screen already (typed, or its form's submit)
        return True
    rt.shared_skips.append(SharedSkip(node_id=node.id, selector=el.selector, name=el.name,
                                      pressed_on=tried_on))
    return True


def note_tried(rt: ExploreRuntime, node: ScreenNode, el: ElementRef, outcome: EdgeOutcome) -> None:
    """X28(a)(1): a chrome control pressed or typed with an outcome other than `errored` is
    shared from now on (an errored try is made again on the next screen it appears on)."""
    if el.chrome and outcome is not EdgeOutcome.ERRORED:
        rt.chrome_tried.setdefault(crawl_coverage.chrome_key(el, node.url_example), node.id)


@dataclass
class FormRun:
    """The form the typing pre-pass is filling right now (X28(b)): its id on this page (the
    `form_ix` enumerate.js gives it), how many of its fields were typed, and what happened that
    decides why it was not submitted. `lost` outlives the form: the screen itself is gone."""

    ix: int | None = None
    typed: int = 0
    off_domain: bool = False
    lost: bool = False
    cleared: bool = False  # a typed value was lost to a reload mid-form (the page moved on)

    def note(self, ix: int, edge: ScreenEdge | None) -> None:
        """Count one typed field of form `ix` (an errored or refused one is not typed)."""
        if self.ix is not None and ix != self.ix and not self.typed:
            self.off_domain = self.cleared = False  # what an untyped field of form `ix - 1` saw
        self.ix = ix
        self.off_domain |= edge is not None and edge.outcome is EdgeOutcome.OFF_DOMAIN_REFUSED
        self.typed += edge is not None and edge.outcome in crawl_coverage.PERFORMED


def finish_form(rt: ExploreRuntime, node: ScreenNode, run: FormRun, *, at_cap: bool) -> int:
    """X28(b): the form `run` just filled gets its submit pressed NOW, values still in the
    fields, and ONE `forms.jsonl` row saying whether, or why not (a form with no typed field has
    no row). Returns what the press spent of the screen's own limit (0 or 1); resets `run`."""
    spent = 0
    if run.typed:
        edge, reason, spent = _press_submit(rt, node, run, at_cap)
        rt.store.add_form(FormRecord(
            crawl_id=rt.crawl.id, node_id=node.id, fields_typed=run.typed,
            submitted=edge is not None, submit_edge=edge.id if edge else None, reason=reason))
    run.ix, run.typed, run.off_domain, run.cleared = None, 0, False, False
    return spent


_CANCEL_LIKE = re.compile(r"^(cancel|close|back|go back|reset|clear|discard|dismiss|abort|"
                          r"decline|skip|never mind|no thanks|not now)\b")
"""A form button that undoes what was typed: whole folded name starts with one of these words."""


def _submit_for(rt: ExploreRuntime, run: FormRun) -> tuple[ElementRef | None, str]:
    """(the form's submit as the page is NOW, or None and the reason it cannot be pressed). A
    Cancel/Reset-like button is not the submit (X28(b)(1)); a form whose typed values a reload
    cleared (`cleared`) has nothing left to send."""
    if run.lost:
        return None, "lost_screen"
    if run.off_domain:
        return None, "off_domain"
    if run.ix is None or run.ix < 0:
        return None, "no_submit_control"
    if run.cleared:
        return None, "lost_screen"
    mine = [e for e in observe(rt.session).elements if e.is_form_submit and e.form_ix == run.ix
            and not _CANCEL_LIKE.match(normalise_label(e.name).casefold())]
    if not mine:
        return None, "no_submit_control"
    el = next((e for e in mine if crawl_coverage.is_candidate(e)), None)
    return (el, "") if el else (None, "submit_unavailable")


def _press_submit(rt: ExploreRuntime, node: ScreenNode, run: FormRun, at_cap: bool,
                  ) -> tuple[ScreenEdge | None, str | None, int]:
    """(the submit edge, None, actions spent of the screen's limit) when pressed, else
    (None, the ONE reason from X28(b)(6)'s closed set, 0)."""
    from autotester.stages import explore_node  # lazy: both import this module's package
    from autotester.stages.explore_return import return_to, why_lost

    el, why = _submit_for(rt, run)
    if el is None:
        return None, why, 0
    refused = deny_reason(el, rt.policy, page=node.url_template + node.title,
                          destroy_ctx=getattr(rt.session, "destroy_ctx", None))
    if is_destructive(el, rt.policy) and (refused is None or "deny-list" in refused):
        return None, "deferred_destructive", 0  # X28(b)(5), held for Umesh: today's path
    if refused is not None:
        return None, f"refused:{refused}", 0
    if reached := explore_runtime.stop_reason(rt):
        rt.stop_reason = reached
        return None, f"bound:{reached}", 0
    if at_cap and not el.chrome:
        return None, "bound:per_node_action_cap", 0
    rt.frontier.spend_action()
    edge = explore_node.try_action(rt, node, el)
    rt.pressed_submits.add((node.id, el.selector))  # pressed once, whatever came of it
    if edge.outcome is EdgeOutcome.ERRORED:
        return None, "submit_unavailable", 0
    note_tried(rt, node, el, edge.outcome)
    if not return_to(rt, node):
        run.lost = True  # the typing must stop: the next field would go into a page that is not it
        explore_node.add_issue(rt, node.id, IssueKind.NAVIGATION,
                               f"could not return to this screen after its submit: {why_lost(rt)}")
    return edge, None, int(not el.chrome)


def drain_deferred(rt: ExploreRuntime) -> None:
    """Press every parked destructive control, in the order it was parked (PS2).

    Runs once, after the non-destructive frontier is empty. Each press re-enters its
    screen first; a screen it cannot re-enter is filed, never guessed at. Screens a press
    discovers stay QUEUED (named in `stop_reason`): nothing ordinary may follow this pass."""
    from autotester.stages import explore, explore_node  # lazy: both import this package's stages
    from autotester.stages.explore_return import return_to, why_lost

    while rt.deferred:
        reached = explore.stop_reason(rt)
        if reached:
            rt.stop_reason = reached
            return
        node_id, el = rt.deferred.pop(0)
        node = rt.nodes[node_id]
        if not return_to(rt, node):
            explore_node.record_edge(rt, node, el, Action.BACK, EdgeOutcome.ERRORED,
                                     f"could not return to this screen: {why_lost(rt)}")
            continue
        rt.frontier.spend_action()
        edge = explore_node.try_action(rt, node, el)
        if explore_node._heartbeat_due(rt):
            explore_node.heartbeat(rt)
        if edge.outcome is EdgeOutcome.DIALOG:
            explore_node.add_issue(rt, node.id, IssueKind.DIALOG, "dialog repeat limit reached")
            rt.deferred = [(n, e) for n, e in rt.deferred if n != node_id]
    if rt.frontier.queue and rt.stop_reason is None:
        rt.stop_reason = (f"destructive_last ({len(rt.frontier.queue)} screen(s) first reached by "
                          "a destructive press were recorded, not explored)")
