"""JSON output renderer -- the machine-readable, schema-versioned format."""

from __future__ import annotations

import json
from pathlib import Path

from debugx.core.snapshot import Snapshot
from debugx.exceptions import OutputError


def render(snapshot: Snapshot) -> str:
    """Render a snapshot to a JSON string."""
    return json.dumps(snapshot.to_dict(), indent=2, sort_keys=False, default=str)


def write(snapshot: Snapshot, path: Path) -> Path:
    """Write a snapshot to ``path`` as JSON, returning the path written."""
    try:
        path.write_text(render(snapshot), encoding="utf-8")
    except OSError as exc:
        raise OutputError("json", str(exc)) from exc
    return path
