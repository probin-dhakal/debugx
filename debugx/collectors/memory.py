"""Collects system and process memory usage."""

from __future__ import annotations

import sys
from typing import Any

from debugx.core.collector import Collector
from debugx.utils.filesystem import human_readable_size


class MemoryCollector(Collector):
    """System-wide and current-process memory usage."""

    name = "memory"

    def is_enabled(self) -> bool:
        return True

    def collect(self) -> dict[str, Any] | dict:
        data: dict[str, Any] = {
            "process_peak_rss": self._process_peak_rss(),
            "system_total": None,
            "system_available": None,
            "system_used_percent": None,
        }

        try:
            import psutil

            vm = psutil.virtual_memory()
            data["system_total"] = human_readable_size(vm.total)
            data["system_available"] = human_readable_size(vm.available)
            data["system_used_percent"] = vm.percent
            data["system_total_bytes"] = vm.total
            data["system_available_bytes"] = vm.available

            process = psutil.Process()
            mem_info = process.memory_info()
            data["process_rss"] = human_readable_size(mem_info.rss)
            data["process_rss_bytes"] = mem_info.rss
        except ImportError:
            data["note"] = "install 'psutil' for system-wide memory metrics"
        except Exception:  # noqa: BLE001, S110 -- psutil is best-effort; missing metrics are fine
            pass

        return data

    @staticmethod
    def _process_peak_rss() -> str | None:
        try:
            import resource  # POSIX only; unavailable on Windows

            usage = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            # Linux reports KB, macOS reports bytes.
            scale = 1024 if sys.platform != "darwin" else 1
            return human_readable_size(usage * scale)
        except (ImportError, AttributeError, ValueError):
            return None
