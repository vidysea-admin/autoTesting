"""AT-241: the signed-in operator's FlowSpec review and case-generation entry points."""

from __future__ import annotations

import re
from pathlib import Path
from xml.etree import ElementTree

import pytest
from fastapi.testclient import TestClient

from autotester.providers.mock import MockProvider
from autotester.schema import flowspec
from autotester.schema.case import ExpandedSteps
from autotester.schema.enums import Action, ReviewStatus
from autotester.schema.flowspec import Flow, FlowSpec, Review, Screen, Step
from autotester.schema.project import Project, SecretRef
from autotester.stages.expand import propose_cases
from autotester.store.project_store import ProjectStore
from autotester.ui.app import app


@pytest.fixture
def scratch_root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv("AUTOTESTER_ROOT", str(tmp_path))
    return tmp_path


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


def _spec(status: ReviewStatus) -> FlowSpec:
    return FlowSpec(
        project="demo", review=Review(status=status),
        screens=[Screen(id="scr_signin", name="Sign in", url_pattern="/signin")],
        flows=[Flow(
            id="flow-login", name="Sign in", entry_screen="scr_signin",
            steps=[
                Step(order=1, action=Action.NAVIGATE, target="https://demo.test/signin"),
                Step(order=2, action=Action.FILL, target="Email", value="a@demo.test"),
                Step(order=3, action=Action.CLICK, target="Sign in"),
            ],
        )],
    )


def _project(root: Path, *, spec: FlowSpec | None = None, name: str = "Demo") -> ProjectStore:
    store = ProjectStore("demo", root)
    store.save_project(Project(slug="demo", name=name, base_url="https://demo.test",
                               allowed_domains=["demo.test"]))
    if spec is not None:
        store.save_flowspec(spec)
    return store


def _mock_generator(monkeypatch: pytest.MonkeyPatch, *, available=True, responses=60) -> None:
    class _Provider(MockProvider):
        def available(self) -> bool:
            return available

    provider = _Provider(responses={"agent": [ExpandedSteps(
        steps=[Step(order=1, action=Action.CLICK, target="Sign in")],
        rationale="exercises the class",
    )] * responses})
    monkeypatch.setattr("autotester.ui.routes_learn.for_role", lambda project, role: provider)


def _approve_proposals(store: ProjectStore) -> None:
    rows = propose_cases(store.load_flowspec())
    store.stage_case_proposals(rows)
    for row in rows:
        store.review_case_proposal(row.id, by="fixture-human", approved=True)


def _disclosures(page: str) -> list[ElementTree.Element]:
    return [ElementTree.fromstring(block)
            for block in re.findall(r"<details\b[^>]*>.*?</details>", page, re.S)]


def _text(node: ElementTree.Element) -> str:
    return " ".join(" ".join(node.itertext()).split())


def _selection_spec() -> FlowSpec:
    spec = _spec(ReviewStatus.DRAFT)
    destination = "/career-quest/university-selection"
    spec.screens.extend([
        Screen(id="home", name="Home", url_pattern="/dashboard"),
        Screen(id="selection", name="Universities", url_pattern=destination),
    ])
    edge = flowspec.SourceRef(source_id="crawl_demo", locator="edge_1b4c161d0f61")
    flow = Flow(id="flow_1d01473fcd20", name="Selection", entry_screen="home",
                exit_screen="selection", steps=[
                    Step(order=1, action=Action.NAVIGATE, target="https://demo.test/dashboard",
                         screen_id="scr_signin"),
                    Step(order=2, action=Action.CLICK,
                         target='role=link[name="University Selection"] >> nth=0',
                         screen_id="home", expected=flowspec.ExpectedState(url=destination),
                         source_ref=edge),
                    Step(order=3, action=Action.CLICK, target="Filters", screen_id="selection"),
                ])
    other = flow.model_copy(deep=True, update={"id": "flow_alternate"})
    other.steps[0].target = "/start"
    other.steps[1].target = "FAQ"
    other.steps[1].source_ref.locator = "edge_112233445566"
    other.steps[2].expected.url = destination
    spec.flows = [other, flow]
    return spec


