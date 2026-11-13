"""Node-recovery bugs in `stages/explore_node.py`: what happens when the
crawl loses a screen it was trying to return to. Split from `test_explore.py`
at its 300-line cap. Contract: qa/contracts/explore.md X11/X13.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import pytest
from crawl_fake import grant_crawl_approval, make_project, make_session

from autotester.browser.observe import PageObserver
from autotester.schema.enums import CrawlStatus, WritePolicy
from autotester.stages import explore, explore_status
from autotester.stages.explore import run_crawl
from autotester.store.project_store import ProjectStore

# -- AT-113: a node the crawl cannot return to must never look explored -----

def test_a_node_the_crawl_cannot_return_to_files_an_issue_and_is_marked_aborted(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """AT-113 (checker-found, gated T-145): before this, a node the crawl could
    never get back to was marked ABORTED_ERROR with NO issue filed, so the
    crawl could end status=completed / stop_reason='frontier empty' / issues=0
    while a screen it never actually explored sat in the graph looking like
    every other one -- a partial crawl indistinguishable from a complete one."""
    from autotester.stages import explore_node

    calls = {"n": 0}
    real_return_to = explore_node.return_to

    def flaky_return_to(rt: object, node: object) -> bool:
        calls["n"] += 1
        return False if calls["n"] == 1 else real_return_to(rt, node)

    monkeypatch.setattr(explore_node, "return_to", flaky_return_to)
    project = make_project()
    session, _page = make_session(tmp_path, project)
    store = ProjectStore("demo", tmp_path)
    grant_crawl_approval(store, project)

    crawl = run_crawl(project, session, store, observer=PageObserver())

    nodes = store.list_nodes(crawl.id)
    aborted = [n for n in nodes if n.status.value == "aborted_error"]
    assert len(aborted) == 1
    issues = store.list_crawl_issues(crawl.id)
    assert any("could not return" in i.detail for i in issues)
    assert crawl.issues >= 1
    assert crawl.status is CrawlStatus.ABORTED
    assert "abandoned" in crawl.stop_reason and "aborted_error" in crawl.stop_reason
    assert not explore_status.is_success(crawl)


def test_a_node_lost_mid_exploration_is_marked_aborted_not_explored(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A node lost after trying a candidate is abandoned, never complete."""
    from autotester.stages import explore_node

    real_return_to = explore_node.return_to
    calls_for_settings = {"n": 0}

    def fail_second_return(rt: object, node: object) -> bool:
        if node.url_template == "/settings":
            calls_for_settings["n"] += 1
            # Entry succeeds; returning after the first action loses the screen.
            if calls_for_settings["n"] > 1:
                return False
        return real_return_to(rt, node)

    monkeypatch.setattr(explore_node, "return_to", fail_second_return)
    # ALLOW_WRITES makes the destructive fixture action an actual tried control.
    project = make_project(WritePolicy.ALLOW_WRITES)
    session, _page = make_session(tmp_path, project)
    store = ProjectStore("demo", tmp_path)
    grant_crawl_approval(store, project)

    exhausted = []
    real_terminal = explore._terminal_status

    def record_terminal(rt, completed, login_case):
        exhausted.append(completed)
        return real_terminal(rt, completed, login_case)

    monkeypatch.setattr(explore, "_terminal_status", record_terminal)
    crawl = run_crawl(project, session, store, observer=PageObserver())

    nodes = store.list_nodes(crawl.id)
    settings = next(n for n in nodes if n.url_template == "/settings")
    assert settings.status.value == "aborted_error"
    issues = store.list_crawl_issues(crawl.id)
    assert any("lost this screen" in i.detail for i in issues)
    assert crawl.status is CrawlStatus.ABORTED
    assert "abandoned" in crawl.stop_reason and "aborted_error" in crawl.stop_reason
    assert exhausted == [False]
    assert any(n.status.value == "explored" and n.url_template == "/students/{id}"
               for n in nodes), "an independent sibling was abandoned too"


