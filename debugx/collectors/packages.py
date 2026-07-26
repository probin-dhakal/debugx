"""Collects installed package names and versions via importlib.metadata."""

from __future__ import annotations

from importlib.metadata import distributions
from typing import Any

from debugx.core.collector import Collector


class PackagesCollector(Collector):
    """Installed distributions in the current environment."""

    name = "packages"

    def collect(self) -> dict[str, Any]:
        packages: dict[str, str] = {}
        for dist in distributions():
            try:
                meta = dist.metadata
                pkg_name = meta["Name"] if meta else None
            except Exception:  # noqa: BLE001
                pkg_name = None
            if not pkg_name:
                continue
            packages[pkg_name] = dist.version

        sorted_names = sorted(packages, key=str.lower)
        return {
            "count": len(packages),
            "packages": {name: packages[name] for name in sorted_names},
        }