def test_the_flowspec_page_shows_what_the_system_thinks_it_learned(
    client: TestClient, scratch_root: Path
) -> None:
    spec = _selection_spec()
    store = _project(scratch_root, spec=spec)
    response = client.get("/projects/demo/flowspec")

    assert response.status_code == 200
    for term in ("Sign in", "/signin", "draft", "href='/projects/demo/sources'", "Add a recording"):
        assert term in response.text
    assert "Generate cases</button>" not in response.text
    assert store.load_flowspec() == spec

    flows = _disclosures(response.text)
    assert len(flows) == 2
    for detail, flow in zip(flows, spec.flows, strict=True):
        assert detail[0].tag == "summary" and "open" not in detail.attrib
        summary = _text(detail[0])
        assert all(term in summary for term in (flow.name, flow.id, "3 steps"))
        start = "/start" if flow.id == "flow_alternate" else "/dashboard"
        assert f"{start} → /dashboard → /career-quest/university-selection" in summary
        assert "Flow exit" in summary and "/signin" not in summary
    navigate, click, last = flows[1].findall("./ol/li")
    assert "navigate" in _text(navigate) and "/dashboard" in _text(navigate)
    click_text = _text(click)
    assert "FAQ" in _text(flows[0].findall("./ol/li")[1])
    for term in ("click", "role=link", "University Selection", "Acted on /dashboard",
                 "Expected URL /career-quest/university-selection", "crawl_demo",
                 "edge_1b4c161d0f61"):
        assert term in click_text
    assert "edge_112233445566" not in click_text
    assert "No expected result recorded" in _text(last)
    assert "No source recorded" in _text(last)
    assert "Expected URL" not in _text(last)


def test_private_ids_and_step_evidence_on_a_reconciled_draft(client, scratch_root):
    spec = _spec(ReviewStatus.DRAFT)
    secret = "fixture-private-word"
    spec.screens[0].name = f"Home {secret}"
    spec.screens[0].url_pattern = f"/signin/{secret}?ticket=private-ticket"
    first = spec.flows[0]
    first.id, first.name, first.kind = "one@example.test", f"Choose <A&B> {secret}", "ideal"
    first.steps[0].target = "https://operator:private-userinfo@demo.test/start#private-fragment"
    fill = first.steps[1]
    fill.target, fill.value = f"Field <A&B> {secret}", "literal-fill-value"
    fill.note, fill.narration = "private-step-note", "private-narration"
    fill.expected = flowspec.ExpectedState(
        url="/result?ticket=private-ticket", visible_text=["Saved <A&B>"],
        dom_asserts=["#confirmed"], absent_text=["Pending", secret],
        visual_signal="Green tick", network=["/api/save?k=key-val"])
    fill.source_ref = flowspec.SourceRef(source_id="video_guide", locator="page 4",
                                         t_start=0, t_end=2.5)
    first.steps[2].source_ref = flowspec.SourceRef(source_id="old record?=private-key",
                                                  locator="https://[legacy")
    spec.flows.append(first.model_copy(deep=True, update={"id": "two@example.test"}))
    store = _project(scratch_root, spec=spec)
    project = store.load_project()
    project.name = f"Demo {secret}"
    project.secrets = [SecretRef(key="DEMO_KEY", domains=["demo.test"])]
    store.save_project(project)
    store.paths.env_file.write_text(f"DEMO_KEY={secret}\n", encoding="utf-8")

    response = client.get("/projects/demo/flowspec")

    assert response.status_code == 200 and "Generate cases</button>" in response.text
    flows = _disclosures(response.text)
    assert len(flows) == 2
    for position, detail in enumerate(flows, 1):
        assert f"Flow {position}" in _text(detail[0]) and "Choose <A&B>" in _text(detail[0])
        assert detail.find(".//a") is None and detail.find(".//img") is None
        navigate, fill_step, legacy = detail.findall("./ol/li")
        assert "/start" in _text(navigate)
        shown = _text(fill_step)
        for term in ("Field <A&B>", "Unknown screen", "Expected URL /result", "withheld",
                     "Visible text Saved <A&B>", "Absent text Pending", "#confirmed", "Green tick",
                     "/api/save", "video_guide", "page 4", "0s", "2.5s"):
            assert term in shown
        assert "withheld" in _text(legacy).lower()
    for hidden in (secret, first.id, spec.flows[1].id, "private-ticket", "private-userinfo",
                   "private-fragment", "private-key", "private-step-note", "private-narration",
                   "key-val", "literal-fill-value", "<A&B>"):
        assert hidden not in response.text


def test_the_flowspec_page_of_a_project_with_no_flowspec_says_so_without_erroring(
        client, scratch_root):
    _project(scratch_root)
    page = client.get("/projects/demo/flowspec")
    assert page.status_code == 200 and "no flowspec" in page.text.lower()


def test_the_flowspec_page_404s_an_unknown_project(client, scratch_root):
    assert client.get("/projects/nope/flowspec").status_code == 404