# -- X24 (D-136): a dead browser ends the crawl at once ---------------------------------------

class TargetClosedError(Exception):
    """Stands in for Playwright's error of the same name (matched by name or message)."""


CLOSED = "Page.goto: Target page, context or browser has been closed"


def _wire_page(page: object, fail_goto_on: str, *, really_closed: bool,
               error: str = CLOSED, closed_flag: bool = True) -> dict[str, list[str]]:
    """Make `fail_goto_on` raise `error` once. `really_closed` decides whether the page stays
    dead (every later call raises) or is alive (a popup died, not it). `closed_flag` is what a
    dead page's `is_closed()` says: Playwright says False for a CRASHED renderer."""
    state = {"dead": False}
    log: dict[str, list[str]] = {"after_death": [], "gotos": []}
    real_goto, real_back, real_eval = page.goto, page.go_back, page.evaluate  # type: ignore[attr-defined]

    def guard(name: str) -> None:
        if state["dead"]:
            log["after_death"].append(name)
            raise TargetClosedError(error)

    def goto(url: str, wait_until: str = "") -> None:
        guard("goto")
        log["gotos"].append(url)
        if url.endswith(fail_goto_on) and not log.get("fired"):
            log["fired"] = ["x"]
            state["dead"] = really_closed
            raise TargetClosedError(error)
        real_goto(url, wait_until)

    def go_back(wait_until: str = "") -> None:
        guard("go_back")
        real_back(wait_until)

    def evaluate(script: str) -> object:
        guard("evaluate")
        return real_eval(script)

    page.goto, page.go_back, page.evaluate = goto, go_back, evaluate  # type: ignore[attr-defined]
    page.is_closed = lambda: state["dead"] and closed_flag  # type: ignore[attr-defined]
    return log


def test_a_closed_browser_ends_the_crawl_at_once_and_visits_nothing_after_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    from autotester.stages import explore_return

    project = make_project()
    session, page = make_session(tmp_path, project)
    log = _wire_page(page, "/students/1", really_closed=True)
    sleeps: list[float] = []  # waits spent AFTER the browser died
    real_sleep = time.sleep

    def sleep(seconds: float) -> None:
        if log.get("fired"):
            sleeps.append(seconds)
        real_sleep(0.001)

    monkeypatch.setattr(explore_return.time, "sleep", sleep)
    store = ProjectStore("demo", tmp_path)
    grant_crawl_approval(store, project)

    crawl = run_crawl(project, session, store, observer=PageObserver())

    assert crawl.status is CrawlStatus.ABORTED
    assert "closed" in (crawl.stop_reason or "").lower()
    assert len(log["after_death"]) <= 2, "recovery kept driving a dead browser"
    assert log["gotos"][-1].endswith("/students/1"), "navigation went on past the death"
    assert sleeps == [], "a dead browser must not spend any wait time"
    nodes = store.list_nodes(crawl.id)
    assert not any(n.status.value.startswith("aborted") for n in nodes), "unreached != abandoned"
    summary = json.loads(store.paths.crawl_summary(crawl.id).read_text("utf-8"))
    assert "/settings" in summary["unreached_paths"]


def _recovery_rt(*, page_closed: bool) -> object:
    """The few runtime fields `_recover` reads, with a session whose goto is closed."""
    from types import SimpleNamespace

    def goto(_url: str) -> None:
        raise TargetClosedError(CLOSED)

    page = SimpleNamespace(is_closed=lambda: page_closed)
    session = SimpleNamespace(goto=goto, _page=page, _context=None)
    return SimpleNamespace(session=session, return_error=None,
                           project=SimpleNamespace(base_url="https://app.test/"),
                           bounds=SimpleNamespace(settle_ms=1))


def test_recover_re_raises_only_when_the_main_page_is_really_closed() -> None:
    from autotester.stages import explore_return

    with pytest.raises(TargetClosedError):
        explore_return._recover(_recovery_rt(page_closed=True))  # type: ignore[arg-type]
    alive = _recovery_rt(page_closed=False)
    explore_return._recover(alive)  # type: ignore[arg-type]  # a dead popup: recorded, not raised
    assert "recovery to https://app.test/ also failed" in alive.return_error  # type: ignore[attr-defined]


