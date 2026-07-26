"""Structured exception hierarchy for debugx.

All exceptions raised intentionally by debugx inherit from
:class:`DebugXError` so callers can catch the whole family with a single
``except DebugXError`` if they want to. debugx's own collectors and
plugins never let these propagate out of :func:`debugx.capture` -- capture
never crashes the caller's program -- but they are useful when using the
lower-level building blocks directly.
"""

from __future__ import annotations


class DebugXError(Exception):
    """Base class for all debugx exceptions."""


class ConfigError(DebugXError):
    """Raised when the capture configuration is invalid."""


class CollectorError(DebugXError):
    """Raised when a collector fails in a way that must be surfaced.

    Under normal operation collectors never raise this -- failures are
    caught by :class:`~debugx.core.collector.Collector` and recorded on the
    :class:`~debugx.core.collector.CollectorResult` instead. This exists for
    collectors that explicitly want to signal a hard failure to internal
    callers/tests.
    """

    def __init__(self, collector_name: str, message: str) -> None:
        self.collector_name = collector_name
        super().__init__(f"collector '{collector_name}' failed: {message}")


class PluginError(DebugXError):
    """Raised when a plugin misbehaves (e.g. bad return type)."""

    def __init__(self, plugin_name: str, message: str) -> None:
        self.plugin_name = plugin_name
        super().__init__(f"plugin '{plugin_name}' failed: {message}")


class PluginTimeoutError(PluginError):
    """Raised when a plugin exceeds its configured timeout."""

    def __init__(self, plugin_name: str, timeout: float) -> None:
        self.timeout = timeout
        super().__init__(plugin_name, f"exceeded timeout of {timeout}s")


class OutputError(DebugXError):
    """Raised when writing a report to disk fails."""

    def __init__(self, output_format: str, message: str) -> None:
        self.output_format = output_format
        super().__init__(f"failed to write '{output_format}' output: {message}")


class ValidationError(DebugXError):
    """Raised when user-supplied input fails validation."""
