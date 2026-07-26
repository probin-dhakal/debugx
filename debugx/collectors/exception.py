"""Captures the current or explicitly supplied exception, if any.

Supports two modes:
    1. ``capture(exception=some_error)`` -- an explicitly supplied exception.
    2. Calling ``capture()`` from inside an ``except:`` block, where
       ``sys.exc_info()`` reflects the exception being handled.
"""

from __future__ import annotations

import sys
import traceback
from typing import Any

from debugx.core.collector import Collector


class ExceptionCollector(Collector):
    """The active exception and its formatted traceback, when present."""

    name = "exception"

    def is_enabled(self) -> bool:
        return bool(self.config.include_stacktrace)

    def collect(self) -> dict[str, Any]:
        exc = self.config.exception
        if exc is not None:
            return self._format(type(exc), exc, exc.__traceback__, explicit=True)

        exc_type, exc_value, exc_tb = sys.exc_info()
        if exc_value is not None:
            return self._format(exc_type, exc_value, exc_tb, explicit=False)

        return {"present": False}

    @staticmethod
    def _format(
        exc_type: type[BaseException] | None, exc_value: BaseException, exc_tb: Any, *, explicit: bool
    ) -> dict[str, Any]:
        formatted = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
        chain = []
        current: BaseException | None = exc_value
        seen: set[int] = set()
        while current is not None and id(current) not in seen:
            seen.add(id(current))
            chain.append({"type": type(current).__name__, "message": str(current)})
            current = current.__cause__ or current.__context__

        return {
            "present": True,
            "explicit": explicit,
            "type": exc_type.__name__ if exc_type else None,
            "message": str(exc_value),
            "formatted_traceback": formatted,
            "chain": chain,
        }
