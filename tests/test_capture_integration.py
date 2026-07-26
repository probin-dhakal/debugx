"""Integration tests exercising the full capture() pipeline end-to-end."""

from __future__ import annotations

from pathlib import Path

import pytest

from debugx import CaptureResult, capture
from debugx.collectors import ALL_COLLECTORS
from debugx.plugins.base import plugin


class TestCaptureEndToEnd:
    def test_default_capture_writes_all_three_formats(self, output_dir: Path) -> None:
        result = capture(output_directory=str(output_dir))
        assert isinstance(result, CaptureResult)
        assert (output_dir / "debug_report.html").exists()
        assert (output_dir / "debug_report.json").exists()
        assert (output_dir / "debug_report.md").exists()

    def test_capture_runs_every_collector(self, output_dir: Path) -> None:
        result = capture(output=["json"], output_directory=str(output_dir))
        assert set(result.snapshot.collectors.keys()) == {c.name for c in ALL_COLLECTORS}

    def test_capture_completes_quickly(self, output_dir: Path) -> None:
        import time

        start = time.perf_counter()
        capture(output=["json"], output_directory=str(output_dir))
        assert time.perf_counter() - start < 5.0

    def test_single_format_only_writes_that_file(self, output_dir: Path) -> None:
        result = capture(output=["json"], output_directory=str(output_dir))
        assert list(result.files.keys()) == ["json"]
        assert not (output_dir / "debug_report.html").exists()

    def test_compress_creates_zip(self, output_dir: Path) -> None:
        result = capture(output=["json"], output_directory=str(output_dir), compress=True)
        assert "zip" in result.files
        assert result.files["zip"].exists()

    def test_disabling_a_collector_marks_it_skipped(self, output_dir: Path) -> None:
        result = capture(output=["json"], output_directory=str(output_dir), include_git=False)
        assert result.snapshot.collectors["git"]["skipped"] is True

    def test_capturing_an_exception(self, output_dir: Path) -> None:
        try:
            raise ValueError("something broke")
        except ValueError as exc:
            result = capture(output=["json"], output_directory=str(output_dir), exception=exc)

        exc_data = result.snapshot.collector_data("exception")
        assert exc_data["present"] is True
        assert exc_data["type"] == "ValueError"

    def test_plugin_output_is_included(self, output_dir: Path) -> None:
        @plugin(name="integration_test_plugin")
        def check() -> dict:
            return {"status": "healthy"}

        result = capture(output=["json"], output_directory=str(output_dir))
        names = [p["name"] for p in result.snapshot.plugins]
        assert "integration_test_plugin" in names

    def test_mask_secrets_disabled_end_to_end(
        self, output_dir: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("SUPER_SECRET_TOKEN", "raw-value-here")
        result = capture(output=["json"], output_directory=str(output_dir), mask_secrets=False)
        env_data = result.snapshot.collector_data("environment")
        assert env_data["variables"]["SUPER_SECRET_TOKEN"] == "raw-value-here"


class TestCaptureNeverCrashes:
    def test_one_broken_collector_does_not_stop_the_rest(
        self, output_dir: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from debugx.collectors.cpu import CPUCollector

        def broken_collect(self) -> dict:
            raise RuntimeError("simulated collector failure")

        monkeypatch.setattr(CPUCollector, "collect", broken_collect)
        result = capture(output=["json"], output_directory=str(output_dir))

        assert result.snapshot.collectors["cpu"]["success"] is False
        assert result.snapshot.summary["collectors_failed"] >= 1
        # Every other collector still ran successfully.
        others = [name for name in result.snapshot.collectors if name != "cpu"]
        assert all(
            result.snapshot.collectors[name]["success"] or result.snapshot.collectors[name].get("skipped")
            for name in others
        )
