"""SDK namespace for rendering Mermaid diagrams as terminal text."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from brave_tui_sdk.screen_components.diagram_canvas.diagram_canvas_detail_provider import (
        DiagramCanvasDetailProvider,
    )


class TuiSdkCanvas:
    """Canvas helper methods exposed to extensions."""

    def __init__(self, runtime: object) -> None:
        """Store runtime adapter."""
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
        arrow_style: str = "filled",
    ) -> str:
        """Render a Mermaid diagram and return its rows joined by newlines."""
        return self._runtime.canvas.render_mermaid(
            source,
            direction=direction,
            ascii_only=ascii_only,
            theme=theme,
            zoom=zoom,
            width=width,
            height=height,
            **({"arrow_style": arrow_style} if arrow_style != "filled" else {}),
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
        arrow_style: str = "filled",
        detail_provider: DiagramCanvasDetailProvider | None = None,
    ) -> None:
        """Show a Mermaid diagram in the interactive viewer over the active workspace.

        The optional detail provider resolves selected semantic items into child
        diagrams or structured inspector fields. It is called only after an
        activation event; ordinary rendering does not invoke provider code.
        """
        self._runtime.canvas.open_viewer(
            source,
            direction=direction,
            ascii_only=ascii_only,
            theme=theme,
            zoom=zoom,
            width=width,
            height=height,
            **({"arrow_style": arrow_style} if arrow_style != "filled" else {}),
            **({"detail_provider": detail_provider} if detail_provider is not None else {}),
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
        arrow_style: str = "filled",
        detail_provider: DiagramCanvasDetailProvider | None = None,
    ) -> None:
        """Draw a Mermaid diagram in a canvas-diagram element of an open workspace screen.

        The optional detail provider resolves selected semantic items into child
        diagrams or structured inspector fields.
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
            **({"arrow_style": arrow_style} if arrow_style != "filled" else {}),
            **({"detail_provider": detail_provider} if detail_provider is not None else {}),
        )
