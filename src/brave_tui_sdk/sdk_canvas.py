"""SDK namespace for rendering Mermaid diagrams as terminal text."""

from __future__ import annotations

from brave_tui_sdk.screen_components.diagram_canvas.diagram_canvas_detail_provider import (
    DiagramCanvasDetailProvider,
)


class TuiSdkCanvas:
    """Canvas helper methods exposed to extensions."""

    def __init__(self, runtime: object) -> None:
        """Store runtime adapter.

        Args:
            runtime: Active TUI runtime instance.

        """
        self._runtime = runtime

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
    ) -> str:
        """Render a Mermaid diagram and return its rows joined by newlines.

        Args:
            source: Mermaid diagram text.
            direction: ``source`` keeps the header direction. ``TB``, ``BT``, ``LR``,
                or ``RL`` replaces it.
            ascii_only: True draws with ASCII characters only.
            theme: Theme name, for example ``default``.
            zoom: ``auto`` or one of ``overview``, ``compact``, ``normal``, ``detailed``.
            width: Largest allowed width in cells. None means no limit.
            height: Largest allowed height in rows. None means no limit.

        Returns:
            str: The rendered diagram as plain text.

        Raises:
            ValueError: An option is invalid, or the source cannot be drawn. The
                message ends with a ``fix:`` line.

        """
        return self._runtime.canvas.render_mermaid(
            source,
            direction=direction,
            ascii_only=ascii_only,
            theme=theme,
            zoom=zoom,
            width=width,
            height=height,
            detail_provider=detail_provider,
        )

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
        detail_provider: DiagramCanvasDetailProvider | None = None,
    ) -> None:
        """Show a Mermaid diagram in the interactive viewer over the active workspace.

        The viewer closes with ``q`` or Escape. Keys select nodes, zoom, search,
        and show node details.

        Args:
            source: Mermaid diagram text.
            direction: ``source`` keeps the header direction. ``TB``, ``BT``, ``LR``,
                or ``RL`` replaces it.
            ascii_only: True draws with ASCII characters only.
            theme: Theme name, for example ``default``.
            zoom: ``auto`` or one of ``overview``, ``compact``, ``normal``, ``detailed``.
            width: Largest diagram width in cells. Zoom never exceeds it.
            height: Largest diagram height in cells. Zoom never exceeds it.
            detail_provider: Optional provider for child diagrams and inspector fields.

        Raises:
            ValueError: An option is invalid, or the source cannot be parsed. The
                message ends with a ``fix:`` line.

        """
        self._runtime.canvas.open_viewer(
            source,
            direction=direction,
            ascii_only=ascii_only,
            theme=theme,
            zoom=zoom,
            width=width,
            height=height,
            detail_provider=detail_provider,
        )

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
        detail_provider: DiagramCanvasDetailProvider | None = None,
    ) -> None:
        """Draw a Mermaid diagram in a ``canvas-diagram`` element of an open workspace screen.

        Keys move the selection in the element. The element redraws on each move.
        Open the full viewer with ``open_viewer``.

        Args:
            screen_id: Id of the open workspace screen, from ``open_workspace_screen``.
            element_id: Id of a ``canvas-diagram`` element in that screen.
            source: Mermaid diagram text.
            direction: ``source`` keeps the header direction. ``TB``, ``BT``, ``LR``,
                or ``RL`` replaces it.
            ascii_only: True draws with ASCII characters only.
            theme: Theme name, for example ``default``.
            zoom: ``auto`` or one of ``overview``, ``compact``, ``normal``, ``detailed``.
            width: Largest allowed width in cells. None means no limit.
            height: Largest allowed height in rows. None means no limit.

        Raises:
            ValueError: An option is invalid, the source cannot be parsed, the diagram
                does not fit the width or height, or the element is not on the open
                screen. The message ends with a ``fix:`` line.

        """
        self._runtime.canvas.attach_diagram(
            screen_id,
            element_id,
            source,
            direction=direction,
            ascii_only=ascii_only,
            theme=theme,
            zoom=zoom,
            width=width,
            height=height,
        )
