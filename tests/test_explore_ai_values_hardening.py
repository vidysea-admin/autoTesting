"""X19/X20 at crawl level (V6, V7, V9, V10): a redactor that cannot be built, a stop that latches
during the model call, the per-edge record on disk, model-free branching, the hostile-provider
sweep and the payload checks run through a real walk. Stubs only; no model, no browser.

Contract: qa/contracts/explore.md X19(c), X19(f), X20(e) and the X20 Verify line, X12.
"""

from __future__ import annotations

import re
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import crawl_fake
import pytest
from crawl_fake import grant_crawl_approval, make_project, make_session
from synthetic_form_support import StubProvider, reply
from test_explore_ai_values import BIO, EMAIL, GRADE, NAME, PHONE, TYPED, _site

from autotester.browser.observe import PageObserver
from autotester.core.redact import Redactor
from autotester.schema.crawl import CrawlBounds
from autotester.schema.enums import Action, WritePolicy
from autotester.schema.screen_graph import ElementRef
from autotester.stages import explore_replay, explore_typing
from autotester.stages import synthetic_values as sv
from autotester.stages.explore import run_crawl
from autotester.store.project_store import ProjectStore


def _run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, site: dict[str, Any],
         provider: StubProvider | None, *, bounds: CrawlBounds | None = None,
         clock: Any = None, hook: Any = None) -> tuple[Any, ProjectStore, Any]:
    monkeypatch.setattr(crawl_fake, "SITE", site)
    monkeypatch.setattr(crawl_fake, "CLICK_TARGETS", {})
    tmp_path.mkdir(parents=True, exist_ok=True)
    project = make_project(WritePolicy.TEST_ACCOUNT)
    session, page = make_session(tmp_path, project)
    for url, elements in site.items():
        page.fillable[url] = {e["selector"] for e in elements if e["role"] != "link"}
    if hook:
        hook(session)
    store = ProjectStore("demo", tmp_path)
    bounds = bounds or CrawlBounds()
    grant_crawl_approval(store, project, bounds)
    kw = {"clock": clock} if clock else {}
    crawl = run_crawl(project, session, store, observer=PageObserver(), policy=TYPED,
                      bounds=bounds, values_provider=provider, **kw)
    return crawl, store, page


# -- V6: a redactor that cannot be built never raises out of the form plan ---------------------

def _rt(provider: StubProvider, redactor: Any, **kw: Any) -> SimpleNamespace:
    secrets = SimpleNamespace(redactor=redactor)
    return SimpleNamespace(values_provider=provider, value_cache={}, store=None, crawl=None,
                           session=SimpleNamespace(secrets=secrets), bounds=CrawlBounds(),
                           clock=lambda: 0.0, started=0.0, **kw)


def test_a_redactor_that_cannot_be_built_means_rule_values_and_no_model_call():
    def broken() -> Redactor:
        raise OSError(".env unreadable")

    provider = StubProvider(reply=reply("Jane Roe"))
    el = ElementRef(role="textbox", name="Display name", selector="input.displayname", tag="input")
    node = SimpleNamespace(elements=[el], title="T", id="n1", url_template="")

    plan = explore_typing._form_plan(_rt(provider, broken), node)  # type: ignore[arg-type]

    assert provider.calls == 0
    assert plan == {0: sv.synthetic_value("Display name", "input.displayname", "textbox")}


def test_the_model_call_gets_twenty_seconds_or_what_the_wall_clock_has_left():
    rt = _rt(None, None)  # type: ignore[arg-type]
    assert explore_typing._budget_s(rt) == 20.0  # type: ignore[arg-type]
    rt.bounds, rt.clock = CrawlBounds(wall_clock_s=100), lambda: 95.0
    assert explore_typing._budget_s(rt) == 5.0  # type: ignore[arg-type]
    rt.clock = lambda: 500.0
    assert explore_typing._budget_s(rt) == 0.0  # type: ignore[arg-type]


