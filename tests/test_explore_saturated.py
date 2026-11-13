"""X22 (D-134 rule 2): the crawl stops when nothing new is found, and that is a completion.

`CrawlBounds.stop_after_no_new = N` ends the crawl with `stop_reason == "saturated"` after exactly
N consecutive counted actions that found no new screen. It reads as COMPLETED, never as a bound,
a bound at the same check wins, and `0` (the default) never fires. Stubbed fake site, no browser.
Contract: qa/contracts/explore.md X22, X4, X18(e).
"""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import crawl_fake
import pytest
from crawl_fake import crawl_it

from autotester.schema.crawl import Crawl, CrawlBounds
from autotester.schema.enums import CrawlStatus, NodeStatus
from autotester.schema.screen_graph import CrawlFrontier
from autotester.stages import explore, explore_status, explore_summary
from autotester.stages.explore_runtime import stop_reason


def _buttons(prefix: str, count: int) -> list[dict[str, Any]]:
    return [{"role": "button", "name": f"{prefix}{i}", "selector": f"button.{prefix}{i}"}
            for i in range(1, count + 1)]


@pytest.fixture
def site(monkeypatch: pytest.MonkeyPatch) -> dict[str, str]:
    """Home with six buttons that all stay on the home screen; the test may add a reveal."""
    targets: dict[str, str] = {}
    monkeypatch.setattr(crawl_fake, "SITE", {
        "https://app.test/": _buttons("b", 6),
        "https://app.test/p2": _buttons("p", 2),
    })
    monkeypatch.setattr(crawl_fake, "CLICK_TARGETS", targets)
    return targets


def _edges_on_home(store: Any, crawl_id: str) -> int:
    return len(store.list_edges(crawl_id))


# -- (b) the counter -----------------------------------------------------------------------

def test_the_counter_counts_actions_and_a_new_screen_resets_it() -> None:
    frontier = CrawlFrontier()
    frontier.found_screen()  # the seed screen counts as new
    assert (frontier.screens_found, frontier.actions_since_new) == (1, 0)
    frontier.spend_action()
    frontier.spend_action()
    assert (frontier.actions_used, frontier.actions_since_new) == (2, 2)
    frontier.found_screen()
    assert (frontier.screens_found, frontier.actions_since_new, frontier.actions_used) == (2, 0, 2)


def test_an_old_crawl_json_and_an_old_frontier_file_still_load(tmp_path: Path) -> None:
    """(a): files written before the field existed load with 0, and the counter default is 0."""
    assert CrawlBounds().stop_after_no_new == 0
    assert CrawlBounds.model_validate({"max_actions": 5}).stop_after_no_new == 0
    crawl, store, _ = crawl_it(tmp_path)
    path = store.paths.crawl_manifest(crawl.id)
    data = json.loads(path.read_text("utf-8"))
    data["bounds"].pop("stop_after_no_new", None)
    path.write_text(json.dumps(data), "utf-8")
    assert store.load_crawl(crawl.id).bounds.stop_after_no_new == 0
    frontier_path = store.paths.crawl_frontier(crawl.id)
    frontier = json.loads(frontier_path.read_text("utf-8"))
    frontier.pop("actions_since_new", None)
    frontier_path.write_text(json.dumps(frontier), "utf-8")
    assert store.load_frontier(crawl.id).actions_since_new == 0
    assert isinstance(store.load_crawl(crawl.id), Crawl)


# -- (c) it fires, after exactly N ------------------------------------------------------------

def test_n_actions_with_nothing_new_stop_the_crawl_saturated(
    tmp_path: Path, site: dict[str, str],
) -> None:
    crawl, store, _ = crawl_it(tmp_path, bounds=CrawlBounds(stop_after_no_new=3))

    assert crawl.stop_reason == "saturated"
    assert crawl.actions == 3, "stops after exactly N such actions, never N plus a node"
    assert _edges_on_home(store, crawl.id) == 3
    assert store.load_frontier(crawl.id).actions_since_new == 3


def test_a_new_screen_resets_the_counter_and_the_crawl_ends_later(
    tmp_path: Path, site: dict[str, str],
) -> None:
    site["button.b2"] = "https://app.test/p2"  # the 2nd action reveals a new screen

    crawl, store, _ = crawl_it(tmp_path, bounds=CrawlBounds(stop_after_no_new=3))

    assert crawl.stop_reason == "saturated"
    assert crawl.actions == 5, "action 2 found a screen, so three more were needed"
    p2 = next(n for n in store.list_nodes(crawl.id) if n.url_template.endswith("/p2"))
    assert p2.status is NodeStatus.QUEUED, "a node still queued at the stop stays queued"


def test_the_seed_screen_counts_as_new(tmp_path: Path, site: dict[str, str]) -> None:
    crawl, store, _ = crawl_it(tmp_path, bounds=CrawlBounds(stop_after_no_new=1))
    assert crawl.actions == 1
    assert store.load_frontier(crawl.id).screens_found == 1


