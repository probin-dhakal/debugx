"""Unit tests for debugx.utils.validators."""

from __future__ import annotations

import pytest

from debugx.exceptions import ValidationError
from debugx.utils.validators import validate_output_directory, validate_output_formats, validate_port


class TestValidateOutputFormats:
    def test_accepts_single_string(self) -> None:
        assert validate_output_formats("html") == ("html",)

    def test_accepts_aliases(self) -> None:
        assert validate_output_formats(["md"]) == ("markdown",)

    def test_deduplicates_preserving_order(self) -> None:
        assert validate_output_formats(["json", "html", "json"]) == ("json", "html")

    def test_rejects_unknown_format(self) -> None:
        with pytest.raises(ValidationError):
            validate_output_formats(["yaml"])

    def test_rejects_empty(self) -> None:
        with pytest.raises(ValidationError):
            validate_output_formats([])


class TestValidateOutputDirectory:
    def test_accepts_nonexistent_directory(self, tmp_path) -> None:
        target = tmp_path / "does" / "not" / "exist"
        assert validate_output_directory(target) == str(target)

    def test_rejects_path_pointing_to_file(self, tmp_path) -> None:
        file_path = tmp_path / "afile.txt"
        file_path.write_text("x")
        with pytest.raises(ValidationError):
            validate_output_directory(file_path)


class TestValidatePort:
    def test_accepts_valid_port(self) -> None:
        assert validate_port(8080) == 8080

    def test_rejects_out_of_range(self) -> None:
        with pytest.raises(ValidationError):
            validate_port(70000)

    def test_rejects_non_int(self) -> None:
        with pytest.raises(ValidationError):
            validate_port("8080")  # type: ignore[arg-type]
