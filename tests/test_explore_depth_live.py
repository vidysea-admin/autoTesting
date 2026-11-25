"""X28 (D-141) against a REAL headless Chromium driven through `BrowserSession`, on a local fixture
server that records every request it receives (`depth_site.DepthSite`, 127.0.0.1 only).

The stubbed-session tests (`test_explore_{shared_chrome,form_submit,overlay_return,depth_safety}`)
prove the logic; these prove it where the DOM is real: `enumerate.js` flags (chrome, form_ix,
overlay), real typing and submit, a real reload that shows an overlay again. The SERVER's record is
the ground truth: the crawl's own counters alone prove nothing (X28 "How it is judged").
Skipped when Chromium is unavailable, like `test_explore_live.py`.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from crawl_live import live_crawl
from depth_site import DepthSite, Route

from autotester.schema.crawl import Crawl, CrawlBounds, SafetyPolicy
from autotester.schema.enums import Action, EdgeOutcome, IssueKind, NodeStatus, WritePolicy
from autotester.stages.crawl_coverage import OVERLAY_CLOSED
from autotester.store.project_store import ProjectStore

BOUNDS = CrawlBounds(max_screens=14, max_actions=90, wall_clock_s=150.0)
TYPING = SafetyPolicy(write_policy=WritePolicy.TEST_ACCOUNT, synthetic_typing=True)
JS = ("<script>function g(p){var x=new XMLHttpRequest();x.open('GET',p,false);x.send();}"
      "function b(c){g('/beacon?c='+c);}</script>")  # synchronous: the server's record keeps step


def page(body: str, title: str = "Fixture") -> str:
    return f"<!doctype html><html><head><title>{title}</title>{JS}</head><body>{body}</body></html>"


@pytest.fixture
def site() -> Iterator[Any]:
    """`start(routes) -> DepthSite`; every server started is shut down at teardown."""
    started: list[DepthSite] = []

    def start(routes: dict[str, Route]) -> DepthSite:
        s = DepthSite({"/beacon": "", **routes})
        s.start()
        started.append(s)
        return s

    yield start
    for s in started:
        s.stop()


def run(tmp_path: Path, s: DepthSite, slug: str, policy: SafetyPolicy | None = None
        ) -> tuple[Crawl, ProjectStore]:
    return live_crawl(tmp_path, s.url, slug=slug, bounds=BOUNDS, policy=policy)


def beacons(s: DepthSite) -> list[str]:
    return [f["c"] for f in s.hits("/beacon")]


# -- (a) shared page chrome ------------------------------------------------------------------

PATHS = ("/", "/a", "/b", "/c", "/help")


def chrome_pages() -> dict[str, Route]:
    header = ("<header><a href='/'>Home</a> <a href='/help'>Help</a> "
              "<button type='button' onclick=\"b('notifications')\">Notifications</button></header>"
              "<nav><a href='/a'>Page A</a> <a href='/b'>Page B</a> <a href='/c'>Page C</a></nav>")
    return {p: page(f"{header}<main><h1>Screen {p}</h1>"
                    f"<button type='button' onclick=\"b('own{p}')\">Own {p}</button></main>")
            for p in PATHS}


def test_a_header_button_is_really_pressed_once_across_five_screens(
        tmp_path: Path, site: Any) -> None:
    """(a)(2): the same header and sidebar on five pages. The server saw ONE Notifications press,
    each page's own button was still pressed (the neighbour that must not be skipped), every
    screen is found exactly once, and the skipped appearances are recorded."""
    s = site(chrome_pages())
    crawl, store = run(tmp_path, s, "depth-chrome")
    assert beacons(s).count("notifications") == 1
    assert sorted(b for b in beacons(s) if b.startswith("own")) == sorted(f"own{p}" for p in PATHS)
    nodes = store.list_nodes(crawl.id)
    assert sorted(n.url_template for n in nodes) == sorted(PATHS)
    assert crawl.shared_skipped > 0 == len([h for h in crawl.coverage.holes
                                            if h.reason.startswith("bound:")])
    assert crawl.shared_skipped == len(crawl.coverage.shared_skips)


def test_a_body_button_with_the_header_buttons_name_is_pressed_on_every_page(
        tmp_path: Path, site: Any) -> None:
    """(a)(4)(i): not chrome, so never shared: a "Notifications" button inside <main>."""
    pages = {p: page(f"<main><h1>Screen {p}</h1><a href='/a'>Page A</a>"
                     f"<button type='button' onclick=\"b('note{p}')\">Notifications"
                     "</button></main>")
             for p in ("/", "/a")}
    s = site(pages)
    run(tmp_path, s, "depth-body")
    assert sorted(beacons(s)) == ["note/", "note/a"]


# -- (b) the submit right after typing -------------------------------------------------------

FORM = ("<main><h1>Profile</h1><form method='post' action='/save'>"
        "<label>Full name <input type='text' name='fullname'></label>"
        "<label>City <input type='text' name='city'></label>"
        "<label>Grade <select name='grade'><option value='1'>One</option>"
        "<option value='2'>Two</option><option value='3'>Three</option></select></label>"
        "<button type='submit'>Save changes</button></form>"
        "<button type='button' onclick=\"b('t1')\">Tab one</button>"
        "<button type='button' onclick=\"b('t2')\">Tab two</button>"
        "<button type='button' onclick=\"b('t3')\">Tab three</button>"
        "<a href='/find'>Find</a></main>")
FIND = ("<main><h1>Find</h1><form method='post' action='/find'>"
        "<input type='text' name='q'><button type='submit'>Find now</button></form></main>")


def form_pages() -> dict[str, Route]:
    return {"/": page(FORM), "/find": page(FIND), "POST /save": page("<p>Saved</p>"),
            "POST /find": page("<p>Found</p>")}


def test_the_server_receives_the_form_once_with_every_typed_value(
        tmp_path: Path, site: Any) -> None:
    """(b)(2): two text fields, a select, a submit not on the destructive list and three other
    buttons. The fixture server received the form exactly once, carrying each typed value (the
    post-guard value of `typed_values.jsonl`); the submit edge follows the form's fill / select
    edges and precedes every other click edge from that screen."""
    s = site(form_pages())
    crawl, store = run(tmp_path, s, "depth-form", TYPING)
    (sent,) = s.hits("/save", "POST")
    typed = {v.value for v in store.list_typed_values(crawl.id)}
    assert sent["fullname"] and sent["city"] and sent["grade"] in {"1", "2", "3"}
    assert {sent["fullname"], sent["city"], sent["grade"]} <= typed
    seed = next(n for n in store.list_nodes(crawl.id) if n.url_template == "/")
    edges = [e for e in store.list_edges(crawl.id) if e.from_node == seed.id]
    sub = next(i for i, e in enumerate(edges) if e.is_submit)
    typing = [i for i, e in enumerate(edges) if e.action in (Action.FILL, Action.SELECT)]
    assert typing and max(typing) < sub
    assert not [e for e in edges[:sub] if e.action is Action.CLICK]


def test_an_unlabelled_field_is_not_lost_between_typing_and_the_submit(
        tmp_path: Path, site: Any) -> None:
    """(b)(2): a text input with no label: typing changes what the page looks like, but the
    request still carries the value (typing may not reload the page between a field and the
    submit), and the form has one record, submitted."""
    s = site(form_pages())
    crawl, store = run(tmp_path, s, "depth-find", TYPING)
    sent = s.hits("/find", "POST")[0]  # a result screen is re-entered by replay (CR2): maybe twice
    assert sent["q"]
    records = {f.node_id: f for f in store.list_forms(crawl.id)}
    find = next(n for n in store.list_nodes(crawl.id) if n.url_template == "/find")
    assert records[find.id].submitted and records[find.id].reason is None
    assert crawl.forms_filled == crawl.forms_submitted + crawl.forms_not_submitted == len(records)


# -- (c) an overlay met on return ------------------------------------------------------------

VEIL = ("<div id='veil' role='dialog' aria-modal='true' style='position:fixed;left:0;top:0;"
        "width:100%;height:100%;background:#fff;z-index:9'><p>Welcome tour</p>"
        "<button type='button' onclick=\"b('next')\">Next</button>"
        "<button type='button' onclick=\"b('skip');g('/tour/skip');"
        "document.getElementById('veil').remove()\">Skip</button></div>")


# X28(c)(1): "a full-page veil that covers the screen's own controls" is an overlay with no role
# and no aria-modal: the same tour, only without the markup a dialog carries.
ROLELESS_VEIL = VEIL.replace(" role='dialog' aria-modal='true'", "")


def tour_page_html(s: DepthSite, _form: dict[str, str], veil: str = VEIL) -> str:
    """The server renders the overlay while a tour is open: a return (back, reload) lands on the
    page WITH the overlay, which is the state X28(c) closes."""
    shown = veil if s.state.get("tour") == "open" else ""
    opener = ("<script>function openTour(){g('/tour/open');"
              f"document.body.insertAdjacentHTML('beforeend',{json.dumps(veil)});}}</script>")
    return page(f"{opener}<main><h1>Home</h1>"
                "<button type='button' onclick='openTour()'>Take a tour</button>"
                "<button type='button' onclick=\"b('B')\">Report B</button>"
                f"<button type='button' onclick=\"b('C')\">Help C</button></main>{shown}")


def tour_site(site: Any, veil: str = VEIL) -> DepthSite:
    def open_tour(s: DepthSite, _f: dict[str, str]) -> str:
        s.state["tour"] = "open"
        return ""

    def skip_tour(s: DepthSite, _f: dict[str, str]) -> str:
        s.state["tour"] = "done"
        return ""

    return site({"/": lambda s, f: tour_page_html(s, f, veil), "/tour/open": open_tour,
                 "/tour/skip": skip_tour})


@pytest.mark.parametrize("veil", [VEIL, ROLELESS_VEIL], ids=["dialog", "roleless-veil"])
def test_an_overlay_met_on_return_is_closed_once_and_the_rest_is_tried(
        tmp_path: Path, site: Any, veil: str) -> None:
    """(c)(5): control A opens a tour overlay (Next, Skip) that the server shows again on a
    return. The server's first beacon is the close (a Skip), then B and C were pressed (the tour's
    own screen is explored later, so Skip arrives again from it); the screen ends `explored`; no
    "lost this screen" NAVIGATION issue; the close is an edge whose reason says
    `overlay closed on return`, counted in `overlays_closed`."""
    s = tour_site(site, veil)
    crawl, store = run(tmp_path, s, "depth-tour")
    assert beacons(s)[0] == "skip" and {"B", "C"} <= set(beacons(s))  # the close, then B and C
    closed = [e for e in store.list_edges(crawl.id) if (e.reason or "").startswith(OVERLAY_CLOSED)]
    assert len(closed) == crawl.overlays_closed == 1
    home = next(n for n in store.list_nodes(crawl.id) if n.depth == 0)
    assert home.status is NodeStatus.EXPLORED and closed[0].from_node == home.id
    assert not [i for i in store.list_crawl_issues(crawl.id) if i.kind is IssueKind.NAVIGATION]
    assert not [n for n in store.list_nodes(crawl.id) if n.status is NodeStatus.ABORTED_ERROR]


# -- (e) safety, against the real DOM --------------------------------------------------------


def danger_pages(s: DepthSite) -> dict[str, Route]:
    gateway = s.url.replace("127.0.0.1", "localhost")  # another host: off the allowed domains
    home = ("<main><h1>Checkout</h1><form method='post' action='/pay'>"
            "<input type='text' name='note' placeholder='Note'>"
            "<button type='submit'>Pay now</button></form>"
            f"<form method='post' action='{gateway}/gateway'>"
            "<input type='text' name='ref' placeholder='Reference'>"
            "<button type='submit'>Continue</button></form></main>")
    return {"/": page(home), "POST /pay": page("<p>Paid</p>"),
            "POST /gateway": page("<h1>Gateway</h1>")}


def test_a_destructive_submit_and_a_gateway_submit_are_not_followed(
        tmp_path: Path, site: Any) -> None:
    """(e)(2)(3): "Pay now" is on the destructive list: the server never receives it and the form
    is recorded `deferred_destructive`. "Continue" (not on the list) is pressed at once but its form
    posts to another host: OFF_DOMAIN_REFUSED, no node on that host, a NAVIGATION issue."""
    s = site({})
    s.routes.update(danger_pages(s))
    crawl, store = run(tmp_path, s, "depth-danger", TYPING)
    assert s.hits("/pay", "POST") == []
    reasons = {f.reason for f in store.list_forms(crawl.id)}
    assert "deferred_destructive" in reasons
    gate = [e for e in store.list_edges(crawl.id) if e.is_submit or e.outcome is
            EdgeOutcome.OFF_DOMAIN_REFUSED]
    assert any(e.outcome is EdgeOutcome.OFF_DOMAIN_REFUSED for e in gate)
    assert not [n for n in store.list_nodes(crawl.id) if "localhost" in n.url_example]
    assert [i for i in store.list_crawl_issues(crawl.id) if i.kind is IssueKind.NAVIGATION]
