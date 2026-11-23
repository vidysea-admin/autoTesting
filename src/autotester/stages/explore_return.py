"""Getting the browser back onto a screen the crawl has already seen.

Split from `explore_node.py` for the 300-line cap: "try a candidate and
classify where it landed" and "find my way back to this exact screen" are two
jobs, and the second grew its own strategy ladder (back -> the node URL ->
replaying the edge that discovered it -> the base URL) when AT-227 showed that
a screen can exist with no URL that reaches it.

Contract: qa/contracts/explore.md X3, X4 (the replay chain is bounded).
"""

from __future__ import annotations

import contextlib
import time
from typing import TYPE_CHECKING

from autotester.browser.observe import observe
from autotester.browser.session import NavigationRefused, check_destination
from autotester.schema.enums import Action, EdgeOutcome, IssueKind
from autotester.schema.screen_graph import ElementRef, ScreenNode
from autotester.stages import crawl_coverage, explore_replay, explore_runtime
from autotester.stages import explore_summary as persisted
from autotester.stages.crawl_coverage import OVERLAY_CLOSED  # noqa: F401 (re-exported)
from autotester.stages.explore_safety import deny_reason, normalise_label
from autotester.stages.screen_identity import is_layout_toggle, node_from

if TYPE_CHECKING:
    from autotester.stages.explore_runtime import ExploreRuntime


MAX_REPLAY_DEPTH = 3
"""How many discovering edges `return_to` will chain. Bounded because the
chain is recursive and a crawl must always terminate (X4); three covers a
modal over a tab over a page and stops well short of a loop."""

RETURN_SETTLE_TOLERANCE_MS = 1500
"""AT-335: extra, BOUNDED tolerance for a rung whose fingerprint check ran
right after `settle()`'s fixed networkidle+500ms grace but before the page
actually finished re-rendering. The 1-in-14 rate this fixes IS measured
(AT-335's own observation plus qa/issues.jsonl AT-389's follow-up), because
every rung (go_back, goto, the replay click) checked the fingerprint exactly
once, so a re-render that landed a little later than `settle`'s fixed grace
read identically to 'landed on the wrong screen'. **The 1500ms/0.15s values
below are NOT independently measured** -- no evidence file records the real
distribution of re-render lag past `settle()`'s grace, so this is a
conservative, bounded guess at a threshold comfortably above typical lag,
not a proven-minimal one; tightening or loosening it later needs its own
measurement. Polled at `_RETURN_POLL_S` rather than slept once, so the
common case (already matches) still returns immediately; bounded so X4
still holds -- this is a ceiling, not a retry without one."""

_RETURN_POLL_S = 0.15

_DISMISS_NAMES = frozenset({"skip", "skip tour", "skip the tour", "close", "close tour",
                            "close dialog", "dismiss", "dismiss tour"})
"""X28(c)(2): the WHOLE folded name must equal one of these ("Skip to main content" is not)."""


def _matches(rt: ExploreRuntime, node: ScreenNode,
             timeout_ms: int = RETURN_SETTLE_TOLERANCE_MS) -> bool:
    """Whether the browser is on `node` right now, tolerating a re-render
    still in flight (AT-335). `settle()` already ran once before every call
    site of this; this is the extra bounded window on top, polled instead of
    checked once."""
    deadline = time.monotonic() + timeout_ms / 1000
    while True:
        if _fingerprint(rt, node.depth) == node.id:
            return True
        if time.monotonic() >= deadline:
            return False
        time.sleep(_RETURN_POLL_S)


def return_to(rt: ExploreRuntime, node: ScreenNode, *, depth: int = 0) -> bool:
    """Get the browser back onto `node` so the next candidate starts from the
    same place. Back, then the node's own URL, then replaying the action that
    discovered it, then the base URL.

    AT-227: the URL short-circuit used to return True on a URL match alone,
    which is wrong for every screen that shares a URL with another — dismiss a
    modal and the crawl went on questioning the dismissed screen as if it were
    still the veiled one. And once that was fixed, a second half of the same
    bug surfaced: a screen reached ONLY by a client-side state change has no
    URL that reaches it, so `goto` could never restore it and the crawl saw the
    dashboard behind the modal, enqueued it, and then abandoned it unexplored.
    `_replay_discovery` is the way back to such a screen.
    """
    rt.return_error = None  # never report a previous node's cause as this one's
    if depth == 0:
        rt.overlay_pressed = False  # X28(c)(3): at most one close press per return
    # AT-335 follow-up: at the terminal depth the replay rung bails at once, so
    # a poll after back/goto only delays that bail -- check once, no window.
    window_ms = 0 if depth >= MAX_REPLAY_DEPTH else RETURN_SETTLE_TOLERANCE_MS
    try:
        if (rt.session.current_url() == node.url_example
                and _fingerprint(rt, node.depth) == node.id):
            return True
        if _close_overlay(rt, node):  # X28(c): same page, overlay open
            return True
        rt.session.go_back()
        rt.session.settle(timeout_ms=rt.bounds.settle_ms)
        if _landed(rt, node, window_ms):
            return True
        rt.session.goto(node.url_example)
        rt.session.settle(timeout_ms=rt.bounds.settle_ms)
        if _landed(rt, node, window_ms):
            return True
        replay_failed = _replay_discovery(rt, node, depth)
        if replay_failed is None:
            return True
        rt.return_error = (f"{_landed_on(rt)}; back and the node URL both landed on a different "
                           f"screen; replaying the action that discovered it: {replay_failed}")
        _recover(rt)
        return False
    except Exception as exc:
        rt.return_error = f"{type(exc).__name__}: {exc}"
        _recover(rt)
        return False


