"""X21(c)(d)(e) and X22(b)(c): what a declaring project's typing crawl may and may not do.

Each X21(d) item is its own test (the contract says so). Stubbed fake site, no browser. A crawl
that is allowed to type here types through `FakeLocator.fill`, so a count of zero is a real zero.
Contract: qa/contracts/explore.md X21, X22, X10-b.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import crawl_fake
import pytest
from crawl_fake import FakeLocator, FakeSitePage, grant_crawl_approval, make_project, make_session
from typer.testing import CliRunner

from autotester.browser.observe import PageObserver
from autotester.core.consent import ApprovalRequired
from autotester.schema.approval import RunApproval
from autotester.schema.crawl import Crawl, CrawlBounds
from autotester.schema.enums import ApprovalKind, EdgeOutcome, WritePolicy
from autotester.schema.project import Project
from autotester.schema.screen_graph import ElementRef
from autotester.stages import explore_consent
from autotester.stages.explore import run_crawl
from autotester.stages.explore_safety import deny_reason
from autotester.store.project_store import ProjectStore

HOME = "https://app.test/"
GATEWAY = "https://checkout.stripe.com/pay/cs_test_1"


def _declaring(write_policy: WritePolicy = WritePolicy.TEST_ACCOUNT, **extra: Any) -> Project:
    return make_project(write_policy).model_copy(update={"crawl_typing": True, **extra})


def _fields(count: int) -> list[dict[str, Any]]:
    return [{"role": "textbox", "name": f"Field {chr(64 + i)}", "selector": f"input.f{i}",
             "tag": "input"} for i in range(1, count + 1)]


@pytest.fixture
def uploads(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Every file upload the fake page is asked for (`set_input_files`), None expected."""
    seen: list[str] = []
    monkeypatch.setattr(FakeLocator, "set_input_files",
                        lambda self, files: seen.append(self.selector), raising=False)
    return seen


def _typed_crawl(tmp_path: Path, project: Project, elements: list[dict[str, Any]],
                 bounds: CrawlBounds, monkeypatch: pytest.MonkeyPatch,
                 clicks: dict[str, str] | None = None,
                 extra_pages: dict[str, list[dict[str, Any]]] | None = None,
                 ) -> tuple[Crawl, ProjectStore, FakeSitePage]:
    """A crawl of one home screen holding `elements`, under the policy `crawl_policy` builds."""
    monkeypatch.setattr(crawl_fake, "SITE", {HOME: elements, **(extra_pages or {})})
    monkeypatch.setattr(crawl_fake, "CLICK_TARGETS", clicks or {})
    monkeypatch.setattr(crawl_fake, "FILL_TARGETS", {})
    session, page = make_session(tmp_path, project)
    page.fillable[HOME] = {el["selector"] for el in elements}
    store = ProjectStore("demo", tmp_path)
    grant_crawl_approval(store, project, bounds)
    crawl = run_crawl(project, session, store, observer=PageObserver(), bounds=bounds,
                      policy=explore_consent.crawl_policy(project))
    return crawl, store, page


# -- X21(d)(1): the deny-list is byte-for-byte the same with the flag on and off ------------------

LABELS = ["Delete account", "Delete", "Remove student", "Pay now", "Checkout", "Buy", "Log out",
          "Sign out", "Deactivate", "Cancel subscription", "Submit order", "Save", "Next",
          "Search", "Students", "Settings", "Edit", "Add note", "Close", "Export"]


def test_the_deny_list_verdict_is_identical_with_the_flag_on_and_off() -> None:
    on = explore_consent.crawl_policy(_declaring())
    off = explore_consent.crawl_policy(_declaring(crawl_typing=False))
    assert on.synthetic_typing is True and off.synthetic_typing is False
    assert on.write_policy is off.write_policy is WritePolicy.TEST_ACCOUNT
    verdicts = {}
    for label in LABELS:
        for role in ("button", "link", "textbox", "combobox"):
            el = ElementRef(role=role, name=label, selector="#x")
            verdicts[(label, role)] = deny_reason(el, on)
            assert verdicts[(label, role)] == deny_reason(el, off), (label, role)
    assert any(verdicts.values()) and not all(verdicts.values()), "the corpus must exercise both"


# -- X21(d)(2): an innocent control that lands on a payment gateway goes no further ---------------

def test_a_control_that_lands_on_a_payment_gateway_is_refused_and_nothing_is_done_there(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, uploads: list[str],
) -> None:
    home = [{"role": "button", "name": "Continue", "selector": "button.go"}, *_fields(1)]
    gateway = [{"role": "textbox", "name": "Card number", "selector": "input.card"},
               {"role": "button", "name": "Confirm", "selector": "button.confirm"}]
    crawl, store, page = _typed_crawl(
        tmp_path, _declaring(), home, CrawlBounds(), monkeypatch,
        clicks={"button.go": GATEWAY}, extra_pages={GATEWAY: gateway})

    edges = store.list_edges(crawl.id)
    refused = [e for e in edges if e.target == "button.go"]
    assert [e.outcome for e in refused] == [EdgeOutcome.OFF_DOMAIN_REFUSED]
    assert not any("stripe" in n.url_example for n in store.list_nodes(crawl.id))
    assert "button.confirm" not in page.clicks and "input.card" not in page.clicks
    assert not any(sel == "input.card" for sel, _v in page.fills + page.selects)
    assert uploads == []


# -- X21(d)(3): the signed approval is still required and still checked --------------------------

