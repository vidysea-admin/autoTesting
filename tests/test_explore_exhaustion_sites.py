"""X26 round 2 (AT-1447): the swallow sites the first pass missed, and a guard so none is new.

The first pass stubbed `session.*` methods, which cannot see a swallow INSIDE the session or in a
stage handler that is not on the click/goto path. Here the REAL `BrowserSession` runs over a fake
page whose own methods raise, and the stage handlers are called with a resource-exhaustion error.
`test_every_broad_handler_is_guarded_or_listed` is the choke point: a new `except Exception` in the
explore stages or the browser must call `raise_if_exhausted` or be listed here with its reason.
Contract: qa/contracts/explore.md X26(a)(b)(c).
"""

from __future__ import annotations

import ast
import errno
import re
from pathlib import Path
from types import SimpleNamespace

import pytest
from crawl_fake import grant_crawl_approval, make_project, make_session

from autotester.browser import evidence
from autotester.browser.observe import PageObserver
from autotester.core.host_memory import raise_if_exhausted
from autotester.schema.enums import CrawlStatus
from autotester.schema.flowspec import ExpectedState
from autotester.schema.screen_graph import ElementRef
from autotester.stages import explore, explore_node, explore_replay, explore_status
from autotester.stages.explore import run_crawl
from autotester.store.project_store import ProjectStore

SRC = Path(__file__).resolve().parent.parent / "src" / "autotester"
BOOM = [MemoryError(), OSError(errno.ENOSPC, "No space left on device")]
IDS = ["MemoryError", "ENOSPC"]


def _boom(exc: BaseException):
    def raiser(*_a: object, **_k: object) -> None:
        raise exc

    return raiser


def test_raise_if_exhausted_is_the_one_predicate() -> None:
    with pytest.raises(MemoryError):
        raise_if_exhausted(MemoryError())
    assert raise_if_exhausted(OSError(errno.ECONNRESET, "reset")) is None
    assert raise_if_exhausted(TimeoutError("t")) is None


# -- the real session's own swallows -----------------------------------------------------------

@pytest.mark.parametrize("exc", BOOM, ids=IDS)
@pytest.mark.parametrize("method", ["wait_for_load_state", "wait_for_timeout"])
def test_the_real_settle_does_not_swallow_resource_exhaustion(
    tmp_path: Path, method: str, exc: BaseException,
) -> None:
    session, page = make_session(tmp_path, make_project())
    setattr(page, method, _boom(exc))
    with pytest.raises(type(exc)):
        session.settle()


@pytest.mark.parametrize("method", ["wait_for_timeout", "locator"])
def test_the_real_settle_with_an_expectation_does_not_swallow(tmp_path: Path, method: str) -> None:
    session, page = make_session(tmp_path, make_project())
    setattr(page, method, _boom(MemoryError()))
    with pytest.raises(MemoryError):
        session.settle(ExpectedState(visible_text=["never shown"]), timeout_ms=1000)


def test_the_real_settle_still_swallows_an_ordinary_error(tmp_path: Path) -> None:
    session, page = make_session(tmp_path, make_project())
    page.wait_for_load_state = _boom(TimeoutError("networkidle"))  # type: ignore[method-assign]
    session.settle()


@pytest.mark.parametrize("exc", BOOM, ids=IDS)
def test_first_option_and_field_value_do_not_swallow_resource_exhaustion(
    tmp_path: Path, exc: BaseException,
) -> None:
    session, page = make_session(tmp_path, make_project())
    page.locator = _boom(exc)  # type: ignore[method-assign]
    with pytest.raises(type(exc)):
        session.first_option("select.grade")
    with pytest.raises(type(exc)):
        session.field_value("input.name")


def test_first_option_and_field_value_still_swallow_an_ordinary_error(tmp_path: Path) -> None:
    session, page = make_session(tmp_path, make_project())
    page.locator = _boom(RuntimeError("detached"))  # type: ignore[method-assign]
    assert session.first_option("select.grade") is None
    assert session.field_value("input.name") == ""


@pytest.mark.parametrize("exc", BOOM, ids=IDS)
def test_the_pre_capture_settle_probe_does_not_swallow(tmp_path: Path, exc: BaseException) -> None:
    session, page = make_session(tmp_path, make_project())
    page.evaluate = _boom(exc)  # type: ignore[method-assign]
    with pytest.raises(type(exc)):
        evidence.settle_for_capture(session, "probe", None)


# -- the stage handlers ------------------------------------------------------------------------

def _crawl(tmp_path: Path, patch) -> object:
    project = make_project()
    session, page = make_session(tmp_path, project)
    patch(session, page)
    store = ProjectStore("demo", tmp_path)
    grant_crawl_approval(store, project)
    return run_crawl(project, session, store, observer=PageObserver())


@pytest.mark.parametrize("exc", BOOM, ids=IDS)
def test_capture_does_not_swallow_resource_exhaustion(tmp_path: Path, exc: BaseException) -> None:
    """A screenshot that cannot be written because the disk is full ends the crawl `aborted`."""
    crawl = _crawl(tmp_path, lambda _s, page: setattr(page, "screenshot", _boom(exc)))
    assert crawl.status is CrawlStatus.ABORTED  # type: ignore[attr-defined]
    reason = crawl.stop_reason or ""  # type: ignore[attr-defined]
    assert type(exc).__name__ in reason and re.search(r"at \S+\.py:\d+ in \w+", reason), reason


