"""Detects whether the current process is running inside a Docker container."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from debugx.core.collector import Collector


class DockerCollector(Collector):
    """Docker container detection and basic container metadata."""

    name = "docker"

    def collect(self) -> dict[str, Any]:
        dockerenv = Path("/.dockerenv").exists()
        cgroup_hit, container_id = self._inspect_cgroup()
        in_container = dockerenv or cgroup_hit or os.environ.get("DEBUGX_FORCE_DOCKER") == "1"

        return {
            "in_container": in_container,
            "container_id": container_id,
            "hostname": os.environ.get("HOSTNAME"),
            "detection_method": "dockerenv" if dockerenv else ("cgroup" if cgroup_hit else None),
        }

    @staticmethod
    def _inspect_cgroup() -> tuple[bool, str | None]:
        cgroup_path = Path("/proc/self/cgroup")
        if not cgroup_path.exists():
            return False, None
        try:
            content = cgroup_path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return False, None

        for line in content.splitlines():
            if "docker" in line or "containerd" in line:
                parts = line.strip().split("/")
                container_id = parts[-1][:64] if parts else None
                return True, (container_id or None)
        return False, None
