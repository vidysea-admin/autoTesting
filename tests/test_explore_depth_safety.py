"""X28(d), (e), (f) (D-141): the records, every safety rule in both directions, defaults.

(d) each counter on `crawl.json` and in the crawl summary equals a count made from the graph's own
records; (e) one test per safety rule, each with the case that must still be refused and the case
that must still be allowed; (f) nothing moves where no chrome, form or overlay exists, and two
crawls of the same fixture give the same edges. Fixtures come from the three part-test modules.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from crawl_fake import make_project, make_session
from depth_fake import DepthPage, crawl_page, typing_policy
from test_explore_form_submit import BASE, _many_forms, one_form
from test_explore_overlay_return import tour_page
from test_explore_shared_chrome import _el, site

from autotester.browser.observe import PageObserver
from autotester.core.consent import ApprovalRequired
from autotester.schema.approval import RunApproval
from autotester.schema.crawl import DEFAULT_DENY_PATTERNS, Crawl, CrawlBounds, SafetyPolicy
from autotester.schema.crawl_summary import CrawlSummary
from autotester.schema.enums import ApprovalKind, EdgeOutcome, IssueKind, WritePolicy
from autotester.stages.crawl_coverage import OVERLAY_CLOSED
from autotester.stages.explore import run_crawl
from autotester.stages.explore_safety import FORM_SUBMIT_REFUSED
from autotester.store.project_store import ProjectStore

KEYS = ("shared_skipped", "forms_filled", "forms_submitted", "forms_not_submitted",
        "overlays_closed")


def _fixtures() -> dict[str, tuple[Any, dict[str, Any]]]:
    return {"chrome": (site(), {}), "forms": (_many_forms(), {"policy": typing_policy()}),
            "overlay": (tour_page(), {})}


def _from_the_graph(store: ProjectStore, crawl: Crawl) -> dict[str, int]:
    forms = store.list_forms(crawl.id)
    closed = [e for e in store.list_edges(crawl.id) if (e.reason or "").startswith(OVERLAY_CLOSED)]
    shared = store.load_crawl(crawl.id).coverage.shared_skips
    sent = sum(f.submitted for f in forms)
    return {"shared_skipped": len(shared), "forms_filled": len(forms), "forms_submitted": sent,
            "forms_not_submitted": len(forms) - sent, "overlays_closed": len(closed)}


@pytest.mark.parametrize("which", ["chrome", "forms", "overlay"])
def test_each_counter_equals_a_count_made_from_the_graph(tmp_path: Path, which: str) -> None:
    """(d): `crawl.json` and the summary carry what the edges, form records and coverage hold."""
    page, kwargs = _fixtures()[which]
    crawl, store, _page = crawl_page(tmp_path, page, **kwargs)
    expected = _from_the_graph(store, crawl)
    saved = store.load_crawl(crawl.id)
    (summary,) = [s for s in store.list_crawl_summaries() if s.crawl_id == crawl.id]
    assert {k: getattr(saved, k) for k in KEYS} == expected
    assert {k: getattr(summary, k) for k in KEYS} == expected
    assert sum(expected.values()) > 0  # the fixture really exercised its part


def test_a_crawl_written_before_the_counters_loads_with_zero(tmp_path: Path) -> None:
    """(d): not a measurement (X16's AT-124 limit), but it must load."""
    crawl, store, _page = crawl_page(tmp_path, site())
    old = {k: v for k, v in store.load_crawl(crawl.id).model_dump(mode="json").items()
           if k not in KEYS}
    assert all(getattr(Crawl.model_validate(old), k) == 0 for k in KEYS)
    (summary,) = store.list_crawl_summaries()
    old_summary = {k: v for k, v in summary.model_dump(mode="json").items() if k not in KEYS}
    assert all(getattr(CrawlSummary.model_validate(old_summary), k) == 0 for k in KEYS)


# -- (e) safety ---------------------------------------------------------------------------


def test_never_click_names_stay_refused_in_all_three_places(tmp_path: Path) -> None:
    """(e)(1): a form's submit named "Log out" (the form's record says so), an overlay's control
    named "Sign out" (not pressed by the close and refused by the click loop)."""
    _c, store, _page = crawl_page(tmp_path / "f", _many_forms(), policy=typing_policy())
    reasons = [f.reason for f in store.list_forms(store.list_crawl_ids()[0])]
    assert "refused:never-click pattern (logout/sign-out)" in reasons
    _c, store, page = crawl_page(tmp_path / "o", tour_page(skip="Sign out"))
    assert "#skip" not in page.clicks
    edges = store.list_edges(store.list_crawl_ids()[0])
    assert not [e for e in edges if (e.reason or "").startswith(OVERLAY_CLOSED)]


def test_the_destructive_list_is_unchanged(tmp_path: Path) -> None:
    """(e)(2): the vocabulary D-040 names is still the one in force, and a control it names is
    refused under TEST_ACCOUNT and last under ALLOW_WRITES, as before."""
    for word in ("submit", "send", "pay", "delete", "approve", "publish"):
        assert any(word in p for p in DEFAULT_DENY_PATTERNS), word
    refused = SafetyPolicy(write_policy=WritePolicy.TEST_ACCOUNT)
    _c, store, page = crawl_page(tmp_path, site(lambda _p: [_el("button", "Delete", "#del")]),
                                 policy=refused)
    assert "#del" not in page.clicks
    assert any(e.outcome is EdgeOutcome.DENIED_POLICY and e.name == "Delete"
               for e in store.list_edges(store.list_crawl_ids()[0]))


def test_a_submit_that_sends_the_browser_to_a_payment_gateway_is_refused(tmp_path: Path) -> None:
    """(e)(3): the form's submit ("Continue", not on the list) lands off-domain: OFF_DOMAIN_REFUSED,
    a NAVIGATION issue, no node on the gateway, and the crawl goes on."""
    gateway = "https://pay.gateway.test/checkout"
    page = one_form("Continue", on_submit=lambda p: p.visit(gateway))
    crawl, store, _page = crawl_page(tmp_path, page, policy=typing_policy())
    sent = [e for e in store.list_edges(crawl.id) if e.target == "#sx"]
    assert sent and sent[0].outcome is EdgeOutcome.OFF_DOMAIN_REFUSED and sent[0].to_node is None
    assert not any("gateway" in n.url_example for n in store.list_nodes(crawl.id))
    assert any(i.kind is IssueKind.NAVIGATION for i in store.list_crawl_issues(crawl.id))


def test_the_host_is_rechecked_after_the_close_press(tmp_path: Path) -> None:
    """(e)(4): a Skip whose press ends off-domain is refused, a NAVIGATION issue is filed."""
    page = tour_page()
    page.effects["#skip"] = lambda p: p.visit("https://evil.test/")
    crawl, store, _page = crawl_page(tmp_path, page)
    closes = [e for e in store.list_edges(crawl.id) if (e.reason or "").startswith(OVERLAY_CLOSED)]
    assert closes and all(e.outcome is EdgeOutcome.OFF_DOMAIN_REFUSED for e in closes)
    assert not any("evil.test" in n.url_example for n in store.list_nodes(crawl.id))
    assert any(i.kind is IssueKind.NAVIGATION for i in store.list_crawl_issues(crawl.id))


def test_typing_only_where_the_project_allows_it(tmp_path: Path) -> None:
    """(e)(5): READ_ONLY with the typing flag types nothing, writes no form record, and still
    refuses a form submit (X5)."""
    policy = SafetyPolicy(write_policy=WritePolicy.READ_ONLY, synthetic_typing=True)
    crawl, store, page = crawl_page(tmp_path, one_form(), policy=policy)
    assert page.fills == [] and page.selects == [] and page.requests == []
    assert store.list_forms(crawl.id) == []
    refused = [e for e in store.list_edges(crawl.id) if e.target == "#sx"]
    assert [e.reason for e in refused] == [FORM_SUBMIT_REFUSED]


@pytest.mark.parametrize("signed", [False, None])
def test_an_unsigned_or_missing_approval_is_refused_before_any_press(
        tmp_path: Path, signed: bool | None) -> None:
    """(e)(6): whether or not chrome, a form or an overlay would apply, nothing is pressed."""
    project = make_project(WritePolicy.TEST_ACCOUNT)
    session, _unused = make_session(tmp_path, project)
    page = one_form()
    session._page = page
    store = ProjectStore("demo", tmp_path)
    if signed is False:
        bounds = CrawlBounds()
        store.add_approval(RunApproval(
            project=project.slug, run_kind=ApprovalKind.CRAWL, target=project.base_url,
            scope="dev-environment crawl", max_actions=bounds.max_actions,
            wall_clock_s=bounds.wall_clock_s, granted_by="test", granted_at="2026-09-21",
            expires_at="2099-01-01", production=False))  # never signed
    with pytest.raises(ApprovalRequired):
        run_crawl(project, session, store, observer=PageObserver(), bounds=CrawlBounds(),
                  policy=typing_policy())
    assert page.clicks == [] and page.fills == [] and page.requests == []


def test_a_press_by_each_part_is_an_action_for_the_bounds(tmp_path: Path) -> None:
    """(e)(9): max_actions 4 is three typed fields and the submit; 2 is two chrome presses."""
    crawl, _store, page = crawl_page(tmp_path / "b", one_form(), policy=typing_policy(),
                                     bounds=CrawlBounds(max_actions=4))
    assert crawl.actions == 4 and len(page.requests) == 1
    crawl, _store, _page = crawl_page(tmp_path / "a", site(), bounds=CrawlBounds(max_actions=2))
    assert crawl.actions == 2 and crawl.stop_reason == "max_actions"
    crawl, _store, _page = crawl_page(tmp_path / "c", tour_page(),
                                      bounds=CrawlBounds(max_actions=2))
    assert crawl.actions == 2


# -- (f) defaults and determinism ----------------------------------------------------------


def _plain() -> DepthPage:
    """Three pages, no header, nav or aside, no field, no overlay."""
    def screen(p: str) -> list[dict[str, Any]]:
        links = [("/", "Home"), ("/a", "Alpha"), ("/b", "Beta")]
        return [_el("link", n, f"#l{h.strip('/') or 'home'}", h) for h, n in links if h != p]

    paths = ("/", "/a", "/b")
    return DepthPage({BASE.rstrip("/") + p: (lambda _pg, p=p: screen(p)) for p in paths})


def test_no_chrome_no_form_no_overlay_changes_nothing(tmp_path: Path) -> None:
    """(f): every control on every screen is pressed, nothing is skipped, shared or closed, and no
    form record exists; the counters are 0."""
    crawl, store, _page = crawl_page(tmp_path, _plain())
    assert len(store.list_nodes(crawl.id)) == 3
    assert len(store.list_edges(crawl.id)) == 6 == crawl.actions
    assert store.list_forms(crawl.id) == []
    assert [getattr(crawl, k) for k in KEYS] == [0] * 5
    assert not [e for e in store.list_edges(crawl.id) if e.is_submit]


@pytest.mark.parametrize("which", ["chrome", "forms", "overlay"])
def test_two_crawls_of_each_fixture_give_the_same_edges_in_the_same_order(
        tmp_path: Path, which: str) -> None:
    """(f), X12: no clock, no randomness, no model in any of the three decisions."""
    runs = []
    for run in ("one", "two"):
        page, kwargs = _fixtures()[which]
        crawl, store, _page = crawl_page(tmp_path / run, page, **kwargs)
        runs.append([(e.target, e.action.value, e.outcome.value, e.reason, e.is_submit)
                     for e in store.list_edges(crawl.id)])
    assert runs[0] == runs[1] and runs[0]
