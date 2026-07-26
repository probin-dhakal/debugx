"""Capture configuration.

:class:`CaptureConfig` is the single object threaded through the whole
pipeline (collectors, plugin manager, reporter). Building it once at the
top of :func:`debugx.capture` means every downstream component receives an
already-validated, immutable view of "what to do" instead of a pile of
loose keyword arguments.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field, fields
from pathlib import Path
from typing import Any

from debugx.constants import (
    DEFAULT_OUTPUT_DIRECTORY,
    SUPPORTED_OUTPUT_FORMATS,
)
from debugx.exceptions import ConfigError
from debugx.utils.validators import validate_output_directory, validate_output_formats

try:  # pragma: no cover - exercised indirectly
    import tomllib  # type: ignore[import-not-found]
except ModuleNotFoundError:  # pragma: no cover - Python < 3.11
    import tomli as tomllib  # type: ignore[no-redef]


@dataclass(frozen=True)
class CaptureConfig:
    """Fully resolved configuration for a single :func:`capture` call."""

    output: tuple[str, ...] = SUPPORTED_OUTPUT_FORMATS
    output_directory: str = DEFAULT_OUTPUT_DIRECTORY
    compress: bool = False
    verbose: bool = False

    include_packages: bool = True
    include_git: bool = True
    include_network: bool = True
    include_processes: bool = True
    include_ports: bool = True
    include_logs: bool = True
    include_runtime: bool = True
    include_docker: bool = True
    include_kubernetes: bool = True
    include_project: bool = True
    include_environment: bool = True
    include_stacktrace: bool = True
    include_performance: bool = True
    include_threads: bool = True

    mask_secrets: bool = True
    exception: BaseException | None = None
    plugins_enabled: bool = True

    extra: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        formats = validate_output_formats(self.output)
        object.__setattr__(self, "output", formats)
        directory = validate_output_directory(self.output_directory)
        object.__setattr__(self, "output_directory", directory)

    @classmethod
    def from_kwargs(cls, **kwargs: Any) -> CaptureConfig:
        """Build a config from ``capture(**kwargs)`` style arguments.

        Unknown keys are collected into ``extra`` instead of raising, so
        plugins can define their own capture-time options without needing
        to modify this dataclass.
        """
        known = {f.name for f in fields(cls)}
        accepted = {k: v for k, v in kwargs.items() if k in known}
        leftover = {k: v for k, v in kwargs.items() if k not in known}

        explicit_extra = accepted.pop("extra", {}) or {}
        accepted["extra"] = {**explicit_extra, **leftover}
        return cls(**accepted)

    @classmethod
    def from_file(cls, path: str | Path) -> CaptureConfig:
        """Load configuration from a TOML or JSON file (used by ``--config``)."""
        file_path = Path(path)
        if not file_path.is_file():
            raise ConfigError(f"config file not found: {file_path}")

        try:
            if file_path.suffix.lower() == ".json":
                data = json.loads(file_path.read_text(encoding="utf-8"))
            else:
                with file_path.open("rb") as fh:
                    data = tomllib.load(fh)
                    data = data.get("tool", {}).get("debugx", data)
        except (json.JSONDecodeError, tomllib.TOMLDecodeError) as exc:
            raise ConfigError(f"could not parse config file {file_path}: {exc}") from exc

        if "output" in data and isinstance(data["output"], list):
            data["output"] = tuple(data["output"])

        return cls.from_kwargs(**data)

    def merged_with(self, **overrides: Any) -> CaptureConfig:
        """Return a new config with ``overrides`` applied on top of this one."""
        base = {f.name: getattr(self, f.name) for f in fields(self)}
        base.update({k: v for k, v in overrides.items() if v is not None})
        return CaptureConfig.from_kwargs(**base)
