# ruff: noqa: F811
"""TS8 (D-155 item 2) (a)-(c): a scheduled run asks the consent gate for the SAME request the
manual launcher computes from the same case set, refuses when the signed limits are short, and a
grown case set is refused without anything being re-signed. (d)-(f) are in
`test_schedule_bounds_worker.py`; the shared world is `schedule_bounds_support.py`.

Real tick (`tick_all`), real gate, real `ProjectStore` under a temp root, a recording consent spy.
Rows are HUMAN-granted (production project): an account-derived row is sized to the request by
construction and could never fall short."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest
from schedule_bounds_support import (
    DAY1,
    DAY2,
    DAY3,
    SECRET,
    SHAPES,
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

from autotester.schema.enums import CaseStatus
from autotester.schema.schedule import SlotOutcome
from autotester.stages import run_launcher, schedule_gate
from autotester.stages.run_launcher import LaunchRefused
from autotester.stages.schedule_wiring import real_gate, real_preview
from autotester.stages.scheduler import Slot

pytestmark = pytest.mark.usefixtures("loopback_single_user")


# --- (a) one computation, three paths ------------------------------------------------------
@pytest.mark.parametrize("shape", sorted(SHAPES))
def test_manual_preview_and_real_check_ask_for_the_same_request(
    world: Path, shape: str, monkeypatch: pytest.MonkeyPatch,
) -> None:
    store = make_project(world)
    cases = make_cases(store, SHAPES[shape])
    need = request_of(cases)
    spy = Spy(monkeypatch)
    with pytest.raises(LaunchRefused):          # no row yet: the manual launcher asks, then refuses
        run_launcher.prepare_run("demo", seams())
    manual = spy.take()
    assert real_preview("demo", world) is not None
    preview = spy.take()
    gate = real_gate("demo", world)(Slot("demo:fixed:x", DAY1, None))  # type: ignore[arg-type]
    real = spy.take()
    assert gate is not None
    want = [(need[0], need[1], need[2], None)]
    assert preview == want and [c[:3] for c in real] == [c[:3] for c in manual] == [need]
    if shape == "large":
        assert need[0] > 200 and need[2] > 600


def test_a_row_that_fits_the_large_set_lets_the_real_check_through(world: Path) -> None:
    store = make_project(world)
    grant(store, *request_of(make_cases(store, SHAPES["large"])))
    q = Q()
    [rec] = tick(world, q).records
    assert rec.outcome is SlotOutcome.ENQUEUED and len(q.entries) == 1


def test_a_small_set_under_a_small_row_is_not_refused_by_a_fixed_200(world: Path) -> None:
    store = make_project(world)
    grant(store, *request_of(make_cases(store, [2, 2])))      # 4 actions: far below the old 200
    q = Q()
    [rec] = tick(world, q).records
    assert rec.outcome is SlotOutcome.ENQUEUED


def test_an_unbound_gate_fails_closed_instead_of_inventing_a_request(
    world: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    store = make_project(world)
    grant(store, 999, 999, 99999.0)
    make_cases(store, [2])
    monkeypatch.setattr(schedule_gate, "_CHECKS", [])      # run_gates never loaded
    q = Q()
    [rec] = tick(world, q).records
    assert rec.outcome is SlotOutcome.BLOCKED_NO_CREDENTIALS and q.entries == []
    assert (rec.detail or "").startswith("approval_required")


def test_the_scheduler_files_hold_no_literal_or_default_request() -> None:
    root = Path(schedule_gate.__file__).parent
    for name in ("schedule_gate.py", "schedule_wiring.py"):
        assert _bad_request_nodes((root / name).read_text(encoding="utf-8")) == [], name
    assert _bad_request_nodes("CrawlBounds()") and _bad_request_nodes("f(actions=200)")
    assert _bad_request_nodes("f(wall_clock_s=600.0)") and _bad_request_nodes("f(probes=0)")


def _bad_request_nodes(source: str) -> list[int]:
    """Lines that build a request out of a literal or an implicit default."""
    bad = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Name | ast.Attribute) and getattr(
                node, "id", getattr(node, "attr", "")) == "CrawlBounds":
            bad.append(node.lineno)
        if isinstance(node, ast.Constant) and node.value in (200, 600) and not isinstance(
                node.value, bool):
            bad.append(node.lineno)
        if isinstance(node, ast.keyword) and node.arg in {
                "actions", "probes", "wall_clock_s", "max_actions"} and isinstance(
                node.value, ast.Constant):
            bad.append(node.value.lineno)
    return bad


# --- (b) insufficient limits refuse, boundary on both sides --------------------------------
@pytest.mark.parametrize("short", [None, "actions", "probes", "wall clock"])
def test_limits_equal_to_the_request_pass_and_one_short_refuses_naming_the_limit(
    world: Path, short: str | None,
) -> None:
    store = make_project(world)
    need = list(request_of(make_cases(store, SHAPES["mixed"])))
    if short:
        need[("actions", "probes", "wall clock").index(short)] -= 1
    grant(store, *need)
    q = Q()
    [rec] = tick(world, q).records
    if short is None:
        assert rec.outcome is SlotOutcome.ENQUEUED and len(q.entries) == 1
        return
    assert rec.outcome is SlotOutcome.REFUSED          # not widened, not blocked_no_credentials
    assert short in (rec.detail or "") and "short by 1" in (rec.detail or "")
    others = {"actions", "probes", "wall clock"} - {short}
    assert not any(f"{o} needs" in (rec.detail or "") for o in others)
    assert_no_trace(store, q)
    assert SECRET not in (rec.detail or "")


def test_a_missing_credential_value_keeps_its_own_outcome(world: Path) -> None:
    store = make_project(world)
    make_cases(store, [2], keyed=True)
    grant(store, 99, 99, 9999.0)
    (world / ".env").write_text("", encoding="utf-8")
    q = Q()
    [rec] = tick(world, q).records
    assert rec.outcome is SlotOutcome.BLOCKED_NO_CREDENTIALS and q.entries == []


# --- (c) beyond the signed scope ------------------------------------------------------------
def test_growth_past_the_signed_limits_refuses_and_shrinking_back_proceeds(world: Path) -> None:
    store = make_project(world)
    ten = make_cases(store, [3] * 10)
    row = grant(store, *request_of(ten))
    bytes_before = store.paths.approvals.read_bytes()
    q = Q()
    assert tick(world, q, DAY1).records[0].outcome is SlotOutcome.ENQUEUED
    added = make_cases(store, [3] * 30, start=10)
    [grown] = tick(world, q, DAY2).records
    assert grown.outcome is SlotOutcome.REFUSED and "actions" in (grown.detail or "")
    for case in added:
        store.update_case(case.model_copy(update={"status": CaseStatus.RETIRED}))
    assert tick(world, q, DAY3).records[0].outcome is SlotOutcome.ENQUEUED
    assert store.paths.approvals.read_bytes() == bytes_before and row.id  # nothing re-signed


# --- review 2026-11-27: the preview of a non-production project asks the real gate's scope -------
def _non_production_with_foreign_key(world: Path, foreign: bool):
    from autotester.schema.project import SecretRef

    store = make_project(world, production=False)
    project = store.load_project()
    host = "other.test" if foreign else "demo.test"
    store.save_project(project.model_copy(update={"secrets": [
        *project.secrets, SecretRef(key="DEMO_TOKEN", domains=[host])]}))
    with (world / ".env").open("a", encoding="utf-8") as env:
        env.write("DEMO_TOKEN=synthetic-token\n")
    [case] = make_cases(store, [2])
    fill = case.steps[-1].model_copy(update={
        "action": "fill", "target": "#tok", "value": "{{SECRET:DEMO_TOKEN}}"})
    store.update_case(case.model_copy(update={"steps": [*case.steps[:-1], fill]}))
    return store


def _snapshot(root: Path) -> dict[str, bytes]:
    return {str(f): f.read_bytes() for f in sorted(root.rglob("*")) if f.is_file()}


@pytest.mark.parametrize(("foreign", "human_row"), [(True, False), (False, False), (True, True)],
                         ids=["key-out-of-scope", "key-in-scope", "out-of-scope-human-row"])
def test_a_non_production_preview_agrees_with_the_real_gate_on_account_scope(
        world: Path, foreign: bool, human_row: bool) -> None:
    store = _non_production_with_foreign_key(world, foreign)
    if human_row:  # the real check falls back to a human-granted row; so must the preview
        store.add_approval(grant(store, 99, 99, 9999.0).model_copy(
            update={"production": False}).sign())
    before = _snapshot(world)
    preview = real_preview("demo", world)
    assert _snapshot(world) == before  # the preview wrote nothing: no row, key, lock or .env
    gate = real_gate("demo", world)(Slot("demo:fixed:x", DAY1, None))  # type: ignore[arg-type]
    blocked = foreign and not human_row
    assert (preview is None) == (gate is None) == (not blocked), (preview, gate)
    if blocked:
        assert preview.split(":")[0] == gate.split(":")[0] == "approval_required"
        assert "out of scope" in gate  # the preview prints only the refusal's first line
