"""One appended entry in the bottom output panel, with an optional collapsed preview."""

from __future__ import annotations

from dataclasses import dataclass

from rich import box
from rich.console import Group, RenderableType
from rich.panel import Panel
from rich.text import Text

from brave_tui.tui_dashboard.workspace.components.bottom_panel.brave_tui_output_segments import render_body

HIDDEN_LINES_HINT = "... {hidden} earlier lines hidden"
EXPAND_HINT = "ctrl+o: expand/collapse"
HINT_STYLE = "dim italic"
NOTICE_STYLE = "yellow"
BOX_STYLE = "on black"
DEFAULT_ACCENT = "cyan"


@dataclass(frozen=True)
class BottomPanelBlock:
    """One boxed entry: header, output body, status footer, and a notice when truncated.

    Args:
        header: First line inside the box, for example ``> echo hi``.
        body: Full output text.
        footer: Last line inside the box, for example ``[exit code 0]``.
        footer_style: Rich style for the footer, for example ``bold green``.
        preview_lines: Body lines shown while collapsed. ``None`` never truncates.
        notice: Line shown inside a truncated box, for example a saved file path.
        accent: Rich color for the box border and header, for example ``magenta``.
    """

    header: str
    body: str
    footer: str = ""
    footer_style: str = "dim"
    preview_lines: int | None = None
    notice: str = ""
    accent: str = DEFAULT_ACCENT

    def is_truncated(self) -> bool:
        if self.preview_lines is None:
            return False
        return len(self.body.splitlines()) > self.preview_lines

    def to_dict(self) -> dict[str, object]:
        """Return a JSON-safe mapping that ``from_dict`` reads back unchanged."""
        return {
            "header": self.header,
            "body": self.body,
            "footer": self.footer,
            "footer_style": self.footer_style,
            "preview_lines": self.preview_lines,
            "notice": self.notice,
            "accent": self.accent,
        }

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> BottomPanelBlock:
        preview = data.get("preview_lines")
        return cls(
            header=str(data.get("header", "")),
            body=str(data.get("body", "")),
            footer=str(data.get("footer", "")),
            footer_style=str(data.get("footer_style", "dim")),
            preview_lines=None if preview is None else int(preview),  # type: ignore[call-overload]
            notice=str(data.get("notice", "")),
            accent=str(data.get("accent", DEFAULT_ACCENT)),
        )

    def render(self, expanded: bool) -> Panel:
        truncated = self.is_truncated()
        rows: list[RenderableType] = [Text(self.header, style=f"bold {self.accent}")]
        body_lines = self.body.splitlines()
        if truncated and not expanded:
            hidden = len(body_lines) - self.preview_lines
            rows.append(Text(HIDDEN_LINES_HINT.format(hidden=hidden), style=HINT_STYLE))
            body_lines = body_lines[hidden:]
        rows.extend(render_body("\n".join(body_lines)))
        if self.footer:
            rows.append(Text(self.footer, style=self.footer_style))
        if truncated and self.notice:
            rows.append(Text(self.notice, style=NOTICE_STYLE))
        return Panel(
            Group(*rows),
            box=box.ROUNDED,
            border_style=self.accent,
            style=BOX_STYLE,
            padding=(0, 2),
            expand=True,
            subtitle=EXPAND_HINT if truncated else None,
            subtitle_align="left",
        )
