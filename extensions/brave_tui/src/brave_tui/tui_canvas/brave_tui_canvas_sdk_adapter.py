"""Mermaid rendering and the interactive viewer for the TUI SDK ``canvas`` namespace."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from brave_tui_sdk.screen_components.diagram_canvas.diagram_canvas_widget import DiagramCanvasWidget
from brave_tui_sdk.screen_components.diagram_canvas.diagram_canvas_detail_provider import (
    DiagramCanvasDetailProvider,
)

from brave_tui.tui_canvas.brave_tui_canvas_error import CanvasError
from brave_tui.tui_canvas.brave_tui_canvas_error_category import CanvasErrorCategory
from brave_tui.tui_canvas.brave_tui_canvas_inline_diagram import CanvasInlineDiagram
from brave_tui.tui_canvas.brave_tui_canvas_render_options import CanvasRenderOptions
from brave_tui.tui_canvas.brave_tui_canvas_service import CanvasService
from brave_tui.tui_canvas.brave_tui_canvas_text_diagram import CanvasTextDiagram
from brave_tui.tui_canvas.brave_tui_canvas_viewer_screen import CanvasViewerScreen
from brave_tui.tui_canvas.brave_tui_canvas_viewer_session import CanvasViewerSession


def _as_value_error(error: CanvasError) -> ValueError:
    location = f" at line {error.line}" if error.line is not None else ""
    fix = error.fix or "Correct the Mermaid source."
    return ValueError(f"{error.category.label}{location}: {error.message} fix: {fix}")


class CanvasSdkAdapter:
    """Render a Mermaid diagram for SDK callers.

    The SDK passes plain arguments and receives plain text. Extensions never see
    canvas types.
    """

    def __init__(
        self,
        push_screen: Callable[[Any], None],
        bind_widget: Callable[[str, str, Callable[[Any], None]], None],
    ) -> None:
        """Create the canvas service and store the callbacks that reach the workspace.

        Args:
            push_screen: Shows a Textual screen in the active workspace on the app thread.
            bind_widget: Runs a callback with the widget ``element_id`` of workspace
                screen ``screen_id``, on the app thread.
        """
        self._service = CanvasService()
        self._push_screen = push_screen
        self._bind_widget = bind_widget

    def render_mermaid(
        self,
        source: str,
        *,
        direction: str = "source",
        ascii_only: bool = False,
        theme: str = "default",
        zoom: str = "auto",
        width: int | None = None,
        height: int | None = None,
        arrow_style: str = "filled",
    ) -> str:
        """Render a Mermaid diagram and return its rows joined by newlines.

        Raises:
            ValueError: An option is invalid, or the source cannot be drawn. The
                message names the failure and ends with a ``fix:`` line.

        """
        options = CanvasRenderOptions(
            direction=direction,
            ascii_only=ascii_only,
            theme=theme,
            zoom=zoom,
            width=width,
            height=height,
            arrow_style=arrow_style,
        )
        try:
            return self._service.render(source, options).to_plain()
        except CanvasError as error:
            raise _as_value_error(error) from error

    def open_viewer(
        self,
        source: str,
        *,
        direction: str = "source",
        ascii_only: bool = False,
        theme: str = "default",
        zoom: str = "auto",
        width: int | None = None,
        height: int | None = None,
        arrow_style: str = "filled",
        detail_provider: DiagramCanvasDetailProvider | None = None,
    ) -> None:
        """Parse a Mermaid diagram and show it in the interactive viewer screen.

        Raises:
            ValueError: An option is invalid, or the source cannot be parsed. The
                message names the failure and ends with a ``fix:`` line.

        """
        options = CanvasRenderOptions(
            direction=direction,
            ascii_only=ascii_only,
            theme=theme,
            zoom=zoom,
            width=width,
            height=height,
            arrow_style=arrow_style,
        )
        self._push_screen(CanvasViewerScreen(self._session(source, options, detail_provider), animate=True))

    def attach_diagram(
        self,
        screen_id: str,
        element_id: str,
        source: str,
        *,
        direction: str = "source",
        ascii_only: bool = False,
        theme: str = "default",
        zoom: str = "auto",
        width: int | None = None,
        height: int | None = None,
        arrow_style: str = "filled",
        detail_provider: DiagramCanvasDetailProvider | None = None,
    ) -> None:
        """Draw a Mermaid diagram in a ``canvas-diagram`` element of an open workspace screen.

        The element redraws when the user moves the selection. The screen keeps
        its own layout. Use ``open_viewer`` for the full-screen view.

        Raises:
            ValueError: An option is invalid, the source cannot be parsed, the diagram
                does not fit the width or height, or the element is missing or is not a
                ``canvas-diagram``. The message names the failure and ends with a ``fix:`` line.

        """
        options = CanvasRenderOptions(
            direction=direction,
            ascii_only=ascii_only,
            theme=theme,
            zoom=zoom,
            width=width,
            height=height,
            arrow_style=arrow_style,
        )
        session = self._session(source, options, detail_provider)

        def bind(widget: object) -> None:
            if not isinstance(widget, DiagramCanvasWidget):
                raise ValueError(
                    f"element {element_id!r} is not a canvas-diagram. "
                    "fix: give the canvas-diagram element this id."
                )
            CanvasInlineDiagram(session, widget).attach()

        self._bind_widget(screen_id, element_id, bind)

    def _session(
        self,
        source: str,
        options: CanvasRenderOptions,
        detail_provider: DiagramCanvasDetailProvider | None = None,
    ) -> CanvasViewerSession:
        try:
            diagram = self._service.parse(source, options)
            if isinstance(diagram, CanvasTextDiagram):
                raise CanvasError(
                    CanvasErrorCategory.UNSUPPORTED,
                    f"The {diagram.diagram_type} diagram is render-only and cannot "
                    "open in the interactive viewer.",
                    fix="Use render_mermaid() to display this diagram as terminal text.",
                )
            # render() raises when no detail level fits the width and height limits.
            start = self._service.render(source, options).detail
        except CanvasError as error:
            raise _as_value_error(error) from error
        return CanvasViewerSession(self._service, diagram, options, start, detail_provider)
