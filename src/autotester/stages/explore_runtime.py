"""The live state of one crawl in flight — session, store, clock, counters.

Split out of `stages/explore.py`, which sat exactly at the C2 300-line cap when
T-165 needed to add the traversal strategy, the persona index and the typed-
value record to it (qa/contracts/crawl-traversal.md, "How a unit is verified":
new logic belongs in a stated-reason new module rather than a file at budget).

Also holds `stop_reason`, the bound check over this state (moved out of `explore.py` at its
cap when D-136 added the `low_memory` bound; `explore.stop_reason` is the same function).

This is a pure move plus T-165's new fields. `stages/explore.py` keeps every
behaviour it had — in particular `run_case` still appears there and only there,
inside `_bootstrap_login`, so `explore.md` X1's verify grep is unaffected.

NOT a schema model, for the reason the original docstring gave: it duplicates
no persisted shape (C1). Nothing here reaches disk except through the `Crawl`
envelope and the JSONL the store writes.
X24's three closed-or-crashed-browser probes (`closed_error`, `crashed_error`,
`browser_is_dead`) live here too: moved from `explore_return.py` at its cap (D-141).
"""

from __future__ import annotations

import contextlib
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from autotester.browser.observe import PageObserver
from autotester.browser.session import BrowserSession
from autotester.core import host_memory
from autotester.schema.crawl import Crawl, CrawlBounds, SafetyPolicy
from autotester.schema.enums import TraversalStrategy
from autotester.schema.project import Project
from autotester.schema.screen_graph import (
    CrawlFrontier,
    ElementRef,
    ScreenEdge,
    ScreenNode,
    SharedSkip,
)
from autotester.stages import network_capture
from autotester.stages.explore_incremental import PersonaIndex
from autotester.stages.explore_safety import DialogBreaker
from autotester.store.project_store import ProjectStore

if TYPE_CHECKING:
    from autotester.providers.base import Provider
    from autotester.stages.explore_guidance import Guidance
    from autotester.stages.explore_replay import TypedAction


@dataclass
class ExploreRuntime:
    """Live objects for one crawl — session, store, clock, in-memory node
    index. NOT a schema model: duplicates no persisted shape (C1)."""

    project: Project
    session: BrowserSession
    store: ProjectStore
    crawl: Crawl
    observer: PageObserver
    breaker: DialogBreaker
    clock: Callable[[], float]
    started: float
    frontier: CrawlFrontier
    nodes: dict[str, ScreenNode] = field(default_factory=dict)
    discovery: dict[str, ScreenEdge] = field(default_factory=dict)
    # node id -> the edge that first reached it (AT-227: a screen that is only a
    # client-side STATE of another has no URL, so replaying this edge is the way back).
    noise: dict[str, int] = field(default_factory=dict)
    edges: int = 0
    denied: int = 0
    issues: int = 0
    tool_failures: int = 0
    stop_reason: str | None = None
    latched_stop: str | None = None
    """The bound (or `saturated`) that ended the walk, kept when `terminal_status` replaces
    `stop_reason` with a login-wall or login-failure sentence, so coverage still names it."""
    seed_error: str | None = None
    login_precheck_error: str | None = None  # AT-273: the precheck's exception, diagnostic
    login_signature: str | None = None
    """X18(a)/AT-462: the login screen's structure, observed before the case typed."""
    login_observe_error: str | None = None  # AT-474: observed_signature()'s error, if any
    return_error: str | None = None  # why the last `return_to` failed (AT-108), scratch
    strategy: TraversalStrategy = TraversalStrategy.BFS
    """CR1: frontier ORDER only. `bfs` is the original FIFO behaviour."""
    persona: PersonaIndex = field(default_factory=lambda: PersonaIndex(None))
    """CR3: the stored persona's cache keys. Empty unless incremental mode is on,
    and an empty index skips nothing — the pre-T-165 behaviour exactly."""
    typed: dict[str, list[TypedAction]] = field(default_factory=dict)
    """CR2: node id -> the values really typed there, in order, so
    `explore_replay` can re-issue them. In memory only; never persisted."""
    last_visited: str | None = None
    """CR1: which screen the hybrid descent is currently descending FROM."""
    deferred: list[tuple[str, ElementRef]] = field(default_factory=list)
    """PS2/D-040: destructive controls the crawl WOULD press, parked as (node id, control)
    until the non-destructive frontier is drained. `explore_traversal.drain_deferred` empties it."""
    skipped_unchanged: int = 0
    """CR3/CR5: screens skipped as unchanged. Counted apart from `screens`."""
    guidance: Guidance | None = None
    """crawl-guidance G5: None (the default) is today's crawl exactly; set only by `run_crawl`
    through `explore_guidance.attach` (guide passed + project opted in + bounds on)."""
    frontier_exhausted: bool = False
    """CR5, and the property the whole unit rests on: set TRUE only where the
    traversal loop really drained the queue. `run_crawl` reads THIS to decide
    whether a crawl may be called complete — never a string comparison against
    `stop_reason`, which a new stop reason (a skip note, a bound qualifier)
    would silently turn into a wrong answer."""

    net_log: list[tuple[str, str, int]] = field(default_factory=list)
    """Every (method, url, status) the observer has handed over so far, kept whole for the
    crawl-wide NETWORK evidence now that responses are drained per action (T-170/NA1)."""
    api_seen: dict[str, dict[network_capture.ApiKey, int]] = field(default_factory=dict)
    """node id -> that screen's (method, path pattern, status) -> count tally (constant-size,
    never raw responses); folded into `ScreenNode.api_calls` by `apply_api_calls`."""
    values_provider: Provider | None = None
    """X19: the model that writes form values. None (the default) is the rule table, no call."""
    value_cache: dict[str, list[str]] = field(default_factory=dict)
    """X20(d): `form_key` -> raw values, loaded from and saved to `form_values.json`."""
    revealed_by: dict[tuple[str, str], ElementRef] = field(default_factory=dict)
    """(node id, selector) -> the layout toggle whose press made that control visible, so
    `explore_return.press_revealer` re-presses it first (a reload hides it)."""

    overlay_pressed: bool = False
    """X28(c)(3): a close press was made during the current `return_to` (reset when it starts)."""
    return_moved: bool = False  # the last `return_to` did more than match the page as it was
    chrome_tried: dict[tuple[str, str, str], str] = field(default_factory=dict)
    """X28(a): shared-control key -> the screen id where it was tried (pressed, typed or parked)."""
    shared_skips: list[SharedSkip] = field(default_factory=list)
    """X28(a)(7): every appearance of a shared control that was not pressed again."""
    pressed_submits: set[tuple[str, str]] = field(default_factory=set)
    """X28(b): (node id, selector) of a submit already pressed right after typing, so the click
    loop does not press it a second time."""

    def take_responses(self, node_id: str | None) -> None:
        """Drain the observer. Everything joins `net_log`; the XHR/fetch subset is
        attributed to `node_id` (None: logged only, attributed to no screen)."""
        self.net_log.extend(self.observer.drain_responses())
        api = self.observer.drain_api_responses()
        if node_id is not None and api:
            network_capture.count_api_calls(
                api, self.project, self.policy, self.session.secrets.redactor(),
                self.api_seen.setdefault(node_id, {}))

    @property
    def bounds(self) -> CrawlBounds:
        return self.crawl.bounds

    @property
    def policy(self) -> SafetyPolicy:
        return self.crawl.policy


