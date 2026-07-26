"""Unit tests for debugx.core.collector -- the isolation/timing contract
every collector relies on to guarantee debugx never crashes."""

from __future__ import annotations

from typing import Any

from debugx.config import CaptureConfig
from debugx.core.collector import Collector, CollectorResult, CollectorRunner


class _WorkingCollector(Collector):
    name = "working"

    def collect(self) -> dict[str, Any]:
        return {"ok": True}


class _FailingCollector(Collector):
    name = "failing"

    def collect(self) -> dict[str, Any]:
        raise RuntimeError("boom")


class _GitLikeCollector(Collector):
    """Named 'git' so config.include_git governs its is_enabled() check."""

    name = "git"

    def collect(self) -> dict[str, Any]:
        return {"ran": True}


class TestCollectorRunner:
    def test_successful_collector_returns_data(self, config: CaptureConfig) -> None:
        result = CollectorRunner.run(_WorkingCollector(config))
        assert result.success
        assert result.data == {"ok": True}
        assert result.execution_time >= 0

    def test_failing_collector_is_isolated(self, config: CaptureConfig) -> None:
        result = CollectorRunner.run(_FailingCollector(config))
        assert not result.success
        assert result.exception_type == "RuntimeError"
        assert "boom" in result.error

    def test_disabled_collector_is_skipped_not_run(self) -> None:
        disabled_config = CaptureConfig(include_git=False)
        collector = _GitLikeCollector(disabled_config)
        result = CollectorRunner.run(collector)
        assert result.skipped
        assert result.success

    def test_enabled_collector_runs_normally(self) -> None:
        collector = _GitLikeCollector(CaptureConfig(include_git=True))
        result = CollectorRunner.run(collector)
        assert not result.skipped
        assert result.data == {"ran": True}


class TestCollectorResult:
    def test_to_dict_success(self) -> None:
        result = CollectorResult(name="x", data={"a": 1}, success=True, execution_time=0.1)
        payload = result.to_dict()
        assert payload["data"] == {"a": 1}
        assert "error" not in payload

    def test_to_dict_failure(self) -> None:
        result = CollectorResult(name="x", error="bad", exception_type="ValueError", success=False)
        payload = result.to_dict()
        assert payload["error"] == "bad"
        assert payload["exception"] == "ValueError"

    def test_to_dict_skipped(self) -> None:
        result = CollectorResult(name="x", skipped=True)
        payload = result.to_dict()
        assert payload["skipped"] is True
        assert "data" not in payload
