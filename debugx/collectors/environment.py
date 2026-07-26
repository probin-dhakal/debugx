"""Collects environment variables, with secret masking applied."""

from __future__ import annotations

import os
from typing import Any

from debugx.core.collector import Collector
from debugx.utils.masking import mask_environment


class EnvironmentCollector(Collector):
    """The process environment, masked for secrets by default."""

    name = "environment"

    def collect(self) -> dict[str, Any]:
        env = dict(os.environ)
        masked = mask_environment(env, mask_secrets=self.config.mask_secrets)
        return {
            "variable_count": len(env),
            "variables": masked,
            "masked": self.config.mask_secrets,
        }
