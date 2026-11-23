"""X28(a) (D-141): page chrome is pressed once in the whole crawl and never spends a screen's limit.

Stubbed session (`depth_fake.DepthPage`). Every test is falsifiable both ways: the shared control
is skipped where X28(a) says, and the neighbouring control that must still be tried is tried (a
body control, a link with another target, a refused control, a try that errored).
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

from depth_fake import DepthPage, crawl_page, typing_policy

from autotester.schema.crawl import CrawlBounds, SafetyPolicy
from autotester.schema.enums import EdgeOutcome, WritePolicy

HOST = "https://app.test"
PATHS = ("/", "/a", "/b", "/c", "/help")


def _el(role: str, name: str, sel: str, href: str | None = None, **kw: Any) -> dict[str, Any]:
    return {"role": role, "name": name, "selector": sel, "href": href,
            "tag": "a" if role == "link" else "button", **kw}


def chrome_bar() -> list[dict[str, Any]]:
    """The same header (Home, Help, Notifications) and sidebar (a link to each page) everywhere."""
    head = [_el("link", "Home", "#h-home", "/", chrome=True),
            _el("link", "Help", "#h-help", "/help", chrome=True),
            _el("button", "Notifications", "#h-note", chrome=True)]
    side = [_el("link", f"Page {x.upper()}", f"#s-{x}", f"/{x}", chrome=True) for x in "abc"]
    return head + side


def own_buttons(count: int) -> Callable[[str], list[dict[str, Any]]]:
    return lambda _path: [_el("button", f"Own {i}", f"#o{i}") for i in range(1, count + 1)]


def site(own: Callable[[str], list[dict[str, Any]]] = lambda _p: [], *,
         chrome: Callable[[], list[dict[str, Any]]] = chrome_bar,
         paths: tuple[str, ...] = PATHS, effects: dict[str, Any] | None = None) -> DepthPage:
    screens = {HOST + p: (lambda _pg, p=p: chrome() + own(p)) for p in paths}
    return DepthPage(screens, effects)


def _edges(store: Any) -> list[Any]:
    return store.list_edges(store.list_crawl_ids()[0])


def _pressed(store: Any, name: str) -> list[Any]:
    return [e for e in _edges(store) if e.name == name and e.outcome is not EdgeOutcome.ERRORED
            and e.outcome is not EdgeOutcome.DENIED_POLICY]


def test_shared_chrome_is_pressed_once_and_every_screen_is_still_found_once(tmp_path: Path) -> None:
    """(a)(2): five pages, the same header and sidebar: one press edge per chrome control, not
    five; each screen found exactly once; far fewer actions than the pre-amendment 6 per page."""
    crawl, store, _page = crawl_page(tmp_path, site())
    for name in ("Home", "Help", "Notifications", "Page A", "Page B", "Page C"):
        assert len(_pressed(store, name)) == 1, name
    assert sorted(n.url_template for n in store.list_nodes(crawl.id)) == sorted(PATHS)
    assert crawl.actions == 6  # was 30: six chrome controls on each of five pages


def test_every_skipped_appearance_is_recorded_and_the_books_balance(tmp_path: Path) -> None:
    """(a)(7) and (d): the skipped appearances sit in a list of their own, none is a `bound:` hole,
    a chrome control counts once, `crawl.shared_skipped` is their number."""
    crawl, store, _page = crawl_page(tmp_path, site())
    cov = crawl.coverage
    assert cov is not None and len(cov.shared_skips) == 24 == crawl.shared_skipped
    seed = next(n for n in store.list_nodes(crawl.id) if n.depth == 0)
    assert {k.pressed_on for k in cov.shared_skips} == {seed.id}
    assert all(k.node_id != seed.id and k.name for k in cov.shared_skips)
    assert not [h for h in cov.holes if h.reason.startswith("bound:")]
    assert cov.controls_discovered == 6 == cov.controls_exercised
    assert cov.controls_exercised + len(cov.holes) == cov.controls_discovered


def test_the_limit_is_the_pages_own_and_a_real_limit_still_shows(tmp_path: Path) -> None:
    """(a)(3): limit 3, five own controls and six chrome ones on five screens: three own controls
    tried on every screen (the first one too), and the limit still reports the two it cut off."""
    crawl, store, _page = crawl_page(tmp_path, site(own_buttons(5)),
                                     bounds=CrawlBounds(per_node_action_cap=3))
    nodes = store.list_nodes(crawl.id)
    assert len(nodes) == len(PATHS)
    for node in nodes:
        tried = [e for e in _edges(store) if e.from_node == node.id and e.name.startswith("Own")
                 and e.outcome is EdgeOutcome.SAME_SCREEN]
        assert len(tried) == 3, node.url_template
    cap = [h for h in crawl.coverage.holes if h.reason == "bound:per_node_action_cap"]
    assert len(cap) == 2 * len(PATHS)


def test_no_cap_hole_when_all_the_pages_own_controls_were_tried(tmp_path: Path) -> None:
    """(a)(3): limit 25, twenty chrome buttons and ten own ones: all ten own are tried and the
    screen carries no `bound:per_node_action_cap` hole, although chrome presses were made from it."""
    def bar() -> list[dict[str, Any]]:
        return [_el("button", f"Tool {i}", f"#t{i}", chrome=True) for i in range(20)]

    crawl, store, _page = crawl_page(tmp_path, site(own_buttons(10), chrome=bar, paths=("/",)),
                                     bounds=CrawlBounds(per_node_action_cap=25))
    own = [e for e in _edges(store) if e.name.startswith("Own")]
    assert len(own) == 10
    assert crawl.coverage.by_reason().get("bound:per_node_action_cap", 0) == 0


def test_a_body_control_with_the_same_name_is_pressed_on_every_screen(tmp_path: Path) -> None:
    """(a)(4)(i): not chrome, so never shared: the same role and name on three screens."""
    def own(_p: str) -> list[dict[str, Any]]:
        return [_el("button", "More", "#more")]

    _crawl, store, _page = crawl_page(tmp_path, site(own, chrome=chrome_bar))
    assert len(_pressed(store, "More")) == len(PATHS)


def test_a_chrome_link_with_another_target_is_still_pressed(tmp_path: Path) -> None:
    """(a)(4)(ii): a "Next" link in the header whose target differs from page to page."""
    chain = {"/": "/a", "/a": "/b", "/b": "/c"}

    def screens() -> dict[str, Any]:
        return {HOST + p: (lambda _pg, p=p: [_el("link", "Next", "#next", chain[p], chrome=True)]
                           if p in chain else []) for p in ("/", "/a", "/b", "/c")}

    _crawl, store, _page = crawl_page(tmp_path, DepthPage(screens()))
    assert len(_pressed(store, "Next")) == 3


def test_a_header_control_that_is_body_elsewhere_is_pressed_where_it_is_body(
        tmp_path: Path) -> None:
    """(a)(4)(iii): "Account" is in the header on `/` and in the page body on `/a`."""
    def seed(_pg: DepthPage) -> list[dict[str, Any]]:
        return [_el("link", "Account", "#acct", "/acct", chrome=True),
                _el("link", "Go A", "#go", "/a")]

    def a(_pg: DepthPage) -> list[dict[str, Any]]:
        return [_el("link", "Account", "#acct2", "/acct")]

    page = DepthPage({HOST + "/": seed, HOST + "/a": a, HOST + "/acct": lambda _pg: []})
    _crawl, store, _page = crawl_page(tmp_path, page)
    assert len(_pressed(store, "Account")) == 2


def test_a_refusal_is_never_a_skip(tmp_path: Path) -> None:
    """(a)(5): a chrome "Log out" is refused on every screen (never shared); a destructive chrome
    control is refused on every screen under TEST_ACCOUNT, and parked ONCE under ALLOW_WRITES."""
    def bar() -> list[dict[str, Any]]:
        return [*chrome_bar(), _el("button", "Log out", "#h-out", chrome=True),
                _el("button", "Delete draft", "#h-del", chrome=True)]

    crawl, store, page = crawl_page(tmp_path / "t", site(chrome=bar),
                                    policy=SafetyPolicy(write_policy=WritePolicy.TEST_ACCOUNT))
    refused = [e for e in _edges(store) if e.outcome is EdgeOutcome.DENIED_POLICY]
    for name in ("Log out", "Delete draft"):
        assert len([e for e in refused if e.name == name]) == len(PATHS), name
    assert not {k.name for k in crawl.coverage.shared_skips} & {"Log out", "Delete draft"}
    crawl, store, page = crawl_page(tmp_path / "w", site(chrome=bar),
                                    policy=SafetyPolicy(write_policy=WritePolicy.ALLOW_WRITES))
    assert page.clicks.count("#h-del") == 1 and page.clicks.count("#h-out") == 0
    assert len(_pressed(store, "Delete draft")) == 1


def test_a_try_that_errored_does_not_make_the_control_shared(tmp_path: Path) -> None:
    """(a)(5): the first press raises; the control is tried again on the next screen, and then shared."""
    calls: list[int] = []

    def flaky(_pg: DepthPage) -> None:
        calls.append(1)
        if len(calls) == 1:
            raise RuntimeError("the page was busy")

    _crawl, store, _page = crawl_page(tmp_path, site(effects={"#h-note": flaky}))
    notes = [e for e in _edges(store) if e.name == "Notifications"]
    assert [e.outcome for e in notes][0] is EdgeOutcome.ERRORED
    assert len(calls) == 2 and len(_pressed(store, "Notifications")) == 1


def test_a_chrome_search_box_is_typed_once_with_its_submit(tmp_path: Path) -> None:
    """(a)(6): a header search field is typed once, its form's submit pressed in that visit, and on
    later screens both are skipped as shared."""
    def bar() -> list[dict[str, Any]]:
        return [_el("textbox", "Search", "#q", chrome=True, tag="input", type="text", form_ix=0,
                    field_label="Search"),
                _el("button", "Search", "#qs", chrome=True, is_form_submit=True, form_ix=0),
                _el("link", "Go A", "#go", "/a")]

    page = site(chrome=bar, paths=("/", "/a"), effects={"#qs": lambda pg: pg.submit("search", "#q")})
    crawl, store, page = crawl_page(tmp_path, page, policy=typing_policy())
    assert [s for s, _v in page.fills] == ["#q"] and len(page.requests) == 1
    assert [f.submitted for f in store.list_forms(crawl.id)] == [True]
    assert {k.name for k in crawl.coverage.shared_skips} == {"Search"}


def test_without_chrome_nothing_is_skipped_and_two_crawls_agree(tmp_path: Path) -> None:
    """(a)(8) and (f): a fixture with no header, nav or aside: every control on every screen is
    pressed, nothing is shared; two crawls give the same edges in the same order (X12)."""
    def bar() -> list[dict[str, Any]]:
        return [{**e, "chrome": False} for e in chrome_bar()]

    runs = []
    for run in ("one", "two"):
        crawl, store, _page = crawl_page(tmp_path / run, site(chrome=bar))
        runs.append([(e.target, e.name, e.outcome.value) for e in store.list_edges(crawl.id)])
        assert crawl.shared_skipped == 0 and crawl.actions == 6 * len(PATHS)
    assert runs[0] == runs[1]
