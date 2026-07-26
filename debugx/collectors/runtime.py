"""Collects process runtime statistics: uptime, PID, GC stats."""

from __future__ import annotations

import gc
import os
import sys
import time
import warnings
from datetime import datetime, timezone
from typing import Any

from debugx.core.collector import Collector

_PROCESS_START = time.time()


class RuntimeCollector(Collector):
    """Process identity, uptime, garbage collector, and warnings state."""

    name = "runtime"

    def collect(self) -> dict[str, Any]:
        now = time.time()
        return {
            "pid": os.getpid(),
            "parent_pid": os.getppid() if hasattr(os, "getppid") else None,
            "process_start_time_utc": datetime.fromtimestamp(_PROCESS_START, tz=timezone.utc).isoformat(),
            "uptime_seconds": round(now - _PROCESS_START, 3),
            "gc": self._gc_stats(),
            "warnings": self._warnings_state(),
        }

    @staticmethod
    def _gc_stats() -> dict[str, Any]:
        counts = gc.get_count()
        return {
            "enabled": gc.isenabled(),
            "generation_counts": {"gen0": counts[0], "gen1": counts[1], "gen2": counts[2]},
            "tracked_objects": len(gc.get_objects()) if gc.isenabled() else None,
            "thresholds": gc.get_threshold(),
        }

    @staticmethod
    def _warnings_state() -> dict[str, Any]:
        return {
            "python_warn_options": list(sys.warnoptions),
            "active_filters": [str(f) for f in warnings.filters[:20]],
            "filter_count": len(warnings.filters),
        }
