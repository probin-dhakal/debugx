"""Tests for individual collectors: every collector must always return a
plain dict and never raise, plus targeted checks of specific behaviour."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from debugx.collectors import ALL_COLLECTORS
from debugx.collectors.docker import DockerCollector
from debugx.collectors.environment import EnvironmentCollector
from debugx.collectors.git import GitCollector
from debugx.collectors.kubernetes import KubernetesCollector
from debugx.collectors.network import NetworkCollector
from debugx.collectors.python_info import PythonInfoCollector
from debugx.config import CaptureConfig


class TestAllCollectorsSmoke:
    @pytest.mark.parametrize("collector_cls", ALL_COLLECTORS, ids=lambda c: c.name)
    def test_collect_returns_dict_without_raising(self, collector_cls, config: CaptureConfig) -> None:
        collector = collector_cls(config)
        result = collector.collect()
        assert isinstance(result, dict)


class TestPythonInfoCollector:
    def test_reports_current_interpreter_version(self, config: CaptureConfig) -> None:
        import platform

        data = PythonInfoCollector(config).collect()
        assert data["version"] == platform.python_version()
        assert data["executable"]


class TestEnvironmentCollector:
    def test_masks_secrets_by_default(self, config: CaptureConfig, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("MY_SECRET_PASSWORD", "hunter2")
        data = EnvironmentCollector(config).collect()
        assert data["variables"]["MY_SECRET_PASSWORD"] == "********"

    def test_respects_mask_secrets_false(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("MY_SECRET_PASSWORD", "hunter2")
        config = CaptureConfig(mask_secrets=False)
        data = EnvironmentCollector(config).collect()
        assert data["variables"]["MY_SECRET_PASSWORD"] == "hunter2"


class TestGitCollector:
    def test_not_a_repository(
        self, tmp_path: Path, config: CaptureConfig, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        data = GitCollector(config).collect()
        assert data["is_repository"] is False

    def test_detects_branch_and_commit_in_real_repo(
        self, tmp_path: Path, config: CaptureConfig, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        git = "git"
        subprocess.run([git, "init", "-q", "-b", "main"], cwd=tmp_path, check=True)
        subprocess.run([git, "config", "user.email", "a@b.com"], cwd=tmp_path, check=True)
        subprocess.run([git, "config", "user.name", "tester"], cwd=tmp_path, check=True)
        (tmp_path / "f.txt").write_text("hello")
        subprocess.run([git, "add", "."], cwd=tmp_path, check=True)
        subprocess.run([git, "commit", "-q", "-m", "initial commit"], cwd=tmp_path, check=True)

        monkeypatch.chdir(tmp_path)
        data = GitCollector(config).collect()
        assert data["is_repository"] is True
        assert data["branch"] == "main"
        assert data["last_commit_message"] == "initial commit"
        assert data["is_dirty"] is False

        (tmp_path / "f.txt").write_text("changed")
        data = GitCollector(config).collect()
        assert data["is_dirty"] is True

    def test_sanitises_credentials_in_remote_url(self) -> None:
        result = GitCollector._sanitise_remote("https://user:secrettoken@github.com/org/repo.git")
        assert "secrettoken" not in result
        assert result == "https://github.com/org/repo.git"


class TestDockerCollector:
    def test_detects_dockerenv_file(self, config: CaptureConfig, monkeypatch: pytest.MonkeyPatch) -> None:
        original_exists = Path.exists

        def fake_exists(self: Path) -> bool:
            if str(self) == "/.dockerenv":
                return True
            return original_exists(self)

        monkeypatch.setattr(Path, "exists", fake_exists)
        data = DockerCollector(config).collect()
        assert data["in_container"] is True
        assert data["detection_method"] == "dockerenv"

    def test_no_docker_detected_on_bare_host(
        self, config: CaptureConfig, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(Path, "exists", lambda self: False)
        monkeypatch.delenv("DEBUGX_FORCE_DOCKER", raising=False)
        data = DockerCollector(config).collect()
        assert data["in_container"] is False


class TestKubernetesCollector:
    def test_detects_in_cluster_via_env_var(
        self, config: CaptureConfig, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("KUBERNETES_SERVICE_HOST", "10.0.0.1")
        monkeypatch.setenv("POD_NAMESPACE", "my-namespace")
        data = KubernetesCollector(config).collect()
        assert data["in_cluster"] is True
        assert data["namespace"] == "my-namespace"

    def test_not_in_cluster_without_markers(
        self, config: CaptureConfig, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.delenv("KUBERNETES_SERVICE_HOST", raising=False)
        data = KubernetesCollector(config).collect()
        assert data["in_cluster"] is False


class TestNetworkCollector:
    def test_dns_failure_is_reported_not_raised(
        self, config: CaptureConfig, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        import socket

        def fake_gethostbyname(host: str) -> str:
            raise OSError("no dns")

        monkeypatch.setattr(socket, "gethostbyname", fake_gethostbyname)
        data = NetworkCollector(config).collect()
        assert data["dns_resolution"]["working"] is False

    def test_no_connectivity_reports_false(
        self, config: CaptureConfig, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        import socket

        def fake_create_connection(*args, **kwargs):
            raise OSError("unreachable")

        monkeypatch.setattr(socket, "create_connection", fake_create_connection)
        data = NetworkCollector(config).collect()
        assert data["internet_available"] is False
