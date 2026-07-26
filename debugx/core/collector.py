"""The collector contract every ``debugx/collectors/*.py`` module implements.

Design: each collector is a small class implementing the :class:`Collector`
Strategy interface (a single ``collect`` method). :class:`CollectorRunner`
wraps execution with timing and total exception isolation so a single
buggy or environment-dependent collector (e.g. one that assumes ``git`` is
installed) can never take down the whole snapshot -- this is what makes
debugx's "never crash" guarantee possible.
"""

from __future__ import annotations

import traceback
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from debugx.config import CaptureConfig
from debugx.utils.helpers import timed


class Collector(ABC):
    """Base class for all data collectors.

    Subclasses implement :meth:`collect` and return a plain, JSON-serialisable
    dictionary. Anything raised inside ``collect`` is caught by
    :class:`CollectorRunner`, not by the collector itself -- collectors
    should not need their own try/except boilerplate.
    """

    #: Unique, stable identifier used as the key in the snapshot and as the
    #: ``include_<name>`` config flag name.
    name: str = "collector"

    def __init__(self, config: CaptureConfig) -> None:
        self.config = config

    def is_enabled(self) -> bool:
        """Whether this collector should run given the current config.

        Default implementation checks ``config.include_<name>`` when such
        an attribute exists, otherwise always runs (used by collectors like
        ``python_info`` that are never optional).
        """
        flag_name = f"include_{self.name}"
        return bool(getattr(self.config, flag_name, True))

    @abstractmethod
    def collect(self) -> dict[str, Any]:
        """Gather and return this collector's data."""
        raise NotImplementedError


@dataclass
class CollectorResult:
    """Outcome of running a single collector."""

    name: str
    data: dict[str, Any] = field(default_factory=dict)
    error: str | None = None
    exception_type: str | None = None
    execution_time: float = 0.0
    success: bool = True
    skipped: bool = False

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "collector_name": self.name,
            "success": self.success,
            "skipped": self.skipped,
            "execution_time": self.execution_time,
        }
        if self.skipped:
            return payload
        if self.success:
            payload["data"] = self.data
        else:
            payload["error"] = self.error
            payload["exception"] = self.exception_type
        return payload


class CollectorRunner:
    """Executes a single :class:`Collector`, isolating failures."""

    @staticmethod
    def run(collector: Collector) -> CollectorResult:
        if not collector.is_enabled():
            return CollectorResult(name=collector.name, skipped=True, success=True)

        with timed() as timer:
            try:
                data = collector.collect()
                return CollectorResult(
                    name=collector.name,
                    data=data,
                    execution_time=timer.elapsed,
                    success=True,
                )
            except Exception as exc:  # noqa: BLE001 - collectors must never crash capture
                return CollectorResult(
                    name=collector.name,
                    error=str(exc),
                    exception_type=type(exc).__name__,
                    execution_time=timer.elapsed,
                    success=False,
                )
            except BaseException as exc:  # pragma: no cover - e.g. KeyboardInterrupt
                tb = "".join(traceback.format_exception_only(type(exc), exc)).strip()
                return CollectorResult(
                    name=collector.name,
                    error=tb,
                    exception_type=type(exc).__name__,
                    execution_time=timer.elapsed,
                    success=False,
                )
