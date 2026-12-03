"""Parser for the supported Mermaid block-beta subset."""

from __future__ import annotations

import re

from brave_tui.tui_canvas.brave_tui_canvas_diagram import CanvasDiagram
from brave_tui.tui_canvas.brave_tui_canvas_error import CanvasError
from brave_tui.tui_canvas.brave_tui_canvas_error_category import CanvasErrorCategory

_HEADER = "block-beta"
_COLUMNS = re.compile(r"^columns\s+(\d+)$")
_NODE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*(?:\s*\[.*\])?$")
_SPACE = re.compile(r"^space(?::[1-9][0-9]*)?$")


class CanvasBlockParser:
    """Translate block-beta declarations and links into BRAVE's graph model.

    The layered graph layout is used for geometry. Mermaid's explicit column
    packing and spacer geometry are not represented; these are surfaced as
    warnings rather than silently treated as exact block layout.
    """

    def parse(self, source: str) -> CanvasDiagram:
        """Parse block-beta declarations and links.

        Supported statements are one node declaration per line, standard
        flowchart links, and a positive columns N directive.
        """
        lines = source.splitlines()
        header_index = next(
            (index for index, raw in enumerate(lines) if raw.strip() and not raw.strip().startswith("%%")),
            None,
        )
        if header_index is None or lines[header_index].strip() != _HEADER:
            raise CanvasError(
                CanvasErrorCategory.PARSE,
                "expected a block-beta header",
                line=header_index + 1 if header_index is not None else None,
                fix="Start the source with 'block-beta'.",
            )
        translated = ["flowchart TB"]
        warnings: list[str] = []
        for number, raw in enumerate(lines[header_index + 1 :], start=header_index + 2):
            text = raw.strip()
            if not text or text.startswith("%%"):
                continue
            if _COLUMNS.fullmatch(text):
                if int(text.split()[1]) < 1:
                    raise CanvasError(
                        CanvasErrorCategory.PARSE,
                        "block columns must be at least 1",
                        line=number,
                        excerpt=text,
                        fix="Set the directive to 'columns 1' or a larger value.",
                    )
                warnings.append(
                    f"line {number}: block columns are advisory; BRAVE uses its layered graph layout"
                )
                continue
            if _SPACE.fullmatch(text):
                warnings.append(
                    f"line {number}: block spacer geometry is not represented "
                    "in the layered layout"
                )
                continue
            if "-->" not in text and "-.->" not in text and "---" not in text and "-.-" not in text:
                if not _NODE.fullmatch(text):
                    raise CanvasError(
                        CanvasErrorCategory.UNSUPPORTED,
                        "block-beta supports one node declaration per line in this renderer",
                        line=number,
                        excerpt=text,
                        fix="Put each block on its own line, for example 'A[API]'.",
                    )
            translated.append(text)
        diagram = CanvasBlockParser._parse_graph("\n".join(translated))
        diagram.source = source
        diagram.warnings.extend(warnings)
        return diagram

    @staticmethod
    def _parse_graph(source: str) -> CanvasDiagram:
        """Use the canonical flowchart parser for node and edge semantics."""
        from brave_tui.tui_canvas.brave_tui_canvas_parser import CanvasParser

        result = CanvasParser().parse(source)
        if not isinstance(result, CanvasDiagram):
            raise CanvasError(
                CanvasErrorCategory.UNSUPPORTED,
                "block-beta cannot contain a sequence diagram",
                fix="Use block declarations and graph links only.",
            )
        return result
