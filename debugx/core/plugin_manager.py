"""Executes registered plugins with isolation, timeouts, and priority ordering.

Plugins run concurrently in a shared thread pool. Each plugin is bounded by
its own ``timeout``: if it hasn't finished in time we stop waiting and
record a timeout result immediately rather than blocking the rest of the
snapshot. Because CPython cannot forcibly kill a thread, a truly hung
plugin's thread is abandoned in the background (the executor is shut down
without waiting) instead of stalling ``capture()`` -- the same trade-off
made by every thread-based timeout mechanism in Python.
"""

from __future__ import annotations

import time
from concurrent.futures import Future, ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeoutError
from dataclasses import dataclass, field
from typing import Any

from debugx.logger import get_logger
from debugx.plugins.base import PluginMetadata, registry
from debugx.plugins.loader import discover_entry_point_plugins

logger = get_logger("core.plugin_manager")


@dataclass
class PluginResult:
    """Outcome of running a single plugin."""

    name: str
    version: str
    source: str
    data: dict[str, Any] = field(default_factory=dict)
    error: str | None = None
    execution_time: float = 0.0
    success: bool = True
    timed_out: bool = False

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "name": self.name,
            "version": self.version,
            "source": self.source,
            "execution_time": self.execution_time,
            "success": self.success,
        }
        if self.success:
            payload["data"] = self.data
        else:
            payload["error"] = self.error
            payload["timed_out"] = self.timed_out
        return payload


class PluginManager:
    """Discovers and executes debugx plugins."""

    def __init__(self, *, discover_entry_points: bool = True) -> None:
        if discover_entry_points:
            discover_entry_point_plugins()

    def list_plugins(self) -> list[PluginMetadata]:
        """Return all registered plugins ordered by priority."""
        return registry.all()

    def run_all(self, *, only_enabled: bool = True) -> list[PluginResult]:
        """Execute every registered plugin and collect results."""
        plugins = [p for p in self.list_plugins() if not only_enabled or p.enabled]
        if not plugins:
            return []

        executor = ThreadPoolExecutor(max_workers=min(8, len(plugins)))
        submissions: list[tuple[PluginMetadata, Future[Any], float]] = [
            (p, executor.submit(p.func), time.perf_counter()) for p in plugins
        ]

        results: list[PluginResult] = []
        try:
            for metadata, future, start in submissions:
                results.append(self._collect_one(metadata, future, start))
        finally:
            # Do not block on threads that ignored their timeout -- they are
            # abandoned to finish (or not) in the background.
            executor.shutdown(wait=False, cancel_futures=False)

        return results

    @staticmethod
    def _collect_one(metadata: PluginMetadata, future: Future[Any], start: float) -> PluginResult:
        try:
            raw = future.result(timeout=metadata.timeout)
        except FutureTimeoutError:
            return PluginResult(
                name=metadata.name,
                version=metadata.version,
                source=metadata.source,
                error=f"plugin exceeded timeout of {metadata.timeout}s",
                execution_time=round(time.perf_counter() - start, 6),
                success=False,
                timed_out=True,
            )
        except Exception as exc:  # noqa: BLE001 - plugin isolation
            logger.warning("plugin '%s' raised an exception", metadata.name, exc_info=True)
            return PluginResult(
                name=metadata.name,
                version=metadata.version,
                source=metadata.source,
                error=str(exc),
                execution_time=round(time.perf_counter() - start, 6),
                success=False,
            )

        elapsed = round(time.perf_counter() - start, 6)
        if not isinstance(raw, dict):
            return PluginResult(
                name=metadata.name,
                version=metadata.version,
                source=metadata.source,
                error=f"plugin must return a dict, got {type(raw).__name__}",
                execution_time=elapsed,
                success=False,
            )

        return PluginResult(
            name=metadata.name,
            version=metadata.version,
            source=metadata.source,
            data=raw,
            execution_time=elapsed,
            success=True,
        )
