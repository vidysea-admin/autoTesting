"""Wave-4 review gaps in the X22 saturated stop and its neighbours (X4, X18(e), X22, X24, X25).

Each test pins one finding of the SSE / AI reviews or the criterion-coverage audit, on a stubbed
fake site (no browser): the persona change report after a saturated crawl, the coverage reason of
a control whose own screen spent its per-node cap, a depth refusal beating saturation, a login
wall or failure keeping the latched stop for coverage, and the X22(c) boundary. Contract:
qa/contracts/explore.md X22, X18(e), X24, X25.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import crawl_fake
import pytest
from crawl_fake import crawl_it, make_project

from autotester.core import host_memory
from autotester.schema.crawl import CrawlBounds
from autotester.schema.enums import CrawlStatus, NodeStatus
from autotester.schema.portal_persona import PersonaScreen, PortalPersona
from autotester.schema.screen_graph import ScreenNode
from autotester.stages import explore_summary, persona_changes
from autotester.stages.explore_incremental import node_key
from autotester.stages.portal_persona import build_portal_persona


def _buttons(prefix: str, count: int) -> list[dict[str, Any]]:
    return [{"role": "button", "name": f"{prefix}{i}", "selector": f"button.{prefix}{i}"}
            for i in range(1, count + 1)]


@pytest.fixture
def site(monkeypatch: pytest.MonkeyPatch) -> dict[str, str]:
    """Home with six buttons that stay on home; a test adds a reveal via the returned dict."""
    targets: dict[str, str] = {}
    monkeypatch.setattr(crawl_fake, "SITE", {
        "https://app.test/": _buttons("b", 6),
        "https://app.test/p2": _buttons("p", 2),
    })
    monkeypatch.setattr(crawl_fake, "CLICK_TARGETS", targets)
    return targets


def _p2(store: Any, crawl_id: str) -> ScreenNode:
    return next(n for n in store.list_nodes(crawl_id) if n.url_template.endswith("/p2"))


# -- S1: a saturated crawl leaves screens queued, and they are unjudged, never `missing` --------

def test_a_stored_screen_that_only_sat_in_the_queue_is_unjudged_not_missing(
    tmp_path: Path, site: dict[str, str],
) -> None:
    site["button.b2"] = "https://app.test/p2"
    crawl, store, _ = crawl_it(tmp_path, bounds=CrawlBounds(stop_after_no_new=3))
    p2 = _p2(store, crawl.id)
    assert crawl.status is CrawlStatus.COMPLETED and p2.status is NodeStatus.QUEUED
    store.save_project(make_project())
    store.save_portal_persona(PortalPersona(project="demo", screens=[PersonaScreen(
        id="s-p2", name="Page 2", url_template=p2.url_template, signature="old-signature")]))

    persona = build_portal_persona(store, crawl_id=crawl.id)

    revision = persona.history[-1]
    assert revision.missing_screens == [], "a screen the crawl never visited was called deleted"
    assert node_key(p2) in revision.missing_unjudged


def test_the_judged_check_refuses_a_queued_node_even_on_a_drained_status() -> None:
    queued = ScreenNode(crawl_id="c", project="p", url_template="/q", url_example="/q",
                        signature="s", name="q", status=NodeStatus.QUEUED)
    explored = queued.model_copy(update={"status": NodeStatus.EXPLORED, "url_template": "/e"})
    assert persona_changes._judged_exhausted([explored], True) is True
    assert persona_changes._judged_exhausted([explored, queued], True) is False


# -- S2: a cap-spent screen keeps its own reason when the crawl later stopped saturated ---------

def test_a_control_its_own_screen_could_not_try_reads_the_per_node_cap_not_saturated(
    tmp_path: Path, site: dict[str, str],
) -> None:
    """Home spends its cap of 2 (b1 reveals p2, b2 finds nothing); p2's first button finds
    nothing too, so with N = 2 the crawl stops saturated. b3..b6 were left by home's cap, which
    is a real bound; p2's second button was left by saturation."""
    site["button.b1"] = "https://app.test/p2"
    crawl, _store, _ = crawl_it(
        tmp_path, bounds=CrawlBounds(per_node_action_cap=2, stop_after_no_new=2))

    assert crawl.stop_reason == "saturated" and crawl.status is CrawlStatus.COMPLETED
    reasons = {h.selector: h.reason for h in crawl.coverage.holes}
    for selector in ("button.b3", "button.b4", "button.b5", "button.b6"):
        assert reasons[selector] == "bound:per_node_action_cap", reasons
    assert reasons["button.p2"] == "saturated", reasons


# -- S3: a depth refusal at the same check as saturation names max_depth (X22(f)) ---------------

def test_a_depth_refusal_at_the_saturated_moment_names_max_depth(
    tmp_path: Path, site: dict[str, str],
) -> None:
    site["button.b1"] = "https://app.test/p2"  # depth 1, deeper than max_depth 0: refused
    crawl, _store, _ = crawl_it(
        tmp_path, bounds=CrawlBounds(max_depth=0, stop_after_no_new=1))

    assert crawl.stop_reason == "max_depth", crawl.stop_reason
    assert crawl.status is CrawlStatus.STOPPED_BOUND


