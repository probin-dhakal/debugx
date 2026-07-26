"""Targeted tests filling coverage gaps in smaller/edge-case modules."""

from __future__ import annotations

import logging
from pathlib import Path
from types import SimpleNamespace

import pytest
from typer.testing import CliRunner

from debugx import exceptions as exc_module
from debugx.cli import app
from debugx.collectors.docker import DockerCollector
from debugx.collectors.logs import LogsCollector
from debugx.collectors.python_info import PythonInfoCollector
from debugx.config import CaptureConfig
from debugx.logger import enable_verbose_logging, get_logger
from debugx.plugins import loader as loader_module
from debugx.plugins.base import registry
from debugx.utils import terminal

runner = CliRunner()


class TestExceptions:
    def test_collector_error_message(self) -> None:
        err = exc_module.CollectorError("git", "boom")
        assert "git" in str(err)
        assert err.collector_name == "git"

    def test_plugin_error_message(self) -> None:
        err = exc_module.PluginError("db", "boom")
        assert "db" in str(err)

    def test_plugin_timeout_error_message(self) -> None:
        err = exc_module.PluginTimeoutError("db", 2.0)
        assert "2.0" in str(err)
        assert err.timeout == 2.0

    def test_output_error_message(self) -> None:
        err = exc_module.OutputError("html", "disk full")
        assert "html" in str(err)
        assert err.output_format == "html"

    def test_validation_and_config_errors_are_debugx_errors(self) -> None:
        assert isinstance(exc_module.ValidationError("x"), exc_module.DebugXError)
        assert isinstance(exc_module.ConfigError("x"), exc_module.DebugXError)


class TestLogger:
    def test_get_logger_namespacing(self) -> None:
        logger = get_logger("collectors.git")
        assert logger.name == "debugx.collectors.git"

    def test_get_logger_default_namespace(self) -> None:
        assert get_logger().name == "debugx"

    def test_enable_verbose_logging_attaches_handler(self) -> None:
        enable_verbose_logging(level=logging.DEBUG)
        logger = logging.getLogger("debugx")
        assert logger.level == logging.DEBUG
        assert any(isinstance(h, logging.StreamHandler) for h in logger.handlers)


