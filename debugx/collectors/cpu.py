"""Collects CPU information, using psutil when available for richer detail."""

from __future__ import annotations

import os
import platform
from typing import Any

from debugx.core.collector import Collector


class CPUCollector(Collector):
    """Logical/physical core counts, frequency, and load where available."""

    name = "cpu"

    def is_enabled(self) -> bool:  # part of runtime/system info, always useful
        return True

    def collect(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "processor": platform.processor() or None,
            "logical_cores": os.cpu_count(),
            "physical_cores": None,
            "frequency_mhz": None,
            "usage_percent": None,
            "load_average": self._load_average(),
        }

        try:
            import psutil

            data["physical_cores"] = psutil.cpu_count(logical=False)
            data["logical_cores"] = psutil.cpu_count(logical=True) or data["logical_cores"]
            freq = psutil.cpu_freq()
            if freq:
                data["frequency_mhz"] = round(freq.current, 2)
            data["usage_percent"] = psutil.cpu_percent(interval=0.1)
        except ImportError:
            data["note"] = "install 'psutil' for detailed CPU metrics"
        except Exception:  # noqa: BLE001, S110 -- psutil is best-effort; missing metrics are fine
            pass

        return data

    @staticmethod
    def _load_average() -> list[float] | None:
        try:
            return [round(x, 2) for x in os.getloadavg()]
        except (OSError, AttributeError):
            return None
