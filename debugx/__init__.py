"""debugx -- a comprehensive, offline-first Python debugging snapshot tool.

Typical usage::

    from debugx import capture

    capture()

This writes ``debug_report.html``, ``debug_report.json``, and
``debug_report.md`` to the current directory, containing a complete
snapshot of the Python runtime, host system, project, and application
environment. debugx never uploads data anywhere -- everything runs and
stays entirely offline.
"""

from __future__ import annotations

from debugx.config import CaptureConfig
from debugx.core.capture import CaptureResult, capture
from debugx.core.snapshot import Snapshot
from debugx.plugins import plugin
from debugx.version import __schema_version__, __version__

__all__ = [
    "capture",
    "CaptureConfig",
    "CaptureResult",
    "Snapshot",
    "plugin",
    "__version__",
    "__schema_version__",
]
