"""X19/X20, the crawl side: AI-written form values reach a real typed walk.

A stubbed provider and the fake site; no model, no browser. `synthetic_values.form_values` (the
value side) is judged in `test_synthetic_form_values.py`; here the walk must call it ONCE per
form, type what it returns (post-guard), skip a `None` field with no edge, cache per crawl on
disk, and never stop because of the model. Contract: qa/contracts/explore.md X19, X20.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import crawl_fake
import pytest
from crawl_fake import grant_crawl_approval, make_project, make_session
from synthetic_form_support import StubProvider, reply

from autotester.browser.observe import PageObserver
from autotester.schema.crawl import CrawlBounds, SafetyPolicy
from autotester.schema.enums import Action, WritePolicy
from autotester.stages import explore_replay
from autotester.stages import synthetic_values as sv
from autotester.stages.explore import run_crawl
from autotester.store.project_store import ProjectStore

TYPED = SafetyPolicy(write_policy=WritePolicy.TEST_ACCOUNT, synthetic_typing=True)
NAME = {"role": "textbox", "name": "Display name", "selector": "input.displayname",
        "tag": "input", "placeholder": "Your name", "maxlength": 40}
BIO = {"role": "textbox", "name": "Bio", "selector": "input.bio", "tag": "input"}
GRADE = {"role": "combobox", "name": "Grade", "selector": "select.grade", "tag": "select",
         "options": ["Grade A", "Grade B"]}
EMAIL = {"role": "textbox", "name": "Email", "selector": "input.email", "tag": "input",
         "type": "email"}
PHONE = {"role": "textbox", "name": "Mobile", "selector": "input.mobile", "tag": "input",
         "type": "tel"}


def _site(*fields: dict[str, Any], second_screen: bool = False) -> dict[str, list[dict[str, Any]]]:
    home = [{"role": "link", "name": "Settings", "selector": "a.settings", "href": "/settings"}]
    site: dict[str, list[dict[str, Any]]] = {"https://app.test/settings": list(fields)}
    if second_screen:  # the same form on a second screen: a different node, the same field set
        home.append({"role": "link", "name": "Profile", "selector": "a.profile",
                     "href": "/profile"})
        site["https://app.test/profile"] = list(fields)
    return {"https://app.test/": home, **site}


def _walk(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, site: dict[str, Any],
          provider: StubProvider | None, *, policy: SafetyPolicy = TYPED,
          crawl_id: str | None = None, hook: Callable[[Any], None] | None = None,
          ) -> tuple[Any, ProjectStore, Any]:
    monkeypatch.setattr(crawl_fake, "SITE", site)
    monkeypatch.setattr(crawl_fake, "CLICK_TARGETS", {})
    project = make_project(WritePolicy.TEST_ACCOUNT)
    session, page = make_session(tmp_path, project)
    for url, elements in site.items():
        page.fillable[url] = {e["selector"] for e in elements if e["role"] != "link"}
    if hook:
        hook(session)
    store = ProjectStore("demo", tmp_path)
    grant_crawl_approval(store, project)
    crawl = run_crawl(project, session, store, observer=PageObserver(), policy=policy,
                      values_provider=provider, crawl_id=crawl_id)
    return crawl, store, page


# -- X19(b): one call per form, in a real walk ------------------------------------------------

def test_one_provider_call_per_form_and_its_values_are_typed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    provider = StubProvider(reply=reply("Jane Roe", "Hello there", "Grade B"))

    crawl, _store, page = _walk(tmp_path, monkeypatch, _site(NAME, BIO, GRADE), provider)

    assert provider.calls == 1, "one provider.act per form, never per field"
    assert page.fills == [("input.displayname", "Jane Roe"), ("input.bio", "Hello there")]
    assert page.selects == [("select.grade", "Grade B")]
    assert "Display name" in provider.prompts[0] and "Your name" in provider.prompts[0]
    assert crawl.stop_reason == "frontier empty"


def test_a_none_field_is_not_typed_and_records_no_edge(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """An email field whose `maxlength` (10) leaves no room for `@autotester.invalid` is skipped."""
    capped = {**EMAIL, "maxlength": 10}
    provider = StubProvider(reply=reply("Jane Roe", "jane@gmail.com", "Hello there"))

    crawl, store, page = _walk(tmp_path, monkeypatch, _site(NAME, capped, BIO), provider)

    assert [s for s, _ in page.fills] == ["input.displayname", "input.bio"]
    typed_edges = [e for e in store.list_edges(crawl.id)
                   if e.action in (Action.FILL, Action.SELECT)]
    assert {e.target for e in typed_edges} == {"input.displayname", "input.bio"}


def test_an_empty_combobox_reply_means_the_first_option_as_before(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    provider = StubProvider(reply=reply("Jane Roe", "Hello there", "not an option"))

    _crawl, _store, page = _walk(tmp_path, monkeypatch, _site(NAME, BIO, GRADE), provider)

    assert page.selects == [("select.grade", "grade-a")]  # the fake's first real option


# -- X19(a)/(e): default unchanged, every failure a fallback -----------------------------------

def test_no_provider_types_the_rule_values_byte_for_byte(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    _crawl, _store, page = _walk(tmp_path, monkeypatch, _site(NAME, BIO), None)

    assert page.fills == [
        ("input.displayname", sv.synthetic_value("Display name", "input.displayname", "textbox")),
        ("input.bio", sv.synthetic_value("Bio", "input.bio", "textbox"))]


def test_a_provider_error_still_types_the_rule_values_and_never_stops_the_crawl(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    broken = StubProvider(exc=RuntimeError("model down"))

    crawl, _store, page = _walk(tmp_path, monkeypatch, _site(NAME, BIO), broken)

    assert broken.calls == 1
    assert page.fills == [
        ("input.displayname", sv.synthetic_value("Display name", "input.displayname", "textbox")),
        ("input.bio", sv.synthetic_value("Bio", "input.bio", "textbox"))]
    assert crawl.stop_reason == "frontier empty"


def test_typing_off_never_calls_the_provider(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    provider = StubProvider(reply=reply("Jane Roe", "Hello there"))
    read_only = SafetyPolicy(write_policy=WritePolicy.READ_ONLY)

    _crawl, _store, page = _walk(tmp_path, monkeypatch, _site(NAME, BIO), provider,
                                 policy=read_only)

    assert provider.calls == 0 and page.fills == []


# -- X20(d): the per-crawl cache, on disk ---------------------------------------------------

def test_a_repeated_form_makes_no_second_call_and_the_cache_is_plain_json_on_disk(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    provider = StubProvider(reply=reply("Jane Roe", "Hello there"))

    crawl, store, page = _walk(
        tmp_path, monkeypatch, _site(NAME, BIO, second_screen=True), provider)

    assert provider.calls == 1, "the second screen has the same field set: a cache hit"
    assert page.fills[:2] == [("input.displayname", "Jane Roe"), ("input.bio", "Hello there")]
    assert page.fills[2:] == page.fills[:2], "identical values on the second occurrence"
    saved = json.loads((store.paths.crawl_dir(crawl.id) / "form_values.json").read_text("utf-8"))
    assert list(saved["entries"].values()) == [["Jane Roe", "Hello there"]]


def test_a_cache_file_from_an_earlier_run_of_the_crawl_makes_the_next_visit_call_free(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    first = StubProvider(reply=reply("Jane Roe", "Hello there"))
    _walk(tmp_path, monkeypatch, _site(NAME, BIO), first, crawl_id="crawl_FIXED")
    second = StubProvider(reply=reply("Someone Else", "Different"))

    _crawl, _store, page = _walk(tmp_path, monkeypatch, _site(NAME, BIO), second,
                                 crawl_id="crawl_FIXED")

    assert first.calls == 1 and second.calls == 0
    assert page.fills[0] == ("input.displayname", "Jane Roe")


def test_a_damaged_cache_file_is_ignored_not_fatal(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    folder = ProjectStore("demo", tmp_path).paths.crawl_dir("crawl_BAD")
    folder.mkdir(parents=True)
    (folder / "form_values.json").write_text("{ not json", "utf-8")
    provider = StubProvider(reply=reply("Jane Roe", "Hello there"))

    crawl, _store, page = _walk(tmp_path, monkeypatch, _site(NAME, BIO), provider,
                                crawl_id="crawl_BAD")

    assert provider.calls == 1 and page.fills[0] == ("input.displayname", "Jane Roe")
    assert crawl.stop_reason == "frontier empty"


# -- X20(a)-(e): what is typed is recorded post-guard ----------------------------------------

def test_the_per_edge_record_holds_the_post_guard_value_never_the_raw_reply(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    recorded: list[str] = []
    real = explore_replay.record

    def spy(rt: Any, node_id: str, element: Any, action: Action, value: str) -> None:
        recorded.append(value)
        real(rt, node_id, element, action, value)

    monkeypatch.setattr(explore_replay, "record", spy)
    provider = StubProvider(reply=reply("Jane Roe", "jane@gmail.com"))

    crawl, store, page = _walk(tmp_path, monkeypatch, _site(NAME, EMAIL), provider)

    assert page.fills == [("input.displayname", "Jane Roe"),
                          ("input.email", "jane@autotester.invalid")]
    assert recorded == ["Jane Roe", "jane@autotester.invalid"]
    on_disk = "".join(p.read_text("utf-8") for p in store.paths.crawl_dir(crawl.id).glob("*.jsonl"))
    assert "gmail" not in on_disk


def test_a_phone_field_keeps_its_own_value_and_that_value_never_leaves_memory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    provider = StubProvider(reply=reply("Jane Roe"))

    def own_value(session: Any) -> None:
        session.field_value = lambda selector: "9123456789"

    crawl, store, page = _walk(tmp_path, monkeypatch, _site(NAME, PHONE), provider, hook=own_value)

    assert ("input.mobile", "9123456789") in page.fills
    assert "9123456789" not in provider.prompts[0], "X19(c): an existing value is never sent"
    assert ("input.displayname", "Jane Roe") in page.fills
    files = [*store.paths.crawl_dir(crawl.id).glob("*"), *store.paths.crawl_summaries_dir.glob("*")]
    assert files, "the crawl wrote its artifacts"
    assert not [f.name for f in files if f.is_file() and "9123456789" in f.read_text("utf-8")]


def test_a_phone_field_with_no_value_is_typed_zeros(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    provider = StubProvider(reply=reply("Jane Roe"))

    _crawl, _store, page = _walk(tmp_path, monkeypatch, _site(NAME, PHONE), provider)

    assert ("input.mobile", "0000000000") in page.fills


def test_the_bounds_a_crawl_with_a_provider_still_respects(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """X19(f): the provider changes values only, never which bound fires."""
    provider = StubProvider(reply=reply("Jane Roe", "Hello there"))
    crawl, _store, _page = _walk(tmp_path, monkeypatch, _site(NAME, BIO), provider)
    assert crawl.status.value == "completed"
    assert CrawlBounds().stop_after_no_new == 0
