"""X28(b) (D-141) review fixes: what a form's submit does when the page is not as the typing left it.

Stubbed session (`depth_fake.DepthPage`); the page's own record of what a form carried
(`page.requests`) is the ground truth. Each test is falsifiable both ways.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from depth_fake import DepthPage, crawl_page, typing_policy
from test_explore_form_submit import BASE, _edges, _fields, _forms, _send, _submit, one_form

from autotester.schema.enums import IssueKind

Q_URL = "https://app.test/q"
ELSEWHERE = {Q_URL: lambda p: [{"name": "Only here", "selector": "#o"}]}


def _two_forms(page: DepthPage) -> list[dict[str, Any]]:
    return [*_fields(0, "x"), _submit(0, "x", "Save changes"),
            *_fields(1, "y"), _submit(1, "y", "Save too")]


def _leave_for_good(p: DepthPage) -> None:
    """The page goes to /q and the crawl's way back lands there too: the screen is lost."""
    p.visit(Q_URL)
    p.back_to, p.redirects[BASE] = Q_URL, Q_URL


def test_a_screen_lost_after_a_submit_stops_the_typing(tmp_path: Path) -> None:
    """(b)(6) lost_screen + X4's "stop, never type into a page that is not the screen": form 0's
    submit navigates away and the crawl cannot return, so form 1 is not typed (typing into the
    wrong page would file `fills` and `forms.jsonl` rows against a screen that is not there)."""
    def leave(p: DepthPage) -> None:
        _send("x")(p)
        _leave_for_good(p)

    page = DepthPage({BASE: _two_forms, **ELSEWHERE}, {"#sx": leave, "#sy": _send("y")})
    crawl, store, page = crawl_page(tmp_path, page, policy=typing_policy())
    assert [s for s, _v in page.fills if s.endswith("y")] == []
    assert [r for r, _ in page.requests] == ["formx"]
    (form,) = _forms(store)
    assert form.submitted and form.reason is None
    issues = [i for i in store.list_crawl_issues(crawl.id) if i.kind is IssueKind.NAVIGATION]
    assert any("after its submit" in i.detail for i in issues)


def _cancel_first(name: str) -> DepthPage:
    def seed(page: DepthPage) -> list[dict[str, Any]]:
        return [*_fields(0, "x"), _submit(0, "c", name), _submit(0, "x", "Save changes")]

    return DepthPage({BASE: seed}, {"#sx": _send("x")})


@pytest.mark.parametrize("name", ["Cancel", "Close", "Reset", "Go back", "Discard changes"])
def test_a_cancel_like_button_before_the_save_is_not_the_submit(tmp_path: Path, name: str) -> None:
    """(b)(1) "the submit button of the HTML form": a form's Cancel/Reset is a button with no type
    too, but pressing it right after the typing throws the typed values away; the Save is the
    submit, whatever the page order."""
    _crawl, store, page = crawl_page(tmp_path, _cancel_first(name), policy=typing_policy())
    assert page.clicks[0] == "#sx" and len(page.requests) == 1
    (form,) = _forms(store)
    assert form.submitted and form.reason is None
    (edge,) = [e for e in _edges(store) if e.id == form.submit_edge]
    assert edge.target == "#sx"


def test_a_form_with_only_a_cancel_like_button_has_no_submit_control(tmp_path: Path) -> None:
    """(b)(1)/(6), the conservative reading (a contract question): a Cancel is not pressed as the
    form's submit, so the form is recorded `no_submit_control` and the click loop keeps the button."""
    def seed(page: DepthPage) -> list[dict[str, Any]]:
        return [*_fields(0, "x"), _submit(0, "c", "Cancel")]

    _crawl, store, page = crawl_page(tmp_path, DepthPage({BASE: seed}), policy=typing_policy())
    (form,) = _forms(store)
    assert not form.submitted and form.reason == "no_submit_control"
    assert "#sc" in page.clicks  # still pressed, by the click loop, as any control
    assert not [e for e in _edges(store) if e.id == form.submit_edge]


def test_a_value_lost_to_a_mid_form_navigation_means_no_submit(tmp_path: Path) -> None:
    """(b)(2) "with the typed values still in them": the second field's `onchange` goes to another
    page of the app; the crawl gets back (fields now empty) and types the third. Sending that would
    carry one value of three, so the form is not submitted: reason `lost_screen` (the closest of
    the closed set, a contract question). (The click loop still presses the Save later as any
    control, as today; what is pinned is that the typing pass does not, with the values gone.)"""
    page = one_form()
    page.screens[Q_URL] = ELSEWHERE[Q_URL]
    page.fill_effects["#bx"] = lambda p: p.visit(Q_URL)
    _crawl, store, page = crawl_page(tmp_path, page, policy=typing_policy())
    assert page.clicks[0] != "#sx"  # not pressed right after the typing
    (form, *_rest) = _forms(store)
    assert form.reason == "lost_screen" and not form.submitted and form.submit_edge is None


def test_an_off_domain_submit_is_marked_as_a_submit_like_its_record_says(tmp_path: Path) -> None:
    """(b)(4) + (b)(3): the press went off-domain (`OFF_DOMAIN_REFUSED`); its record says
    `submitted`, so the edge it names carries the mark and the counts agree."""
    page = one_form()
    page.effects["#sx"] = lambda p: p.visit("https://evil.test/")
    crawl, store, _page = crawl_page(tmp_path, page, policy=typing_policy())
    marked = [e for e in _edges(store) if e.is_submit]
    (form,) = _forms(store)
    assert form.submitted and [e.id for e in marked] == [form.submit_edge]
    assert len(marked) == crawl.forms_submitted == 1
