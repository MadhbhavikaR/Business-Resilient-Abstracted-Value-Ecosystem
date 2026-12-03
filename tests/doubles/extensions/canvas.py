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
        width: int | None = None,
        height: int | None = None,
        arrow_style: str = "filled",
        detail_provider: object | None = None,
    ) -> None:
        call = {
            "screen_id": screen_id,
            "element_id": element_id,
            "source": source,
            "direction": direction,
            "ascii_only": ascii_only,
            "theme": theme,
            "zoom": zoom,
            "width": width,
            "height": height,
        }
        if arrow_style != "filled":
            call["arrow_style"] = arrow_style
        if detail_provider is not None:
            call["detail_provider"] = detail_provider
        self.attach_calls.append(call)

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
        call = {
            "source": source,
            "direction": direction,
            "ascii_only": ascii_only,
            "theme": theme,
            "zoom": zoom,
            "width": width,
            "height": height,
        }
        if arrow_style != "filled":
            call["arrow_style"] = arrow_style
        self.viewer_calls.append(call)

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
        call = {
            "source": source,
            "direction": direction,
            "ascii_only": ascii_only,
            "theme": theme,
            "zoom": zoom,
            "width": width,
            "height": height,
        }
        if arrow_style != "filled":
            call["arrow_style"] = arrow_style
        self.calls.append(call)
        return f"[diagram {direction}] {source.splitlines()[0]}"