# -- V7: no fill fires after a bound latched during the model call ----------------------------

def test_no_fill_fires_when_the_wall_clock_ran_out_during_the_model_call(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    now = [0.0]

    class SlowModel(StubProvider):
        def act(self, *args: Any, **kw: Any) -> Any:
            now[0] += 1000.0  # the crawl's own clock: the call took far longer than the bound
            return super().act(*args, **kw)

    provider = SlowModel(reply=reply("Jane Roe", "Hello there"))

    crawl, _store, page = _run(tmp_path, monkeypatch, _site(NAME, BIO), provider,
                               bounds=CrawlBounds(wall_clock_s=100), clock=lambda: now[0])

    assert provider.calls == 1
    assert page.fills == [], "X4: no FILL once any bound latched"
    assert crawl.stop_reason == "wall_clock_s"


# -- V9: each typed edge records its post-guard value on disk ---------------------------------

def test_the_per_edge_record_is_on_disk_post_guard_and_reads_back(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    provider = StubProvider(reply=reply("Jane Roe", "jane@gmail.com"))

    def own_value(session: Any) -> None:
        session.field_value = lambda selector: "9123456789"

    crawl, store, page = _run(tmp_path, monkeypatch, _site(NAME, EMAIL, PHONE), provider,
                              hook=own_value)

    records = store.list_typed_values(crawl.id)
    assert [(r.selector, r.action, r.value) for r in records] == [
        ("input.displayname", Action.FILL, "Jane Roe"),
        ("input.email", Action.FILL, "jane@autotester.invalid"),
        ("input.mobile", Action.FILL, explore_replay.PHONE_MARKER)]
    assert ("input.mobile", "9123456789") in page.fills
    folder = store.paths.crawl_dir(crawl.id)
    assert (folder / "typed_values.jsonl").is_file()
    blob = "".join(f.read_text("utf-8") for f in folder.glob("*.jsonl"))
    assert "gmail" not in blob, "the records hold the guarded value, never the raw reply"
    every = [*folder.glob("*"), *store.paths.crawl_summaries_dir.glob("*")]
    assert not [f.name for f in every if f.is_file() and "9123456789" in f.read_text("utf-8")]


def test_a_select_is_recorded_with_the_option_that_was_picked(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    provider = StubProvider(reply=reply("Jane Roe", "Grade B"))

    crawl, store, _page = _run(tmp_path, monkeypatch, _site(NAME, GRADE), provider)

    assert [(r.action, r.value) for r in store.list_typed_values(crawl.id)] == [
        (Action.FILL, "Jane Roe"), (Action.SELECT, "Grade B")]


def test_a_crawl_that_typed_nothing_has_no_record_to_load(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    crawl, store, _page = _run(tmp_path, monkeypatch, _site(), None)
    assert store.list_typed_values(crawl.id) == []


# -- V10(a): X19(f) and X12, the walk does not depend on what the model said -------------------

def _nav_site() -> dict[str, list[dict[str, Any]]]:
    site = _site(NAME, BIO)
    site["https://app.test/after"] = [{"role": "button", "name": "Next", "selector": "button.next"}]
    return site


def _shape(crawl: Any, store: ProjectStore) -> tuple[Any, ...]:
    edges = store.list_edges(crawl.id)
    return (sorted(n.url_template for n in store.list_nodes(crawl.id)),
            sorted(Counter(str(e.outcome) for e in edges).items()),
            crawl.denied, crawl.stop_reason, crawl.actions)


@pytest.mark.parametrize("bad", [
    StubProvider(reply={"x": 1}), StubProvider(exc=RuntimeError("model down"))],
    ids=["garbage", "raising"])
def test_the_same_walk_with_a_valid_garbage_or_raising_provider_reaches_the_same_places(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, bad: StubProvider,
) -> None:
    monkeypatch.setattr(crawl_fake, "FILL_TARGETS", {"input.bio": "https://app.test/after"})
    good = StubProvider(reply=reply("Jane Roe", "Hello there"))

    reference = _run(tmp_path / "good", monkeypatch, _nav_site(), good)
    other = _run(tmp_path / "bad", monkeypatch, _nav_site(), bad)

    assert good.calls == 1 and bad.calls >= 1
    assert any("after" in t for t in _shape(*reference[:2])[0]), "the fill reached a second screen"
    assert _shape(*other[:2]) == _shape(*reference[:2])


# -- V10(b): the X20 Verify sweep over a stubbed crawl with a hostile provider -----------------

def test_a_hostile_provider_cannot_put_a_foreign_address_a_number_or_a_long_value_on_a_page(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    short = {**NAME, "maxlength": 12}
    mail = {**EMAIL, "maxlength": 40}
    hostile = reply("x" * 500, "mail jane@gmail.com or +91 98765 43210 at http://evil.example/p",
                    "9876543210")
    limits = {"input.displayname": 12, "input.email": 40}

    def own_value(session: Any) -> None:
        session.field_value = lambda selector: ""

    crawl, store, page = _run(tmp_path, monkeypatch, _site(short, BIO, mail, PHONE),
                              StubProvider(reply=hostile), hook=own_value)

    typed = [*page.fills, *page.selects]
    assert len(typed) == 4
    records = [(r.selector, r.value) for r in store.list_typed_values(crawl.id)]
    assert len(records) == 4
    for where in (typed, records):
        for selector, value in where:
            if value == explore_replay.PHONE_MARKER:
                assert selector == "input.mobile"
                continue
            assert all(m.group(1).lower() == "autotester.invalid"
                       for m in re.finditer(r"@([\w.\-]+)", value)), (selector, value)
            assert len(value) <= limits.get(selector, 10_000), (selector, value)
            assert "evil" not in value and "<" not in value
            if selector == "input.mobile":
                assert value == "0000000000"
            elif selector != "input.email":
                assert set(re.sub(r"\D", "", value)) <= {"0"}, (selector, value)
    assert crawl.stop_reason == "frontier empty"


# -- V10(c): X19(c) through a real walk ------------------------------------------------------

def test_a_current_value_the_page_body_and_a_secret_never_reach_the_prompt(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    site = _site(NAME, {"role": "textbox", "name": "Token", "selector": "input.tok",
                        "tag": "input", "field_label": "Token {{SECRET:K}}"},
                 {"role": "link", "name": "BODY-TEXT-456", "selector": "a.body", "href": "/x"})

    def prefilled(session: Any) -> None:
        session.field_value = lambda selector: "EXISTING-VALUE-123"
        session.secrets.redactor = lambda: Redactor({"K": "hunter2"})

    provider = StubProvider(reply=reply("Jane Roe"))
    _crawl, _store, _page = _run(tmp_path, monkeypatch, site, provider, hook=prefilled)

    assert provider.calls == 1
    for banned in ("EXISTING-VALUE-123", "BODY-TEXT-456", "{{SECRET", "hunter2"):
        assert banned not in provider.prompts[0], banned


def test_a_label_equal_to_a_resolved_secret_keeps_the_model_out_and_types_rule_values(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    leaky = {"role": "textbox", "name": "Nickname", "selector": "input.nick", "tag": "input",
             "field_label": "hunter2"}

    def real_redactor(session: Any) -> None:
        session.secrets.redactor = lambda: Redactor({"K": "hunter2"})

    provider = StubProvider(reply=reply("Jane Roe", "Nick"))
    crawl, _store, page = _run(tmp_path, monkeypatch, _site(NAME, leaky), provider,
                               hook=real_redactor)

    assert provider.calls == 0
    assert page.fills == [
        ("input.displayname", sv.synthetic_value("Display name", "input.displayname", "textbox")),
        ("input.nick", sv.synthetic_value("Nickname", "input.nick", "textbox"))]
    assert crawl.stop_reason == "frontier empty"
