"""Collects disk usage for the current working directory's filesystem."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

from debugx.core.collector import Collector
from debugx.utils.filesystem import human_readable_size


class DiskCollector(Collector):
    """Disk usage of the volume containing the current working directory."""

    name = "disk"

    def is_enabled(self) -> bool:
        return True

    def collect(self) -> dict[str, Any]:
        cwd = Path.cwd()
        usage = shutil.disk_usage(cwd)
        percent_used = round((usage.used / usage.total) * 100, 2) if usage.total else 0.0

        data: dict[str, Any] = {
            "path": str(cwd),
            "total": human_readable_size(usage.total),
            "used": human_readable_size(usage.used),
            "free": human_readable_size(usage.free),
            "percent_used": percent_used,
            "total_bytes": usage.total,
            "used_bytes": usage.used,
            "free_bytes": usage.free,
            "partitions": self._partitions(),
        }
        return data

    @staticmethod
    def _partitions() -> list[dict[str, Any]] | None:
        try:
            import psutil

            partitions = []
            for part in psutil.disk_partitions(all=False):
                try:
                    usage = psutil.disk_usage(part.mountpoint)
                except (PermissionError, OSError):
                    continue
                partitions.append(
                    {
                        "device": part.device,
                        "mountpoint": part.mountpoint,
                        "fstype": part.fstype,
                        "total": human_readable_size(usage.total),
                        "percent_used": usage.percent,
                    }
                )
            return partitions
        except ImportError:
            return None
        except Exception:  # noqa: BLE001
            return None
