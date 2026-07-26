"""Version information for debugx.

The single source of truth for the package version. ``pyproject.toml``
reads this value dynamically so the version only needs to be bumped here.
"""

from __future__ import annotations

__version__: str = "0.1.0"
__schema_version__: str = "1.0"

__all__ = ["__version__", "__schema_version__"]
