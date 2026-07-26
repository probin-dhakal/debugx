"""Unit tests for debugx.utils.filesystem."""

from __future__ import annotations

from pathlib import Path

from debugx.utils.filesystem import (
    ensure_dir,
    find_file_upwards,
    human_readable_size,
    is_within_size_limit,
    safe_glob,
    tail_lines,
)


class TestHumanReadableSize:
    def test_bytes(self) -> None:
        assert human_readable_size(500) == "500 B"

    def test_kilobytes(self) -> None:
        assert human_readable_size(2048) == "2.0 KB"

    def test_gigabytes(self) -> None:
        assert human_readable_size(2 * 1024**3) == "2.0 GB"


class TestFindFileUpwards:
    def test_finds_marker_in_current_dir(self, tmp_path: Path) -> None:
        marker = tmp_path / "marker.txt"
        marker.write_text("x")
        assert find_file_upwards("marker.txt", start=tmp_path) == marker

    def test_finds_marker_in_ancestor(self, tmp_path: Path) -> None:
        marker = tmp_path / "marker.txt"
        marker.write_text("x")
        nested = tmp_path / "a" / "b" / "c"
        nested.mkdir(parents=True)
        assert find_file_upwards("marker.txt", start=nested) == marker

    def test_returns_none_when_absent(self, tmp_path: Path) -> None:
        assert find_file_upwards("does-not-exist.txt", start=tmp_path, max_levels=2) is None


class TestEnsureDir:
    def test_creates_nested_directory(self, tmp_path: Path) -> None:
        target = tmp_path / "a" / "b"
        result = ensure_dir(target)
        assert result == target
        assert target.is_dir()

    def test_idempotent_on_existing_directory(self, tmp_path: Path) -> None:
        ensure_dir(tmp_path)
        ensure_dir(tmp_path)  # should not raise
        assert tmp_path.is_dir()


class TestTailLines:
    def test_returns_last_n_lines(self, tmp_path: Path) -> None:
        log_file = tmp_path / "app.log"
        log_file.write_text("\n".join(f"line {i}" for i in range(100)))
        lines = tail_lines(log_file, 5)
        assert lines == [f"line {i}" for i in range(95, 100)]

    def test_handles_file_smaller_than_num_lines(self, tmp_path: Path) -> None:
        log_file = tmp_path / "small.log"
        log_file.write_text("only one line")
        assert tail_lines(log_file, 10) == ["only one line"]


class TestSafeGlob:
    def test_matches_patterns_and_caps_results(self, tmp_path: Path) -> None:
        for i in range(5):
            (tmp_path / f"f{i}.log").write_text("x")
        matches = safe_glob(tmp_path, ("*.log",), max_matches=3)
        assert len(matches) == 3


class TestIsWithinSizeLimit:
    def test_small_file_within_limit(self, tmp_path: Path) -> None:
        f = tmp_path / "small.txt"
        f.write_text("hello")
        assert is_within_size_limit(f, max_bytes=100)

    def test_large_file_exceeds_limit(self, tmp_path: Path) -> None:
        f = tmp_path / "big.txt"
        f.write_text("x" * 1000)
        assert not is_within_size_limit(f, max_bytes=100)

    def test_missing_file_returns_false(self, tmp_path: Path) -> None:
        assert not is_within_size_limit(tmp_path / "nope.txt")
