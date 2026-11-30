"""Load the BRAVE startup banner shared by the CLI, serve, TUI, and log files."""

from __future__ import annotations

from importlib.resources import files


def load_banner() -> list[str]:
    """Return the banner as a list of lines without trailing newlines."""
    return files("brave").joinpath("banner").read_text(encoding="utf-8").splitlines()
