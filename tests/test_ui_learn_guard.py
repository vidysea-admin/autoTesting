"""Privacy guards at the workflow review page and its Generate button (AT-890, expand.md X6)."""

from __future__ import annotations

import base64
import html

import pytest
from fastapi.testclient import TestClient

from autotester.providers.mock import MockProvider
from autotester.schema.case import ExpandedSteps
from autotester.schema.enums import Action
from autotester.schema.flowspec import ExpectedState, Flow, FlowSpec, Screen, SourceRef, Step
from autotester.schema.project import Project, SecretRef
from autotester.stages.expand import propose_cases
from autotester.stages.review import approve
from autotester.store.project_store import ProjectStore
from autotester.ui.app import app

SECRET = "Hunter2-Zebra-4411"


def test_private_legacy_review_with_missing_or_restored_credentials(tmp_path, monkeypatch):
    monkeypatch.setenv("AUTOTESTER_ROOT", str(tmp_path))
    store = ProjectStore("demo", tmp_path)
    project = Project(slug="demo", name=f"Demo {SECRET}", base_url="https://demo.test",
                      secrets=[SecretRef(key="DEMO_KEY", domains=["demo.test"])])
    store.save_project(project)
    click = Step(order=1, action=Action.CLICK,
                 target='role=link[name="Jamie jamie@example.test"] >> nth=0',
                 screen_id="home", expected=ExpectedState(url="/profile/jamie-example"),
                 source_ref=SourceRef(source_id="crawl_demo", locator="some-legacy-private-token"))
    spec = FlowSpec(project="demo", screens=[
        Screen(id="home", name="Home", url_pattern="/dashboard"),
        Screen(id="home", name="Second home", url_pattern="/other-home"),
        Screen(id="profile", name="Profile", url_pattern=click.expected.url)],
        flows=[Flow(id="flow_demo", name="Open profile", entry_screen="home", steps=[click])])
    store.save_flowspec(spec)
    client = TestClient(app)
    missing = client.get("/projects/demo/flowspec")
    assert missing.status_code == 503 and "/projects/demo/env" in missing.text
    assert "Workflow review unavailable" in missing.text and SECRET not in missing.text
    assert "Open profile" not in missing.text

    store.paths.env_file.write_text(f"DEMO_KEY={SECRET}\n", encoding="utf-8")
    result = client.get("/projects/demo/flowspec")
    assert result.status_code == 200 and SECRET not in result.text
    assert "<strong>Home</strong></td><td><code>/dashboard" in result.text
    assert "<strong>Second home</strong></td><td><code>/other-home" in result.text
    assert "Acted on <code>Ambiguous screen" in result.text and "Locator withheld" in result.text
    assert 'name="Jamie jamie@example.test"' in html.unescape(result.text)  # D-159
    assert click.source_ref.locator not in result.text


def test_labels_show_names_emails_and_phones_but_never_a_secret(tmp_path, monkeypatch):
    """D-159: demo-account data shows as recorded; a declared secret still never does."""
    monkeypatch.setenv("AUTOTESTER_ROOT", str(tmp_path))
    store = ProjectStore("demo", tmp_path)
    store.save_project(Project(slug="demo", name="Demo", base_url="https://demo.test",
                               secrets=[SecretRef(key="DEMO_KEY", domains=["demo.test"])]))
    store.paths.env_file.write_text(f"DEMO_KEY={SECRET}\n", encoding="utf-8")
    labels = ["University Selection", "Jamie Example", "Email jamie@example.test",
              "Call +91 90000 00000 now", "name: Jamie Example", f"Password {SECRET}"]
    steps = [Step(order=i, action=Action.CLICK, target=f'role=link[name="{label}"] >> nth=0')
             for i, label in enumerate(labels, 1)]
    store.save_flowspec(FlowSpec(project="demo", flows=[
        Flow(id="flow_labels", name="Labels", entry_screen="home", steps=steps)]))
    page = TestClient(app).get("/projects/demo/flowspec")
    text = html.unescape(page.text)
    assert page.status_code == 200 and SECRET not in text
    for label in labels[:-1]:
        assert f'role=link[name="{label}"] >> nth=0' in text
    assert "<name>" not in text and "<email>" not in text and "<phone>" not in text
    assert 'name="Password [REDACTED]' in text


def test_a_guard_refusal_is_a_themed_400_with_nothing_written_sent_or_echoed(
        tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AUTOTESTER_ROOT", str(tmp_path))
    (tmp_path / ".env").write_text(f"ST_PASS={SECRET}\n", encoding="utf-8")
    encoded = base64.b64encode(SECRET.encode()).decode()
    store = ProjectStore("demo", tmp_path)
    store.save_project(Project(
        slug="demo", name="Demo", base_url="https://demo.test", allowed_domains=["demo.test"],
        secrets=[SecretRef(key="ST_PASS", domains=["demo.test"])]))
    spec = approve(FlowSpec(project="demo", flows=[Flow(
        id="flow_x", name="Sign in", entry_screen="scr", steps=[
            Step(order=1, action=Action.NAVIGATE, target="https://demo.test/signin"),
            Step(order=2, action=Action.FILL, target="password", value=encoded)])]), by="umesh")
    store.save_flowspec(spec)
    rows = propose_cases(spec)
    store.stage_case_proposals(rows)
    for row in rows:
        store.review_case_proposal(row.id, "umesh", approved=True)

    class _Spy(MockProvider):
        def available(self) -> bool:
            return True

    spy = _Spy(responses={"agent": [ExpandedSteps(steps=[], rationale="n/a")] * 60})
    import autotester.ui.routes_learn as routes_learn_module
    monkeypatch.setattr(routes_learn_module, "for_role", lambda project, role: spy)

    response = TestClient(app).post("/projects/demo/cases/generate", follow_redirects=False)

    assert response.status_code == 400
    assert response.headers["content-type"].startswith("text/html")
    assert "Internal Server Error" not in response.text and "AutoTester" in response.text
    assert SECRET not in response.text and encoded not in response.text
    assert spy.prompts == [] and store.list_cases() == []
