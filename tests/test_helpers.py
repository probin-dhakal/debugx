"""Unit tests for debugx.utils.helpers."""

from __future__ import annotations

import time

from debugx.utils.helpers import bytes_to_mb, first_present, safe_call, timed, truncate


class TestTimed:
    def test_elapsed_is_positive(self) -> None:
        with timed() as timer:
            time.sleep(0.01)
        assert timer.elapsed >= 0.01


class TestSafeCall:
    def test_success_captures_value(self) -> None:
        result = safe_call(lambda: 1 + 1)
        assert result.success
        assert result.value == 2
        assert result.error is None

    def test_failure_captures_exception_without_raising(self) -> None:
        def boom() -> int:
            raise ValueError("nope")

        result = safe_call(boom)
        assert not result.success
        assert isinstance(result.error, ValueError)
        assert result.value is None

    def test_records_execution_time(self) -> None:
        result = safe_call(lambda: time.sleep(0.01))
        assert result.execution_time >= 0.01


class TestTruncate:
    def test_short_text_unchanged(self) -> None:
        assert truncate("hello", max_length=100) == "hello"

    def test_long_text_truncated_with_suffix(self) -> None:
        text = "x" * 5000
        result = truncate(text, max_length=100)
        assert len(result) <= 100
        assert result.endswith("(truncated)")


class TestFirstPresent:
    def test_returns_first_non_none(self) -> None:
        assert first_present({"a": None, "b": 2}, "a", "b") == 2

    def test_returns_none_when_all_missing(self) -> None:
        assert first_present({}, "a", "b") is None


class TestBytesToMb:
    def test_conversion(self) -> None:
        assert bytes_to_mb(1024 * 1024) == 1.0
