"""X26 (D-137 item 8, AT-1447): a resource-exhaustion error inside the walk is a crash.

Before this a `MemoryError` raised by `session.goto` (or click, fill, settle, back, observe) was
caught by `try_action` / `return_to` / `_recover` as an errored edge, so the crawl read
`completed` / "frontier empty". Judged with a stubbed session, call-counted; nothing here
depends on the real machine. Contract: qa/contracts/explore.md X26, X23, X24.
"""

from __future__ import annotations

import errno
import json
import re
from collections.abc import Callable
from pathlib import Path
from types import SimpleNamespace

import pytest
from crawl_fake import grant_crawl_approval, make_project, make_session
from test_explore_node_recovery import _wire_page

from autotester.browser.observe import PageObserver
from autotester.browser.session import NavigationRefused
from autotester.core.host_memory import is_resource_exhaustion
from autotester.schema.crawl import SafetyPolicy
from autotester.schema.enums import CrawlStatus, EdgeOutcome, WritePolicy
from autotester.stages import explore_replay, explore_return
from autotester.stages.explore import run_crawl
from autotester.store.project_store import ProjectStore

CALLS = ("goto", "click", "fill", "select_option", "settle", "go_back")
SETTINGS = "https://app.test/settings"
TYPED = SafetyPolicy(write_policy=WritePolicy.TEST_ACCOUNT, synthetic_typing=True)
RAISES: dict[str, Callable[[], BaseException]] = {
    "MemoryError": MemoryError,
    "RecursionError": RecursionError,
    "ENOSPC": lambda: OSError(errno.ENOSPC, "No space left on device"),
}


def _trip(session: object, method: str, fail: Callable[[], BaseException],
          when: Callable[[tuple[object, ...]], bool] = lambda _a: True) -> dict[str, list[str]]:
    """Make the first matching `method` call raise `fail()`; log every session call after it."""
    log: dict[str, list[str]] = {"after": [], "fired": []}
    for name in CALLS:
        real = getattr(session, name)

        def wrapped(*a: object, _real: Callable = real, _name: str = name, **kw: object) -> object:
            if log["fired"]:
                log["after"].append(f"{_name} {a}")
            elif _name == method and when(a):
                log["fired"].append(f"{_name} {a}")
                raise fail()
            return _real(*a, **kw)

        setattr(session, name, wrapped)
    return log


def _crawl(tmp_path: Path, method: str, fail: Callable[[], BaseException],
           when: Callable[[tuple[object, ...]], bool] = lambda _a: True, *, typed: bool = False):
    project = make_project(WritePolicy.TEST_ACCOUNT if typed else WritePolicy.READ_ONLY)
    session, page = make_session(tmp_path, project)
    page.fillable[SETTINGS] = {"input.displayname", "select.grade"}
    log = _trip(session, method, fail, when)
    store = ProjectStore("demo", tmp_path)
    grant_crawl_approval(store, project)
    crawl = run_crawl(project, session, store, observer=PageObserver(),
                      policy=TYPED if typed else None)
    return crawl, store, log


def _assert_crash(crawl: object, store: ProjectStore, log: dict[str, list[str]],
                  error_type: str, message: str = "") -> None:
    assert log["fired"], "the stub never fired: the test proves nothing"
    assert crawl.status is CrawlStatus.ABORTED  # type: ignore[attr-defined]
    reason = crawl.stop_reason or ""  # type: ignore[attr-defined]
    assert error_type in reason and message in reason, reason
    assert re.search(r"at \S+\.py:\d+ in \w+", reason), f"no file, line and function: {reason}"
    assert log["after"] == [], f"calls went on after the crash: {log['after']}"
    nodes = store.list_nodes(crawl.id)  # type: ignore[attr-defined]
    assert nodes, "prior writes must load (X11)"
    assert not any(n.status.value.startswith("aborted") for n in nodes), "unreached != abandoned"
    summary = json.loads(store.paths.crawl_summary(crawl.id).read_text("utf-8"))  # type: ignore[attr-defined]
    assert summary["unreached_paths"], "the screens never reached are named (D-040)"


def _type_of(name: str) -> str:
    return "OSError" if name == "ENOSPC" else name


def _message_of(name: str) -> str:
    return "No space left on device" if name == "ENOSPC" else ""


