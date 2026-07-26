"""Detects whether the process is running inside a Kubernetes pod.

Only metadata is collected (namespace, pod, node names) -- the service
account token itself is never read, only its presence is noted, since
that file is a credential.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from debugx.core.collector import Collector

_SA_DIR = Path("/var/run/secrets/kubernetes.io/serviceaccount")


class KubernetesCollector(Collector):
    """Kubernetes namespace, pod, and node information."""

    name = "kubernetes"

    def collect(self) -> dict[str, Any]:
        service_host = os.environ.get("KUBERNETES_SERVICE_HOST")
        in_cluster = bool(service_host) or _SA_DIR.exists()

        namespace = self._read_namespace()
        return {
            "in_cluster": in_cluster,
            "namespace": namespace,
            "pod_name": os.environ.get("POD_NAME") or os.environ.get("HOSTNAME"),
            "node_name": os.environ.get("NODE_NAME"),
            "service_account_present": (_SA_DIR / "token").exists(),
            "api_server_host": service_host,
            "api_server_port": os.environ.get("KUBERNETES_SERVICE_PORT"),
        }

    @staticmethod
    def _read_namespace() -> str | None:
        namespace_file = _SA_DIR / "namespace"
        if namespace_file.exists():
            try:
                return namespace_file.read_text(encoding="utf-8").strip() or None
            except OSError:
                return None
        return os.environ.get("POD_NAMESPACE")
