"""The host's resources: the free-memory reading for the low-memory stop, and the exhaustion test.

Windows reports free commit (`ullAvailPageFile`, the figure that ran out on 2026-11-13), Linux
`MemAvailable`. Anything else, or any error, is `None`, and `None` switches the guard off: this
never raises (qa/contracts/explore.md X25(b), D-136). `is_resource_exhaustion` is X26(a) (D-137):
the errors a crawl must end on instead of recording them as an errored edge. No dependency
beyond the stdlib.
"""

from __future__ import annotations

import ctypes
import errno
import sys
from pathlib import Path

_MB = 1024 * 1024
_EXHAUSTED_ERRNOS = frozenset({errno.ENOMEM, errno.ENOSPC, errno.EMFILE, errno.ENFILE})


def is_resource_exhaustion(exc: BaseException) -> bool:
    """X26(a): `MemoryError`, `RecursionError`, or an `OSError` whose errno is ENOMEM, ENOSPC,
    EMFILE or ENFILE. Any other error (a timeout, ECONNRESET, a refusal) is ordinary."""
    if isinstance(exc, MemoryError | RecursionError):
        return True
    return isinstance(exc, OSError) and exc.errno in _EXHAUSTED_ERRNOS


def raise_if_exhausted(exc: BaseException) -> None:
    """X26: the first line of every `except Exception` that wraps a session call. A resource
    error is re-raised so it reaches the crawl's crash handler; anything else returns and the
    handler goes on as before. One place, so a new handler has one thing to copy."""
    if is_resource_exhaustion(exc):
        raise exc


def parse_meminfo(text: str) -> int | None:
    """`MemAvailable` (kB) of a `/proc/meminfo` text, in MB; None when absent or malformed."""
    for line in text.splitlines():
        if line.startswith("MemAvailable:"):
            parts = line.split()
            return int(parts[1]) // 1024 if len(parts) > 1 and parts[1].isdigit() else None
    return None


def _windows_free_commit_mb() -> int | None:
    class _Status(ctypes.Structure):
        _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]

    status = _Status()
    status.dwLength = ctypes.sizeof(status)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):  # type: ignore[attr-defined]
        return None
    return int(status.ullAvailPageFile // _MB)


def _read() -> int | None:
    if sys.platform == "win32":
        return _windows_free_commit_mb()
    if sys.platform.startswith("linux"):
        return parse_meminfo(Path("/proc/meminfo").read_text(encoding="ascii"))
    return None


def free_memory_mb() -> int | None:
    """Free memory in MB as an int, or None when it cannot be read. Never raises."""
    try:
        return _read()
    except Exception:
        return None
