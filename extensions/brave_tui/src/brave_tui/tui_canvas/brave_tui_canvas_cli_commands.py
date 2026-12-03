"""Headless CLI commands for BRAVE Mermaid canvas rendering and validation."""

from __future__ import annotations

import sys
from collections.abc import Mapping

from brave_core_sdk import CliCommand, CliParameter, CliResult

from brave_tui.tui_canvas.brave_tui_canvas_detail_level import CanvasDetailLevel
from brave_tui.tui_canvas.brave_tui_canvas_error import CanvasError
from brave_tui.tui_canvas.brave_tui_canvas_error_category import CanvasErrorCategory
from brave_tui.tui_canvas.brave_tui_canvas_input_reader import CanvasInputReader
from brave_tui.tui_canvas.brave_tui_canvas_render_options import (
    ARROW_STYLES,
    COLOR_MODES,
    DIRECTIONS,
    LAYOUTS,
    ZOOM_LEVELS,
    CanvasRenderOptions,
)
from brave_tui.tui_canvas.brave_tui_canvas_service import CanvasService
from brave_tui.tui_canvas.brave_tui_canvas_sequence_diagram import CanvasSequenceDiagram
from brave_tui.tui_canvas.brave_tui_canvas_theme import CanvasTheme
from brave_tui.tui_canvas.brave_tui_canvas_text_diagram import CanvasTextDiagram
from brave_tui.tui_canvas.brave_tui_canvas_viewer_app import CanvasViewerApp
from brave_tui.tui_canvas.brave_tui_canvas_viewer_session import CanvasViewerSession

_BOOL_CHOICES = ("true", "false")


