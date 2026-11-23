"""X28(b) (D-141): a typed form's submit is pressed right after its fields, values still in them.

Stubbed session (`depth_fake.DepthPage`); the page's own record of what a form carried
(`page.requests`) is the ground truth, never the crawl's counters alone. Every test is
falsifiable both ways: the press happens where X28(b) says, and does not where it says not.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from depth_fake import DepthPage, crawl_page, typing_policy

from autotester.schema.crawl import CrawlBounds
from autotester.schema.enums import Action, WritePolicy

BASE = "https://app.test/"
OTHERS = (("Show layout", "#layout"), ("Help", "#help"), ("Export view", "#export"))


def _fields(ix: int, tag: str, *, unlabelled: bool = False,
            page: DepthPage | None = None) -> list[dict[str, Any]]:
    """Two text fields and a select, all in form `ix` (ids `#a<tag>`, `#b<tag>`, `#g<tag>`)."""
    def text(sel: str, label: str) -> dict[str, Any]:
        own = unlabelled and page is not None
        return {"role": "textbox", "name": page.values.get(sel, "") if own else label,
                "selector": sel, "tag": "input", "type": "text", "form_ix": ix,
                "field_label": "" if own else label, "name_is_value": own}

    return [text(f"#a{tag}", "Display name"), text(f"#b{tag}", "City"),
            {"role": "combobox", "name": "Grade", "selector": f"#g{tag}", "tag": "select",
             "form_ix": ix, "field_label": "Grade"}]


def _submit(ix: int, tag: str, name: str, **extra: Any) -> dict[str, Any]:
    return {"name": name, "selector": f"#s{tag}", "is_form_submit": True, "form_ix": ix, **extra}


def _send(tag: str) -> Any:
    """What a server does with the form: record it, then serve the page again with empty fields."""
    def effect(page: DepthPage) -> None:
        page.submit(f"form{tag}", f"#a{tag}", f"#b{tag}", f"#g{tag}")
        page.values.clear()

    return effect


def one_form(submit: str = "Save changes", *, unlabelled: bool = False,
             on_submit: Any = None) -> DepthPage:
    """The seed screen: one form (2 text fields, a select, a submit) and three other buttons."""
    def seed(page: DepthPage) -> list[dict[str, Any]]:
        others = [{"name": n, "selector": s} for n, s in OTHERS]
        return [*_fields(0, "x", unlabelled=unlabelled, page=page), _submit(0, "x", submit),
                *others]

    return DepthPage({BASE: seed}, {"#sx": on_submit or _send("x")})


def _edges(store: Any) -> list[Any]:
    return store.list_edges(store.list_crawl_ids()[0])


def _forms(store: Any) -> list[Any]:
    return store.list_forms(store.list_crawl_ids()[0])


def _typed(store: Any, crawl_id: str) -> dict[str, str]:
    path = store.paths.crawl_dir(crawl_id) / "typed_values.jsonl"
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
    return {r["selector"]: r["value"] for r in rows}


@pytest.mark.parametrize("unlabelled", [False, True])
def test_submit_is_pressed_once_right_after_typing_with_the_values_in_it(
        tmp_path: Path, unlabelled: bool) -> None:
    """(b)(2): the server gets the form once, carrying each typed value; the submit edge follows the
    form's fill/select edges and precedes every other click from the screen. With a field whose
    name is its own value (the signature changes as it is typed) nothing reloads in between."""
    crawl, store, page = crawl_page(tmp_path, one_form(unlabelled=unlabelled),
                                    policy=typing_policy())
    assert len(page.requests) == 1
    name, carried = page.requests[0]
    assert name == "formx" and set(carried) == {"#ax", "#bx", "#gx"}
    assert all(carried.values())
    assert carried == {k: v for k, v in _typed(store, crawl.id).items() if k in carried}
    edges = [e for e in _edges(store) if e.from_node == _seed(store, crawl).id]
    kinds = [(e.action, e.target) for e in edges]
    submit_at = kinds.index((Action.CLICK, "#sx"))
    assert [a for a, _ in kinds[:submit_at]] == [Action.FILL, Action.FILL, Action.SELECT]
    others = [i for i, (a, t) in enumerate(kinds) if a is Action.CLICK and t != "#sx"]
    assert all(i > submit_at for i in others)


def _seed(store: Any, crawl: Any) -> Any:
    return next(n for n in store.list_nodes(crawl.id) if n.depth == 0)


def test_the_submit_edge_carries_the_mark_and_no_other_edge_does(tmp_path: Path) -> None:
    """(b)(4): `is_submit` is a field on the submit's edge only; the form's record names that edge."""
    crawl, store, _page = crawl_page(tmp_path, one_form(), policy=typing_policy())
    marked = [e for e in _edges(store) if e.is_submit]
    assert [e.target for e in marked] == ["#sx"]
    (form,) = _forms(store)
    assert form.submitted and form.submit_edge == marked[0].id and form.reason is None
    assert form.fields_typed == 3
    assert (crawl.forms_filled, crawl.forms_submitted, crawl.forms_not_submitted) == (1, 1, 0)


def test_the_submit_is_not_pressed_a_second_time_by_the_click_loop(tmp_path: Path) -> None:
    """(b)(3): one press, one action: the page was served the form once and the click loop skipped it."""
    _crawl, store, page = crawl_page(tmp_path, one_form(), policy=typing_policy())
    assert page.clicks.count("#sx") == 1
    assert len([e for e in _edges(store) if e.target == "#sx"]) == 1


@pytest.mark.parametrize("name", ["Submit", "Send", "Pay now", "Delete"])
def test_a_submit_the_destructive_list_names_is_held_back(tmp_path: Path, name: str) -> None:
    """(b)(5): not pressed at once; recorded `deferred_destructive`; under TEST_ACCOUNT never pressed
    (refused, as today); under ALLOW_WRITES pressed after every non-destructive control."""
    _crawl, store, page = crawl_page(tmp_path / "t", one_form(name), policy=typing_policy())
    (form,) = _forms(store)
    assert not form.submitted and form.reason == "deferred_destructive"
    assert page.requests == []
    _crawl, store, page = crawl_page(tmp_path / "w", one_form(name),
                                     policy=typing_policy(WritePolicy.ALLOW_WRITES))
    (form,) = _forms(store)
    assert form.reason == "deferred_destructive" and len(page.requests) == 1
    last = page.clicks.index("#sx")
    assert all(page.clicks.index(s) < last for _n, s in OTHERS)
    assert [e.target for e in _edges(store) if e.is_submit] == ["#sx"]  # the mark, by any path


@pytest.mark.parametrize("name", ["Save changes", "Search", "Apply", "Update", "Find Best Matches"])
def test_a_submit_not_on_the_list_is_pressed_at_once(tmp_path: Path, name: str) -> None:
    """(b)(5) other direction: first click on the screen, before every other control."""
    _crawl, _store, page = crawl_page(tmp_path, one_form(name), policy=typing_policy())
    assert page.clicks[0] == "#sx" and len(page.requests) == 1


def _many_forms() -> DepthPage:
    """Five forms on one screen, one per reason the crawl can give for a form it did not submit."""
    def seed(page: DepthPage) -> list[dict[str, Any]]:
        out = [*_fields(0, "0"), _submit(0, "0", "Save changes")]            # submitted
        out += _fields(1, "1")                                               # no submit control
        out += [*_fields(2, "2"), _submit(2, "2", "Submit")]                 # deferred_destructive
        out += [*_fields(3, "3"), _submit(3, "3", "Log out")]                # refused
        out += [*_fields(4, "4"), _submit(4, "4", "Save", enabled=False)]    # unavailable
        return out

    return DepthPage({BASE: seed}, {"#s0": _send("0")})


def test_every_filled_form_has_one_record_with_one_reason_and_the_books_balance(
        tmp_path: Path) -> None:
    """(b)(6) and (e)(1): five forms, five reasons; counters equal what `forms.jsonl` holds."""
    crawl, store, page = crawl_page(tmp_path, _many_forms(), policy=typing_policy())
    reasons = [f.reason for f in _forms(store)]
    assert reasons == [None, "no_submit_control", "deferred_destructive",
                       "refused:never-click pattern (logout/sign-out)", "submit_unavailable"]
    assert [r for r, _ in page.requests] == ["form0"]
    assert crawl.forms_filled == 5 == crawl.forms_submitted + crawl.forms_not_submitted
    assert (crawl.forms_submitted, crawl.forms_not_submitted) == (1, 4)
    assert all(f.fields_typed == 3 for f in _forms(store))


def test_fields_in_no_form_have_no_submit_control(tmp_path: Path) -> None:
    """(b)(1)/(6): a typed field outside every form: recorded `no_submit_control`; a button outside
    every form stays in the click loop (pressed as any control, not `is_submit` right after typing)."""
    def seed(page: DepthPage) -> list[dict[str, Any]]:
        return [*_fields(-1, "n"), {"name": "Go", "selector": "#go", "is_form_submit": True}]

    _crawl, store, page = crawl_page(tmp_path, DepthPage({BASE: seed}), policy=typing_policy())
    assert [f.reason for f in _forms(store)] == ["no_submit_control"]
    assert "#go" in page.clicks and page.fills  # typed, then the control is just a click


def test_a_bound_that_latched_stops_the_submit_and_says_so(tmp_path: Path) -> None:
    """(b)(3): max_actions 3 = the three typed fields; the submit press is stopped before it."""
    _crawl, store, page = crawl_page(tmp_path, one_form(), policy=typing_policy(),
                                     bounds=CrawlBounds(max_actions=3))
    (form,) = _forms(store)
    assert not form.submitted and form.reason == "bound:max_actions"
    assert page.requests == []


def test_the_submit_is_one_action_of_the_screens_own_limit(tmp_path: Path) -> None:
    """(b)(3): limit 3 and three typed fields: the limit is used up, the submit says
    `bound:per_node_action_cap`; limit 4: the submit is the fourth and the form is sent."""
    _c, store, page = crawl_page(tmp_path / "3", one_form(), policy=typing_policy(),
                                 bounds=CrawlBounds(per_node_action_cap=3))
    assert [f.reason for f in _forms(store)] == ["bound:per_node_action_cap"]
    assert page.requests == []
    _c, store, page = crawl_page(tmp_path / "4", one_form(), policy=typing_policy(),
                                 bounds=CrawlBounds(per_node_action_cap=4))
    assert [f.reason for f in _forms(store)] == [None] and len(page.requests) == 1
    assert not set(page.clicks) & {s for _n, s in OTHERS}  # the limit is spent: nothing else


def test_a_submit_that_navigates_enqueues_the_new_screen(tmp_path: Path) -> None:
    """(b)(3): like any press, a submit that lands on a new screen discovers it."""
    done = "https://app.test/done"

    def go(page: DepthPage) -> None:
        _send("x")(page)
        page.visit(done)

    page = one_form(on_submit=go)
    page.screens[done] = lambda p: [{"name": "Back home", "selector": "#home"}]
    crawl, store, page = crawl_page(tmp_path, page, policy=typing_policy())
    assert any(n.url_template == "/done" for n in store.list_nodes(crawl.id))
    (submit,) = [e for e in _edges(store) if e.is_submit]
    assert submit.to_node is not None


def test_a_typed_action_that_ends_off_domain_means_the_form_is_not_submitted(
        tmp_path: Path) -> None:
    """(b)(6) off_domain and (e)(4): the second field's `onchange` sends the browser off-domain."""
    def seed(page: DepthPage) -> list[dict[str, Any]]:
        return [*_fields(0, "x"), _submit(0, "x", "Save changes")]

    page = DepthPage({BASE: seed}, {"#sx": _send("x")})
    page.fill_effects["#bx"] = lambda p: p.visit("https://evil.test/")
    crawl, store, page = crawl_page(tmp_path, page, policy=typing_policy())
    (form,) = _forms(store)
    assert form.reason == "off_domain" and not form.submitted and form.submit_edge is None
    assert not any("evil.test" in n.url_example for n in store.list_nodes(crawl.id))


