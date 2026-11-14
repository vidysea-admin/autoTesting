"""D-136 review finding 3 (X25): the finish path never reads host memory again.

Split from `test_crawl_coverage_bounds.py` at doctor's 300-line cap. A crawl that ended for any
reason but `low_memory` must never be labelled `bound:low_memory` because the host dipped while it
was finishing, and one that did stop for it still names it, with no host read.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest
from crawl_fake import crawl_it
from test_crawl_coverage_bounds import _runtime

from autotester.schema.crawl import CrawlBounds, CrawlCoverage
from autotester.schema.enums import CrawlStatus
from autotester.stages import crawl_coverage


def test_a_crawl_that_drained_its_frontier_is_never_labelled_low_memory_after_a_late_dip(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The bound is 3000 MB; the crawl drains its frontier with 5000 MB free, and memory dips to
    2900 only once the crawl is finishing. Coverage must name no bound: re-reading the host there
    made a COMPLETED crawl's untried controls read `bound:low_memory`, host-dependent and wrong."""
    from autotester.core import host_memory
    from autotester.stages import explore

    free = {"mb": 5000}
    monkeypatch.setattr(host_memory, "free_memory_mb", lambda: free["mb"])
    real_fold = explore._fold_network_evidence

    def dip_then_fold(rt: object) -> None:
        free["mb"] = 2900  # the first thing `_finish` does; coverage is computed after it
        real_fold(rt)  # type: ignore[arg-type]

    monkeypatch.setattr(explore, "_fold_network_evidence", dip_then_fold)
    seen: dict[str, object] = {}
    real_compute = crawl_coverage.compute_coverage

    def capture(**kwargs: object) -> CrawlCoverage:
        seen.update(kwargs)
        return real_compute(**kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(crawl_coverage, "compute_coverage", capture)

    crawl, _store, _page = crawl_it(tmp_path, bounds=CrawlBounds(min_free_memory_mb=3000))

    assert crawl.stop_reason != "low_memory" and crawl.status is CrawlStatus.COMPLETED
    assert seen["bound"] is None
    assert not any("low_memory" in h.reason for h in crawl.coverage.holes)


def test_the_finish_path_does_not_call_the_memory_reader_at_all(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from autotester.core import host_memory

    def boom() -> int:
        raise AssertionError("the host was read after the crawl had ended")

    monkeypatch.setattr(host_memory, "free_memory_mb", boom)
    seen: dict[str, object] = {}

    def capture(**kwargs: object) -> CrawlCoverage:
        seen.update(kwargs)
        return CrawlCoverage()

    monkeypatch.setattr(crawl_coverage, "compute_coverage", capture)
    crawl_coverage.of_run(
        _runtime(stop_reason="frontier empty", frontier=SimpleNamespace(
            screens_found=1, actions_used=0), bounds=CrawlBounds(min_free_memory_mb=3000)),
        CrawlStatus.COMPLETED)

    assert seen["bound"] is None


def test_a_crawl_that_stopped_for_low_memory_keeps_naming_it(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The latched reason still reaches coverage (the other direction): no host read needed."""
    seen: dict[str, object] = {}

    def capture(**kwargs: object) -> CrawlCoverage:
        seen.update(kwargs)
        return CrawlCoverage()

    monkeypatch.setattr(crawl_coverage, "compute_coverage", capture)
    crawl_coverage.of_run(_runtime(stop_reason="low_memory"), CrawlStatus.STOPPED_BOUND)
    assert seen["bound"] == "low_memory"
