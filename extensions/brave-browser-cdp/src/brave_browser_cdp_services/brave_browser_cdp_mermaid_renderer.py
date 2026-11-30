"""Render the flow model as a Mermaid flowchart."""

from __future__ import annotations

import re
from typing import Any


class MermaidRenderer:
    """Turn the flow model into Mermaid text. Labels never contain input values."""

    def render(self, model: dict[str, Any]) -> str:
        """Return a Mermaid ``flowchart LR`` document."""
        lines = ["flowchart LR"]
        ids: dict[str, str] = {}
        for page in model["pages"]:
            node = _node_id(page["path"], ids)
            label = _escape(f"{page['title'] or page['path']}\\n{page['path']}")
            lines.append(f'    {node}["{label}"]')
        for transition in model["transitions"]:
            source = _node_id(transition["from"], ids)
            target = _node_id(transition["to"], ids)
            trigger = _escape(transition.get("trigger", ""))
            lines.append(f'    {source} -->|"{trigger}"| {target}')
        return "\n".join(lines) + "\n"


def _node_id(path: str, ids: dict[str, str]) -> str:
    if path not in ids:
        base = "p_" + (re.sub(r"[^A-Za-z0-9]+", "_", path).strip("_") or "root")
        candidate = base
        counter = 2
        while candidate in ids.values():
            candidate = f"{base}_{counter}"
            counter += 1
        ids[path] = candidate
    return ids[path]


def _escape(text: str) -> str:
    return text.replace('"', "'")
