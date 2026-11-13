"""A bound that fires mid-screen on the LAST queued screen still names itself (X4, AT-463).

`_bfs` checks the bounds before each node, and `visit_node` checks them before each action. The
inner check only stopped acting: it never recorded which bound fired. On any screen but the last
the next loop-top check named it, so the gap hid. On the last queued screen the queue was empty,
`_bfs` wrote "frontier empty", and a crawl that ran out of actions read COMPLETED — the checker's
probe: one login-shaped page, max_actions=1, status completed, the submit never even evaluated.

The existing X4 tests all crawl the default fake site, where screens are still queued when a
bound fires, so they pass either way. These pin the single-screen case.
"""

from __future__ import annotations

from pathlib import Path

import crawl_fake
import pytest
from crawl_fake import FakeSitePage, crawl_it, grant_crawl_approval, make_project, make_session

from autotester.browser.observe import PageObserver
from autotester.core import host_memory
from autotester.schema.crawl import Crawl, CrawlBounds
from autotester.schema.enums import CrawlStatus
from autotester.stages.explore import run_crawl
from autotester.store.project_store import ProjectStore

_THREE_BUTTONS = [
    {"role": "button", "name": f"Show panel {i}", "selector": f"#b{i}"} for i in (1, 2, 3)
]


@pytest.fixture
def one_screen(monkeypatch: pytest.MonkeyPatch) -> None:
    """One screen, three safe controls that do not navigate: nothing is ever queued after it."""
    monkeypatch.setitem(crawl_fake.SITE, crawl_fake.BASE, _THREE_BUTTONS)


def test_max_actions_firing_on_the_last_screen_names_itself(
    tmp_path: Path, one_screen: None,
) -> None:
    crawl, _store, _page = crawl_it(tmp_path, bounds=CrawlBounds(max_actions=2))

    assert crawl.actions == 2, "the precondition: the third control was cut off, not tried"
    assert crawl.stop_reason == "max_actions"
    assert crawl.status is CrawlStatus.STOPPED_BOUND


def test_wall_clock_firing_on_the_last_screen_names_itself(
    tmp_path: Path, one_screen: None,
) -> None:
    """The clock passes the limit after the first action, with the queue already empty."""
    readings = iter([0.0, 0.0, 0.0, 0.0] + [999.0] * 50)

    crawl, _store, _page = crawl_it(tmp_path, bounds=CrawlBounds(wall_clock_s=10.0),
                                    clock=lambda: next(readings))

    assert crawl.actions < 3, "the precondition: the bound cut the screen short"
    assert crawl.stop_reason == "wall_clock_s"
    assert crawl.status is CrawlStatus.STOPPED_BOUND


def test_a_last_screen_that_finishes_inside_its_bounds_is_still_completed(
    tmp_path: Path, one_screen: None,
) -> None:
    """The guard must be able to say yes: all three controls tried, no bound reached."""
    crawl, _store, _page = crawl_it(tmp_path, bounds=CrawlBounds(max_actions=10))

    assert crawl.actions == 3
    assert crawl.stop_reason == "frontier empty"
    assert crawl.status is CrawlStatus.COMPLETED


def test_the_per_node_cap_is_not_a_crawl_bound(tmp_path: Path, one_screen: None) -> None:
    """The cap ends one SCREEN, not the crawl: a last screen cut short by its own cap is still a
    finished crawl (its untried control is named by V7 coverage as bound:per_node_action_cap)."""
    crawl, _store, _page = crawl_it(tmp_path, bounds=CrawlBounds(per_node_action_cap=2))

    assert crawl.actions == 2
    assert crawl.stop_reason == "frontier empty"
    assert crawl.status is CrawlStatus.COMPLETED


# -- X25 (D-136): a low-memory host stops the crawl cleanly, as a bound -------------------------
# The reader is stubbed (`host_memory.free_memory_mb`); nothing here depends on the real machine.

def _low_memory_crawl(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, reader, *,
                      bound: int = 3000) -> tuple[Crawl, FakeSitePage, list[str]]:
    """Crawl the one-screen site with `reader(page)` as the host's free memory."""
    project = make_project()
    session, page = make_session(tmp_path, project)
    closed: list[str] = []
    session.close = lambda: closed.append("close")  # type: ignore[method-assign]
    monkeypatch.setattr(host_memory, "free_memory_mb", lambda: reader(page))
    bounds = CrawlBounds(min_free_memory_mb=bound)
    store = ProjectStore("demo", tmp_path)
    grant_crawl_approval(store, project, bounds)
    crawl = run_crawl(project, session, store, observer=PageObserver(), bounds=bounds)
    return crawl, page, closed


def test_low_memory_before_the_first_action_stops_with_zero_actions_and_closes_the_browser(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, one_screen: None,
) -> None:
    crawl, page, closed = _low_memory_crawl(tmp_path, monkeypatch, lambda _p: 100)

    assert (crawl.actions, page.clicks) == (0, [])
    assert crawl.stop_reason == "low_memory"
    assert crawl.status is CrawlStatus.STOPPED_BOUND
    assert closed == ["close"], "the stop must close the browser it was running"


def test_low_memory_after_k_actions_stops_with_k_actions_and_names_what_it_left(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, one_screen: None,
) -> None:
    crawl, page, closed = _low_memory_crawl(
        tmp_path, monkeypatch, lambda p: 100 if len(p.clicks) >= 1 else 5000)

    assert crawl.actions == 1 and len(page.clicks) == 1
    assert crawl.stop_reason == "low_memory"
    assert crawl.status is CrawlStatus.STOPPED_BOUND
    assert closed == ["close"]
    assert crawl.coverage is not None
    assert {h.reason for h in crawl.coverage.holes} == {"bound:low_memory"}


def test_free_memory_equal_to_the_bound_does_not_stop_the_crawl(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, one_screen: None,
) -> None:
    crawl, _page, _closed = _low_memory_crawl(tmp_path, monkeypatch, lambda _p: 3000)
    assert (crawl.actions, crawl.stop_reason) == (3, "frontier empty")


def test_a_bound_of_zero_is_off_whatever_the_reader_says(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, one_screen: None,
) -> None:
    reads: list[int] = []
    crawl, _page, closed = _low_memory_crawl(
        tmp_path, monkeypatch, lambda _p: reads.append(1) or 0, bound=0)
    assert (crawl.actions, crawl.stop_reason) == (3, "frontier empty")
    assert reads == [], "an off guard must not even read the host"
    assert closed == [], "a crawl that was not stopped leaves closing to its caller"


def test_an_unreadable_host_never_stops_the_crawl(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, one_screen: None,
) -> None:
    crawl, _page, _closed = _low_memory_crawl(tmp_path, monkeypatch, lambda _p: None)
    assert (crawl.actions, crawl.status) == (3, CrawlStatus.COMPLETED)


def test_a_crawl_written_before_the_field_loads_with_the_guard_off() -> None:
    assert CrawlBounds.model_validate({"max_actions": 5}).min_free_memory_mb == 0
