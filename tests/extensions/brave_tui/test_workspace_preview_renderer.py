"""Tests for workspace preview renderer module."""

from textual.widgets import ProgressBar, Static

from brave_tui.tui_dashboard.workspace.brave_tui_workspace_preview_service import WorkspacePreviewRenderer


def _widget_text(widget: Static) -> str:
    return str(widget.content)


class TestWorkspacePreviewRenderer:
    """Verify deterministic helper and fallback behavior."""

    def test_feedback_lines_filter_blank_messages(self) -> None:
        renderer = WorkspacePreviewRenderer()

        lines = renderer._feedback_lines(
            {
                "error": "Required field is missing",
                "warning": "",
                "suggestion": "Use a short name",
                "tooltip": "   ",
                "help": "Check extension docs",
            }
        )

        assert len(lines) == 3
        assert [_widget_text(line) for line in lines] == [
            "Required field is missing",
            "Use a short name",
            "Check extension docs",
        ]

    def test_build_returns_fallback_for_non_dict_preview(self) -> None:
        renderer = WorkspacePreviewRenderer()

        widget = renderer.build(None)

        assert isinstance(widget, Static)
        assert _widget_text(widget) == "Rendered preview unavailable."


def test_progress_preview_renders_native_progress_bar() -> None:
    renderer = WorkspacePreviewRenderer()

    widget = renderer.build({"kind": "progress", "label": "Upload", "value": 40, "size": 20})

    bars = [child for child in widget._pending_children if isinstance(child, ProgressBar)]
    assert len(bars) == 1
    assert bars[0].total == 100
    assert bars[0].progress == 40
