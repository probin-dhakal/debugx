"""Collects information about currently active Python threads."""

from __future__ import annotations

import threading
from typing import Any

from debugx.core.collector import Collector


class ThreadsCollector(Collector):
    """Currently active threads in this process."""

    name = "threads"

    def collect(self) -> dict[str, Any]:
        current = threading.current_thread()
        threads_info = []
        for thread in threading.enumerate():
            threads_info.append(
                {
                    "name": thread.name,
                    "ident": thread.ident,
                    "daemon": thread.daemon,
                    "alive": thread.is_alive(),
                    "is_current": thread is current,
                    "is_main": thread is threading.main_thread(),
                }
            )
        return {
            "active_count": threading.active_count(),
            "threads": threads_info,
        }
