"""The :class:`Snapshot` data model -- the single object every output
renderer (HTML/Markdown/JSON) consumes.

Keeping one canonical, versioned schema means adding a new output format
never requires touching the collection pipeline, and the JSON output is
simply this object serialised, so it is guaranteed to stay in sync with
the other formats.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from debugx.version import __schema_version__


@dataclass
class Snapshot:
    """A complete debugging snapshot ready to be rendered."""

    generated_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    schema_version: str = __schema_version__
    duration_seconds: float = 0.0
    collectors: dict[str, dict[str, Any]] = field(default_factory=dict)
    plugins: list[dict[str, Any]] = field(default_factory=list)
    summary: dict[str, Any] = field(default_factory=dict)
    performance: dict[str, Any] | None = None
    config: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "schema_version": self.schema_version,
            "generated_at": self.generated_at,
            "duration_seconds": self.duration_seconds,
            "summary": self.summary,
            "collectors": self.collectors,
            "plugins": self.plugins,
            "config": self.config,
        }
        if self.performance is not None:
            payload["performance"] = self.performance
        return payload

    def collector_data(self, name: str) -> dict[str, Any] | None:
        """Convenience accessor for a single collector's ``data`` payload."""
        entry = self.collectors.get(name)
        if not entry or not entry.get("success") or entry.get("skipped"):
            return None
        return entry.get("data")
