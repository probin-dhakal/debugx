"""Builds a :class:`Snapshot` from raw collector/plugin results.

This is the one place that understands how to turn the flat list of
:class:`~debugx.core.collector.CollectorResult` objects into the richer,
cross-referenced ``summary`` block shown at the top of every report (the
"summary cards" in the HTML dashboard, the headline table in Markdown).
"""

from __future__ import annotations

from typing import Any

from debugx.config import CaptureConfig
from debugx.core.collector import CollectorResult
from debugx.core.plugin_manager import PluginResult
from debugx.core.snapshot import Snapshot


class SnapshotFormatter:
    """Assembles collector/plugin results into a single :class:`Snapshot`."""

    def __init__(self, config: CaptureConfig) -> None:
        self.config = config

    def build(
        self,
        collector_results: list[CollectorResult],
        plugin_results: list[PluginResult],
        *,
        total_duration: float,
    ) -> Snapshot:
        collectors = {result.name: result.to_dict() for result in collector_results}
        plugins = [result.to_dict() for result in plugin_results]

        snapshot = Snapshot(
            duration_seconds=round(total_duration, 4),
            collectors=collectors,
            plugins=plugins,
            summary=self._build_summary(collector_results, plugin_results),
            config=self._config_summary(),
        )

        if self.config.include_performance:
            snapshot.performance = self._build_performance(collector_results, plugin_results, total_duration)

        return snapshot

    def _config_summary(self) -> dict[str, Any]:
        return {
            "mask_secrets": self.config.mask_secrets,
            "output_formats": list(self.config.output),
            "plugins_enabled": self.config.plugins_enabled,
        }

    @staticmethod
    def _build_summary(
        collector_results: list[CollectorResult], plugin_results: list[PluginResult]
    ) -> dict[str, Any]:
        by_name = {r.name: r for r in collector_results}
        failed = [r.name for r in collector_results if not r.success and not r.skipped]
        skipped = [r.name for r in collector_results if r.skipped]

        def data_of(name: str) -> dict[str, Any]:
            result = by_name.get(name)
            if result and result.success and not result.skipped:
                return result.data
            return {}

        python_info = data_of("python_info")
        os_info = data_of("operating_system")
        git_info = data_of("git")
        memory_info = data_of("memory")
        disk_info = data_of("disk")
        exception_info = data_of("exception")
        cpu_info = data_of("cpu")

        return {
            "python_version": python_info.get("version"),
            "platform": os_info.get("platform"),
            "hostname": os_info.get("hostname"),
            "cpu_logical_cores": cpu_info.get("logical_cores"),
            "memory_used_percent": memory_info.get("system_used_percent"),
            "disk_used_percent": disk_info.get("percent_used"),
            "git_branch": git_info.get("branch"),
            "git_commit": git_info.get("commit_short"),
            "git_dirty": git_info.get("is_dirty"),
            "has_active_exception": exception_info.get("present", False),
            "collectors_run": len(collector_results),
            "collectors_failed": len(failed),
            "collectors_skipped": len(skipped),
            "failed_collector_names": failed,
            "plugins_run": len(plugin_results),
            "plugins_failed": len([p for p in plugin_results if not p.success]),
        }

    @staticmethod
    def _build_performance(
        collector_results: list[CollectorResult],
        plugin_results: list[PluginResult],
        total_duration: float,
    ) -> dict[str, Any]:
        collector_entries: list[dict[str, Any]] = [
            {"name": r.name, "execution_time": r.execution_time, "skipped": r.skipped}
            for r in collector_results
        ]
        plugin_entries: list[dict[str, Any]] = [
            {"name": p.name, "execution_time": p.execution_time} for p in plugin_results
        ]
        collector_timings = sorted(
            collector_entries, key=lambda item: float(item["execution_time"]), reverse=True
        )
        plugin_timings = sorted(plugin_entries, key=lambda item: float(item["execution_time"]), reverse=True)
        return {
            "total_duration_seconds": round(total_duration, 4),
            "slowest_collectors": collector_timings[:10],
            "slowest_plugins": plugin_timings[:10],
        }
