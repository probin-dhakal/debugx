"""The ``capture()`` orchestration engine.

This module wires together every other piece of debugx: it builds a
:class:`~debugx.config.CaptureConfig`, runs all enabled collectors
concurrently (I/O-bound work benefits from threads, and total isolation
means a slow collector cannot block others), runs plugins, formats a
:class:`~debugx.core.snapshot.Snapshot`, and writes reports via
:class:`~debugx.core.reporter.Reporter`.
"""

from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from debugx.collectors import ALL_COLLECTORS
from debugx.config import CaptureConfig
from debugx.core.collector import CollectorResult, CollectorRunner
from debugx.core.formatter import SnapshotFormatter
from debugx.core.plugin_manager import PluginManager, PluginResult
from debugx.core.reporter import Reporter
from debugx.core.snapshot import Snapshot
from debugx.logger import enable_verbose_logging, get_logger

logger = get_logger("core.capture")


@dataclass
class CaptureResult:
    """Return value of :func:`capture`.

    Bundles the structured :class:`Snapshot` (for programmatic use, e.g.
    inspecting ``result.snapshot.summary`` in a test) alongside the paths
    of any report files that were written to disk.
    """

    snapshot: Snapshot
    files: dict[str, Path]

    def __repr__(self) -> str:  # pragma: no cover - cosmetic
        written = ", ".join(f"{k}={v}" for k, v in self.files.items())
        return f"CaptureResult({written})"


def _run_collectors(config: CaptureConfig) -> list[CollectorResult]:
    collectors = [cls(config) for cls in ALL_COLLECTORS]
    results: list[CollectorResult] = []
    with ThreadPoolExecutor(max_workers=min(16, max(1, len(collectors)))) as executor:
        futures = [executor.submit(CollectorRunner.run, collector) for collector in collectors]
        for future in futures:
            results.append(future.result())
    return results


def _run_plugins(config: CaptureConfig) -> list[PluginResult]:
    if not config.plugins_enabled:
        return []
    manager = PluginManager()
    return manager.run_all()


def capture(**kwargs: Any) -> CaptureResult:
    """Capture a complete debugging snapshot and write reports to disk.

    This is debugx's primary public API. Called with no arguments it
    writes ``debug_report.html``, ``debug_report.json``, and
    ``debug_report.md`` to the current directory using sensible,
    security-conscious defaults (secret masking on, all collectors on).

    Args:
        **kwargs: Any field of :class:`~debugx.config.CaptureConfig`, e.g.
            ``output``, ``output_directory``, ``mask_secrets``,
            ``include_git``, ``compress``, ``verbose``, ``exception``.

    Returns:
        A :class:`CaptureResult` with the structured snapshot and the
        paths of every report file written.

    Example:
        >>> from debugx import capture
        >>> result = capture(output=["json"], output_directory="./reports")
        >>> result.snapshot.summary["python_version"]  # doctest: +SKIP
    """
    config = CaptureConfig.from_kwargs(**kwargs)
    return capture_with_config(config)


def capture_with_config(config: CaptureConfig) -> CaptureResult:
    """Run a capture from an already-built :class:`CaptureConfig`.

    Used by the CLI, which needs to merge a ``--config`` file with
    individual flag overrides before running -- :func:`capture` itself
    only accepts flat keyword arguments.
    """
    start = time.perf_counter()

    if config.verbose:
        enable_verbose_logging()
        logger.debug("starting capture with config: %s", config)

    collector_results = _run_collectors(config)
    plugin_results = _run_plugins(config)

    total_duration = time.perf_counter() - start
    snapshot = SnapshotFormatter(config).build(
        collector_results, plugin_results, total_duration=total_duration
    )

    files = Reporter(config).write(snapshot)

    if config.verbose:
        logger.debug("capture complete in %.4fs, wrote: %s", total_duration, files)

    return CaptureResult(snapshot=snapshot, files=files)
