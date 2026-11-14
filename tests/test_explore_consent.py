"""The crawl consent pre-flight (`stages/explore_consent.py`).

AT-535 (X10-b condition 3): a synthetic-typing run covered by a production
approval is refused BEFORE the browser opens — D-029's four conditions are
enforced where the run begins, and the refusal names the approval's id. The
base capability is untouched: the same approval still covers an ordinary
READ_ONLY crawl, and a dev-environment approval covers typing.

Contract: qa/contracts/explore.md X10-b (condition 3), qa/contracts/coverage.md
(no coverage claim); gate: qa/gates/live-crawl-target.md (Pathlynks dev).

D-134 rule 1 / X21: a project that declares `crawl_typing` (a test demo account) may type under
a production approval; every other refusal is unchanged with the flag on.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from crawl_fake import make_project

from autotester.schema.approval import RunApproval
from autotester.schema.crawl import CrawlBounds, SafetyPolicy
from autotester.schema.enums import ApprovalKind, WritePolicy
from autotester.schema.project import Project
from autotester.store.project_store import ProjectStore

TYPED_POLICY = SafetyPolicy(write_policy=WritePolicy.TEST_ACCOUNT, synthetic_typing=True)
READ_ONLY_POLICY = SafetyPolicy(write_policy=WritePolicy.READ_ONLY)


def _store_with(tmp_path: Path, production: bool) -> tuple[ProjectStore, object]:
    project = make_project(WritePolicy.TEST_ACCOUNT)
    store = ProjectStore("demo", tmp_path)
    bounds = CrawlBounds()
    store.add_approval(RunApproval(
        project=project.slug, run_kind=ApprovalKind.CRAWL, target=project.base_url,
        scope="production crawl" if production else "dev-environment crawl",
        max_actions=bounds.max_actions, wall_clock_s=bounds.wall_clock_s,
        granted_by="test", granted_at="2026-09-21", expires_at="2099-01-01",
        production=production,
    ).sign())
    return store, project


def test_typing_is_refused_against_a_production_approval(tmp_path: Path) -> None:
    from autotester.core.consent import ApprovalRequired
    from autotester.stages.explore_consent import require_consent

    store, project = _store_with(tmp_path, production=True)
    with pytest.raises(ApprovalRequired, match="synthetic typing"):
        require_consent(project, store, CrawlBounds(), policy=TYPED_POLICY)


def test_the_same_approval_still_covers_an_ordinary_read_only_crawl(
    tmp_path: Path,
) -> None:
    """Condition 3 narrows TYPING runs only — the base capability is unchanged."""
    from autotester.stages.explore_consent import require_consent

    store, project = _store_with(tmp_path, production=True)
    require_consent(project, store, CrawlBounds(), policy=READ_ONLY_POLICY)


def test_typing_runs_against_a_dev_approval(tmp_path: Path) -> None:
    """The happy path the Pathlynks stage-2 crawl will use: TEST_ACCOUNT policy
    + synthetic_typing + a production:false approval — consent holds."""
    from autotester.stages.explore_consent import require_consent

    store, project = _store_with(tmp_path, production=False)
    require_consent(project, store, CrawlBounds(), policy=TYPED_POLICY)

# -- D-134 rule 1 / X21: the project's `crawl_typing` declaration -----------------

def _declaring(project: Project) -> Project:
    return project.model_copy(update={"crawl_typing": True})


def test_crawl_typing_defaults_false_and_a_file_without_it_loads() -> None:
    """X21(a): no existing project file changes behaviour."""
    assert not make_project().crawl_typing  # None: off, and never written (byte identity)
    legacy = make_project().model_dump(mode="json")
    legacy.pop("crawl_typing")
    assert not Project.model_validate(legacy).crawl_typing


def test_a_production_approval_allows_typing_when_the_project_declares_it(tmp_path: Path) -> None:
    """X21(b), flag true: NOT refused on this ground. The approval stays production: true."""
    from autotester.stages.explore_consent import require_consent

    store, project = _store_with(tmp_path, production=True)
    approval = require_consent(_declaring(project), store, CrawlBounds(), policy=TYPED_POLICY)
    assert approval.production is True


def test_flag_on_with_typing_off_is_allowed_and_types_nothing(tmp_path: Path) -> None:
    """X21(b), third direction: the flag alone enables no typing (X10-b condition 1)."""
    from autotester.stages.explore_consent import require_consent
    from autotester.stages.explore_safety import typing_allowed

    store, project = _store_with(tmp_path, production=True)
    require_consent(_declaring(project), store, CrawlBounds(), policy=READ_ONLY_POLICY)
    assert typing_allowed(READ_ONLY_POLICY) is False
    assert typing_allowed(SafetyPolicy(write_policy=WritePolicy.READ_ONLY,
                                       synthetic_typing=True)) is False


def test_the_flag_never_makes_an_unsigned_approval_acceptable(tmp_path: Path) -> None:
    """X21(d)(3): an unsigned row is refused whether or not `crawl_typing` is set."""
    from autotester.core.consent import ApprovalRequired
    from autotester.stages.explore_consent import require_consent

    project = _declaring(make_project(WritePolicy.TEST_ACCOUNT))
    store = ProjectStore("demo", tmp_path)
    store.add_approval(RunApproval(
        project=project.slug, run_kind=ApprovalKind.CRAWL, target=project.base_url,
        scope="dev-environment crawl", max_actions=CrawlBounds().max_actions,
        wall_clock_s=CrawlBounds().wall_clock_s, granted_by="test",
        granted_at="2026-09-21", expires_at="2099-01-01", production=False,
    ))  # never signed
    with pytest.raises(ApprovalRequired):
        require_consent(project, store, CrawlBounds(), policy=TYPED_POLICY)


def test_the_flag_never_flips_the_production_target_check(tmp_path: Path) -> None:
    """X21(d)(3) / D-088: a project that is production still needs a human production row."""
    from autotester.core.consent import ApprovalRequired
    from autotester.stages.explore_consent import require_consent

    store, project = _store_with(tmp_path, production=False)  # a dev row only
    prod = _declaring(project).model_copy(update={"production": True})
    with pytest.raises(ApprovalRequired):
        require_consent(prod, store, CrawlBounds(), policy=TYPED_POLICY)


@pytest.mark.parametrize("label", ["Delete account", "Pay now", "Checkout", "Log out"])
def test_the_deny_list_and_never_click_still_hold_with_the_flag_on(label: str) -> None:
    """X21(d)(1)(2)(5): TEST_ACCOUNT + typing + crawl_typing still refuses destructive,
    payment and session-ending controls by name."""
    from autotester.schema.screen_graph import ElementRef
    from autotester.stages.explore_safety import deny_reason, policy_for

    policy = policy_for(_declaring(make_project(WritePolicy.TEST_ACCOUNT)),
                        synthetic_typing=True)
    assert deny_reason(ElementRef(role="button", name=label, selector="#x"), policy)
