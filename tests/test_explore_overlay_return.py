"""X28(c) (D-141): a return that lands on the same page with an overlay open closes it once.

Stubbed session (`depth_fake.DepthPage`): every test is falsifiable both ways -- the close
happens where X28(c) says, and does not where it says not (a different page, no dismiss control,
a control the safety rules refuse, a bound that latched, a near-match after the close).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from depth_fake import DepthPage, crawl_page

from autotester.schema.crawl import CrawlBounds, SafetyPolicy
from autotester.schema.enums import EdgeOutcome, IssueKind, NodeStatus
from autotester.stages.explore_return import OVERLAY_CLOSED

BASE = "https://app.test/"


def _tour_overlay(skip: str = "Skip") -> list[dict[str, Any]]:
    return [{"name": "Next", "selector": "#next", "overlay": True},
            {"name": skip, "selector": "#skip", "overlay": True}]


_OWN = (("Take a tour", "#tour"), ("Reports", "#reports"), ("Help", "#help"))


def _under(page: DepthPage) -> list[dict[str, Any]]:
    return [{"name": n, "selector": s, "obscured": True} for n, s in _OWN]


def _own() -> list[dict[str, Any]]:
    return [{"name": n, "selector": s} for n, s in _OWN]


def tour_page(*, sticky: bool = False, drift: bool = False, skip: str = "Skip",
              dismiss: bool = True) -> DepthPage:
    """A page with controls A (Take a tour), B, C. A opens a tour overlay (Next, Skip). `sticky`:
    a reload shows the overlay again and Skip does not close it. `drift`: after Skip the page
    has one control more than the recorded screen."""

    def seed(page: DepthPage) -> list[dict[str, Any]]:
        if page.state.get("tour") or page.sticky:
            controls = [_tour_overlay(skip)[0]] + (_tour_overlay(skip)[1:] if dismiss else [])
            return _under(page) + controls
        extra = [{"name": "Extra", "selector": "#extra"}] if page.drift else []
        return _own() + extra

    def open_tour(page: DepthPage) -> None:
        page.state["tour"] = True
        page.sticky = sticky

    def close_tour(page: DepthPage) -> None:
        page.drift = drift
        if not sticky:
            page.state["tour"] = False

    page = DepthPage({BASE: seed}, {"#tour": open_tour, "#skip": close_tour})
    page.sticky, page.drift = False, False
    return page


def _edges(store: Any) -> list[Any]:
    return store.list_edges(store.list_crawl_ids()[0])


def _close_edges(store: Any) -> list[Any]:
    return [e for e in _edges(store) if (e.reason or "").startswith(OVERLAY_CLOSED)]


def _issues(store: Any, kind: IssueKind) -> list[Any]:
    return [i for i in store.list_crawl_issues(store.list_crawl_ids()[0]) if i.kind is kind]


def test_overlay_is_closed_once_and_the_other_controls_are_tried(tmp_path: Path) -> None:
    """(c)(5): after A the overlay is closed once, B and C are pressed, the screen ends explored,
    no 'lost this screen' issue is filed, the close is an edge from the screen, counted."""
    crawl, store, page = crawl_page(tmp_path, tour_page())
    seed = next(n for n in store.list_nodes(crawl.id) if n.depth == 0)
    assert seed.status is NodeStatus.EXPLORED
    assert {"#reports", "#help"} <= set(page.clicks)
    assert not [i for i in _issues(store, IssueKind.NAVIGATION) if "lost" in i.detail]
    closes = _close_edges(store)
    assert len(closes) == 1 and closes[0].from_node == seed.id
    assert closes[0].target == "#skip" and closes[0].outcome is EdgeOutcome.SAME_SCREEN
    assert crawl.overlays_closed == 1


def test_the_tour_state_stays_a_screen_of_its_own(tmp_path: Path) -> None:
    """(c)(4) last sentence: returning to the overlay state with its overlay open closes nothing."""
    crawl, store, _page = crawl_page(tmp_path, tour_page())
    nodes = store.list_nodes(crawl.id)
    assert len(nodes) == 2
    assert all(n.status is NodeStatus.EXPLORED for n in nodes)
    assert len(_close_edges(store)) == 1  # the visit of the tour screen closed nothing


def test_an_overlay_that_comes_back_is_closed_once_per_return(tmp_path: Path) -> None:
    """(c)(3): a reload shows it again; the close control is pressed once, the return then ends
    as today (the seed has no discovering edge to replay, so the screen is abandoned)."""
    crawl, store, page = crawl_page(tmp_path, tour_page(sticky=True))
    first_return = page.clicks[:3]
    assert first_return.count("#skip") <= 1
    assert len(_close_edges(store)) == 1
    seed = next(n for n in store.list_nodes(crawl.id) if n.depth == 0)
    assert seed.status is NodeStatus.ABORTED_ERROR
    assert _issues(store, IssueKind.NAVIGATION)


def test_a_page_that_differs_by_one_control_is_not_accepted(tmp_path: Path) -> None:
    """(c)(4): after the close the page has one control more: the press is recorded and the
    screen is lost; no partial match is accepted."""
    crawl, store, _page = crawl_page(tmp_path, tour_page(drift=True))
    seed = next(n for n in store.list_nodes(crawl.id) if n.depth == 0)
    assert len(_close_edges(store)) == 1
    assert seed.status is NodeStatus.ABORTED_ERROR
    assert any("lost" in i.detail for i in _issues(store, IssueKind.NAVIGATION))


def test_no_dismiss_control_means_nothing_is_pressed(tmp_path: Path) -> None:
    """(c)(2)/(6): an overlay with no Skip/Close ends as today, and 'Skip to main content' and
    'Close account' are not dismiss controls."""
    for name in ("Skip to main content", "Close account"):
        _crawl, store, page = crawl_page(tmp_path / name[:4], tour_page(skip=name))
        assert _close_edges(store) == [] and "#skip" not in page.clicks[:4]
    _crawl, store, _page = crawl_page(tmp_path / "none", tour_page(dismiss=False, sticky=True))
    assert _close_edges(store) == []
    assert any("lost" in i.detail for i in _issues(store, IssueKind.NAVIGATION))


def test_a_refused_dismiss_control_is_not_pressed(tmp_path: Path) -> None:
    """(c)(6)/(e)(1): the dismiss control goes through the same refusal rules (never-click)."""
    policy = SafetyPolicy(never_click_patterns=[r"\bskip\b"])
    _crawl, store, page = crawl_page(tmp_path, tour_page(), policy=policy)
    assert _close_edges(store) == [] and "#skip" not in page.clicks[:4]


def test_a_return_that_lands_on_a_different_page_closes_nothing(tmp_path: Path) -> None:
    """(c)(1)/(6): the overlay is on /other; the return that leaves it is not a close."""
    other = "https://app.test/other"

    def seed(page: DepthPage) -> list[dict[str, Any]]:
        return [{"name": "Go", "selector": "#go"}]

    def dialog(page: DepthPage) -> list[dict[str, Any]]:
        return [{"name": "Skip", "selector": "#skip", "overlay": True}]

    page = DepthPage({BASE: seed, other: dialog}, {"#go": lambda p: p.visit(other)})
    crawl, store, _page = crawl_page(tmp_path, page)
    assert _close_edges(store) == []
    assert crawl.overlays_closed == 0


def test_the_close_press_is_an_action_under_x4(tmp_path: Path) -> None:
    """(c)(3): checked before the press and counted toward max_actions. Two actions: A and the
    close; one action: A only, the bound latched before the close."""
    _c, store, page = crawl_page(tmp_path / "a", tour_page(), bounds=CrawlBounds(max_actions=2))
    assert page.clicks[:2] == ["#tour", "#skip"] and len(_close_edges(store)) == 1
    crawl, store, page = crawl_page(tmp_path / "b", tour_page(), bounds=CrawlBounds(max_actions=1))
    assert "#skip" not in page.clicks and _close_edges(store) == []
    assert crawl.stop_reason == "max_actions"


def test_the_close_spends_none_of_the_screens_own_limit(tmp_path: Path) -> None:
    """(c)(3): limit 3, three own controls: A, B, C are all pressed although a close was made."""
    _c, _store, page = crawl_page(tmp_path, tour_page(), bounds=CrawlBounds(per_node_action_cap=3))
    assert {"#tour", "#reports", "#help"} <= set(page.clicks)


def test_a_failed_return_names_where_it_landed(tmp_path: Path) -> None:
    """(c)(7): the reason names the templated path and the screen id of the page it landed on."""
    q_url = "https://app.test/q"

    def seed(page: DepthPage) -> list[dict[str, Any]]:
        return [{"name": "Jump", "selector": "#jump"}]

    def q(page: DepthPage) -> list[dict[str, Any]]:
        return [{"name": "Only here", "selector": "#only"}]

    def jump(page: DepthPage) -> None:
        page.visit(q_url)
        page.back_to, page.redirects[BASE] = q_url, q_url

    page = DepthPage({BASE: seed, q_url: q}, {"#jump": jump})
    crawl, store, _page = crawl_page(tmp_path, page)
    q_node = next(n for n in store.list_nodes(crawl.id) if n.url_template == "/q")
    lost = [e for e in _edges(store) if e.error_class == "ReturnLost"]
    assert lost and "/q" in lost[0].reason and q_node.id in lost[0].reason
    issue = next(i for i in _issues(store, IssueKind.NAVIGATION) if "lost" in i.detail)
    assert "/q" in issue.detail and q_node.id in issue.detail
