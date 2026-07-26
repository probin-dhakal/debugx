"""Collects local network information and connectivity status.

This collector never sends application data anywhere. "Internet
availability" is determined with a bare TCP handshake (or a DNS lookup) to
well-known infrastructure hosts -- the same kind of check most CLI tools
perform to decide whether to bother trying a network operation. No payload
is ever transmitted, and debugx does not use the result for anything
except reporting it back to the developer.
"""

from __future__ import annotations

import socket
from typing import Any

from debugx.constants import CONNECTIVITY_CHECK_TARGETS, NETWORK_CHECK_TIMEOUT
from debugx.core.collector import Collector


class NetworkCollector(Collector):
    """Hostname, local IP address, DNS status, and internet reachability."""

    name = "network"

    def collect(self) -> dict[str, Any]:
        hostname = socket.gethostname()
        return {
            "hostname": hostname,
            "local_ip": self._local_ip(),
            "fqdn": socket.getfqdn(),
            "dns_resolution": self._dns_status(),
            "internet_available": self._check_connectivity(),
        }

    @staticmethod
    def _local_ip() -> str | None:
        # UDP "connect" performs no handshake and sends no packets; it only
        # asks the OS routing table which local interface would be used.
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
                sock.settimeout(NETWORK_CHECK_TIMEOUT)
                sock.connect(("1.1.1.1", 80))
                return str(sock.getsockname()[0])
        except OSError:
            try:
                return socket.gethostbyname(socket.gethostname())
            except OSError:
                return None

    @staticmethod
    def _dns_status() -> dict[str, Any]:
        try:
            resolved = socket.gethostbyname("example.com")
            return {"working": True, "resolved_example_com": resolved}
        except OSError as exc:
            return {"working": False, "error": str(exc)}

    @staticmethod
    def _check_connectivity() -> bool:
        for host, port in CONNECTIVITY_CHECK_TARGETS:
            try:
                with socket.create_connection((host, port), timeout=NETWORK_CHECK_TIMEOUT):
                    return True
            except OSError:
                continue
        return False
