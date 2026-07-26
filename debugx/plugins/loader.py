"""Third-party plugin discovery via Python entry points.

Any installed package can ship a debugx plugin without depending on
debugx's internals by declaring it in their own ``pyproject.toml``::

    [project.entry-points."debugx.plugins"]
    my_plugin = "my_package.plugins:my_plugin_function"

The referenced callable must take no arguments and return a mapping, the
same contract as an in-process ``@plugin``-decorated function.
"""

from __future__ import annotations

from importlib.metadata import entry_points

from debugx.constants import DEFAULT_PLUGIN_PRIORITY, DEFAULT_PLUGIN_TIMEOUT_SECONDS, PLUGIN_ENTRY_POINT_GROUP
from debugx.logger import get_logger
from debugx.plugins.base import PluginMetadata, registry

logger = get_logger("plugins.loader")


def discover_entry_point_plugins() -> list[PluginMetadata]:
    """Load and register plugins declared via the ``debugx.plugins`` entry point group.

    Failures to import an individual entry point are logged and skipped --
    a broken third-party plugin must never prevent debugx from running.
    """
    discovered: list[PluginMetadata] = []
    try:
        eps = entry_points(group=PLUGIN_ENTRY_POINT_GROUP)
    except Exception:  # noqa: BLE001 - entry point discovery must never crash
        logger.debug("entry point discovery failed", exc_info=True)
        return discovered

    for ep in eps:
        try:
            func = ep.load()
        except Exception:  # noqa: BLE001 - a broken plugin must not break capture
            logger.warning("failed to load plugin entry point '%s'", ep.name, exc_info=True)
            continue

        if not callable(func):
            logger.warning("entry point '%s' did not resolve to a callable", ep.name)
            continue

        metadata = PluginMetadata(
            name=ep.name,
            func=func,
            version=getattr(func, "__version__", "0.1.0"),
            priority=getattr(func, "__plugin_priority__", DEFAULT_PLUGIN_PRIORITY),
            timeout=getattr(func, "__plugin_timeout__", DEFAULT_PLUGIN_TIMEOUT_SECONDS),
            enabled=True,
            source="entry_point",
            description=(func.__doc__ or "").strip().splitlines()[0] if func.__doc__ else "",
        )
        registry.register(metadata)
        discovered.append(metadata)

    return discovered