def _row(project: Project, **overrides: Any) -> RunApproval:
    fields: dict[str, Any] = dict(
        project=project.slug, run_kind=ApprovalKind.CRAWL, target=project.base_url,
        scope="dev-environment crawl", max_actions=CrawlBounds().max_actions,
        wall_clock_s=CrawlBounds().wall_clock_s, granted_by="test", granted_at="2026-09-21",
        expires_at="2099-01-01", production=False)
    fields.update(overrides)
    return RunApproval(**fields)


def _typed_consent(tmp_path: Path, row: RunApproval, project: Project) -> None:
    store = ProjectStore("demo", tmp_path)
    store.add_approval(row)
    explore_consent.require_consent(project, store, CrawlBounds(),
                                    policy=explore_consent.crawl_policy(project))


def test_a_tampered_signature_is_refused_with_the_flag_on(tmp_path: Path) -> None:
    project = _declaring()
    forged = _row(project).sign().model_copy(update={"signature": "0" * 64})
    with pytest.raises(ApprovalRequired):
        _typed_consent(tmp_path, forged, project)


def test_an_expired_approval_is_refused_with_the_flag_on(tmp_path: Path) -> None:
    project = _declaring()
    with pytest.raises(ApprovalRequired):
        _typed_consent(tmp_path, _row(project, expires_at="2020-01-01").sign(), project)


def test_a_production_approval_stays_production_when_the_flag_lets_the_crawl_type(
    tmp_path: Path,
) -> None:
    project = _declaring()
    store = ProjectStore("demo", tmp_path)
    store.add_approval(_row(project, production=True, scope="production crawl").sign())
    approval = explore_consent.require_consent(
        project, store, CrawlBounds(), policy=explore_consent.crawl_policy(project))
    assert approval.production is True
    assert store.list_approvals()[0].production is True


# -- X21(d)(5): password never typed, upload never performed, never-click patterns stay ----------

def test_a_password_input_and_a_file_input_are_never_filled_or_uploaded(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, uploads: list[str],
) -> None:
    home = [
        {"role": "textbox", "name": "Display name", "selector": "input.name", "tag": "input"},
        {"role": "textbox", "name": "Secret", "selector": "input.pw", "tag": "input",
         "type": "password"},
        {"role": "textbox", "name": "Attachment", "selector": "input.file", "tag": "input",
         "type": "file"},
        {"role": "button", "name": "Delete account", "selector": "button.del"},
        {"role": "link", "name": "Log out", "selector": "a.out", "href": "/logged-out"},
    ]
    _crawl, _store, page = _typed_crawl(
        tmp_path, _declaring(), home, CrawlBounds(), monkeypatch,
        clicks={"button.del": "https://app.test/deleted"},
        extra_pages={"https://app.test/deleted": [], "https://app.test/logged-out": []})

    assert [sel for sel, _v in page.fills] == ["input.name"], "typing must be live, and only there"
    assert not any(sel in {"input.pw", "input.file"} for sel, _v in page.fills + page.selects)
    assert uploads == []
    assert "button.del" not in page.clicks and "a.out" not in page.clicks


# -- X21(e) and X22(b)/(c): typed actions are bounded and counted --------------------------------

def test_max_actions_two_over_a_three_field_form_gives_exactly_two_fills(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    crawl, _store, page = _typed_crawl(
        tmp_path, _declaring(), _fields(3), CrawlBounds(max_actions=2), monkeypatch)
    assert len(page.fills) == 2
    assert crawl.stop_reason == "max_actions" and crawl.actions == 2


def test_stop_after_no_new_two_over_a_three_field_form_stops_after_two_fills(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    crawl, _store, page = _typed_crawl(
        tmp_path, _declaring(), _fields(3), CrawlBounds(stop_after_no_new=2), monkeypatch)
    assert len(page.fills) == 2
    assert crawl.stop_reason == "saturated" and crawl.actions == 2


# -- X21(c): the CLI path, flag on, READ_ONLY: a real stubbed crawl types nothing -----------------

runner = CliRunner()


def _cli_crawl(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
               write_policy: WritePolicy) -> FakeSitePage:
    from autotester.cli import app

    project = _declaring(write_policy)
    monkeypatch.setenv("AUTOTESTER_ROOT", str(tmp_path))
    monkeypatch.setattr(crawl_fake, "SITE", {HOME: _fields(2)})
    monkeypatch.setattr(crawl_fake, "CLICK_TARGETS", {})
    session, page = make_session(tmp_path, project)
    page.fillable[HOME] = {"input.f1", "input.f2"}
    store = ProjectStore("demo", tmp_path)
    store.save_project(project)
    grant_crawl_approval(store, project, CrawlBounds())

    class Browser:
        def __init__(self, *_a: object, **_k: object) -> None: ...
        def __enter__(self) -> object:
            return session
        def __exit__(self, *_a: object) -> None: ...

    monkeypatch.setattr("autotester.browser.session.BrowserSession", Browser)
    result = runner.invoke(app, ["explore", "demo"])
    assert result.exit_code == 0, re.sub(r"\s+", " ", result.output)
    return page


def test_the_cli_with_crawl_typing_under_read_only_performs_zero_fills(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    page = _cli_crawl(tmp_path, monkeypatch, WritePolicy.READ_ONLY)
    assert page.fills == [] and page.selects == []


def test_the_same_cli_run_under_test_account_does_type(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The control for the test above: this fixture can type, so its zero is a real zero."""
    page = _cli_crawl(tmp_path, monkeypatch, WritePolicy.TEST_ACCOUNT)
    assert len(page.fills) == 2
