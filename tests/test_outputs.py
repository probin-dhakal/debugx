"""Unit tests for debugx.outputs (json, markdown, html renderers)."""

from __future__ import annotations

import json as jsonlib
from pathlib import Path

from debugx.core.snapshot import Snapshot
from debugx.outputs import html as html_output
from debugx.outputs import json as json_output
from debugx.outputs import markdown as markdown_output


def _sample_snapshot() -> Snapshot:
    return Snapshot(
        collectors={
            "python_info": {"success": True, "execution_time": 0.01, "data": {"version": "3.12.0"}},
            "broken": {
                "success": False,
                "execution_time": 0.01,
                "error": "boom",
                "exception": "RuntimeError",
            },
            "skipped_one": {"success": True, "skipped": True, "execution_time": 0.0},
            "exception": {
                "success": True,
                "execution_time": 0.01,
                "data": {
                    "present": True,
                    "type": "ValueError",
                    "message": "bad",
                    "formatted_traceback": "Traceback...\nValueError: bad\n",
                },
            },
        },
        plugins=[
            {
                "name": "db",
                "version": "1.0",
                "source": "local",
                "success": True,
                "execution_time": 0.01,
                "data": {"status": "ok"},
            }
        ],
        summary={
            "python_version": "3.12.0",
            "collectors_run": 4,
            "collectors_failed": 1,
            "has_active_exception": True,
            "plugins_run": 1,
        },
        performance={
            "total_duration_seconds": 0.5,
            "slowest_collectors": [{"name": "python_info", "execution_time": 0.01, "skipped": False}],
            "slowest_plugins": [],
        },
    )


class TestJsonOutput:
    def test_render_produces_valid_json(self) -> None:
        text = json_output.render(_sample_snapshot())
        data = jsonlib.loads(text)
        assert data["summary"]["python_version"] == "3.12.0"

    def test_write_creates_file(self, tmp_path: Path) -> None:
        path = json_output.write(_sample_snapshot(), tmp_path / "out.json")
        assert path.exists()
        assert jsonlib.loads(path.read_text())["schema_version"]


class TestMarkdownOutput:
    def test_render_includes_summary_and_collectors(self) -> None:
        text = markdown_output.render(_sample_snapshot())
        assert "# debugx Debug Report" in text
        assert "python_info" in text
        assert "broken" in text
        assert "FAILED" in text

    def test_render_flags_active_exception(self) -> None:
        text = markdown_output.render(_sample_snapshot())
        assert "active exception was captured" in text

    def test_write_creates_file(self, tmp_path: Path) -> None:
        path = markdown_output.write(_sample_snapshot(), tmp_path / "out.md")
        assert path.exists()
        assert "debugx" in path.read_text()


class TestHtmlOutput:
    def test_render_is_well_formed_document(self) -> None:
        text = html_output.render(_sample_snapshot())
        assert text.strip().startswith("<!doctype html>")
        assert text.strip().endswith("</html>")
        assert "<script" in text

    def test_render_escapes_dangerous_content(self) -> None:
        snapshot = _sample_snapshot()
        snapshot.collectors["python_info"]["data"]["version"] = "<script>alert(1)</script>"
        text = html_output.render(snapshot)
        assert "<script>alert(1)</script>" not in text
        assert "&lt;script&gt;" in text

    def test_embedded_json_data_block_present(self) -> None:
        text = html_output.render(_sample_snapshot())
        assert 'id="debugx-json-data"' in text

    def test_write_creates_file(self, tmp_path: Path) -> None:
        path = html_output.write(_sample_snapshot(), tmp_path / "out.html", markdown_text="# hi")
        assert path.exists()
        assert "<!doctype html>" in path.read_text()

    def test_script_closing_sequence_is_neutralised(self) -> None:
        snapshot = _sample_snapshot()
        snapshot.collectors["python_info"]["data"]["version"] = "</script><script>alert(1)</script>"
        text = html_output.render(snapshot)
        assert "</script><script>alert(1)</script>" not in text
