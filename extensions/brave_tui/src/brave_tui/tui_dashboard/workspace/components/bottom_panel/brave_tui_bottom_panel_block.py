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
THINKING_STYLE = "dim italic"
TOOLS_STYLE = "yellow"
THINKING_FOLDED = "▸"
THINKING_OPEN = "▾"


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
        header_style: Rich style for the header. Empty uses ``bold`` with the accent.
        thinking: Model reasoning. It shows as a folded line, and as dim text when the box is expanded.
        tools: Tool activity. It shows as a folded line, and as tool-colored text when the box is expanded.
    """

    header: str
    body: str
    footer: str = ""
    footer_style: str = "dim"
    preview_lines: int | None = None
    notice: str = ""
    accent: str = DEFAULT_ACCENT
    header_style: str = ""
    thinking: str = ""
    tools: str = ""

    def is_truncated(self) -> bool:
        if self.preview_lines is None:
            return False
        return len(self.body.splitlines()) > self.preview_lines

    def plain_text(self) -> str:
        """Return the whole box as plain text without ANSI codes, for the clipboard."""
        parts = [self.header, self.thinking, self.tools, Text.from_ansi(self.body).plain, self.footer]
        return "\n".join(part for part in parts if part)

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
            "header_style": self.header_style,
            "thinking": self.thinking,
            "tools": self.tools,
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
            header_style=str(data.get("header_style", "")),
            thinking=str(data.get("thinking", "")),
            tools=str(data.get("tools", "")),
        )

    def render(self, expanded: bool) -> Panel:
        truncated = self.is_truncated()
        header_style = self.header_style or f"bold {self.accent}"
        rows: list[RenderableType] = [Text(self.header, style=header_style)]
        if self.thinking:
            rows.extend(_render_fold(self.thinking, "thinking", THINKING_STYLE, expanded))
        if self.tools:
            rows.extend(_render_fold(self.tools, "tools", TOOLS_STYLE, expanded))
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
        has_fold = truncated or bool(self.thinking) or bool(self.tools)
        return Panel(
            Group(*rows),
            box=box.ROUNDED,
            border_style=self.accent,
            style=BOX_STYLE,
            padding=(0, 2),
            expand=True,
            subtitle=EXPAND_HINT if has_fold else None,
            subtitle_align="left",
        )


def _render_fold(text: str, label: str, style: str, expanded: bool) -> list[RenderableType]:
    """Show a section as a folded line, or as styled lines when the box is expanded."""
    lines = text.splitlines()
    if not expanded:
        return [Text(f"{THINKING_FOLDED} {label} ({len(lines)} lines)", style=style)]
    rows: list[RenderableType] = [Text(f"{THINKING_OPEN} {label}", style=style)]
    rows.extend(Text(line, style=style) for line in lines)
    return rows
