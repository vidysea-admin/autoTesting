"""X28 (D-141) review fixes against a REAL headless Chromium, on the recording fixture server
(`depth_site.DepthSite`, 127.0.0.1 only). Same pattern and helpers as `test_explore_depth_live.py`.

What only a real DOM can show: a form's identity when another form is inserted above it, a Cancel
button that is a real `<button>` with no type, a real reload that clears typed values, an overlay
that changes step on the same page without a reload, and a page-scoped `<aside>`. The SERVER's own
record (`seq`: every POST and every beacon, in the order it arrived) is the ground truth.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from depth_site import DepthSite, Route
from test_explore_depth_live import TYPING, beacons, page, run, site  # noqa: F401 (fixture)

from autotester.schema.crawl import Crawl
from autotester.schema.enums import Action, IssueKind
from autotester.stages.crawl_coverage import OVERLAY_CLOSED
from autotester.store.project_store import ProjectStore


def seq(s: DepthSite) -> list[str]:
    """Every POST and every beacon the server received, in arrival order."""
    return [f"POST {p}" if m == "POST" else f"beacon:{f['c']}"
            for m, p, f, _h in s.log if m == "POST" or p == "/beacon"]


def node_of(store: ProjectStore, crawl: Crawl, template: str) -> Any:
    return next(n for n in store.list_nodes(crawl.id) if n.url_template == template)


def form_of(store: ProjectStore, crawl: Crawl, template: str) -> Any:
    node = node_of(store, crawl, template)
    return next(f for f in store.list_forms(crawl.id) if f.node_id == node.id)


# -- fix 1: a submit after which the screen cannot be returned to --------------------------------

TWO_FORMS = ("<main><h1>Two forms</h1><form method='post' action='/save'>"
             "<input id='first-name' type='text' name='fullname' placeholder='Full name'>"
             "<button type='submit'>Save changes</button></form>"
             "<form method='post' action='/second'>"
             "<input id='second-q' type='text' name='q2' placeholder='Query'>"
             "<button type='submit'>Search</button></form></main>")


def test_a_screen_the_submit_took_away_stops_the_typing(
        tmp_path: Path, site: Any) -> None:  # noqa: F811
    """(b)(6) lost_screen: once the first form is saved the server shows another page at "/"
    for good, so the crawl cannot return. The second form is NOT typed into (no fill edge on its
    field, nothing sent to /second), the first form is recorded submitted, and the loss is filed."""
    def home(s: DepthSite, _f: dict[str, str]) -> str:
        if s.state.get("saved"):
            return page("<main><h1>Moved on</h1><button type='button'>Done</button></main>")
        return page(TWO_FORMS)

    def saved(s: DepthSite, _f: dict[str, str]) -> str:
        s.state["saved"] = True
        return page("<p>Saved</p>")

    s = site({"/": home, "POST /save": saved, "POST /second": page("<p>Found</p>")})
    crawl, store = run(tmp_path, s, "depth-lost", TYPING)
    assert seq(s).count("POST /save") == 1 and "POST /second" not in seq(s)
    typing = (Action.FILL, Action.SELECT)
    assert [e for e in store.list_edges(crawl.id) if e.target == "#second-q"
            and e.action in typing] == []
    assert form_of(store, crawl, "/").submitted
    assert [i for i in store.list_crawl_issues(crawl.id) if i.kind is IssueKind.NAVIGATION
            and "after its submit" in i.detail]


# -- fix 2: a form's identity does not shift when the DOM changes --------------------------------

SHIFT = ("<main><h1>Profile</h1><form method='post' action='/save'>"
         "<label>Full name <input type='text' name='fullname' oninput='cookie()'></label>"
         "<label>City <input type='text' name='city'></label>"
         "<button type='submit'>Save changes</button></form>"
         "<button type='button' onclick=\"b('other')\">Other</button></main>"
         "<script>function cookie(){if(window.shown)return;window.shown=1;"
         "var f=document.createElement('form');f.method='post';f.action='/cookie';"
         "f.innerHTML=\"<button type='submit'>Accept cookies</button>\";"
         "document.body.insertBefore(f,document.body.firstChild);}</script>")


def test_a_form_inserted_above_does_not_change_which_submit_is_pressed(
        tmp_path: Path, site: Any) -> None:  # noqa: F811
    """(b)(1) "the submit button of the HTML form that holds the fields the crawl typed": a cookie
    form is inserted at the TOP of the page when the first field is typed, so the profile form is
    no longer `document.forms[0]`. The first thing the server receives is the profile form."""
    s = site({"/": page(SHIFT), "POST /save": page("<p>Saved</p>"),
              "POST /cookie": page("<p>Cookies</p>")})
    crawl, store = run(tmp_path, s, "depth-shift", TYPING)
    posts = [x for x in seq(s) if x.startswith("POST")]
    assert posts[0] == "POST /save" and posts.count("POST /save") == 1
    (sent,) = s.hits("/save", "POST")
    assert sent["fullname"] and sent["city"]
    assert form_of(store, crawl, "/").submitted


# -- fix 3: a Cancel-like button is not the form's submit ----------------------------------------

CANCEL = ("<main><h1>Edit</h1><form method='post' action='/save'>"
          "<label>Full name <input type='text' name='fullname'></label>"
          "<button onclick=\"b('cancel');return false\">Cancel</button>"
          "<button type='submit'>Save changes</button></form>"
          "<a href='/only'>Only cancel</a></main>")
ONLY = ("<main><h1>Only</h1><form method='post' action='/only'>"
        "<label>Note <input type='text' name='note'></label>"
        "<button onclick=\"b('cancel2');return false\">Cancel</button></form></main>")


def test_the_save_is_pressed_not_the_cancel_that_comes_first(
        tmp_path: Path, site: Any) -> None:  # noqa: F811
    """(b)(1): `<button>Cancel</button>` has no type, so it IS a submit button to the HTML spec;
    the crawl presses the Save before it, the server gets the form, and a form with nothing but a
    Cancel is recorded `no_submit_control` and nothing is sent (the conservative reading)."""
    s = site({"/": page(CANCEL), "/only": page(ONLY), "POST /save": page("<p>Saved</p>"),
              "POST /only": page("<p>Only</p>")})
    crawl, store = run(tmp_path, s, "depth-cancel", TYPING)
    order = seq(s)
    assert order.count("POST /save") == 1
    assert order.index("POST /save") < order.index("beacon:cancel")
    assert form_of(store, crawl, "/").submitted
    only = form_of(store, crawl, "/only")
    assert not only.submitted and only.reason == "no_submit_control"
    assert "POST /only" not in order


# -- fix 4: typed values a reload cleared ---------------------------------------------------------

CLEARED = ("<main><h1>Signup</h1><form method='post' action='/save'>"
           "<label>Full name <input type='text' name='fullname'></label>"
           "<label>City <input type='text' name='city' "
           "oninput=\"location.href='/elsewhere'\"></label>"
           "<label>Grade <select name='grade'><option>1</option><option>2</option></select>"
           "</label><button type='submit'>Save changes</button></form></main>")


def test_a_form_whose_values_a_navigation_cleared_is_not_submitted(
        tmp_path: Path, site: Any) -> None:  # noqa: F811
    """(b)(2) "with the typed values still in them": typing in City sends the page to /elsewhere;
    the crawl gets back to a form whose fields are empty. Pressing Save would send a form with
    only the later values, so it is not pressed: `lost_screen`, the closest of the closed set."""
    s = site({"/": page(CLEARED), "/elsewhere": page("<main><h1>Elsewhere</h1></main>"),
              "POST /save": page("<p>Saved</p>")})
    crawl, store = run(tmp_path, s, "depth-cleared", TYPING)
    form = form_of(store, crawl, "/")
    assert not form.submitted and form.reason == "lost_screen" and form.submit_edge is None
    assert any(n.url_template == "/elsewhere" for n in store.list_nodes(crawl.id))


# -- fix 6: the overlay close, on the node that IS an overlay state ------------------------------

STEP_ONE = ("<div id='veil' role='dialog' aria-modal='true' style='position:fixed;left:0;top:0;"
            "width:100%;height:100%;background:#fff;z-index:9'><p>Step one</p>"
            "<button type='button' onclick=\"b('next');stepTwo()\">Next</button>"
            "<button type='button' onclick=\"b('skip');closeTour()\">Skip</button></div>")
STEPS_JS = ("function closeTour(){var v=document.getElementById('veil');if(v)v.remove();}"
            "function stepTwo(){var v=document.getElementById('veil');v.innerHTML='';"
            "var p=document.createElement('p');p.textContent='Step two';v.appendChild(p);"
            "var s=document.createElement('button');s.type='button';s.textContent='Skip';"
            "s.onclick=function(){b('skip2');closeTour();};v.appendChild(s);}"
            f"function openTour(){{document.body.insertAdjacentHTML('beforeend',"
            f"{json.dumps(STEP_ONE)});}}")


def test_the_tour_step_returned_to_is_not_closed_over(
        tmp_path: Path, site: Any) -> None:  # noqa: F811
    """(c)(4) last sentence: "Next" moves the open tour to step two ON THE SAME PAGE (no reload).
    Returning to the step-one screen finds the same page with another overlay; closing it would end
    the very state the return is after. Every close the crawl made is from the page that has no
    overlay of its own (the one "Take a tour" was pressed on)."""
    body = (f"<script>{STEPS_JS}</script><main><h1>Home</h1>"
            "<button type='button' onclick='openTour()'>Take a tour</button>"
            "<button type='button' onclick=\"b('B')\">Report B</button></main>")
    s = site({"/": page(body)})
    crawl, store = run(tmp_path, s, "depth-steps")
    home = next(n for n in store.list_nodes(crawl.id) if n.depth == 0)
    closes = [e for e in store.list_edges(crawl.id) if (e.reason or "").startswith(OVERLAY_CLOSED)]
    assert closes and {e.from_node for e in closes} == {home.id}
    assert "next" in beacons(s) and "B" in beacons(s)


# -- X28(a)(1)/(4): <header>, <nav>, <aside> are chrome, the stated limit -------------------------


def test_a_page_scoped_aside_button_is_shared_by_name_as_the_contract_says(
        tmp_path: Path, site: Any) -> None:  # noqa: F811
    """(a)(1) "an element ... inside a `<header>`, `<nav>` or `<aside>`" is chrome, and (a)(4)
    "Known limit, stated not hidden: a chrome button with an unchanged name whose effect depends on
    the screen is pressed once only". Two pages each have an `<aside>` button "Mark complete" that
    acts on THAT page: it is pressed once, the other appearance is a `shared_skips` row, and it is
    not a hole."""
    def screen(path: str, other: str) -> str:
        return page(f"<aside><button type='button' onclick=\"b('mark{path}')\">Mark complete"
                    f"</button></aside><main><h1>Screen {path}</h1><a href='{other}'>Go on</a>"
                    "</main>")

    routes: dict[str, Route] = {"/": screen("/", "/p2"), "/p2": screen("/p2", "/")}
    s = site(routes)
    crawl, _store = run(tmp_path, s, "depth-aside")
    assert len([b for b in beacons(s) if b.startswith("mark")]) == 1
    skipped = [k for k in crawl.coverage.shared_skips if k.name == "Mark complete"]
    assert len(skipped) == 1 and crawl.shared_skipped >= 1
    assert not [h for h in crawl.coverage.holes if h.name == "Mark complete"]
