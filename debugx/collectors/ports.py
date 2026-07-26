"""Collects locally listening TCP ports.

Prefers ``psutil`` (permission-aware, no external processes spawned). When
unavailable, falls back to probing a bounded list of well-known local
ports via a short TCP connect -- localhost only, never a remote scan.
"""

from __future__ import annotations

import socket
from typing import Any

from debugx.constants import COMMON_PORTS
from debugx.core.collector import Collector


class PortsCollector(Collector):
    """Ports currently listening on the local machine."""

    name = "ports"

    def collect(self) -> dict[str, Any]:
        listening = self._via_psutil()
        method = "psutil"
        if listening is None:
            listening = self._via_probe()
            method = "localhost_probe"

        return {
            "method": method,
            "listening_count": len(listening),
            "listening_ports": listening,
        }

    @staticmethod
    def _via_psutil() -> list[dict[str, Any]] | None:
        try:
            import psutil

            results: list[dict[str, Any]] = []
            for conn in psutil.net_connections(kind="inet"):
                if conn.status == psutil.CONN_LISTEN and conn.laddr:
                    port = conn.laddr.port
                    results.append(
                        {
                            "port": port,
                            "address": conn.laddr.ip,
                            "pid": conn.pid,
                            "service_guess": COMMON_PORTS.get(port),
                        }
                    )
            results.sort(key=lambda item: item["port"])
            return results
        except ImportError:
            return None
        except (PermissionError, OSError):
            return []
        except Exception:  # noqa: BLE001
            return None

    @staticmethod
    def _via_probe() -> list[dict[str, Any]]:
        open_ports = []
        for port, service in COMMON_PORTS.items():
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
                sock.settimeout(0.1)
                if sock.connect_ex(("127.0.0.1", port)) == 0:
                    open_ports.append(
                        {"port": port, "address": "127.0.0.1", "pid": None, "service_guess": service}
                    )
        return open_ports
