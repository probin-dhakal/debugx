"""Plugin base types and the ``@plugin`` decorator.

debugx's plugin system is intentionally function-first: a plugin is any
zero-argument callable that returns a JSON-serialisable mapping. The
``@plugin`` decorator attaches metadata (name, version, priority, timeout)
and registers the function in a process-wide registry that
:class:`debugx.core.plugin_manager.PluginManager` reads at capture time.

Example:
    >>> from debugx.plugins.base import plugin
    >>> @plugin(name="database", priority=10, timeout=2.0)
    ... def check_database() -> dict:
    ...     return {"status": "healthy"}
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from debugx.constants import DEFAULT_PLUGIN_PRIORITY, DEFAULT_PLUGIN_TIMEOUT_SECONDS

PluginFunc = Callable[[], dict[str, Any]]


@dataclass(frozen=True)
class PluginMetadata:
    """Metadata describing a registered plugin."""

    name: str
    func: PluginFunc
    version: str = "0.1.0"
    priority: int = DEFAULT_PLUGIN_PRIORITY
    timeout: float = DEFAULT_PLUGIN_TIMEOUT_SECONDS
    enabled: bool = True
    source: str = "local"  # "local" or "entry_point"
    description: str = ""


@dataclass
class PluginRegistry:
    """Process-wide registry of plugins registered via ``@plugin``."""

    _plugins: dict[str, PluginMetadata] = field(default_factory=dict)

    def register(self, metadata: PluginMetadata) -> None:
        self._plugins[metadata.name] = metadata

    def unregister(self, name: str) -> None:
        self._plugins.pop(name, None)

    def get(self, name: str) -> PluginMetadata | None:
        return self._plugins.get(name)

    def all(self) -> list[PluginMetadata]:
        """Return all registered plugins ordered by ascending priority."""
        return sorted(self._plugins.values(), key=lambda p: (p.priority, p.name))

    def clear(self) -> None:
        self._plugins.clear()

    def set_enabled(self, name: str, enabled: bool) -> bool:
        """Enable/disable a plugin by name. Returns ``False`` if not found."""
        existing = self._plugins.get(name)
        if existing is None:
            return False
        self._plugins[name] = PluginMetadata(
            name=existing.name,
            func=existing.func,
            version=existing.version,
            priority=existing.priority,
            timeout=existing.timeout,
            enabled=enabled,
            source=existing.source,
            description=existing.description,
        )
        return True


#: The single process-wide registry used by the ``@plugin`` decorator.
registry = PluginRegistry()


def plugin(
    *,
    name: str | None = None,
    version: str = "0.1.0",
    priority: int = DEFAULT_PLUGIN_PRIORITY,
    timeout: float = DEFAULT_PLUGIN_TIMEOUT_SECONDS,
    enabled: bool = True,
    description: str = "",
) -> Callable[[PluginFunc], PluginFunc]:
    """Decorator registering a function as a debugx plugin.

    Args:
        name: Plugin name shown in reports. Defaults to the function name.
        version: Free-form plugin version string.
        priority: Lower values execute first. Defaults to 100.
        timeout: Seconds allowed before the plugin is aborted.
        enabled: Whether the plugin runs by default.
        description: Human-readable summary shown by ``debugx plugins``.

    Returns:
        The original function, unmodified, so it can still be called or
        tested directly outside of debugx.
    """

    def decorator(func: PluginFunc) -> PluginFunc:
        metadata = PluginMetadata(
            name=name or func.__name__,
            func=func,
            version=version,
            priority=priority,
            timeout=timeout,
            enabled=enabled,
            source="local",
            description=description or (func.__doc__ or "").strip().splitlines()[0] if func.__doc__ else "",
        )
        registry.register(metadata)
        return func

    return decorator