LATCHED_BOUNDS = frozenset(
    {"max_screens", "max_actions", "wall_clock_s", "max_depth", "low_memory", "saturated"})
"""`saturated` (X22) is latched like a bound but is NOT one: `terminal_status` reads it as a
completion (it is absent from that function's bound set)."""


def _low_memory(rt: ExploreRuntime) -> bool:
    """X25: free memory strictly below a bound above 0; an unreadable host (None) never trips it."""
    floor = rt.bounds.min_free_memory_mb
    free = host_memory.free_memory_mb() if floor > 0 else None
    return free is not None and free < floor


def _counter_bound(rt: ExploreRuntime) -> str | None:
    """The bound the crawl's own counters and clock have reached; reads nothing from the host."""
    if rt.frontier.screens_found >= rt.bounds.max_screens:
        return "max_screens"
    if rt.frontier.actions_used >= rt.bounds.max_actions:
        return "max_actions"
    if rt.clock() - rt.started >= rt.bounds.wall_clock_s:
        return "wall_clock_s"
    return None


def stop_reason(rt: ExploreRuntime) -> str | None:
    """Which bound (if any) has been reached. Checked before every node and
    before every action, so a bound cannot be overshot by a whole node. A bound beats
    `saturated` (X22(f)) at the same check."""
    if rt.stop_reason in LATCHED_BOUNDS:
        return rt.stop_reason
    if reached := _counter_bound(rt):
        return reached
    if _low_memory(rt):
        return "low_memory"
    n = rt.bounds.stop_after_no_new
    return "saturated" if n > 0 and rt.frontier.actions_since_new >= n else None


def finish_bound(rt: ExploreRuntime) -> str | None:
    """The bound a FINISHED crawl's coverage names: the latched stop reason, else the counters.
    Never reads the host again (X25): memory dipping after the crawl ended, on a frontier that
    drained, must not relabel its controls `low_memory`."""
    if (kept := getattr(rt, "latched_stop", None)) is not None:  # S4: survives the replacement
        return kept
    return rt.stop_reason if rt.stop_reason in LATCHED_BOUNDS else _counter_bound(rt)


def close_on_low_memory(rt: ExploreRuntime) -> None:
    """X25(d): a crawl stopped for `low_memory` closes its browser at once (the host is short of
    the very memory it holds). Never raises; a second `close()` by the caller is a no-op."""
    if rt.stop_reason == "low_memory":
        with contextlib.suppress(Exception):
            rt.session.close()


def closed_error(exc: BaseException) -> bool:
    """Whether `exc` LOOKS like Playwright's closed-target error: the trigger to look, not proof."""
    return ("has been closed" in str(exc)
            or any(c.__name__ == "TargetClosedError" for c in type(exc).__mro__))


def crashed_error(exc: BaseException) -> bool:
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
