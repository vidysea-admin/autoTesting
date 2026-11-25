# ruff: noqa: F811
"""TS8 (d)-(f): the worker checks again at start; the gate asks for the manual launcher's probes
and account keys; a project with no runnable case is refused before any entry. (a)-(c) are in
`test_schedule_bounds.py`; the shared world is `schedule_bounds_support.py`."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest
from schedule_bounds_support import (
    DAY1,
    SHAPES,
    Counted,
    Q,
    Spy,
    assert_no_trace,
    grant,
    make_cases,
    make_project,
    request_of,
    seams,
    tick,
    world,  # noqa: F401
)
from schedule_fakes import loopback_single_user  # noqa: F401

from autotester.core import consent
from autotester.schema.approval_revocation import ApprovalRevocation
from autotester.schema.schedule import SlotOutcome
from autotester.stages import run_launcher
from autotester.stages.run_launcher import LaunchRefused
from autotester.stages.schedule_store import project_records_path, read_records
from autotester.stages.schedule_wiring import (
    NullQueue,
    real_gate,
    real_preview,
    schedule_paths,
    tick_all,
)
from autotester.stages.scheduler import Slot

pytestmark = pytest.mark.usefixtures("loopback_single_user")


# --- (d) the worker checks again at start ----------------------------------------------------
@pytest.mark.parametrize("late", ["revoke", "expire", "grow"])
def test_the_worker_rechecks_and_rewrites_the_slot_to_refused(
    world: Path, monkeypatch: pytest.MonkeyPatch, late: str,
) -> None:
    from autotester.ui import routes_runs
    store = make_project(world)
    row = grant(store, *request_of(make_cases(store, [2, 2, 2])))
    q = Q()
    [rec] = tick(world, q).records
    assert rec.outcome is SlotOutcome.ENQUEUED
    if late == "revoke":
        store.paths.approval_revocations.parent.mkdir(parents=True, exist_ok=True)
        from autotester.store.approval_revocations import add_revocation
        add_revocation(store.paths.approval_revocations, ApprovalRevocation(
            approval_id=row.id, revoked_by="u", reason="r", revoked_at="2026-10-08").sign())
    elif late == "expire":
        class Later(datetime):
            @classmethod
            def now(cls, tz=None):
                return datetime(2100, 6, 1, tzinfo=UTC)
        monkeypatch.setattr(consent, "datetime", Later)
    else:
        make_cases(store, [12] * 5, start=50)
    monkeypatch.setattr(routes_runs, "_seams", lambda **k: seams())
    with pytest.raises(routes_runs.RunRefused):
        routes_runs.tick_runner(q.entries[0])
    assert Counted.browser == 0 and Counted.connect == 0
    [after] = read_records(project_records_path(schedule_paths(world).records, "demo"))
    assert after.outcome is SlotOutcome.REFUSED and after.detail


# --- (e) probes and keys, (f) no cases --------------------------------------------------------
def test_the_gate_asks_for_the_same_account_keys_the_manual_launcher_passes(
    world: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    store = make_project(world, production=False)
    make_cases(store, [2, 3], keyed=True)
    spy = Spy(monkeypatch)
    run_launcher.prepare_run("demo", seams())
    manual = spy.take()
    assert real_gate("demo", world)(Slot("demo:fixed:x", DAY1, None)) is None  # type: ignore[arg-type]
    real = spy.take()
    assert real == manual and real[0][3] == frozenset({"DEMO_USER"}) and real[0][1] > 0


def test_a_project_with_no_runnable_case_is_refused_before_any_entry(
    world: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    store = make_project(world)
    grant(store, 500, 500, 99999.0)
    spy = Spy(monkeypatch)
    q = Q()
    [rec] = tick(world, q).records
    assert rec.outcome is SlotOutcome.REFUSED and "no cases to run" in (rec.detail or "")
    assert spy.take() == [] and (real_preview("demo", world) or "").endswith(
        "no cases to run; add or restore a case first")
    assert_no_trace(store, q)
    with pytest.raises(LaunchRefused, match="no cases to run"):   # the manual launcher agrees
        run_launcher.prepare_run("demo", seams())


def test_a_dry_run_names_the_short_limit_and_enqueues_nothing(world: Path) -> None:
    store = make_project(world)
    actions, probes, wall = request_of(make_cases(store, SHAPES["mixed"]))
    grant(store, actions - 1, probes, wall)
    report = tick_all(DAY1, root=world, queue=NullQueue(), dry_run=True)
    [why] = report.would_block_reasons.values()
    assert report.would_fire == [] and "actions" in why and "short by 1" in why
