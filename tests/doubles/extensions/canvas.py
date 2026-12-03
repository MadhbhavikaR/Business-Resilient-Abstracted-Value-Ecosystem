from __future__ import annotations


class Canvas:
    def __init__(self) -> None:
        self.calls: list[dict[str, object]] = []
        self.viewer_calls: list[dict[str, object]] = []
        self.attach_calls: list[dict[str, object]] = []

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
        arrow_style: str = "filled",
    ) -> None:
        self.attach_calls.append(
            {
                "screen_id": screen_id,
                "element_id": element_id,
                "source": source,
                "direction": direction,
                "ascii_only": ascii_only,
                "theme": theme,
                "zoom": zoom,
                "arrow_style": arrow_style,
            }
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
    ) -> None:
        self.viewer_calls.append(
            {
                "source": source,
                "direction": direction,
                "ascii_only": ascii_only,
                "theme": theme,
                "zoom": zoom,
                "width": width,
                "height": height,
                "arrow_style": arrow_style,
            }
        )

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
        self.calls.append(
            {
                "source": source,
                "direction": direction,
                "ascii_only": ascii_only,
                "theme": theme,
                "zoom": zoom,
                "width": width,
                "height": height,
                "arrow_style": arrow_style,
            }
        )
        return f"[diagram {direction}] {source.splitlines()[0]}"