# -- S4: a wall or a failed login keeps the latched stop for coverage ---------------------------

def _walled_home(monkeypatch: pytest.MonkeyPatch) -> None:
    submit = {"role": "button", "name": "Sign in", "selector": "#go", "is_form_submit": True}
    links = [{"role": "link", "name": f"Refresh {i}", "selector": f"a.r{i}",
              "href": crawl_fake.BASE} for i in range(1, 6)]
    monkeypatch.setitem(crawl_fake.SITE, crawl_fake.BASE, [submit, *links])


def test_a_saturated_login_wall_reads_its_untried_controls_saturated(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    _walled_home(monkeypatch)
    crawl, _store, _ = crawl_it(tmp_path, bounds=CrawlBounds(stop_after_no_new=2))

    assert crawl.status is CrawlStatus.LOGIN_WALL
    assert crawl.actions == 2, "the precondition: the saturated stop fired with links untried"
    untried = {h.selector: h.reason for h in crawl.coverage.holes if h.selector.startswith("a.r")}
    assert {untried["a.r3"], untried["a.r4"], untried["a.r5"]} == {"saturated"}, untried
    assert "bound fired" not in (crawl.stop_reason or ""), "saturated is never a bound (X18(e))"


def test_a_low_memory_login_wall_reads_its_untried_controls_low_memory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    _walled_home(monkeypatch)
    reads = {"n": 0}

    def free() -> int:
        reads["n"] += 1
        return 5000 if reads["n"] <= 4 else 100

    monkeypatch.setattr(host_memory, "free_memory_mb", free)
    crawl, _store, _ = crawl_it(tmp_path, bounds=CrawlBounds(min_free_memory_mb=3000))

    assert crawl.status is CrawlStatus.LOGIN_WALL
    assert "low_memory" in (crawl.stop_reason or "")
    untried = {h.reason for h in crawl.coverage.holes if h.selector.startswith("a.r")}
    assert "bound:low_memory" in untried, untried


# -- S8 (X22(c)): the Nth action is the last one; the next node is never visited ----------------

def test_the_nth_action_ends_the_crawl_before_the_next_node_is_visited(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Home has four buttons and the first reveals p2; N is 3. The reveal resets the counter, so
    b2, b3, b4 are the three no-new actions: 4 actions in all, and p2 stays queued, unvisited."""
    monkeypatch.setattr(crawl_fake, "SITE", {
        "https://app.test/": _buttons("b", 4), "https://app.test/p2": _buttons("p", 2)})
    monkeypatch.setattr(crawl_fake, "CLICK_TARGETS", {"button.b1": "https://app.test/p2"})

    crawl, store, _ = crawl_it(tmp_path, bounds=CrawlBounds(stop_after_no_new=3))

    assert crawl.stop_reason == "saturated" and crawl.actions == 4
    p2 = _p2(store, crawl.id)
    assert p2.status is NodeStatus.QUEUED
    assert [e for e in store.list_edges(crawl.id) if e.from_node == p2.id] == []


# -- S9: small pins -----------------------------------------------------------------------------

def test_saturated_together_with_a_failed_login_is_still_login_failed_and_names_no_bound() -> None:
    """X18(e): a login that never left the login screen is LOGIN_FAILED however the crawl ended,
    and `saturated` adds no `-- the saturated bound fired` clause."""
    from autotester.schema.case import Case
    from autotester.schema.enums import Action, CaseClass, CaseKind
    from autotester.schema.flowspec import Step
    from autotester.schema.screen_graph import ElementRef
    from autotester.stages.explore_status import terminal_status

    case = Case(project="demo", flow_id="login", kind=CaseKind.BEST, case_class=CaseClass.HAPPY,
                title="log in", steps=[
                    Step(order=1, action=Action.NAVIGATE, target="https://app.test/"),
                    Step(order=2, action=Action.FILL, target="#email", value="someone"),
                    Step(order=3, action=Action.CLICK, target="#go")])
    login_screen = ScreenNode(
        crawl_id="c", project="demo", url_template="/", url_example="https://app.test/",
        signature="sig", name="Login", elements=[
            ElementRef(role="textbox", name="Email", selector="#email"),
            ElementRef(role="button", name="Sign in", selector="#go", is_form_submit=True)])

    status, reason = terminal_status(
        completed=False, actions_used=3, denied=1, nodes=[login_screen], edges=[],
        login_case=case, login_signature="sig", current_stop_reason="saturated")

    assert status is CrawlStatus.LOGIN_FAILED
    assert reason is not None and "bound" not in reason


def test_the_low_memory_stop_has_its_own_safe_code() -> None:
    assert explore_summary.safe_stop_reason("low_memory") == "low_memory"
