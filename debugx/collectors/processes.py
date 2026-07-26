"""Collects a snapshot of running processes.

Uses ``psutil`` when available (no subprocesses spawned, no shell
invoked). Without it, only the current process is reported -- debugx
never shells out to tools like ``ps`` to enumerate processes, since that
would mean executing external commands with parsed output.
"""

from __future__ import annotations

import os
import sys
from typing import Any

from debugx.core.collector import Collector

_MAX_PROCESSES_LISTED = 50


class ProcessesCollector(Collector):
    """Running processes visible to the current user."""

    name = "processes"

    def collect(self) -> dict[str, Any]:
        try:
            import psutil

            processes = []
            for proc in psutil.process_iter(
                ["pid", "name", "username", "status", "cpu_percent", "memory_percent"]
            ):
                try:
                    info = proc.info
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
                processes.append(
                    {
                        "pid": info.get("pid"),
                        "name": info.get("name"),
                        "username": info.get("username"),
                        "status": info.get("status"),
                        "cpu_percent": info.get("cpu_percent"),
                        "memory_percent": round(info.get("memory_percent") or 0.0, 2),
                    }
                )

            processes.sort(key=lambda p: p.get("memory_percent") or 0.0, reverse=True)
            return {
                "method": "psutil",
                "total_count": len(processes),
                "top_processes": processes[:_MAX_PROCESSES_LISTED],
                "current_pid": os.getpid(),
            }
        except ImportError:
            return {
                "method": "current_process_only",
                "total_count": 1,
                "top_processes": [
                    {
                        "pid": os.getpid(),
                        "name": os.path.basename(sys.executable),
                        "username": None,
                        "status": "running",
                        "cpu_percent": None,
                        "memory_percent": None,
                    }
                ],
                "current_pid": os.getpid(),
                "note": "install 'psutil' for a full process list",
            }
