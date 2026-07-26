"""debugx plugin system.

Public re-exports for third-party plugin authors::

    from debugx.plugins import plugin
"""

from __future__ import annotations

from debugx.plugins.base import PluginMetadata, PluginRegistry, plugin, registry
from debugx.plugins.loader import discover_entry_point_plugins

__all__ = [
    "plugin",
    "registry",
    "PluginMetadata",
    "PluginRegistry",
    "discover_entry_point_plugins",
]
