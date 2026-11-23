"""X28(b) (D-141) review fixes: a form's submit when the page is not as the typing left it.

Stubbed session (`depth_fake.DepthPage`); the page's own record of what a form carried
(`page.requests`) is the ground truth. Each test is falsifiable both ways.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from depth_fake import DepthPage, crawl_page, typing_policy
from test_explore_form_submit import BASE, _edges, _fields, _forms, _send, _submit, one_form
from test_explore_overlay_return import _close_edges, tour_page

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
    form's submit, so the form is recorded `no_submit_control`; the click loop keeps the button."""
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


def test_an_untyped_refused_field_does_not_poison_the_next_form(tmp_path: Path) -> None:
    """(b)(3)/(6): form 0's only field ends OFF_DOMAIN_REFUSED (typed 0, so it has no record);
    form 1 then types fine. `off_domain` belongs to form 0: form 1 is submitted right after its
    typing, with its values in it, and its record says so (not `off_domain`)."""
    def seed(page: DepthPage) -> list[dict[str, Any]]:
        return [*_fields(0, "x")[:1], _submit(0, "x", "Save changes"),
                *_fields(1, "y"), _submit(1, "y", "Save too")]

    page = DepthPage({BASE: seed}, {"#sx": _send("x"), "#sy": _send("y")})
    page.fill_effects["#ax"] = lambda p: p.visit("https://evil.test/")
    _crawl, store, page = crawl_page(tmp_path, page, policy=typing_policy())
    (form,) = _forms(store)
    assert form.submitted and form.reason is None
    name, carried = page.requests[0]  # the typing pass pressed it, before any click-loop press
    assert name == "formy" and all(carried.values())


def _leave_then_fail(p: DepthPage) -> None:
    p.visit(Q_URL)
    raise RuntimeError("the field detached while the page moved")


def test_an_errored_typing_that_moved_the_page_means_no_submit(tmp_path: Path) -> None:
    """(b)(2): the second field's typing ERRORS after its `onchange` took the page to /q; the crawl
    gets back (fields empty) and types the third. Only a PERFORMED outcome set `cleared`, so a
    form carrying one value of three was sent. Any outcome after which the return did more than
    match the page loses the values: `lost_screen`, the pass presses nothing."""
    page = one_form()
    page.screens[Q_URL] = ELSEWHERE[Q_URL]
    page.fill_effects["#bx"] = _leave_then_fail
    _crawl, store, page = crawl_page(tmp_path, page, policy=typing_policy())
    assert page.clicks[0] != "#sx"
    (form, *_rest) = _forms(store)
    assert form.reason == "lost_screen" and not form.submitted and form.submit_edge is None


def test_an_errored_typing_that_left_the_page_alone_still_submits(tmp_path: Path) -> None:
    """(b)(2), the guard against over-clearing: the same errored field, but the page did not move,
    so nothing was reloaded and the other typed values are still in the form (no `cleared`)."""
    def fail(p: DepthPage) -> None:
        raise RuntimeError("the field refused the value")

    page = one_form()
    page.fill_effects["#bx"] = fail
    _crawl, store, page = crawl_page(tmp_path, page, policy=typing_policy())
    (form, *_rest) = _forms(store)
    assert form.submitted and form.reason is None and form.fields_typed == 2
    assert page.requests[0][0] == "formx"


def test_a_submit_press_that_errored_is_not_pressed_again(tmp_path: Path) -> None:
    """(b)(6)/(a)(1): the first press of the form's submit ERRORED (`submit_unavailable`); the
    click loop must not press the same control a second time. It is marked pressed whatever the
    outcome."""
    def boom(p: DepthPage) -> None:
        raise RuntimeError("the button detached")

    _crawl, store, page = crawl_page(tmp_path, one_form(on_submit=boom), policy=typing_policy())
    assert page.clicks.count("#sx") == 1
    (form,) = _forms(store)
    assert not form.submitted and form.reason == "submit_unavailable"


def _submit_typed_skip() -> DepthPage:
    """The tour page whose Skip is a `type=submit` button (`is_form_submit`) inside the dialog."""
    page = tour_page()
    seed = page.screens[BASE]
    page.screens[BASE] = lambda p: [{**e, "is_form_submit": True} if e["selector"] == "#skip"
                                    else e for e in seed(p)]
    return page


def test_a_submit_typed_dismiss_button_is_not_marked_a_submit(tmp_path: Path) -> None:
    """(b)(4)/(c): the tour's Skip is a `type=submit` button inside a dialog form. Pressing it to
    close the overlay on a return is the close of X28(c), not a form submit: its edge carries no
    `is_submit` (the typing pass's own submit press is the only thing the mark means). Run under
    a policy that lets a submit control be pressed (TEST_ACCOUNT); see the READ_ONLY sibling."""
    _crawl, store, _page = crawl_page(tmp_path, _submit_typed_skip(), policy=typing_policy())
    (close,) = _close_edges(store)
    assert close.target == "#skip" and close.is_submit is None


def test_a_read_only_policy_refuses_a_submit_typed_dismiss_button(tmp_path: Path) -> None:
    """(e)/(c): under READ_ONLY a `type=submit` control is refused (`FORM_SUBMIT_REFUSED`), so the
    close press is never made and no close edge exists: the refusal the sibling test above needs
    lifted to reach its `is_submit` assertion."""
    _crawl, store, _page = crawl_page(tmp_path, _submit_typed_skip())
    assert _close_edges(store) == []


def test_an_errored_first_field_that_moved_the_page_does_not_block_the_submit(
        tmp_path: Path) -> None:
    """(b)(2)/(6): the FIRST field's typing errors after moving the page; nothing of the form was
    typed yet, so no typed value was lost on the way back. The next fields are typed and the form
    is submitted (a move counts as `cleared` only when an earlier typed value could be dropped)."""
    page = one_form()
    page.screens[Q_URL] = ELSEWHERE[Q_URL]
    page.fill_effects["#ax"] = _leave_then_fail
    _crawl, store, page = crawl_page(tmp_path, page, policy=typing_policy())
    (form, *_rest) = _forms(store)
    assert form.submitted and form.reason is None and form.fields_typed == 2
    assert page.requests[0][0] == "formx" and page.requests[0][1]["#bx"]
