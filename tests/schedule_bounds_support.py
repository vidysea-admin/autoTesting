"""Shared world for the TS8 tests (`test_schedule_bounds*.py`): a production project under a
temp root, human-granted signed rows, a stub queue, a recording consent spy, counting browser and
transport. Not a test module. Keys and values are made up; the signing key is the conftest one."""

from __future__ import annotations

import os
import socket
from datetime import datetime
from pathlib import Path

import pytest
from schedule_fakes import daily, utc

from autotester.browser.session import BrowserSession
from autotester.core import consent
from autotester.schema.approval import RunApproval
from autotester.schema.case import Case
from autotester.schema.enums import Action, ApprovalKind, CaseClass, CaseKind
from autotester.schema.flowspec import Step
from autotester.schema.project import Project, SecretRef
from autotester.schema.run_queue import QueueEntry
from autotester.stages import explore_consent, run_gates, schedule_gate
from autotester.stages.execute import probe_request
from autotester.stages.parallel_run import ParallelPlan
from autotester.stages.run_budget import action_cost, wall_clock_request_s
from autotester.stages.run_launcher import RunSeams
from autotester.stages.schedule_wiring import tick_all
from autotester.store.project_store import ProjectStore

BASE = "https://demo.test/app"
SAVED, DAY1, DAY2, DAY3 = utc(2026, 10, 7, 12), utc(2026, 10, 8, 9, 0, 10), utc(
    2026, 10, 9, 9, 0, 10), utc(2026, 10, 10, 9, 0, 10)
SHAPES = {"one": [1], "mixed": [1, 2, 3, 4, 5, 6, 7], "large": [12] * 40}
SECRET = "synthetic-demo-value"


class Counted:
    """Browser sessions and outbound connects: both must stay 0 on every refusal."""
    browser = connect = 0


class Q:
    """A stub queue: records submissions, reports no busy entry."""

    def __init__(self) -> None:
        self.entries: list[QueueEntry] = []

    def submit(self, project: str, **kw: object) -> QueueEntry:
        entry = QueueEntry(id=f"e{len(self.entries)}", project=project, trigger="schedule",
                           slot_key=kw.get("slot_key"), requested_by=kw.get("requested_by"))
        self.entries.append(entry)
        return entry

    def snapshot(self, project: str | None = None) -> list[QueueEntry]:
        return []


@pytest.fixture
def world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("AUTOTESTER_ROOT", str(tmp_path))
    Counted.browser = Counted.connect = 0
    monkeypatch.setattr(BrowserSession, "__init__", lambda s, *a, **k: setattr(
        Counted, "browser", Counted.browser + 1))
    monkeypatch.setattr(socket.socket, "connect", lambda s, *a, **k: (_ for _ in ()).throw(
        OSError("blocked by test")))
    (tmp_path / ".env").write_text(f"DEMO_USER={SECRET}\n", encoding="utf-8")
    return tmp_path


def make_project(root: Path, production: bool = True) -> ProjectStore:
    store = ProjectStore("demo", root)
    store.save_project(Project(
        slug="demo", name="Demo", base_url=BASE, allowed_domains=["demo.test"],
        production=production, secrets=[SecretRef(key="DEMO_USER", domains=["demo.test"])],
        schedule=daily()))
    os.utime(store.paths.config, (SAVED.timestamp(), SAVED.timestamp()))
    return store


def make_cases(store: ProjectStore, steps: list[int], *, start: int = 0, keyed: bool = False,
           asserts: bool = True) -> list[Case]:
    made = []
    for i, n in enumerate(steps, start=start):
        body = [Step(order=k, action=Action.CLICK, target="#go") for k in range(n)]
        if asserts and n:
            body[0] = Step(order=0, action=Action.ASSERT, target="#ok")
        if keyed:
            body[-1] = Step(order=n - 1, action=Action.FILL, target="#user",
                            value="{{SECRET:DEMO_USER}}")
        made.append(store.add_case(Case(
            project="demo", flow_id=f"f{i}", kind=CaseKind.BEST, case_class=CaseClass.HAPPY,
            title=f"case {i}", steps=body)))
    return made


def request_of(cases: list[Case]) -> tuple[int, int, float]:
    """The manual launcher's request, from the very functions it uses (not a copy)."""
    return sum(action_cost(c) for c in cases), probe_request(cases), wall_clock_request_s(cases)


def grant(store: ProjectStore, actions: int, probes: int, wall: float,
           expires: str = "2099-01-01") -> RunApproval:
    row = RunApproval(project="demo", run_kind=ApprovalKind.LIVE_CASE, target=BASE,
                      scope="fixture human grant", max_actions=actions, max_probes=probes,
                      wall_clock_s=wall, production=True, granted_by="test-human",
                      granted_at="2026-10-01", expires_at=expires).sign()
    return store.add_approval(row)


def tick(root: Path, queue: Q, now: datetime = DAY1):
    return tick_all(now, root=root, queue=queue)


def assert_no_trace(store: ProjectStore, queue: Q) -> None:
    assert queue.entries == [] and not store.paths.runs_dir.exists()
    assert Counted.browser == 0 and Counted.connect == 0


def seams() -> RunSeams:
    class Judge:
        trace = None

        def __init__(self, project: Project) -> None:
            self.project = project

        def available(self) -> bool:
            return True

    return RunSeams(judge_factory=Judge, planner=lambda *a, **k: ParallelPlan(
        1, 1, 1, "config", 99999.0, 8))


class Spy:
    """Records what each consent entry point is asked for: (actions, probes, wall clock, keys)."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch) -> None:
        self.calls: list[tuple] = []
        real_prod, real_cover = consent.require_project_approval, explore_consent.covering_approval

        def prod(rows, *, project, kind, target, actions=0, probes=0, wall_clock_s=0.0, **kw):
            self.calls.append((actions, probes, wall_clock_s, None))
            return real_prod(rows, project=project, kind=kind, target=target, actions=actions,
                             probes=probes, wall_clock_s=wall_clock_s, **kw)

        def cover(project, store, bounds, *, probes=0, account_keys=None, **kw):
            self.calls.append((bounds.max_actions, probes, bounds.wall_clock_s,
                               frozenset(account_keys or ())))
            return real_cover(project, store, bounds, probes=probes, account_keys=account_keys,
                              **kw)

        # the preview reads the rows itself (one record: `prod`); the real path and the manual
        # launcher go through `covering_approval` (one record: `cover`), never both
        monkeypatch.setattr(schedule_gate, "require_project_approval", prod)
        monkeypatch.setattr(run_gates, "covering_approval", cover)

    def take(self) -> list[tuple]:
        out, self.calls = self.calls, []
        return out
