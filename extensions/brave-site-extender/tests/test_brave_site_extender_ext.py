"""Tests for the site:generate command of brave-site-extender."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml
from brave_site_extender.brave_site_extender_ext import SiteExtenderExtension


def _inputs(folder: Path) -> dict[str, str]:
    return {
        "analysis": str(_analysis_file(folder)),
        "base_url": "https://api.example.com",
        "name": "orders-api",
    }


def _analysis_file(folder: Path) -> Path:
    path = folder / "analysis.yaml"
    path.write_text(
        yaml.safe_dump(
            {
                "start_path": "/",
                "pages": [{"path": "/", "title": "Home"}],
                "transitions": [],
                "matched_calls": [],
                "unmatched_calls": [],
            }
        ),
        encoding="utf-8",
    )
    return path


def test_site_generate_writes_project_to_output_directory(tmp_path: Path) -> None:
    output = tmp_path / "out"
    command = SiteExtenderExtension().cli_commands({"output_directory": str(output)})[0]

    result = command.invoke(_inputs(tmp_path))

    assert (output / "orders-api").is_dir()
    assert str(output / "orders-api") in result.text


def test_site_generate_fails_without_output_directory(tmp_path: Path) -> None:
    command = SiteExtenderExtension().cli_commands({})[0]

    with pytest.raises(ValueError, match="fix: set output_directory"):
        command.invoke(_inputs(tmp_path))
