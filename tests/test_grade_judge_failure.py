"""AT-1423: a judge that cannot give a usable answer is one INCONCLUSIVE verdict, not a dead batch.

`grade()` turns a `ProviderError` from the judge call into an INCONCLUSIVE verdict that names the
failure, so the checkpointed GRADE stage (`orchestrate_downstream`) and the `grade_case` agent tool
(both call `grade()` bare) keep going with the other cases (core-invariants C12: fail closed, never
a guess). Any other exception still aborts the stage (`test_orchestrate_downstream` pins that).
Fakes only: no network, no real key.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from downstream_fixture import downstream_fixture
from test_agent_tools import _case as tool_case
from test_agent_tools import _ctx as tool_ctx
from test_agent_tools import _go, _nav
from test_orchestrate_downstream import _additional_case, _expand

from autotester.core.redact import Redactor
from autotester.providers.base import ProviderError
from autotester.providers.mock import MockProvider
from autotester.schema.enums import EvidenceKind, Outcome, Result
from autotester.schema.run import Evidence, RawResult
from autotester.schema.run_state import PipelineBatch, StageName
from autotester.schema.verdict import Criterion, Judgment, Rubric
from autotester.stages.grade import grade
from autotester.store.filestore import read_json

OMITTED = "judge answer omitted defect_observed after one repair"


def _rubric() -> Rubric:
    return Rubric(id="rub_t", criteria=[Criterion(id="c1", text="x")])


def _raw() -> RawResult:
    return RawResult(case_id="case_t", outcome=Outcome.COMPLETED, evidence=[
        Evidence(kind=EvidenceKind.DOM, path="url http://127.0.0.1/x.html", step_order=1)])


class _Unanswering(MockProvider):
    id = "unanswering"

    def judge(self, *args: Any, **kwargs: Any) -> Any:
        raise ProviderError(OMITTED)


def test_a_judge_that_cannot_answer_grades_inconclusive_not_raises() -> None:
    verdict = grade(_rubric(), _raw(), "run_1", _Unanswering())
    assert verdict.result is Result.INCONCLUSIVE
    assert verdict.grader_provider == "rule"  # no model verdict; same label as the AT-573 path
    assert verdict.rubric_hash == _rubric().fingerprint and verdict.case_id == "case_t"
    assert OMITTED in (verdict.note or "") and verdict.scoreboard.startswith("not judged")


def test_the_failure_note_is_scrubbed_of_known_secret_values() -> None:
    class Leaky(_Unanswering):
        def judge(self, *args: Any, **kwargs: Any) -> Any:
            raise ProviderError("upstream echoed hunter2-value")

    verdict = grade(_rubric(), _raw(), "run_1", Leaky(),
                    redactor=Redactor({"APP_PASS": "hunter2-value"}))
    assert "hunter2-value" not in (verdict.note or "")


def test_a_non_provider_failure_still_raises() -> None:
    class Broken(_Unanswering):
        def judge(self, *args: Any, **kwargs: Any) -> Any:
            raise RuntimeError("bug in our code")

    with pytest.raises(RuntimeError):
        grade(_rubric(), _raw(), "run_1", Broken())


def test_one_unanswered_case_does_not_stop_the_grading_batch(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    f = downstream_fixture(tmp_path)
    store, _, _, _, _, judge, ctx = f
    expanded = _expand(f)
    second = _additional_case(expanded, store, "case-second")
    observed = ctx.runners[StageName.EXECUTE](ctx, expanded)
    real_judge, calls = judge.judge, []

    def first_unanswered(*args: Any, **kwargs: Any) -> Any:
        calls.append(1)
        if len(calls) == 1:
            raise ProviderError(OMITTED)
        return real_judge(*args, **kwargs)

    monkeypatch.setattr(judge, "judge", first_unanswered)
    graded = ctx.runners[StageName.GRADE](ctx, observed)
    batch = read_json(Path(graded), PipelineBatch)
    assert len(batch.verdicts) == 2 and batch.grading_error is None
    assert {v.case_id for v in store.load_verdicts(ctx.run_id)} == {c.id for c in batch.cases}
    assert second.id in {v.case_id for v in batch.verdicts}
    first = next(v for v in batch.verdicts if OMITTED in (v.note or ""))
    assert first.result is Result.INCONCLUSIVE and len(calls) == 2


def test_the_grade_case_agent_tool_reports_an_inconclusive_verdict(tmp_path: Path) -> None:
    from test_agent_tools import Spies

    ctx = tool_ctx(tmp_path, Spies())
    ctx.judge = _Unanswering()
    case = ctx.store.add_case(tool_case([_nav()], rubric=True))
    ctx.store.save_rubric(Rubric(id="r1", case_id=case.id, criteria=[Criterion(id="c1", text="t")]))
    ctx.store.save_result("run-1", RawResult(case_id=case.id, outcome=Outcome.COMPLETED))
    out = _go(ctx, "grade_case", {"case_id": case.id})
    assert out.ok and out.summary.startswith("INCONCLUSIVE")
    assert ctx.store.load_verdicts("run-1")[0].result is Result.INCONCLUSIVE


def test_a_judgment_still_grades_normally() -> None:
    judge = MockProvider(responses={"judge": [Judgment(
        result=Result.PASS, criteria_total=1, criteria_met=1, scoreboard="1/1",
        note="visible", defect_observed=False)]})
    assert grade(_rubric(), _raw(), "run_1", judge).result is Result.PASS
