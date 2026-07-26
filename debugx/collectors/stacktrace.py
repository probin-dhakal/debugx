"""Captures the current Python call stack at the point ``capture()`` runs."""

from __future__ import annotations

import traceback
from typing import Any

from debugx.core.collector import Collector

_FRAMES_TO_SKIP = 0
_MAX_FRAMES = 100


class StacktraceCollector(Collector):
    """The synchronous call stack leading up to the capture call."""

    name = "stacktrace"

    def collect(self) -> dict[str, Any]:
        frames = traceback.extract_stack()
        # Drop debugx's own internal frames (collector/runner/capture) so the
        # report highlights the caller's code, not our plumbing.
        trimmed = [f for f in frames if "debugx" not in f.filename.replace("\\", "/").split("/")[-2:]]
        if not trimmed:
            trimmed = list(frames)

        formatted = traceback.format_list(trimmed[-_MAX_FRAMES:])
        return {
            "depth": len(trimmed),
            "frames": [
                {
                    "file": frame.filename,
                    "line": frame.lineno,
                    "function": frame.name,
                    "code": frame.line,
                }
                for frame in trimmed[-_MAX_FRAMES:]
            ],
            "formatted": "".join(formatted),
        }
