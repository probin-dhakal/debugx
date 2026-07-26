"""Collects host operating system, hostname, and architecture information."""

from __future__ import annotations

import platform
import socket
from typing import Any

from debugx.core.collector import Collector


class OperatingSystemCollector(Collector):
    """OS name/version, hostname, and CPU architecture."""

    name = "operating_system"

    def is_enabled(self) -> bool:  # always run -- foundational info
        return True

    def collect(self) -> dict[str, Any]:
        uname = platform.uname()
        return {
            "system": uname.system,
            "release": uname.release,
            "version": uname.version,
            "platform": platform.platform(),
            "hostname": self._hostname(),
            "architecture": platform.machine(),
            "bitness": platform.architecture()[0],
            "byte_order": "little" if self._is_little_endian() else "big",
            "libc": self._libc_version(),
        }

    @staticmethod
    def _hostname() -> str:
        try:
            return socket.gethostname()
        except Exception:  # noqa: BLE001
            return "unknown"

    @staticmethod
    def _is_little_endian() -> bool:
        import sys

        return sys.byteorder == "little"

    @staticmethod
    def _libc_version() -> str | None:
        try:
            name, ver = platform.libc_ver()
            return f"{name} {ver}".strip() or None
        except Exception:  # noqa: BLE001
            return None
