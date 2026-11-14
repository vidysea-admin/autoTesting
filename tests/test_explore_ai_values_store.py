"""X20(d)/(b): the cache file's store round trip, a failed save, and the one current-value read."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from synthetic_form_support import StubProvider, reply
from test_explore_ai_values import BIO, NAME, _site, _walk

from autotester.browser.evidence import EvidenceMixin
from autotester.schema.enums import IssueKind
from autotester.schema.screen_graph import ElementRef, FormField, FormValueCache
from autotester.store.project_store import ProjectStore


def test_form_values_round_trip_and_a_missing_or_broken_file_is_empty(tmp_path: Path) -> None:
    store = ProjectStore("demo", tmp_path)
    assert store.load_form_values("crawl_X") == {}
    store.save_form_values("crawl_X", FormValueCache(entries={"k": ["a", "b"]}))
    assert store.load_form_values("crawl_X") == {"k": ["a", "b"]}
    (store.paths.crawl_dir("crawl_X") / "form_values.json").write_text('{"entries": 3}', "utf-8")
    assert store.load_form_values("crawl_X") == {}


def test_a_failed_cache_save_is_an_issue_not_a_stop(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    def boom(self: Any, crawl_id: str, cache: Any) -> None:
        raise OSError("disk full")

    monkeypatch.setattr(ProjectStore, "save_form_values", boom)
    provider = StubProvider(reply=reply("Jane Roe", "Hello there"))

    crawl, store, page = _walk(tmp_path, monkeypatch, _site(NAME, BIO), provider)

    assert crawl.stop_reason == "frontier empty" and len(page.fills) == 2
    issues = store.list_crawl_issues(crawl.id)
    assert any(i.kind is IssueKind.EVIDENCE and "disk full" in i.detail for i in issues)


class _Target:
    def __init__(self, kind: str | None, value: str | Exception) -> None:
        self.kind, self.value = kind, value

    def get_attribute(self, name: str, **kw: Any) -> str | None:
        return self.kind

    def input_value(self, **kw: Any) -> str:
        if isinstance(self.value, Exception):
            raise self.value
        return self.value


class _Session(EvidenceMixin):
    def __init__(self, target: _Target) -> None:
        self.target = target
        self.state = SimpleNamespace(secret_locators=["#secret"])

    def locate(self, locator: str) -> _Target:
        return self.target

    def _timeout(self, *a: Any) -> dict[str, Any]:
        return {}


def test_field_value_reads_a_text_field_and_never_a_password_or_a_secret_locator() -> None:
    assert _Session(_Target("tel", "9123456789")).field_value("#p") == "9123456789"
    assert _Session(_Target("password", "hunter2")).field_value("#p") == ""
    assert _Session(_Target("text", "hunter2")).field_value("#secret") == ""
    assert _Session(_Target("text", RuntimeError("detached"))).field_value("#p") == ""


# -- the page enumeration supplies what FormField needs --------------------------------------

def test_the_element_model_carries_the_field_attributes_in_memory_only() -> None:
    el = ElementRef(role="textbox", selector="#a", placeholder="Your name", maxlength=40,
                    options=["A", "B"], name_is_value=True)
    assert (el.placeholder, el.maxlength, el.options, el.name_is_value) == (
        "Your name", 40, ["A", "B"], True)
    assert not {"placeholder", "maxlength", "options", "name_is_value"} & set(el.model_dump())
    assert ElementRef(role="textbox", selector="#a").maxlength is None


def test_enumerate_js_reports_the_new_field_attributes_and_no_current_value() -> None:
    from autotester.browser import observe

    js = observe._ENUMERATE_JS
    for key in ("placeholder:", "maxlength:", "options:", "name_is_value:"):
        assert key in js, key
    assert "input_value" not in js and ".value," not in js, "no field's current value is read"


def test_the_form_field_is_built_from_the_element_and_a_value_named_field_is_not_sent() -> None:
    from types import SimpleNamespace

    from autotester.stages import explore_typing

    el = ElementRef(role="textbox", selector="#n", name="EXISTING-VALUE-123", name_is_value=True,
                    field_label="Display name", placeholder="Your name", maxlength=40,
                    type="text")
    asked = SimpleNamespace(values_provider=object(), session=SimpleNamespace())
    plain = SimpleNamespace(values_provider=None, session=SimpleNamespace())

    sent = explore_typing._field_of(asked, el)  # type: ignore[arg-type]
    assert isinstance(sent, FormField)
    assert (sent.name, sent.label, sent.placeholder, sent.maxlength, sent.type) == (
        "", "Display name", "Your name", 40, "text")
    assert sent.existing == ""
    assert explore_typing._field_of(plain, el).name == "EXISTING-VALUE-123"  # type: ignore[arg-type]


def test_a_stub_without_the_session_reader_means_no_existing_value() -> None:
    from types import SimpleNamespace

    from autotester.stages import explore_typing

    el = ElementRef(role="textbox", selector="#p", name="Phone", type="tel")
    rt = SimpleNamespace(values_provider=None, session=SimpleNamespace())
    assert explore_typing._field_of(rt, el).existing == ""  # type: ignore[arg-type]
