"""`core/host_memory.py`: the free-memory reading the crawl's low-memory stop compares against.

Contract: qa/contracts/explore.md X25(b) (D-136). The real reading is host-dependent, so only its
shape is pinned here; the Linux parser is judged on a fake `/proc/meminfo`.
"""

from __future__ import annotations

import sys

import pytest

from autotester.core import host_memory

MEMINFO = "MemTotal:       16384000 kB\nMemFree:          100000 kB\nMemAvailable:    2048000 kB\n"


def test_the_reading_is_a_nonnegative_int_or_none_on_this_host() -> None:
    reading = host_memory.free_memory_mb()
    assert reading is None or (isinstance(reading, int) and reading >= 0)


@pytest.mark.skipif(sys.platform != "win32", reason="the Windows struct is only read on Windows")
def test_on_windows_the_real_reading_is_an_int_above_zero() -> None:
    """A wrong `MEMORYSTATUSEX` layout reads 0 or garbage, or fails and gives None; each of
    those would still satisfy the loose shape check above, so Windows pins a real figure."""
    reading = host_memory.free_memory_mb()
    assert isinstance(reading, int)
    assert reading > 0


def test_the_linux_reader_returns_mem_available_of_the_proc_file(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """`_read` on a Linux host goes through `/proc/meminfo`; fed a sample text it reports
    `MemAvailable` in MB (not MemFree, not kB)."""

    class _Proc:
        def __init__(self, name: str) -> None:
            assert name == "/proc/meminfo"

        def read_text(self, encoding: str = "") -> str:
            return MEMINFO

    monkeypatch.setattr(host_memory.sys, "platform", "linux")
    monkeypatch.setattr(host_memory, "Path", _Proc)
    assert host_memory.free_memory_mb() == 2000


def test_meminfo_mem_available_is_reported_in_mb() -> None:
    assert host_memory.parse_meminfo(MEMINFO) == 2000


@pytest.mark.parametrize("text", ["", "MemTotal: 5 kB\n", "MemAvailable: lots kB\n"])
def test_a_meminfo_without_a_usable_mem_available_is_none(text: str) -> None:
    assert host_memory.parse_meminfo(text) is None


def test_any_failure_to_read_is_none_never_an_exception(monkeypatch: pytest.MonkeyPatch) -> None:
    def boom() -> int:
        raise OSError("no such counter")

    monkeypatch.setattr(host_memory, "_read", boom)
    assert host_memory.free_memory_mb() is None
