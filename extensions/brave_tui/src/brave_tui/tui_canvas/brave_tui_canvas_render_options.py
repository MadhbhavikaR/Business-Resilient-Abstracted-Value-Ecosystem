"""Options for one canvas render."""

from __future__ import annotations

from dataclasses import dataclass

from brave_tui.tui_canvas.brave_tui_canvas_arrow_style import CanvasArrowStyle
from brave_tui.tui_canvas.brave_tui_canvas_theme import CanvasTheme

ARROW_STYLES = CanvasArrowStyle.names()
COLOR_MODES = ("auto", "always", "never")
ZOOM_LEVELS = ("auto", "overview", "compact", "normal", "detailed")
LAYOUTS = ("layered",)
DIRECTIONS = ("source", "TB", "BT", "LR", "RL")


@dataclass(frozen=True)
class CanvasRenderOptions:
    """Settings that control one render.

    Attributes:
        ascii_only: True draws with ASCII characters only.
        color: ``auto``, ``always``, or ``never``. ``auto`` colors a terminal only.
        theme: Name of a theme from ``CanvasTheme.names()``.
        zoom: ``auto`` or one detail level. ``auto`` tries normal, then compact,
            then overview.
        wrap: True wraps long node labels. False cuts them with an ellipsis.
        width: Largest allowed width in cells. None means no limit.
        height: Largest allowed height in rows. None means no limit.
        layout: Layout algorithm. Only ``layered`` exists.
        encoding: Text encoding of the input file.
        direction: ``source`` keeps the header direction. Otherwise ``TB``, ``BT``,
            ``LR``, or ``RL`` replaces it.
        arrow_style: ``filled``, ``open``, or ``chevron`` controls Unicode arrowheads.

    Raises:
        ValueError: A setting has a value outside its allowed set, or a size is below 1.

    """

    ascii_only: bool = False
    color: str = "auto"
    theme: str = "default"
    zoom: str = "auto"
    wrap: bool = True
    width: int | None = None
    height: int | None = None
    layout: str = "layered"
    encoding: str = "utf-8"
    direction: str = "source"
    arrow_style: str = "filled"

    def __post_init__(self) -> None:
        if self.arrow_style not in CanvasArrowStyle.names():
            raise ValueError(
                f"arrow_style must be one of {CanvasArrowStyle.names()}, got {self.arrow_style!r}. "
                f"fix: pass one of {', '.join(CanvasArrowStyle.names())}."
            )
        if self.direction not in DIRECTIONS:
            raise ValueError(
                f"direction must be one of {DIRECTIONS}, got {self.direction!r}. "
                f"fix: pass one of {', '.join(DIRECTIONS)}."
            )
        if self.color not in COLOR_MODES:
            raise ValueError(
                f"color must be one of {COLOR_MODES}, got {self.color!r}. "
                f"fix: pass one of {', '.join(COLOR_MODES)}."
            )
        if self.theme not in CanvasTheme.names():
            raise ValueError(
                f"theme must be one of {CanvasTheme.names()}, got {self.theme!r}. "
                f"fix: pass one of {', '.join(CanvasTheme.names())}."
            )
        if self.zoom not in ZOOM_LEVELS:
            raise ValueError(
                f"zoom must be one of {ZOOM_LEVELS}, got {self.zoom!r}. "
                f"fix: pass one of {', '.join(ZOOM_LEVELS)}."
            )
        for name, value in (("width", self.width), ("height", self.height)):
            if value is not None and value < 1:
                raise ValueError(f"{name} must be at least 1, got {value}. fix: pass a {name} of 1 or more.")