@pytest.mark.parametrize(("action", "before", "after", "note"), [
    ("approve", ReviewStatus.DRAFT, ReviewStatus.APPROVED, "looks right"),
    ("request-edit", ReviewStatus.APPROVED, ReviewStatus.NEEDS_EDIT, "screen 2 is wrong"),
])
def test_the_gate_records_each_signed_review(client, scratch_root, action, before, after, note):
    store = _project(scratch_root, spec=_spec(before))
    response = client.post(f"/projects/demo/flowspec/{action}", data={"by": "umesh", "note": note},
                           follow_redirects=False)
    assert response.status_code == 303
    saved = store.load_flowspec().review
    assert saved.status is after and saved.by == "umesh" and saved.note == note


@pytest.mark.parametrize(("by", "note", "message", "onward"), [
    ("  ", "", "This review is not signed", "<title>"),
    ("umesh", "{{SECRET:NOPE}}", "This review cannot be saved", "Return to the review"),
])
def test_refused_reviews_preserve_the_draft(client, scratch_root, by, note, message, onward):
    store = _project(scratch_root, spec=_spec(ReviewStatus.DRAFT))
    response = client.post("/projects/demo/flowspec/approve", data={"by": by, "note": note},
                           follow_redirects=False)
    assert response.status_code == 400 and '"detail"' not in response.text
    assert message in response.text and onward in response.text
    assert store.load_flowspec().review.status is ReviewStatus.DRAFT


def test_generate_creates_real_cases_in_the_projects_cases_file(client, scratch_root, monkeypatch):
    store = _project(scratch_root, spec=_spec(ReviewStatus.APPROVED))
    _approve_proposals(store)
    _mock_generator(monkeypatch)
    response = client.post("/projects/demo/cases/generate", follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == "/projects/demo/cases"
    assert len(store.list_cases()) > 1


def test_generate_when_the_model_fails_midway_is_refused_as_a_page_not_a_500(
    client, scratch_root, monkeypatch,
):
    """AT-264: an exhausted mock raises the same ProviderError as a failed model response."""
    store = _project(scratch_root, spec=_spec(ReviewStatus.APPROVED))
    _approve_proposals(store)
    _mock_generator(monkeypatch, responses=0)
    response = client.post("/projects/demo/cases/generate", follow_redirects=False)
    assert response.status_code == 400
    assert response.headers["content-type"].startswith("text/html")
    assert "Internal Server Error" not in response.text and "AutoTester" in response.text
    assert store.list_cases() == [], "a partial failure must not leave partial cases"


def test_generate_on_an_unapproved_flowspec_is_refused_as_a_page_not_raw_json(
    client, scratch_root, monkeypatch,
):
    store = _project(scratch_root, spec=_spec(ReviewStatus.DRAFT))
    _mock_generator(monkeypatch)
    response = client.post("/projects/demo/cases/generate", follow_redirects=False)
    assert response.status_code == 400
    assert response.headers["content-type"].startswith("text/html")
    assert '"detail"' not in response.text and "AutoTester" in response.text
    assert store.list_cases() == []


def test_generate_without_a_flowspec_is_refused_as_a_page(client, scratch_root, monkeypatch):
    store = _project(scratch_root)
    _mock_generator(monkeypatch)
    response = client.post("/projects/demo/cases/generate", follow_redirects=False)
    assert response.status_code == 400
    assert response.headers["content-type"].startswith("text/html")
    assert store.list_cases() == []


def test_generate_without_a_configured_provider_is_refused_as_a_page(
    client, scratch_root, monkeypatch,
):
    store = _project(scratch_root, spec=_spec(ReviewStatus.APPROVED))
    _approve_proposals(store)
    _mock_generator(monkeypatch, available=False)
    response = client.post("/projects/demo/cases/generate", follow_redirects=False)
    assert response.status_code == 400
    assert response.headers["content-type"].startswith("text/html")
    assert store.list_cases() == []


def test_generate_stages_pending_without_implicit_happy_approval(client, scratch_root, monkeypatch):
    store = _project(scratch_root, spec=_spec(ReviewStatus.APPROVED))
    monkeypatch.setattr("autotester.ui.routes_learn.for_role",
                        lambda project, role: pytest.fail("pending proposals reached provider"))
    response = client.post("/projects/demo/cases/generate", follow_redirects=False)
    assert response.status_code == 400 and "human review" in response.text
    assert store.list_cases() == []
    assert store.list_case_proposals()
    assert all(row.status == "proposed" for row in store.list_case_proposals())
