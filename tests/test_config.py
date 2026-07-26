"""Unit tests for debugx.config.CaptureConfig."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from debugx.config import CaptureConfig
from debugx.exceptions import ConfigError, ValidationError


class TestDefaults:
    def test_default_output_formats(self) -> None:
        config = CaptureConfig()
        assert config.output == ("html", "json", "markdown")

    def test_defaults_enable_all_collectors(self) -> None:
        config = CaptureConfig()
        assert config.include_git
        assert config.include_network
        assert config.mask_secrets


class TestFromKwargs:
    def test_known_keys_are_applied(self) -> None:
        config = CaptureConfig.from_kwargs(include_git=False, mask_secrets=False)
        assert config.include_git is False
        assert config.mask_secrets is False

    def test_unknown_keys_go_to_extra(self) -> None:
        config = CaptureConfig.from_kwargs(some_plugin_option="value")
        assert config.extra["some_plugin_option"] == "value"

    def test_explicit_extra_kwarg_is_not_double_wrapped(self) -> None:
        config = CaptureConfig.from_kwargs(extra={"path": "/x"})
        assert config.extra == {"path": "/x"}

    def test_explicit_extra_kwarg_merges_with_unknown_keys(self) -> None:
        config = CaptureConfig.from_kwargs(extra={"path": "/x"}, task_id="abc")
        assert config.extra == {"path": "/x", "task_id": "abc"}

    def test_string_output_is_normalised(self) -> None:
        config = CaptureConfig.from_kwargs(output="json")
        assert config.output == ("json",)

    def test_invalid_output_raises(self) -> None:
        with pytest.raises(ValidationError):
            CaptureConfig.from_kwargs(output=["not-a-format"])


class TestFromFile:
    def test_loads_json_config(self, tmp_path: Path) -> None:
        path = tmp_path / "debugx.json"
        path.write_text(json.dumps({"output": ["json"], "mask_secrets": False}))
        config = CaptureConfig.from_file(path)
        assert config.output == ("json",)
        assert config.mask_secrets is False

    def test_loads_toml_config(self, tmp_path: Path) -> None:
        path = tmp_path / "debugx.toml"
        path.write_text('output = ["html"]\ncompress = true\n')
        config = CaptureConfig.from_file(path)
        assert config.output == ("html",)
        assert config.compress is True

    def test_loads_toml_under_tool_debugx_table(self, tmp_path: Path) -> None:
        path = tmp_path / "pyproject.toml"
        path.write_text('[tool.debugx]\noutput = ["markdown"]\n')
        config = CaptureConfig.from_file(path)
        assert config.output == ("markdown",)

    def test_missing_file_raises_config_error(self, tmp_path: Path) -> None:
        with pytest.raises(ConfigError):
            CaptureConfig.from_file(tmp_path / "nope.toml")

    def test_invalid_json_raises_config_error(self, tmp_path: Path) -> None:
        path = tmp_path / "bad.json"
        path.write_text("{not valid json")
        with pytest.raises(ConfigError):
            CaptureConfig.from_file(path)


class TestMergedWith:
    def test_overrides_only_provided_fields(self) -> None:
        base = CaptureConfig(include_git=False)
        merged = base.merged_with(include_network=False)
        assert merged.include_git is False
        assert merged.include_network is False

    def test_none_values_do_not_override(self) -> None:
        base = CaptureConfig(compress=True)
        merged = base.merged_with(compress=None)
        assert merged.compress is True
