"""X25(d) / X18(e): `low_memory` is a named bound, never a completion.

Pins the status mapping the D-136 checker found unpinned (its surviving mutant: dropping
`low_memory` from `terminal_status`'s bound set still passed 50 tests): a `low_memory` stop
reads `STOPPED_BOUND` whether or not the caller says the frontier drained, and on a login wall it
is a named bound with the untried-links claim dropped. Contract: qa/contracts/explore.md X25(d).
"""

from __future__ import annotations

import pytest

from autotester.schema.enums import CrawlStatus
from autotester.stages import explore_status

BOUNDS = ("max_screens", "max_actions", "wall_clock_s", "max_depth", "low_memory")


@pytest.mark.parametrize("completed", [True, False])
@pytest.mark.parametrize("bound", BOUNDS)
def test_a_named_bound_is_never_reported_completed(bound: str, completed: bool) -> None:
    status, _reason = explore_status.terminal_status(
        completed=completed, actions_used=3, denied=0, nodes=[], edges=[],
        login_case=None, current_stop_reason=bound)
    assert status is CrawlStatus.STOPPED_BOUND


@pytest.mark.parametrize("bound", BOUNDS)
def test_a_bound_on_a_login_wall_is_named_and_drops_the_untried_links_claim(
    bound: str, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(explore_status, "is_login_wall", lambda nodes, edges: True)
    status, reason = explore_status.terminal_status(
        completed=False, actions_used=3, denied=2, nodes=[], edges=[],
        login_case=None, current_stop_reason=bound)
    assert status is CrawlStatus.LOGIN_WALL
    assert f"the {bound} bound fired" in reason
    assert reason.startswith(explore_status.LOGIN_WALL_REASON_BOUND)