# -- (d) 0 never fires --------------------------------------------------------------------------

def test_zero_never_fires_even_after_two_thousand_actions_with_nothing_new() -> None:
    rt = SimpleNamespace(
        stop_reason=None, bounds=CrawlBounds(max_actions=10_000, stop_after_no_new=0),
        frontier=SimpleNamespace(screens_found=1, actions_used=2000, actions_since_new=2000),
        clock=lambda: 0.0, started=0.0)
    assert stop_reason(rt) is None  # type: ignore[arg-type]
    rt.bounds = CrawlBounds(max_actions=10_000, stop_after_no_new=2000)
    assert stop_reason(rt) == "saturated"  # type: ignore[arg-type]


def test_with_the_bound_off_the_same_site_ends_by_draining_its_frontier(
    tmp_path: Path, site: dict[str, str],
) -> None:
    crawl, _store, _ = crawl_it(tmp_path)
    assert crawl.stop_reason != "saturated"
    assert crawl.actions == 6


# -- (e) reported as completed -----------------------------------------------------------------

def test_a_saturated_crawl_is_completed_and_no_surface_calls_it_a_bound(
    tmp_path: Path, site: dict[str, str],
) -> None:
    crawl, store, _ = crawl_it(tmp_path, bounds=CrawlBounds(stop_after_no_new=3))

    assert crawl.status is CrawlStatus.COMPLETED
    assert "bound" not in crawl.stop_reason
    summary = json.loads(store.paths.crawl_summary(crawl.id).read_text("utf-8"))
    assert summary["stop_reason"] == "saturated"
    assert summary["status"] == "completed"
    assert explore_status.is_success(crawl)


def test_the_summary_still_names_what_was_left_unreached(
    tmp_path: Path, site: dict[str, str],
) -> None:
    site["button.b2"] = "https://app.test/p2"
    crawl, store, _ = crawl_it(tmp_path, bounds=CrawlBounds(stop_after_no_new=3))
    summary = json.loads(store.paths.crawl_summary(crawl.id).read_text("utf-8"))
    assert "/p2" in summary["unreached_paths"]


def test_the_untried_controls_of_a_saturated_crawl_are_not_labelled_a_bound(
    tmp_path: Path, site: dict[str, str],
) -> None:
    crawl, _store, _ = crawl_it(tmp_path, bounds=CrawlBounds(stop_after_no_new=3))
    reasons = {h.reason for h in crawl.coverage.holes}
    assert reasons == {"saturated"}, reasons
    assert crawl.coverage.percent <= 99


def test_the_stop_code_table_knows_saturated() -> None:
    assert explore_summary.safe_stop_reason("saturated") == "saturated"


@pytest.mark.parametrize("completed", [True, False])
def test_terminal_status_reads_saturated_like_a_drained_frontier(completed: bool) -> None:
    """The production call site passes `completed=False` for a stop that is not "frontier
    empty"; `saturated` must still come out COMPLETED with no bound clause (X18(e) unchanged)."""
    status, reason = explore_status.terminal_status(
        completed=completed, actions_used=3, denied=0, nodes=[], edges=[],
        login_case=None, current_stop_reason="saturated")
    assert status is CrawlStatus.COMPLETED
    assert reason is None


def test_a_saturated_crawl_on_a_login_wall_is_still_a_login_wall(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """X18(a)/(b) apply to it identically: a wall is never COMPLETED, and no bound is named."""
    monkeypatch.setattr(explore_status, "is_login_wall", lambda nodes, edges: True)
    status, reason = explore_status.terminal_status(
        completed=False, actions_used=3, denied=2, nodes=[], edges=[],
        login_case=None, current_stop_reason="saturated")
    assert status is CrawlStatus.LOGIN_WALL
    assert reason == explore_status.LOGIN_WALL_REASON
    assert "bound fired" not in reason


# -- (f) a bound beats saturation -------------------------------------------------------------

def test_a_bound_at_the_same_check_is_the_named_stop(tmp_path: Path, site: dict[str, str]) -> None:
    crawl, _store, _ = crawl_it(
        tmp_path, bounds=CrawlBounds(max_actions=3, stop_after_no_new=3))

    assert crawl.stop_reason == "max_actions"
    assert crawl.status is CrawlStatus.STOPPED_BOUND


def test_stop_reason_names_the_bound_before_saturation() -> None:
    rt = SimpleNamespace(
        stop_reason=None, bounds=CrawlBounds(max_actions=3, stop_after_no_new=3),
        frontier=SimpleNamespace(screens_found=1, actions_used=3, actions_since_new=3),
        clock=lambda: 0.0, started=0.0)
    assert stop_reason(rt) == "max_actions"  # type: ignore[arg-type]
    assert explore.stop_reason is stop_reason
