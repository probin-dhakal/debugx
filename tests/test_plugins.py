"""Unit tests for the debugx plugin system (@plugin decorator, registry, manager)."""

from __future__ import annotations

import time

from debugx.core.plugin_manager import PluginManager
from debugx.plugins.base import plugin, registry


class TestPluginDecorator:
    def test_registers_with_defaults(self) -> None:
        @plugin()
        def my_plugin() -> dict:
            return {"ok": True}

        meta = registry.get("my_plugin")
        assert meta is not None
        assert meta.version == "0.1.0"
        assert meta.priority == 100
        assert meta.enabled is True

    def test_custom_metadata_is_stored(self) -> None:
        @plugin(name="custom", version="2.0", priority=5, timeout=1.5, enabled=False)
        def _fn() -> dict:
            return {}

        meta = registry.get("custom")
        assert meta.version == "2.0"
        assert meta.priority == 5
        assert meta.timeout == 1.5
        assert meta.enabled is False

    def test_decorated_function_still_callable_directly(self) -> None:
        @plugin(name="direct")
        def my_fn() -> dict:
            return {"value": 42}

        assert my_fn() == {"value": 42}


class TestPluginRegistry:
    def test_all_sorted_by_priority(self) -> None:
        @plugin(name="low_priority_number", priority=1)
        def a() -> dict:
            return {}

        @plugin(name="high_priority_number", priority=50)
        def b() -> dict:
            return {}

        names = [p.name for p in registry.all()]
        assert names.index("low_priority_number") < names.index("high_priority_number")

    def test_set_enabled_toggles_plugin(self) -> None:
        @plugin(name="toggle_me")
        def _fn() -> dict:
            return {}

        assert registry.set_enabled("toggle_me", False)
        assert registry.get("toggle_me").enabled is False

    def test_set_enabled_returns_false_for_unknown(self) -> None:
        assert registry.set_enabled("does-not-exist", False) is False


class TestPluginManager:
    def test_runs_registered_plugin_successfully(self) -> None:
        @plugin(name="healthy")
        def check() -> dict:
            return {"status": "ok"}

        manager = PluginManager(discover_entry_points=False)
        results = manager.run_all()
        assert len(results) == 1
        assert results[0].success
        assert results[0].data == {"status": "ok"}

    def test_plugin_exception_is_isolated(self) -> None:
        @plugin(name="crashy")
        def crash() -> dict:
            raise RuntimeError("plugin exploded")

        manager = PluginManager(discover_entry_points=False)
        results = manager.run_all()
        assert len(results) == 1
        assert not results[0].success
        assert "plugin exploded" in results[0].error

    def test_plugin_timeout_is_enforced(self) -> None:
        @plugin(name="slow", timeout=0.05)
        def slow() -> dict:
            time.sleep(2)
            return {}

        manager = PluginManager(discover_entry_points=False)
        start = time.perf_counter()
        results = manager.run_all()
        elapsed = time.perf_counter() - start
        assert elapsed < 1.5  # we must not block on the hung plugin
        assert not results[0].success
        assert results[0].timed_out

    def test_plugin_returning_non_dict_is_reported_as_error(self) -> None:
        @plugin(name="bad_return")
        def bad() -> dict:
            return "not a dict"  # type: ignore[return-value]

        manager = PluginManager(discover_entry_points=False)
        results = manager.run_all()
        assert not results[0].success
        assert "dict" in results[0].error

    def test_disabled_plugins_excluded_by_default(self) -> None:
        @plugin(name="disabled_one", enabled=False)
        def _fn() -> dict:
            return {}

        manager = PluginManager(discover_entry_points=False)
        results = manager.run_all(only_enabled=True)
        assert results == []

    def test_no_plugins_returns_empty_list(self) -> None:
        manager = PluginManager(discover_entry_points=False)
        assert manager.run_all() == []
