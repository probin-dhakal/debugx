"""CLI tests using Typer's CliRunner (no subprocesses, fast and reliable)."""

from __future__ import annotations

import json
from pathlib import Path

from typer.testing import CliRunner

from debugx.cli import app
from debugx.plugins.base import plugin
from debugx.version import __version__

runner = CliRunner()


class TestVersionCommand:
    def test_prints_version(self) -> None:
        result = runner.invoke(app, ["version"])
        assert result.exit_code == 0
        assert __version__ in result.stdout


class TestSystemCommand:
    def test_prints_system_summary_without_writing_files(self, tmp_path: Path, monkeypatch) -> None:
        monkeypatch.chdir(tmp_path)
        result = runner.invoke(app, ["system"])
        assert result.exit_code == 0
        assert "Hostname" in result.stdout
        assert not (tmp_path / "debug_report.json").exists()


class TestDoctorCommand:
    def test_runs_and_exits_zero(self) -> None:
        result = runner.invoke(app, ["doctor"])
        assert result.exit_code == 0
        assert "debugx doctor" in result.stdout


class TestPluginsCommand:
    def test_lists_no_plugins_message(self) -> None:
        result = runner.invoke(app, ["plugins"])
        assert result.exit_code == 0
        assert "No plugins registered" in result.stdout or "debugx plugins" in result.stdout

    def test_lists_registered_plugin(self) -> None:
        @plugin(name="cli_test_plugin")
        def check() -> dict:
            return {}

        result = runner.invoke(app, ["plugins"])
        assert result.exit_code == 0
        assert "cli_test_plugin" in result.stdout


class TestCaptureCommand:
    def test_capture_writes_default_formats(self, tmp_path: Path) -> None:
        result = runner.invoke(app, ["capture", "-o", str(tmp_path)])
        assert result.exit_code == 0
        assert (tmp_path / "debug_report.html").exists()
        assert (tmp_path / "debug_report.json").exists()
        assert (tmp_path / "debug_report.md").exists()

    def test_capture_json_only(self, tmp_path: Path) -> None:
        result = runner.invoke(app, ["capture", "--json", "-o", str(tmp_path)])
        assert result.exit_code == 0
        assert (tmp_path / "debug_report.json").exists()
        assert not (tmp_path / "debug_report.html").exists()

    def test_capture_no_git_flag(self, tmp_path: Path) -> None:
        result = runner.invoke(app, ["capture", "--json", "--no-git", "-o", str(tmp_path)])
        assert result.exit_code == 0
        data = json.loads((tmp_path / "debug_report.json").read_text())
        assert data["collectors"]["git"]["skipped"] is True

    def test_capture_with_config_file(self, tmp_path: Path) -> None:
        config_path = tmp_path / "debugx.toml"
        config_path.write_text('output = ["json"]\n')
        result = runner.invoke(app, ["capture", "--config", str(config_path), "-o", str(tmp_path)])
        assert result.exit_code == 0
        assert (tmp_path / "debug_report.json").exists()
        assert not (tmp_path / "debug_report.html").exists()

    def test_capture_with_invalid_config_file_fails_cleanly(self, tmp_path: Path) -> None:
        result = runner.invoke(app, ["capture", "--config", str(tmp_path / "missing.toml")])
        assert result.exit_code == 1


class TestReportCommand:
    def test_rerenders_html_from_json_snapshot(self, tmp_path: Path) -> None:
        capture_result = runner.invoke(app, ["capture", "--json", "-o", str(tmp_path)])
        assert capture_result.exit_code == 0

        report_dir = tmp_path / "rendered"
        result = runner.invoke(
            app, ["report", str(tmp_path / "debug_report.json"), "--html", "-o", str(report_dir)]
        )
        assert result.exit_code == 0
        assert (report_dir / "debug_report.html").exists()

    def test_missing_source_file_fails_cleanly(self, tmp_path: Path) -> None:
        result = runner.invoke(app, ["report", str(tmp_path / "nope.json")])
        assert result.exit_code == 1
