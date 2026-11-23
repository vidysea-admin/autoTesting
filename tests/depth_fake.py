"""A scriptable fake page for the crawl-depth (X28) tests -- not a test module.

`crawl_fake.FakeSitePage` serves a fixed table; X28 needs a page with STATE (an overlay that is
open or closed, typed values that a reload clears, a server that records what a form carried).
`DepthPage` keeps `state` and `values`, reset on every real navigation (goto / back) the way a
reload resets a page, and records every request a submit would have sent in `requests`.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

from crawl_fake import (
    FakeLocator,
    FakeSitePage,
    _element,
    grant_crawl_approval,
    make_project,
    make_session,
)

from autotester.browser.observe import PageObserver
from autotester.schema.crawl import CrawlBounds, SafetyPolicy
from autotester.schema.enums import WritePolicy
from autotester.stages.explore import run_crawl
from autotester.store.project_store import ProjectStore

Elements = Callable[["DepthPage"], list[dict[str, Any]]]
Effect = Callable[["DepthPage"], None]


class DepthLocator(FakeLocator):
    def click(self) -> None:
        self.page.clicks.append(self.selector)
        effect = self.page.effects.get(self.selector)
        if effect:
            effect(self.page)

    def fill(self, value: str) -> None:
        self.page.fills.append((self.selector, value))
        self.page.values[self.selector] = value
        effect = self.page.fill_effects.get(self.selector)
        if effect:
            effect(self.page)

    def select_option(self, value: str) -> None:
        self.page.selects.append((self.selector, value))
        self.page.values[self.selector] = value


class DepthPage(FakeSitePage):
    """`screens`: url -> elements; `effects`: selector -> what a click does; `fill_effects`:
    selector -> what typing into it does. `submit(name)` records a form POST with the values."""

    def __init__(self, screens: dict[str, Elements], effects: dict[str, Effect] | None = None,
                 start: str = "https://app.test/") -> None:
        super().__init__(start)
        self.screens, self.effects = screens, effects or {}
        self.fill_effects: dict[str, Effect] = {}
        self.state: dict[str, Any] = {}
        self.values: dict[str, str] = {}
        self.requests: list[tuple[str, dict[str, str]]] = []
        self.back_to: str | None = None  # a back step that lands here, whatever the history says

    def locator(self, selector: str) -> DepthLocator:
        return DepthLocator(self, selector)

    def _fresh(self) -> None:
        self.state, self.values = {}, {}  # a reload shows the page as served, fields empty

    def visit(self, url: str) -> None:
        super().visit(url)
        self._fresh()

    def go_back(self, wait_until: str = "") -> None:
        super().go_back(wait_until)
        if self.back_to:
            self.url = self.back_to
        self._fresh()

    def submit(self, name: str, *fields: str) -> None:
        """The server's record: a form `name` arrived carrying the current value of each field."""
        self.requests.append((name, {f: self.values.get(f, "") for f in fields}))

    def evaluate(self, script: str) -> list[dict[str, Any]]:
        make = self.screens.get(self.url)
        return [_element(raw) for raw in (make(self) if make else [])]


def crawl_page(tmp_path: Path, page: DepthPage, *, bounds: CrawlBounds | None = None,
               policy: SafetyPolicy | None = None,
               write_policy: WritePolicy = WritePolicy.READ_ONLY,
               store: ProjectStore | None = None) -> tuple[Any, ProjectStore, DepthPage]:
    tmp_path.mkdir(parents=True, exist_ok=True)
    write_policy = policy.write_policy if policy else write_policy
    project = make_project(write_policy)
    session, _unused = make_session(tmp_path, project)
    session._page = page
    store = store or ProjectStore("demo", tmp_path)
    bounds = bounds or CrawlBounds()
    grant_crawl_approval(store, project, bounds)
    crawl = run_crawl(project, session, store, observer=PageObserver(), bounds=bounds,
                      policy=policy or SafetyPolicy(write_policy=write_policy))
    return crawl, store, page


def typing_policy(write_policy: WritePolicy = WritePolicy.TEST_ACCOUNT) -> SafetyPolicy:
    return SafetyPolicy(write_policy=write_policy, synthetic_typing=True)