def test_capture_still_files_an_ordinary_screenshot_failure_as_evidence(tmp_path: Path) -> None:
    crawl = _crawl(tmp_path, lambda _s, page: setattr(page, "screenshot",
                                                      _boom(RuntimeError("compositor"))))
    assert crawl.status is not CrawlStatus.ABORTED  # type: ignore[attr-defined]
    assert crawl.tool_failures > 0  # type: ignore[attr-defined]


def test_the_seed_goto_resource_exhaustion_names_its_frame(tmp_path: Path) -> None:
    def patch(_session: object, page: object) -> None:
        page.goto = _boom(MemoryError())  # type: ignore[attr-defined]

    crawl = _crawl(tmp_path, patch)
    reason = crawl.stop_reason or ""  # type: ignore[attr-defined]
    assert crawl.status is CrawlStatus.ABORTED  # type: ignore[attr-defined]
    assert "could not open base_url" not in reason
    assert "MemoryError" in reason and re.search(r"at \S+\.py:\d+ in \w+", reason), reason


def test_the_login_precheck_does_not_swallow_resource_exhaustion() -> None:
    rt = SimpleNamespace(session=SimpleNamespace(goto=_boom(MemoryError())),
                         bounds=SimpleNamespace(settle_ms=1), login_precheck_error=None)
    with pytest.raises(MemoryError):
        explore._already_past_login(rt, "https://app.test/login")  # type: ignore[arg-type]
    rt.session.goto = _boom(TimeoutError("slow"))
    assert explore._already_past_login(rt, "https://app.test/login") is False  # type: ignore[arg-type]
    assert "TimeoutError" in rt.login_precheck_error


def test_observed_signature_does_not_swallow_resource_exhaustion(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(explore_status, "observe", _boom(MemoryError()))
    with pytest.raises(MemoryError):
        explore_status.observed_signature(object())
    monkeypatch.setattr(explore_status, "observe", _boom(RuntimeError("detached")))
    assert explore_status.observed_signature(object()) == (None, "RuntimeError: detached")


@pytest.mark.parametrize("exc", BOOM, ids=IDS)
def test_persisting_a_typed_value_does_not_swallow_a_full_disk(
    exc: BaseException, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(explore_replay.explore_summary, "scrubbed", lambda _rt, rec: rec)
    filed: list[str] = []
    monkeypatch.setattr(explore_node, "add_issue",
                        lambda _rt, _n, _k, detail, **_kw: filed.append(detail))
    el = ElementRef(role="textbox", name="Name", selector="input.a", tag="input")
    rt = SimpleNamespace(crawl=SimpleNamespace(id="c1"),
                         store=SimpleNamespace(add_typed_value=_boom(exc)))
    with pytest.raises(type(exc)):
        explore_replay._persist(rt, "n1", el, explore_replay.Action.FILL, "v")  # type: ignore[arg-type]
    rt.store.add_typed_value = _boom(RuntimeError("locked"))
    explore_replay._persist(rt, "n1", el, explore_replay.Action.FILL, "v")  # type: ignore[arg-type]
    assert filed and "typed value not recorded" in filed[0]


# -- the guard: no new unguarded broad handler -------------------------------------------------

# (file, function) -> why swallowing every Exception there cannot hide a session resource error.
ALLOWED = {
    ("stages/explore.py", "run_crawl"): "the crash handler itself: it records crash_reason",
    ("stages/explore_guidance.py", "order"): "G4: a model-side failure, no session call",
    ("stages/explore_guidance.py", "_persona"): "reads a stored graph, no session call",
    ("stages/explore_guidance_payload.py", "href_path"): "parses a URL string, no session call",
    ("stages/explore_incremental.py", "load_index"): "loads the stored persona, no session call",
    ("stages/explore_runtime.py", "browser_is_dead"): "X24 probe: a probe that fails is dead",
    ("stages/explore_typing.py", "_redactor"): "builds the redactor, no session call",
    ("stages/explore_typing.py", "_budget_s"): "reads the wall clock, no session call",
    ("browser/evidence.py", "screenshot"): "re-raises everything but the one CDP compositor race",
    ("browser/assertions.py", "met"): "assertion reads for run_case: unmet is fail-safe",
    ("browser/assertions.py", "_page_url"): "assertion read for run_case",
    ("browser/assertions.py", "body_text"): "assertion read for run_case",
}
GUARDED_FILES = ["stages/explore*.py", "browser/evidence.py", "browser/assertions.py",
                 "browser/session.py"]


def _unguarded_handlers() -> set[tuple[str, str]]:
    found: set[tuple[str, str]] = set()
    for pattern in GUARDED_FILES:
        for path in sorted(SRC.glob(pattern)):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for func in ast.walk(tree):
                if not isinstance(func, ast.FunctionDef | ast.AsyncFunctionDef):
                    continue
                for node in ast.walk(func):
                    if not (isinstance(node, ast.ExceptHandler)
                            and isinstance(node.type, ast.Name) and node.type.id == "Exception"):
                        continue
                    names = {n.id for n in ast.walk(node) if isinstance(n, ast.Name)}
                    if not names & {"raise_if_exhausted", "is_resource_exhaustion"}:
                        found.add((path.relative_to(SRC).as_posix(), func.name))
    return found


def test_every_broad_handler_is_guarded_or_listed() -> None:
    found = _unguarded_handlers()
    assert found <= set(ALLOWED), f"an `except Exception` without raise_if_exhausted: " \
                                  f"{sorted(found - set(ALLOWED))}"
    stale = set(ALLOWED) - found
    assert not stale, f"ALLOWED lists a handler that no longer exists or is now guarded: {stale}"
