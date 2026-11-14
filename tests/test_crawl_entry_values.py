"""The two crawl entry points hand `run_crawl` its typed-value provider, and the CLI carries the
two new bounds (X19(a), X22(a), X25(a); D-135, D-136).

No browser, key or network: `BrowserSession` and `run_crawl` are stand-ins that record what they
were given, and the provider factory is a fake. Contract: qa/contracts/explore.md.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from typer.testing import CliRunner

from autotester import providers
from autotester.cli import app as cli_app
from autotester.providers.base import ProviderError
from autotester.schema.crawl import Crawl
from autotester.schema.enums import WritePolicy
from autotester.schema.project import Project
from autotester.stages import synthetic_values
from autotester.store.project_store import ProjectStore
from autotester.ui.app import app as ui_app

runner = CliRunner()


class FakeProvider:
    """A provider that can serve a call; the crawl is stubbed, so no call is ever made."""

    def available(self) -> bool:
        return True


class OfflineProvider(FakeProvider):
    def available(self) -> bool:
        return False


@pytest.fixture
def root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv("AUTOTESTER_ROOT", str(tmp_path))
    store = ProjectStore("demo", tmp_path)
    store.save_project(Project(
        slug="demo", name="Demo", base_url="https://demo.test/", allowed_domains=["demo.test"],
        write_policy=WritePolicy.TEST_ACCOUNT, crawl_typing=True))
    return tmp_path


@pytest.fixture
def seen(root: Path, monkeypatch: pytest.MonkeyPatch) -> dict[str, object]:
    """What the entry points handed over: the pre-flight's bounds and policy, the run's kwargs."""
    got: dict[str, object] = {}

    class Session:
        def __init__(self, *_a: object, **_k: object) -> None: pass
        def __enter__(self) -> Session: return self
        def __exit__(self, *_a: object) -> None: pass

    def preflight(_p: object, _s: object, bounds: object, **kw: object) -> None:
        got["preflight"] = (bounds, kw.get("policy"))

    def run(_p: object, _s: object, _st: object, **kwargs: object) -> Crawl:
        got["run"] = kwargs
        return Crawl(project="demo", id=str(kwargs["crawl_id"]))

    monkeypatch.setattr("autotester.browser.session.BrowserSession", Session)
    monkeypatch.setattr("autotester.stages.explore_consent.require_consent", preflight)
    monkeypatch.setattr("autotester.stages.explore.run_crawl", run)
    return got


def _provider_is(monkeypatch: pytest.MonkeyPatch, provider: object) -> list[tuple[object, object]]:
    asked: list[tuple[object, object]] = []

    def for_role(project: object = None, role: object = "judge") -> object:
        asked.append((project, role))
        if isinstance(provider, Exception):
            raise provider
        return provider

    monkeypatch.setattr(providers, "for_role", for_role)
    return asked


# -- X22(a) / X25(a): the two flags reach CrawlBounds --------------------------------

def test_both_new_flags_reach_the_crawl_bounds(
    seen: dict[str, object], monkeypatch: pytest.MonkeyPatch,
) -> None:
    _provider_is(monkeypatch, FakeProvider())

    result = runner.invoke(cli_app, ["explore", "demo", "--stop-after-no-new", "17",
                                     "--min-free-memory-mb", "2500"])

    assert result.exit_code == 0, result.output
    bounds, _policy = seen["preflight"]  # type: ignore[misc]
    assert (bounds.stop_after_no_new, bounds.min_free_memory_mb) == (17, 2500)
    assert seen["run"]["bounds"] is bounds  # type: ignore[index]


def test_the_two_flags_default_to_off(
    seen: dict[str, object], monkeypatch: pytest.MonkeyPatch,
) -> None:
    _provider_is(monkeypatch, FakeProvider())

    runner.invoke(cli_app, ["explore", "demo"])

    bounds, _policy = seen["preflight"]  # type: ignore[misc]
    assert (bounds.stop_after_no_new, bounds.min_free_memory_mb) == (0, 0)


# -- X19(a): the provider reaches run_crawl from both entry points -------------------

def test_the_cli_hands_run_crawl_the_projects_agent_provider_and_the_policy(
    seen: dict[str, object], monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = FakeProvider()
    asked = _provider_is(monkeypatch, fake)

    result = runner.invoke(cli_app, ["explore", "demo"])

    assert result.exit_code == 0, result.output
    run = seen["run"]
    assert run["values_provider"] is fake  # type: ignore[index]
    assert run["policy"].synthetic_typing is True  # type: ignore[index]
    assert [role for _p, role in asked] == ["agent"]
    assert asked[0][0].slug == "demo"  # type: ignore[attr-defined]


def test_the_ui_route_hands_run_crawl_the_projects_agent_provider_and_the_policy(
    seen: dict[str, object], monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = FakeProvider()
    asked = _provider_is(monkeypatch, fake)

    response = TestClient(ui_app).post("/projects/demo/explore", follow_redirects=False)

    assert response.status_code == 303
    run = seen["run"]
    assert run["values_provider"] is fake  # type: ignore[index]
    assert run["policy"].synthetic_typing is True  # type: ignore[index]
    assert [role for _p, role in asked] == ["agent"]


# -- X19(a)/(e): no provider, the crawl still starts on rule values -------------------

@pytest.mark.parametrize("provider", [OfflineProvider(), ProviderError("no model")], ids=repr)
def test_with_no_usable_provider_the_cli_crawl_still_starts(
    seen: dict[str, object], monkeypatch: pytest.MonkeyPatch, provider: object,
) -> None:
    _provider_is(monkeypatch, provider)

    result = runner.invoke(cli_app, ["explore", "demo"])

    assert result.exit_code == 0, result.output
    assert seen["run"]["values_provider"] is None  # type: ignore[index]
    assert seen["run"]["policy"].synthetic_typing is True  # type: ignore[index]


@pytest.mark.parametrize("provider", [OfflineProvider(), ProviderError("no model")], ids=repr)
def test_with_no_usable_provider_the_ui_crawl_still_starts(
    seen: dict[str, object], monkeypatch: pytest.MonkeyPatch, provider: object,
) -> None:
    _provider_is(monkeypatch, provider)

    response = TestClient(ui_app).post("/projects/demo/explore", follow_redirects=False)

    assert response.status_code == 303
    assert seen["run"]["values_provider"] is None  # type: ignore[index]


def test_values_provider_is_the_one_helper_both_entry_points_use(
    root: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = FakeProvider()
    asked = _provider_is(monkeypatch, fake)
    project = ProjectStore("demo", root).load_project()

    assert synthetic_values.values_provider(project) is fake
    assert asked == [(project, "agent")]
