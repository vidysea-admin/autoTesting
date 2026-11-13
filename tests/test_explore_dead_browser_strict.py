"""X24 (D-136) tightened: once the browser is dead, no later node is touched at all.

`test_explore_node_recovery.py` allows up to two calls after the death; the contract says a
session that raises the closed error while visiting node 2 of 5 receives NO further navigation or
action call for nodes 3 to 5. The calls that still reach the dead page belong to the node that was
being visited (its post-action read and its one recovery attempt, which re-raises); this pins the
later nodes at exactly zero. Stubbed session.
"""

from __future__ import annotations

from pathlib import Path

from crawl_fake import grant_crawl_approval, make_project, make_session
from test_explore_node_recovery import _wire_page

from autotester.browser.observe import PageObserver
from autotester.schema.enums import CrawlStatus
from autotester.stages.explore import run_crawl
from autotester.store.project_store import ProjectStore

DEAD_NODE = "/students/1"
LATER_NODE = "/students/2"


def test_no_navigation_or_action_call_reaches_a_later_node_after_the_death(tmp_path: Path) -> None:
    project = make_project()
    session, page = make_session(tmp_path, project)
    log = _wire_page(page, DEAD_NODE, really_closed=True)
    after_death: list[str] = []
    wired_goto, wired_click = page.goto, page.locator

    def goto(url: str, wait_until: str = "") -> None:
        if log.get("fired"):
            after_death.append(url)
        wired_goto(url, wait_until)

    def locator(selector: str) -> object:
        if log.get("fired"):
            after_death.append(f"locator {selector}")
        return wired_click(selector)

    page.goto, page.locator = goto, locator  # type: ignore[method-assign]
    store = ProjectStore("demo", tmp_path)
    grant_crawl_approval(store, project)

    crawl = run_crawl(project, session, store, observer=PageObserver())

    assert crawl.status is CrawlStatus.ABORTED
    assert not any(LATER_NODE in call for call in after_death), after_death
    assert not any(call.startswith("locator") for call in after_death), after_death
    assert len(after_death) <= 1, f"more than the one recovery attempt: {after_death}"
    assert [u for u in log["gotos"] if u.endswith(LATER_NODE)] == []
