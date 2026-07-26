"""Unit tests for debugx.core.snapshot and debugx.core.formatter."""

from __future__ import annotations

from debugx.config import CaptureConfig
from debugx.core.collector import CollectorResult
from debugx.core.formatter import SnapshotFormatter
from debugx.core.plugin_manager import PluginResult
from debugx.core.snapshot import Snapshot


class TestSnapshot:
    def test_to_dict_contains_core_fields(self) -> None:
        snapshot = Snapshot(collectors={"x": {"success": True, "data": {}}})
        payload = snapshot.to_dict()
        assert "schema_version" in payload
        assert "generated_at" in payload
        assert payload["collectors"] == {"x": {"success": True, "data": {}}}

    def test_performance_omitted_when_none(self) -> None:
        snapshot = Snapshot()
        assert "performance" not in snapshot.to_dict()

    def test_collector_data_returns_none_for_failed(self) -> None:
        snapshot = Snapshot(collectors={"x": {"success": False, "error": "boom"}})
        assert snapshot.collector_data("x") is None

    def test_collector_data_returns_payload_for_success(self) -> None:
        snapshot = Snapshot(collectors={"x": {"success": True, "data": {"a": 1}}})
        assert snapshot.collector_data("x") == {"a": 1}


class TestSnapshotFormatter:
    def _results(self) -> list[CollectorResult]:
        return [
            CollectorResult(
                name="python_info", data={"version": "3.12.0"}, success=True, execution_time=0.01
            ),
            CollectorResult(
                name="operating_system",
                data={"platform": "Linux", "hostname": "box"},
                success=True,
                execution_time=0.02,
            ),
            CollectorResult(
                name="memory", data={"system_used_percent": 50.0}, success=True, execution_time=0.01
            ),
            CollectorResult(name="disk", data={"percent_used": 70.0}, success=True, execution_time=0.01),
            CollectorResult(
                name="git",
                data={"branch": "main", "commit_short": "abc123", "is_dirty": False},
                success=True,
                execution_time=0.01,
            ),
            CollectorResult(name="cpu", data={"logical_cores": 8}, success=True, execution_time=0.01),
            CollectorResult(name="exception", data={"present": False}, success=True, execution_time=0.01),
            CollectorResult(
                name="broken",
                error="failed hard",
                exception_type="RuntimeError",
                success=False,
                execution_time=0.01,
            ),
            CollectorResult(name="skipped_one", skipped=True, success=True),
        ]

    def test_build_summary_pulls_from_collectors(self) -> None:
        config = CaptureConfig()
        formatter = SnapshotFormatter(config)
        snapshot = formatter.build(self._results(), [], total_duration=0.5)

        assert snapshot.summary["python_version"] == "3.12.0"
        assert snapshot.summary["platform"] == "Linux"
        assert snapshot.summary["git_branch"] == "main"
        assert snapshot.summary["collectors_failed"] == 1
        assert snapshot.summary["failed_collector_names"] == ["broken"]
        assert snapshot.summary["collectors_skipped"] == 1

    def test_performance_included_when_enabled(self) -> None:
        config = CaptureConfig(include_performance=True)
        formatter = SnapshotFormatter(config)
        snapshot = formatter.build(self._results(), [], total_duration=0.5)
        assert snapshot.performance is not None
        assert snapshot.performance["total_duration_seconds"] == 0.5

    def test_performance_excluded_when_disabled(self) -> None:
        config = CaptureConfig(include_performance=False)
        formatter = SnapshotFormatter(config)
        snapshot = formatter.build(self._results(), [], total_duration=0.5)
        assert snapshot.performance is None

    def test_plugin_results_included(self) -> None:
        config = CaptureConfig()
        formatter = SnapshotFormatter(config)
        plugin_result = PluginResult(
            name="db", version="1.0", source="local", data={"ok": True}, success=True
        )
        snapshot = formatter.build(self._results(), [plugin_result], total_duration=0.1)
        assert snapshot.plugins[0]["name"] == "db"
        assert snapshot.summary["plugins_run"] == 1