def test_a_form_whose_screen_was_lost_is_recorded_lost_screen(tmp_path: Path) -> None:
    """(b)(6) lost_screen: a typed field navigates away and the crawl cannot get back."""
    q_url = "https://app.test/q"

    def seed(page: DepthPage) -> list[dict[str, Any]]:
        return [*_fields(0, "x"), _submit(0, "x", "Save changes")]

    page = DepthPage({BASE: seed, q_url: lambda p: [{"name": "Only here", "selector": "#o"}]},
                     {"#sx": _send("x")})

    def jump(p: DepthPage) -> None:
        p.visit(q_url)
        p.back_to, p.redirects[BASE] = q_url, q_url

    page.fill_effects["#bx"] = jump
    _crawl, store, page = crawl_page(tmp_path, page, policy=typing_policy())
    (form, *_rest) = _forms(store)
    assert form.reason == "lost_screen" and not form.submitted


def test_typing_off_changes_nothing(tmp_path: Path) -> None:
    """(b) preamble / (e)(5): no `crawl_typing`: no field typed, no form record, and the submit is
    refused under READ_ONLY exactly as before."""
    crawl, store, page = crawl_page(tmp_path, one_form())
    assert page.fills == [] and page.requests == [] and _forms(store) == []
    assert crawl.forms_filled == 0
    refused = [e for e in _edges(store) if e.target == "#sx"]
    assert [e.outcome.value for e in refused] == ["denied_policy"]
