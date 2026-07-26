"""Collects a summary of currently loaded Python modules."""

from __future__ import annotations

import sys
from typing import Any

from debugx.core.collector import Collector

#: Cap on the number of module names included, to keep reports readable.
_MAX_MODULES_LISTED = 200


class ModulesCollector(Collector):
    """Loaded top-level modules in the current interpreter."""

    name = "modules"

    def collect(self) -> dict[str, Any]:
        all_modules = sorted(sys.modules.keys())
        top_level = sorted({name.split(".")[0] for name in all_modules if not name.startswith("_")})
        return {
            "total_loaded": len(all_modules),
            "top_level_count": len(top_level),
            "top_level_modules": top_level[:_MAX_MODULES_LISTED],
            "truncated": len(top_level) > _MAX_MODULES_LISTED,
        }