# -- (a) which errors --------------------------------------------------------------------------

@pytest.mark.parametrize("exc", [
    MemoryError(), RecursionError(), OSError(errno.ENOMEM, "x"), OSError(errno.ENOSPC, "x"),
    OSError(errno.EMFILE, "x"), OSError(errno.ENFILE, "x"),
])
def test_the_resource_exhaustion_set(exc: BaseException) -> None:
    assert is_resource_exhaustion(exc) is True


@pytest.mark.parametrize("exc", [
    Exception("boom"), OSError(errno.ECONNRESET, "reset"), OSError("no errno"),
    TimeoutError("t"), RuntimeError("Page crashed"), NavigationRefused("off domain"),
    KeyError("k"),
])
def test_everything_else_is_not_resource_exhaustion(exc: BaseException) -> None:
    assert is_resource_exhaustion(exc) is False


# -- (b)(c)(d) the crawl ends aborted, naming where, and calls nothing after -------------------

@pytest.mark.parametrize("name", list(RAISES))
def test_goto_raising_resource_exhaustion_aborts_the_crawl(tmp_path: Path, name: str) -> None:
    """Node 2 of 5: today `completed` / `frontier empty`."""
    crawl, store, log = _crawl(tmp_path, "goto", RAISES[name],
                               lambda a: str(a[0]).endswith("/students/1"))
    _assert_crash(crawl, store, log, _type_of(name), _message_of(name))


@pytest.mark.parametrize("name", list(RAISES))
def test_click_raising_resource_exhaustion_aborts_the_crawl(tmp_path: Path, name: str) -> None:
    crawl, store, log = _crawl(tmp_path, "click", RAISES[name], lambda a: a[0] == "button.edit")
    _assert_crash(crawl, store, log, _type_of(name), _message_of(name))


def test_settle_raising_memory_error_aborts_the_crawl(tmp_path: Path) -> None:
    seen = {"n": 0}

    def third_settle(_a: tuple[object, ...]) -> bool:
        seen["n"] += 1
        return seen["n"] == 3

    crawl, store, log = _crawl(tmp_path, "settle", MemoryError, third_settle)
    _assert_crash(crawl, store, log, "MemoryError")


def test_fill_raising_memory_error_aborts_the_crawl(tmp_path: Path) -> None:
    crawl, store, log = _crawl(tmp_path, "fill", MemoryError, typed=True)
    _assert_crash(crawl, store, log, "MemoryError")


def test_select_option_raising_memory_error_aborts_the_crawl(tmp_path: Path) -> None:
    crawl, store, log = _crawl(tmp_path, "select_option", MemoryError, typed=True)
    _assert_crash(crawl, store, log, "MemoryError")


def test_back_raising_memory_error_in_the_return_aborts_the_crawl(tmp_path: Path) -> None:
    crawl, store, log = _crawl(tmp_path, "go_back", MemoryError)
    _assert_crash(crawl, store, log, "MemoryError")


# -- (b) the return and recovery rungs, called directly ----------------------------------------

def _return_rt(fail_on: str) -> SimpleNamespace:
    def boom(*_a: object, **_k: object) -> None:
        raise MemoryError()

    def fine(*_a: object, **_k: object) -> None:
        return None

    stub = {n: boom if n == fail_on else fine for n in ("go_back", "settle", "goto")}
    session = SimpleNamespace(current_url=lambda: "https://app.test/elsewhere",
                              _page=SimpleNamespace(is_closed=lambda: False), **stub)
    return SimpleNamespace(session=session, return_error=None, discovery={}, nodes={},
                           project=SimpleNamespace(base_url="https://app.test/"),
                           bounds=SimpleNamespace(settle_ms=1))


