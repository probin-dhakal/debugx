"""Small generic helpers shared across collectors and core modules."""

from __future__ import annotations

import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any, Generic, TypeVar

T = TypeVar("T")


@dataclass
class Timer:
    """A simple stopwatch used to time collector/plugin execution."""

    start: float = 0.0
    end: float = 0.0

    @property
    def elapsed(self) -> float:
        stop = self.end or time.perf_counter()
        return round(stop - self.start, 6)


@contextmanager
def timed() -> Iterator[Timer]:
    """Context manager yielding a :class:`Timer` for the wrapped block."""
    timer = Timer(start=time.perf_counter())
    try:
        yield timer
    finally:
        timer.end = time.perf_counter()


@dataclass
class SafeResult(Generic[T]):
    """Outcome of :func:`safe_call`."""

    value: T | None
    error: BaseException | None
    execution_time: float

    @property
    def success(self) -> bool:
        return self.error is None


def safe_call(func: Callable[[], T]) -> SafeResult[T]:
    """Call ``func`` with no arguments, never letting it raise.

    Returns a :class:`SafeResult` capturing the return value (or ``None``),
    any exception raised, and how long the call took. This is the
    foundation of debugx's "never crash" guarantee for collectors.
    """
    with timed() as timer:
        try:
            value = func()
            error: BaseException | None = None
        except BaseException as exc:  # noqa: BLE001 - intentional catch-all
            value = None
            error = exc
    return SafeResult(value=value, error=error, execution_time=timer.elapsed)


def truncate(text: str, max_length: int = 2000, *, suffix: str = "... (truncated)") -> str:
    """Truncate long strings so reports stay a reasonable size."""
    if len(text) <= max_length:
        return text
    return text[: max_length - len(suffix)] + suffix


def first_present(mapping: dict[str, Any], *keys: str) -> Any:
    """Return the first non-``None`` value found in ``mapping`` for ``keys``."""
    for key in keys:
        if key in mapping and mapping[key] is not None:
            return mapping[key]
    return None


def bytes_to_mb(num_bytes: float) -> float:
    """Convert bytes to megabytes, rounded to 2 decimal places."""
    return round(num_bytes / (1024 * 1024), 2)