def test_a_closed_error_while_the_main_page_is_alive_is_still_recoverable(
    tmp_path: Path,
) -> None:
    """A closed popup or secondary tab raises the same error; the main page is alive, so the
    crawl recovers as before (X7) instead of aborting."""
    project = make_project()
    session, page = make_session(tmp_path, project)
    log = _wire_page(page, "/students/1", really_closed=False)
    store = ProjectStore("demo", tmp_path)
    grant_crawl_approval(store, project)

    crawl = run_crawl(project, session, store, observer=PageObserver())

    assert "crawl error" not in (crawl.stop_reason or "")
    assert any(u.endswith("/settings") for u in log["gotos"]), "the crawl stopped walking"


# -- D-136 review finding 2: a CRASHED renderer is as dead as a closed browser ------------------

CRASHED = "Page.goto: Page crashed"


@pytest.mark.parametrize("message", [CRASHED, "Page.evaluate: Target crashed"])
def test_a_crashed_renderer_ends_the_crawl_at_once_and_walks_no_further_node(
    tmp_path: Path, message: str,
) -> None:
    """Failing state: the renderer is OOM-killed, so every call raises `Page crashed` while
    `page.is_closed()` stays False. The old code recorded the failure and walked every remaining
    node (the ~15-minute abandon-them-all behaviour X24 exists to end)."""
    project = make_project()
    session, page = make_session(tmp_path, project)
    log = _wire_page(page, "/students/1", really_closed=True, error=message, closed_flag=False)
    store = ProjectStore("demo", tmp_path)
    grant_crawl_approval(store, project)

    crawl = run_crawl(project, session, store, observer=PageObserver())

    assert crawl.status is CrawlStatus.ABORTED
    assert "crashed" in (crawl.stop_reason or "").lower()
    assert len(log["after_death"]) <= 2, "recovery kept driving a crashed renderer"
    assert log["gotos"][-1].endswith("/students/1"), "navigation went on past the crash"
    nodes = store.list_nodes(crawl.id)
    assert not any(n.status.value.startswith("aborted") for n in nodes), "unreached != abandoned"


def test_recover_re_raises_a_crash_even_though_the_page_is_not_closed() -> None:
    from autotester.stages import explore_return

    rt = _recovery_rt(page_closed=False)

    def crashed(_url: str) -> None:
        raise RuntimeError(CRASHED)

    rt.session.goto = crashed  # type: ignore[attr-defined]
    with pytest.raises(RuntimeError, match="Page crashed"):
        explore_return._recover(rt)  # type: ignore[arg-type]


def test_an_ordinary_error_in_recovery_is_still_recorded_not_raised() -> None:
    """The other direction: a timeout is X7-recoverable and the crawl goes on."""
    from autotester.stages import explore_return

    rt = _recovery_rt(page_closed=False)

    def slow(_url: str) -> None:
        raise TimeoutError("Page.goto: Timeout 30000ms exceeded")

    rt.session.goto = slow  # type: ignore[attr-defined]
    explore_return._recover(rt)  # type: ignore[arg-type]
    assert "Timeout" in rt.return_error  # type: ignore[attr-defined]


def test_no_dead_probe_reads_a_persistent_contexts_browser() -> None:
    """`context.browser` is None on a persistent context (the only kind `BrowserSession.start`
    makes), so a probe on it can never fire: the page's own `is_closed` decides, alone."""
    from types import SimpleNamespace

    from autotester.stages import explore_return

    browser = SimpleNamespace(is_connected=lambda: False)
    session = SimpleNamespace(_page=SimpleNamespace(is_closed=lambda: False),
                              _context=SimpleNamespace(browser=browser))
    assert explore_return.browser_is_dead(session) is False
    session._page = SimpleNamespace(is_closed=lambda: True)
    assert explore_return.browser_is_dead(session) is True