class TestTerminal:
    def test_supports_color_respects_no_color(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("NO_COLOR", "1")
        assert terminal.supports_color() is False

    def test_supports_color_respects_force_color(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.delenv("NO_COLOR", raising=False)
        monkeypatch.setenv("FORCE_COLOR", "1")
        assert terminal.supports_color() is True

    def test_supports_color_false_for_non_tty(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.delenv("NO_COLOR", raising=False)
        monkeypatch.delenv("FORCE_COLOR", raising=False)
        fake_stream = SimpleNamespace(isatty=lambda: False)
        assert terminal.supports_color(fake_stream) is False

    def test_colorize_wraps_when_supported(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("FORCE_COLOR", "1")
        result = terminal.colorize("hi", "red")
        assert result.startswith("\033[31m")

    def test_colorize_passthrough_for_unknown_color(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("FORCE_COLOR", "1")
        assert terminal.colorize("hi", "not-a-color") == "hi"

    def test_terminal_width_falls_back_on_error(self, monkeypatch: pytest.MonkeyPatch) -> None:
        import os

        def raise_oserror():
            raise OSError("no tty")

        monkeypatch.setattr(os, "get_terminal_size", raise_oserror)
        assert terminal.terminal_width(default=42) == 42


class TestPluginLoader:
    def test_discovers_and_registers_entry_point_plugins(self, monkeypatch: pytest.MonkeyPatch) -> None:
        def working_plugin() -> dict:
            return {"ok": True}

        fake_ep = SimpleNamespace(name="ep_plugin", load=lambda: working_plugin)
        monkeypatch.setattr(loader_module, "entry_points", lambda group: [fake_ep])

        discovered = loader_module.discover_entry_point_plugins()
        assert len(discovered) == 1
        assert registry.get("ep_plugin") is not None

    def test_broken_entry_point_is_skipped(self, monkeypatch: pytest.MonkeyPatch) -> None:
        def raise_on_load():
            raise ImportError("missing dependency")

        fake_ep = SimpleNamespace(name="broken_plugin", load=raise_on_load)
        monkeypatch.setattr(loader_module, "entry_points", lambda group: [fake_ep])

        discovered = loader_module.discover_entry_point_plugins()
        assert discovered == []
        assert registry.get("broken_plugin") is None

    def test_non_callable_entry_point_is_skipped(self, monkeypatch: pytest.MonkeyPatch) -> None:
        fake_ep = SimpleNamespace(name="not_callable", load=lambda: "just a string")
        monkeypatch.setattr(loader_module, "entry_points", lambda group: [fake_ep])

        discovered = loader_module.discover_entry_point_plugins()
        assert discovered == []

    def test_entry_points_lookup_failure_is_handled(self, monkeypatch: pytest.MonkeyPatch) -> None:
        def raise_lookup(group):
            raise RuntimeError("broken environment")

        monkeypatch.setattr(loader_module, "entry_points", raise_lookup)
        assert loader_module.discover_entry_point_plugins() == []


class TestDockerCgroupDetection:
    def test_detects_docker_via_cgroup(self, config: CaptureConfig, monkeypatch: pytest.MonkeyPatch) -> None:
        def fake_exists(self: Path) -> bool:
            return str(self) == "/proc/self/cgroup"

        def fake_read_text(self: Path, encoding=None, errors=None) -> str:
            return "12:pids:/docker/abcdef0123456789\n"

        monkeypatch.setattr(Path, "exists", fake_exists)
        monkeypatch.setattr(Path, "read_text", fake_read_text)

        data = DockerCollector(config).collect()
        assert data["in_container"] is True
        assert data["detection_method"] == "cgroup"
        assert data["container_id"] == "abcdef0123456789"

    def test_cgroup_read_error_is_handled(
        self, config: CaptureConfig, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        def fake_exists(self: Path) -> bool:
            return str(self) == "/proc/self/cgroup"

        def fake_read_text(self: Path, encoding=None, errors=None):
            raise OSError("permission denied")

        monkeypatch.setattr(Path, "exists", fake_exists)
        monkeypatch.setattr(Path, "read_text", fake_read_text)

        data = DockerCollector(config).collect()
        assert data["in_container"] is False


class TestPythonInfoVenvDetection:
    def test_conda_environment_detected(self, config: CaptureConfig, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("CONDA_DEFAULT_ENV", "myenv")
        monkeypatch.delenv("VIRTUAL_ENV", raising=False)
        data = PythonInfoCollector(config).collect()
        assert data["virtual_environment"]["type"] == "conda"
        assert data["virtual_environment"]["active"] is True

    def test_pip_version_falls_back_to_none_when_unavailable(
        self, config: CaptureConfig, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        import shutil

        import debugx.collectors.python_info as pi_module

        def raise_not_found(name: str) -> str:
            raise Exception("package not found")

        monkeypatch.setattr(pi_module, "pkg_version", raise_not_found)
        monkeypatch.setattr(shutil, "which", lambda name: None)
        assert pi_module.PythonInfoCollector._pip_version() is None

    def test_pip_version_uses_subprocess_when_metadata_lookup_fails(
        self, config: CaptureConfig, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        import shutil
        import subprocess as subprocess_module

        import debugx.collectors.python_info as pi_module

        def raise_not_found(name: str) -> str:
            raise Exception("package not found")

        monkeypatch.setattr(pi_module, "pkg_version", raise_not_found)
        monkeypatch.setattr(shutil, "which", lambda name: "/usr/bin/pip")
        monkeypatch.setattr(
            subprocess_module,
            "run",
            lambda *a, **k: SimpleNamespace(stdout="pip 24.0 from /usr/lib\n"),
        )
        assert pi_module.PythonInfoCollector._pip_version() == "pip 24.0 from /usr/lib"


class TestLogsCollectorWithRealFiles:
    def test_reads_and_masks_log_file(
        self, tmp_path: Path, config: CaptureConfig, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        (tmp_path / "pyproject.toml").write_text("[project]\nname='x'\n")
        log_file = tmp_path / "app.log"
        log_file.write_text("startup ok\npassword=hunter2\nAKIAIOSFODNN7EXAMPLE leaked\n")

        monkeypatch.chdir(tmp_path)
        data = LogsCollector(config).collect()
        assert data["files_found"] >= 1
        joined = "\n".join(data["logs"][0]["lines"])
        assert "hunter2" not in joined
        assert "AKIAIOSFODNN7EXAMPLE" not in joined


class TestCliExtraFlags:
    def test_capture_all_flags_combined(self, tmp_path: Path) -> None:
        result = runner.invoke(
            app,
            [
                "capture",
                "--all",
                "--compress",
                "--no-network",
                "--no-packages",
                "--no-logs",
                "--no-processes",
                "--no-mask-secrets",
                "-o",
                str(tmp_path),
            ],
        )
        assert result.exit_code == 0
        assert (tmp_path / "debug_report.zip").exists()

    def test_report_all_formats(self, tmp_path: Path) -> None:
        capture_result = runner.invoke(app, ["capture", "--json", "-o", str(tmp_path)])
        assert capture_result.exit_code == 0
        out_dir = tmp_path / "rendered_all"
        result = runner.invoke(
            app, ["report", str(tmp_path / "debug_report.json"), "--all", "-o", str(out_dir)]
        )
        assert result.exit_code == 0
        assert (out_dir / "debug_report.html").exists()
        assert (out_dir / "debug_report.md").exists()

    def test_report_invalid_json_fails_cleanly(self, tmp_path: Path) -> None:
        bad = tmp_path / "bad.json"
        bad.write_text("{not json")
        result = runner.invoke(app, ["report", str(bad)])
        assert result.exit_code == 1

    def test_doctor_when_git_missing(self, monkeypatch: pytest.MonkeyPatch) -> None:
        import shutil

        monkeypatch.setattr(shutil, "which", lambda name: None)
        result = runner.invoke(app, ["doctor"])
        assert result.exit_code == 0
        assert "not found" in result.stdout
