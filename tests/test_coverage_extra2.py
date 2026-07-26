"""Further targeted tests closing remaining coverage gaps."""

from __future__ import annotations

import traceback
from pathlib import Path

import pytest

from debugx import capture
from debugx.collectors.exception import ExceptionCollector
from debugx.collectors.git import GitCollector
from debugx.collectors.stacktrace import StacktraceCollector
from debugx.config import CaptureConfig
from debugx.core.collector import Collector, CollectorRunner
from debugx.core.plugin_manager import PluginResult
from debugx.exceptions import OutputError
from debugx.outputs import html as html_output
from debugx.outputs import json as json_output
from debugx.outputs import markdown as markdown_output
from debugx.plugins.base import PluginMetadata, registry
from debugx.utils.filesystem import human_readable_size, tail_lines
from debugx.utils.masking import mask_object


class TestMaskObjectEdgeCases:
    def test_set_of_scalars_roundtrips_as_set(self) -> None:
        result = mask_object({1, 2, 3})
        assert result == {1, 2, 3}

    def test_generic_sequence_is_masked_elementwise(self) -> None:
        result = mask_object(range(3))
        assert result == [0, 1, 2]

    def test_unknown_object_falls_back_to_str(self) -> None:
        class Weird:
            __slots__ = ()

            def __repr__(self) -> str:
                return "<weird>"

        assert mask_object(Weird()) == "<weird>"


class TestHumanReadableSizeExabytes:
    def test_extremely_large_value_reaches_eb(self) -> None:
        result = human_readable_size(1024**7)
        assert result.endswith("EB")


class TestTailLinesSeeksFromEnd:
    def test_large_file_seeks_from_end(self, tmp_path: Path) -> None:
        log_file = tmp_path / "big.log"
        log_file.write_text("\n".join(f"line-{i}" for i in range(1000)))
        lines = tail_lines(log_file, 3, max_bytes=200)
        assert lines[-1] == "line-999"


class TestCollectorAbstractMethod:
    def test_base_collect_raises_not_implemented_directly(self, config: CaptureConfig) -> None:
        class _PassthroughCollector(Collector):
            name = "passthrough"

            def collect(self):
                return super().collect()  # type: ignore[safe-super]

        with pytest.raises(NotImplementedError):
            _PassthroughCollector(config).collect()

    def test_collector_runner_isolates_the_same_failure(self, config: CaptureConfig) -> None:
        class _PassthroughCollector(Collector):
            name = "passthrough"

            def collect(self):
                return super().collect()  # type: ignore[safe-super]

        result = CollectorRunner.run(_PassthroughCollector(config))
        assert not result.success
        assert result.exception_type == "NotImplementedError"


class TestPluginRegistryUnregister:
    def test_unregister_removes_plugin(self) -> None:
        registry.register(PluginMetadata(name="temp", func=lambda: {}))
        assert registry.get("temp") is not None
        registry.unregister("temp")
        assert registry.get("temp") is None


class TestPluginResultToDictFailure:
    def test_failure_payload_includes_error_and_timeout_flag(self) -> None:
        result = PluginResult(
            name="x", version="1.0", source="local", error="boom", success=False, timed_out=True
        )
        payload = result.to_dict()
        assert payload["error"] == "boom"
        assert payload["timed_out"] is True


class TestGitCollectorEdgeCases:
    def test_git_not_on_path(
        self, tmp_path: Path, config: CaptureConfig, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        (tmp_path / ".git").mkdir()
        monkeypatch.chdir(tmp_path)
        import shutil

        monkeypatch.setattr(shutil, "which", lambda name: None)
        data = GitCollector(config).collect()
        assert data["is_repository"] is True
        assert "note" in data

    def test_run_returns_none_on_missing_executable(self) -> None:
        result = GitCollector._run("/definitely/not/a/real/git/binary", Path("."), ["status"])
        assert result is None

    def test_sanitise_remote_returns_unchanged_when_at_sign_before_scheme_split(self) -> None:
        # "@" appears in the scheme portion, not after "://", so there is
        # nothing valid to strip and the original URL is returned untouched.
        url = "weird@scheme://host/path"
        assert GitCollector._sanitise_remote(url) == url

    def test_sanitise_remote_passthrough_for_plain_url(self) -> None:
        url = "https://github.com/org/repo.git"
        assert GitCollector._sanitise_remote(url) == url


class TestExceptionCollectorImplicit:
    def test_captures_exception_from_sys_exc_info(self, config: CaptureConfig) -> None:
        try:
            raise KeyError("implicit")
        except KeyError:
            data = ExceptionCollector(config).collect()

        assert data["present"] is True
        assert data["explicit"] is False
        assert data["type"] == "KeyError"


class TestStacktraceCollectorFallback:
    def test_falls_back_to_full_stack_when_all_frames_are_internal(
        self, config: CaptureConfig, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        fake_frame = traceback.FrameSummary("/site-packages/debugx/core/capture.py", 10, "capture")

        monkeypatch.setattr(traceback, "extract_stack", lambda: [fake_frame])
        data = StacktraceCollector(config).collect()
        assert data["depth"] == 1
        assert data["frames"][0]["function"] == "capture"


class TestOutputWriteFailures:
    def test_json_write_failure_raises_output_error(self, tmp_path: Path) -> None:
        from debugx.core.snapshot import Snapshot

        with pytest.raises(OutputError):
            json_output.write(Snapshot(), tmp_path)  # a directory, not a file

    def test_markdown_write_failure_raises_output_error(self, tmp_path: Path) -> None:
        from debugx.core.snapshot import Snapshot

        with pytest.raises(OutputError):
            markdown_output.write(Snapshot(), tmp_path)

    def test_html_write_failure_raises_output_error(self, tmp_path: Path) -> None:
        from debugx.core.snapshot import Snapshot

        with pytest.raises(OutputError):
            html_output.write(Snapshot(), tmp_path)


class TestMarkdownEmptyData:
    def test_empty_collector_data_renders_placeholder(self) -> None:
        from debugx.core.snapshot import Snapshot

        snapshot = Snapshot(collectors={"empty_one": {"success": True, "execution_time": 0.0, "data": {}}})
        text = markdown_output.render(snapshot)
        assert "_no data_" in text

    def test_failed_plugin_renders_error_block(self) -> None:
        from debugx.core.snapshot import Snapshot

        snapshot = Snapshot(plugins=[{"name": "p", "version": "1.0", "success": False, "error": "boom"}])
        text = markdown_output.render(snapshot)
        assert "boom" in text


class TestCaptureVerboseAndPluginsDisabled:
    def test_verbose_capture_runs_without_error(self, output_dir: Path) -> None:
        result = capture(output=["json"], output_directory=str(output_dir), verbose=True)
        assert result.snapshot.summary["collectors_run"] > 0

    def test_plugins_disabled_returns_no_plugin_results(self, output_dir: Path) -> None:
        result = capture(output=["json"], output_directory=str(output_dir), plugins_enabled=False)
        assert result.snapshot.plugins == []