def _landed(rt: ExploreRuntime, node: ScreenNode, timeout_ms: int = RETURN_SETTLE_TOLERANCE_MS
            ) -> bool:
    """On `node` now, or after the one overlay close this return may make."""
    return _matches(rt, node, timeout_ms) or _close_overlay(rt, node)


def _landed_on(rt: ExploreRuntime) -> str:
    """X28(c)(7): the templated path and screen id of the page the browser is on (no page text)."""
    with contextlib.suppress(Exception):
        here = node_from(observe(rt.session), rt.crawl.id, rt.project.slug, 0)
        return f"landed on {here.url_template} (screen {here.id})"
    return "landed page not observable"


def _dismiss_control(elements: list[ElementRef]) -> ElementRef | None:
    """X28(c)(2): the first usable control inside an overlay whose WHOLE folded name is a word."""
    for el in elements:
        if el.overlay and crawl_coverage.is_candidate(el) and (
                normalise_label(el.name).casefold() in _DISMISS_NAMES):
            return el
    return None


def _close_overlay(rt: ExploreRuntime, node: ScreenNode) -> bool:
    """X28(c): on `node`'s page (same templated path) with an overlay open and the signature not
    matching: press ONE dismiss control, once per `return_to`; True only on a FULL id match (X3).
    The usual refusals, bound check and host re-check apply; one action, none of the screen's cap."""
    from autotester.stages.explore_node import add_issue, record_edge  # lazy: it imports us

    try:
        if rt.overlay_pressed:
            return False
        obs = observe(rt.session)
    except Exception:
        return False  # a page that cannot be observed is reported by the ladder's own rungs
    here = node_from(obs, rt.crawl.id, rt.project.slug, node.depth)
    if here.id == node.id or here.url_template != node.url_template:
        return False
    el = _dismiss_control(obs.elements)  # only an overlay's own control; a veil-covered one is
    if el is None or explore_runtime.stop_reason(rt):  # not a candidate (is_candidate)
        return False
    if deny_reason(el, rt.policy, page=node.url_template + node.title,
                   destroy_ctx=getattr(rt.session, "destroy_ctx", None)) is not None:
        return False
    rt.overlay_pressed = True
    rt.frontier.spend_action()
    try:
        rt.session.click(el.selector)
        rt.session.settle(timeout_ms=rt.bounds.settle_ms)
        check_destination(rt.project, rt.session.current_url())  # X7
    except NavigationRefused as exc:
        add_issue(rt, node.id, IssueKind.NAVIGATION, str(exc))
        record_edge(rt, node, el, Action.CLICK, EdgeOutcome.OFF_DOMAIN_REFUSED,
                    f"{OVERLAY_CLOSED}: {exc}")
        return False
    except Exception as exc:
        reason = f"{OVERLAY_CLOSED}: {type(exc).__name__}: {exc}"
        record_edge(rt, node, el, Action.CLICK, EdgeOutcome.ERRORED, reason,
                    error_class=type(exc).__name__)
        return False
    ok = _matches(rt, node)
    record_edge(rt, node, el, Action.CLICK, EdgeOutcome.SAME_SCREEN, OVERLAY_CLOSED,
                node.id if ok else None)  # a near match is not this screen
    return ok


