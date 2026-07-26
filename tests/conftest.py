"""Shared pytest fixtures for the debugx test suite."""

from __future__ import annotations

from pathlib import Path

import pytest

from debugx.config import CaptureConfig
from debugx.plugins.base import registry


@pytest.fixture(autouse=True)
def _clear_plugin_registry():
    """Ensure plugin registrations from one test never leak into another."""
    registry.clear()
    yield
    registry.clear()


@pytest.fixture
def config() -> CaptureConfig:
    """A default CaptureConfig, useful wherever a collector needs one."""
    return CaptureConfig()


@pytest.fixture
def output_dir(tmp_path: Path) -> Path:
    directory = tmp_path / "reports"
    directory.mkdir()
    return directory