@pytest.mark.parametrize("fail_on", ["go_back", "settle", "goto"])
def test_return_to_and_recover_do_not_swallow_resource_exhaustion(
    fail_on: str, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(explore_return, "_matches", lambda *_a, **_k: False)
    node = SimpleNamespace(url_example="https://app.test/here", depth=0, id="n1", elements=[])
    with pytest.raises(MemoryError):
        explore_return.return_to(_return_rt(fail_on), node)  # type: ignore[arg-type]


def test_recover_does_not_swallow_resource_exhaustion() -> None:
    with pytest.raises(MemoryError):
        explore_return._recover(_return_rt("goto"))  # type: ignore[arg-type]
    with pytest.raises(MemoryError):
        explore_return._recover(_return_rt("settle"))  # type: ignore[arg-type]


def test_return_to_does_not_swallow_an_observe_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    def boom(*_a: object) -> None:
        raise MemoryError()

    monkeypatch.setattr(explore_return, "observe", boom)
    rt = _return_rt("none")
    rt.session.current_url = lambda: "https://app.test/here"
    node = SimpleNamespace(url_example="https://app.test/here", depth=0, id="n1")
    with pytest.raises(MemoryError):
        explore_return.return_to(rt, node)  # type: ignore[arg-type]


def test_a_replayed_click_or_fill_does_not_swallow_resource_exhaustion() -> None:
    def boom(*_a: object, **_k: object) -> None:
        raise MemoryError()

    edge = SimpleNamespace(action=explore_replay.Action.CLICK, from_node="n1", target="a.x",
                           name="x")
    session = SimpleNamespace(click=boom, settle=boom, fill=boom, select_option=boom)
    rt = SimpleNamespace(session=session, typed={}, revealed_by={}, nodes={},
                         bounds=SimpleNamespace(settle_ms=1))
    with pytest.raises(MemoryError):
        explore_replay.perform(rt, edge)  # type: ignore[arg-type]
    typed = SimpleNamespace(
        element=SimpleNamespace(selector="input.a"), action=explore_replay.Action.FILL, value="v")
    rt = SimpleNamespace(session=session, typed={"n1": [typed]}, revealed_by={}, nodes={},
                         policy=TYPED, bounds=SimpleNamespace(settle_ms=1))
    typed.element = explore_replay.ElementRef(role="textbox", name="Name", selector="input.a",
                                              tag="input")
    with pytest.raises(MemoryError):
        explore_replay.replay_fills(rt, "n1")  # type: ignore[arg-type]


# -- (e) the other direction: one test each ----------------------------------------------------

@pytest.mark.parametrize("make", [lambda: Exception("boom"),
                                  lambda: OSError(errno.ECONNRESET, "Connection reset")])
def test_an_ordinary_error_from_goto_stays_an_errored_edge_and_the_crawl_continues(
    tmp_path: Path, make: Callable[[], BaseException],
) -> None:
    crawl, store, log = _crawl(tmp_path, "goto", make,
                               lambda a: str(a[0]).endswith("/students/1"))
    assert log["fired"]
    assert "crawl error" not in (crawl.stop_reason or "")
    assert any(e.outcome is EdgeOutcome.ERRORED for e in store.list_edges(crawl.id))
    assert log["after"], "X7 recovery and the walk must carry on after an ordinary error"


def test_an_ordinary_error_from_click_stays_an_errored_edge(tmp_path: Path) -> None:
    crawl, store, log = _crawl(tmp_path, "click", lambda: OSError(errno.ECONNRESET, "reset"),
                               lambda a: a[0] == "button.edit")
    assert log["fired"] and "crawl error" not in (crawl.stop_reason or "")
    assert any(e.outcome is EdgeOutcome.ERRORED and e.target == "button.edit"
               for e in store.list_edges(crawl.id))


def test_a_navigation_refusal_is_still_off_domain_refused(tmp_path: Path) -> None:
    crawl, store, log = _crawl(tmp_path, "goto", lambda: NavigationRefused("off-domain"),
                               lambda a: str(a[0]).endswith("/students/1"))
    assert log["fired"] and "crawl error" not in (crawl.stop_reason or "")
    assert any(e.outcome is EdgeOutcome.OFF_DOMAIN_REFUSED for e in store.list_edges(crawl.id))


def test_a_dead_browser_still_ends_the_crawl_as_x24(tmp_path: Path) -> None:
    project = make_project()
    session, page = make_session(tmp_path, project)
    log = _wire_page(page, "/students/1", really_closed=True)
    store = ProjectStore("demo", tmp_path)
    grant_crawl_approval(store, project)
    crawl = run_crawl(project, session, store, observer=PageObserver())
    assert crawl.status is CrawlStatus.ABORTED
    assert "closed" in (crawl.stop_reason or "").lower()
    assert log["gotos"][-1].endswith("/students/1")