def _replay_discovery(rt: ExploreRuntime, node: ScreenNode, depth: int) -> str | None:
    """Re-perform the edge that first reached `node`, from its own screen.

    `None` means the browser is back on `node`; any string is the reason it is
    not. Only ever replays an action the crawl already performed once and
    policy already allowed, so this introduces no action the safety guard has
    not already seen.

    Every exit names its own cause. The first version returned a bare `False`
    from four different places, including `except Exception: return False` —
    the shape AT-114 was filed for, where "this control is gone because the
    panel only opens once" and "the browser died" become the same answer. A
    replay that lands somewhere else is a failure, not a near miss, and a
    reader needs to know WHICH failure it was."""
    edge = rt.discovery.get(node.id)
    if edge is None:
        return "no edge discovered this screen (it was the crawl's seed)"
    if depth >= MAX_REPLAY_DEPTH:
        return f"the replay chain hit MAX_REPLAY_DEPTH={MAX_REPLAY_DEPTH}"
    if edge.from_node not in rt.nodes:
        return f"the screen it was discovered from ({edge.from_node[-6:]}) is not in this crawl"
    if not return_to(rt, rt.nodes[edge.from_node], depth=depth + 1):
        return f"could not get back to the screen it was discovered from: {why_lost(rt)}"
    # CR2 (crawl-traversal.md): re-performing the edge means re-issuing the
    # VALUES it was performed with, not only the click. A screen reachable only
    # behind a filled, submitted form is otherwise unreachable by `return_to`,
    # and a screen discovered BY a typed action was being "replayed" by clicking
    # a text input. `explore_replay` owns that and re-checks the X10-b gate.
    failed = explore_replay.perform(rt, edge)
    if failed is not None:
        return failed
    # AT-335: arrival is confirmed by the bounded poll, not a single sample --
    # a replayed edge is exactly the slow path the tolerance was measured for.
    if _landed(rt, node):
        return None
    return f"re-performing {edge.name or edge.target!r} landed on a different screen"


def note_revealed(rt: ExploreRuntime, node: ScreenNode, toggle: ElementRef,
                  seen: ScreenNode) -> None:
    """A layout toggle left the crawl on `node` (SAME_SCREEN). Any control now visible that the
    node did not know joins THE SAME node's elements -- persisted, so coverage counts it -- and
    remembers `toggle` as its revealer; the click loop then explores it like any other control.
    No node is minted: identity is untouched (the toggle's other effects, e.g. flipped labels,
    stay ignored)."""
    known = {(e.role, e.selector) for e in rt.nodes.get(node.id, node).elements}
    fresh = [e for e in seen.elements if e.visible and not is_layout_toggle(e)
             and (e.role, e.selector) not in known]
    if not fresh:
        return
    for el in fresh:
        rt.revealed_by[(node.id, el.selector)] = toggle
    grown = rt.nodes.get(node.id, node)
    grown = grown.model_copy(update={"elements": [*grown.elements, *fresh]})
    rt.nodes[node.id] = grown
    rt.store.update_node(persisted.scrubbed(rt, grown))


def why_lost(rt: ExploreRuntime) -> str:
    """The cause `return_to` recorded, or an explicit admission that none was.

    AT-108: the old text said only *that* the crawl lost a screen. "Cause not
    recorded" is still worse than a cause, but it is honest, and it is the
    string that tells a reader the gap is in this crawler rather than in the
    product it was looking at."""
    return rt.return_error or "cause not recorded"


def _fingerprint(rt: ExploreRuntime, depth: int) -> str:
    return node_from(observe(rt.session), rt.crawl.id, rt.project.slug, depth).id


def _closed_error(exc: BaseException) -> bool:
    """Whether `exc` LOOKS like Playwright's closed-target error: the trigger to look, not proof."""
    return ("has been closed" in str(exc)
            or any(c.__name__ == "TargetClosedError" for c in type(exc).__mro__))


def _crashed_error(exc: BaseException) -> bool:
    """A renderer that crashed (OOM-killed: "Page crashed" / "Target crashed"). Unlike a closed
    page, `is_closed()` stays False, and every later call on that page raises again: proof."""
    return "Page crashed" in str(exc) or "Target crashed" in str(exc)


def browser_is_dead(session: object) -> bool:
    """X24 (D-136): whether the crawl session's main page is really closed. A closed popup or
    secondary tab leaves it alive; a probe that itself fails is dead. Only the page is probed:
    `BrowserSession.start` makes a persistent context, whose `.browser` is always None."""
    page = getattr(session, "_page", None)
    try:
        return page is None or bool(getattr(page, "is_closed", lambda: False)())
    except Exception:
        return True


def _recover(rt: ExploreRuntime) -> None:
    """Last resort: put the browser back on the base URL. A failure here is
    the most serious thing that can happen mid-crawl — every screen visited
    after it is suspect — so it is recorded rather than passed over (AT-108).

    X24 (D-136): a really closed browser, or a crashed renderer, is not recoverable and is not
    recorded and walked past (every remaining node abandoned in turn cost ~15 minutes): it is
    re-raised, so `run_crawl` ends the crawl `aborted` at once, unreached screens still queued."""
    try:
        rt.session.goto(rt.project.base_url)
        rt.session.settle(timeout_ms=rt.bounds.settle_ms)
    except Exception as exc:
        if _crashed_error(exc) or (_closed_error(exc) and browser_is_dead(rt.session)):
            raise
        rt.return_error = (f"{rt.return_error or 'return failed'}; recovery to "
                           f"{rt.project.base_url} also failed — "
                           f"{type(exc).__name__}: {exc}")