class CanvasCliCommands:
    """Build the canvas:render, canvas:validate, and canvas:tui commands."""

    def __init__(self, service: CanvasService) -> None:
        self._service = service

    def commands(self, config: Mapping[str, object]) -> tuple[CliCommand, ...]:
        """Return the commands. Defaults come from the extension settings.

        Args:
            config: The ``extensions.brave_tui`` settings section.

        Returns:
            The canvas commands.

        Raises:
            ValueError: A canvas setting is missing or not a string.

        """
        theme_default = self._setting(config, "canvas_default_theme")
        zoom_default = self._setting(config, "canvas_default_zoom")
        file_param = CliParameter(
            name="file",
            description="Mermaid file to read",
            required=True,
        )
        encoding_param = CliParameter(
            name="encoding",
            description="Text encoding of the Mermaid file",
            default="utf-8",
        )
        return (
            CliCommand(
                name="canvas:render",
                summary="Render a Mermaid diagram as terminal text",
                parameters=(
                    file_param,
                    CliParameter(
                        name="zoom",
                        description="Detail level. auto picks the largest level that fits",
                        default=zoom_default,
                        choices=ZOOM_LEVELS,
                    ),
                    CliParameter(name="width", description="Largest width in cells. Omit for no limit"),
                    CliParameter(name="height", description="Largest height in rows. Omit for no limit"),
                    CliParameter(
                        name="theme",
                        description="Color theme",
                        default=theme_default,
                        choices=CanvasTheme.names(),
                    ),
                    CliParameter(
                        name="ascii",
                        description="Draw with ASCII characters only",
                        default="false",
                        choices=_BOOL_CHOICES,
                    ),
                    CliParameter(
                        name="color",
                        description="Color output. auto colors a terminal only",
                        default="auto",
                        choices=COLOR_MODES,
                    ),
                    CliParameter(
                        name="wrap",
                        description="Wrap long node labels. false cuts them with an ellipsis",
                        default="true",
                        choices=_BOOL_CHOICES,
                    ),
                    CliParameter(
                        name="layout",
                        description="Layout algorithm",
                        default="layered",
                        choices=LAYOUTS,
                    ),
                    CliParameter(
                        name="arrow_style",
                        description="Arrowhead shape",
                        default="filled",
                        choices=ARROW_STYLES,
                    ),
                    CliParameter(
                        name="direction",
                        description="Flow direction. source keeps the direction in the Mermaid header",
                        default="source",
                        choices=DIRECTIONS,
                    ),
                    encoding_param,
                ),
                handler=self._render,
            ),
            CliCommand(
                name="canvas:validate",
                summary="Check that a Mermaid diagram parses and is supported",
                parameters=(file_param, encoding_param),
                handler=self._validate,
            ),
            CliCommand(
                name="canvas:tui",
                summary="Open a Mermaid diagram in an interactive terminal viewer",
                parameters=(
                    file_param,
                    CliParameter(
                        name="zoom",
                        description="Starting detail level. auto starts at the normal level",
                        default=zoom_default,
                        choices=ZOOM_LEVELS,
                    ),
                    CliParameter(
                        name="theme",
                        description="Color theme",
                        default=theme_default,
                        choices=CanvasTheme.names(),
                    ),
                    CliParameter(
                        name="ascii",
                        description="Draw with ASCII characters only",
                        default="false",
                        choices=_BOOL_CHOICES,
                    ),
                    CliParameter(
                        name="layout",
                        description="Layout algorithm",
                        default="layered",
                        choices=LAYOUTS,
                    ),
                    CliParameter(
                        name="arrow_style",
                        description="Arrowhead shape",
                        default="filled",
                        choices=ARROW_STYLES,
                    ),
                    CliParameter(
                        name="direction",
                        description="Flow direction. source keeps the direction in the Mermaid header",
                        default="source",
                        choices=DIRECTIONS,
                    ),
                    CliParameter(
                        name="reduced_motion",
                        description="Keep the selected node steady instead of blinking",
                        default="false",
                        choices=_BOOL_CHOICES,
                    ),
                    encoding_param,
                ),
                handler=self._tui,
            ),
        )

    def _render(self, args: dict[str, str]) -> CliResult:
        try:
            options = CanvasRenderOptions(
                ascii_only=args["ascii"] == "true",
                color=args["color"],
                theme=args["theme"],
                zoom=args["zoom"],
                wrap=args["wrap"] == "true",
                width=self._size(args, "width"),
                height=self._size(args, "height"),
                layout=args["layout"],
                encoding=args["encoding"],
                direction=args["direction"],
                arrow_style=args["arrow_style"],
            )
            source = CanvasInputReader.read(args["file"], options.encoding)
            result = self._service.render(source, options)
        except CanvasError as error:
            return CliResult(text=error.format(), exit_code=error.category.exit_code)
        if options.color == "always" or (options.color == "auto" and sys.stdout.isatty()):
            body = result.to_ansi()
        else:
            body = result.to_plain()
        text = "\n".join([body, *(f"warning: {note}" for note in result.warnings)])
        return CliResult(
            text=text,
            data={
                "detail": result.detail.value,
                "width": result.width,
                "height": result.height,
                "warnings": list(result.warnings),
            },
        )

    def _tui(self, args: dict[str, str]) -> CliResult:
        if not sys.stdout.isatty():
            error = CanvasError(
                CanvasErrorCategory.TERMINAL,
                "canvas:tui needs an interactive terminal.",
                fix="Run canvas:tui in a terminal, or use canvas:render to print the diagram.",
            )
            return CliResult(text=error.format(), exit_code=error.category.exit_code)
        try:
            options = CanvasRenderOptions(
                ascii_only=args["ascii"] == "true",
                theme=args["theme"],
                zoom=args["zoom"],
                layout=args["layout"],
                encoding=args["encoding"],
                direction=args["direction"],
                arrow_style=args["arrow_style"],
            )
            source = CanvasInputReader.read(args["file"], options.encoding)
            diagram = self._service.parse(source, options)
            if isinstance(diagram, CanvasTextDiagram):
                raise CanvasError(
                    CanvasErrorCategory.UNSUPPORTED,
                    f"The {diagram.diagram_type} diagram is render-only and has no "
                    "interactive node geometry.",
                    fix="Use canvas:render to display this diagram as terminal text.",
                )
            start = None if options.zoom == "auto" else CanvasDetailLevel(options.zoom)
            session = CanvasViewerSession(self._service, diagram, options, start)
        except CanvasError as error:
            return CliResult(text=error.format(), exit_code=error.category.exit_code)
        CanvasViewerApp(session, animate=args["reduced_motion"] != "true").run()
        return CliResult(text="")

    def _validate(self, args: dict[str, str]) -> CliResult:
        try:
            source = CanvasInputReader.read(args["file"], args["encoding"])
            diagram = self._service.validate(source)
        except CanvasError as error:
            return CliResult(text=error.format(), exit_code=error.category.exit_code)
        if isinstance(diagram, CanvasTextDiagram):
            summary = f"Valid {diagram.diagram_type} diagram: {diagram.item_count} items."
            data: dict[str, object] = {
                "diagram_type": diagram.diagram_type,
                "items": diagram.item_count,
                "warnings": list(diagram.warnings),
            }
        elif isinstance(diagram, CanvasSequenceDiagram):
            summary = (
                f"Valid sequence diagram: {len(diagram.participants)} participants, "
                f"{diagram.message_count} messages."
            )
            data: dict[str, object] = {
                "participants": len(diagram.participants),
                "messages": diagram.message_count,
                "warnings": list(diagram.warnings),
            }
        else:
            summary = (
                f"Valid flowchart: {len(diagram.nodes)} nodes, {len(diagram.edges)} edges, "
                f"{len(diagram.subgraphs)} subgraphs."
            )
            data = {
                "nodes": len(diagram.nodes),
                "edges": len(diagram.edges),
                "subgraphs": len(diagram.subgraphs),
                "warnings": list(diagram.warnings),
            }
        text = "\n".join([summary, *(f"warning: {note}" for note in diagram.warnings)])
        return CliResult(text=text, data=data)

    @staticmethod
    def _size(args: dict[str, str], name: str) -> int | None:
        raw = args.get(name, "")
        if not raw:
            return None
        if not raw.isdigit():
            raise ValueError(f"{name} must be a whole number, got {raw!r}. fix: pass a {name} of 1 or more.")
        return int(raw)

    @staticmethod
    def _setting(config: Mapping[str, object], key: str) -> str:
        if key not in config:
            raise ValueError(f"Setting {key} is missing. fix: add {key} to config.yaml.")
        value = config[key]
        if not isinstance(value, str):
            raise ValueError(
                f"Setting {key} must be text, got {type(value).__name__}. fix: set {key} to text."
            )
        return value
