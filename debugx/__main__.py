"""Enables ``python -m debugx`` as an alias for the ``debugx`` CLI."""

from __future__ import annotations

from debugx.cli import app

if __name__ == "__main__":
    app()
