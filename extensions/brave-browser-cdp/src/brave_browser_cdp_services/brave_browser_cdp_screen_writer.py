"""Write the analysis files and one YAML screen spec per page."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import yaml

from brave_browser_cdp_services.brave_browser_cdp_mermaid_renderer import MermaidRenderer


class ScreenWriter:
    """Write ``flow.mmd``, ``analysis.yaml``, and ``screens/<name>.yaml``."""

    def __init__(self, renderer: MermaidRenderer) -> None:
        """Store the Mermaid renderer."""
        self._renderer = renderer

    def write(self, model: dict[str, Any], output_dir: Path) -> list[Path]:
        """Write all files and return their paths.

        Raises:
            RuntimeError: A file cannot be written.
        """
        screens_dir = output_dir / "screens"
        try:
            screens_dir.mkdir(parents=True, exist_ok=True)
            written = [self._write_text(output_dir / "flow.mmd", self._renderer.render(model))]
            written.append(self._write_text(output_dir / "analysis.yaml", _dump(_analysis(model))))
            for page in model["pages"]:
                name = _screen_name(page["path"])
                screen = _screen(page, model, name)
                written.append(self._write_text(screens_dir / f"{name}.yaml", _dump(screen)))
        except OSError as error:
            raise RuntimeError(
                f"cannot write analysis to {output_dir}: {error}. fix: verify write access"
            ) from error
        return written

    @staticmethod
    def _write_text(target: Path, text: str) -> Path:
        target.write_text(text, encoding="utf-8")
        return target


def _dump(data: dict[str, Any]) -> str:
    return yaml.safe_dump(data, sort_keys=False, allow_unicode=True)


def _analysis(model: dict[str, Any]) -> dict[str, Any]:
    return {
        "start_path": model["start_path"],
        "pages": [
            {"path": page["path"], "title": page["title"], "screen": _screen_name(page["path"])}
            for page in model["pages"]
        ],
        "transitions": model["transitions"],
        "matched_calls": model["matched_calls"],
        "unmatched_calls": model["unmatched_calls"],
    }


def _screen(page: dict[str, Any], model: dict[str, Any], name: str) -> dict[str, Any]:
    outgoing = [item for item in model["transitions"] if item["from"] == page["path"]]
    return {
        "screen": name,
        "title": page["title"] or page["path"],
        "source_path": page["path"],
        "screenshot": page["screenshot"],
        "fields": [_describe(item) for item in page["fields"]],
        "actions": [_describe(item) for item in page["actions"]],
        "links": [_describe(item) for item in page["links"]],
        "api_calls": [
            {
                "operation_id": call["operation_id"],
                "method": call["method"],
                "path": call["spec_path"],
                "summary": call["summary"],
                "response_fields": call["response_fields"],
            }
            for call in page["api_calls"]
        ],
        "navigates_to": [
            {"screen": _screen_name(item["to"]), "trigger": item["trigger"]} for item in outgoing
        ],
    }


def _describe(element: dict[str, Any]) -> dict[str, str]:
    return {
        "label": element.get("label", ""),
        "tag": element.get("tag", ""),
        "type": element.get("type", ""),
        "name": element.get("name", ""),
    }


def _screen_name(path: str) -> str:
    name = re.sub(r"[^a-z0-9]+", "_", path.lower()).strip("_")
    return name or "root"
