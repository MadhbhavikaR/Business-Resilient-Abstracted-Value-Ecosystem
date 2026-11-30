"""Base widget for panels shown inside the workspace activity area."""

from __future__ import annotations

from textual.containers import Vertical

from brave_tui_sdk.screen_components.breadcrump.breadcrump_model import BreadcrumbSegmentSelected


class WorkspaceActivityPanel(Vertical):
    """Panel that the app shows in the workspace, below the header and above the footer.

    The host app owns the panel lifecycle. Calling ``dismiss`` closes the panel
    and passes the result to the callback that opened it.
    """

    DEFAULT_CSS = """
    WorkspaceActivityPanel {
        width: 100%;
        height: 100%;
    }
    """

    def on_breadcrumb_segment_selected(self, event: BreadcrumbSegmentSelected) -> None:
        """Close the panel when the user clicks a breadcrumb segment. Subclasses can override this."""
        event.stop()
        self.close_panel()

    def close_panel(self) -> None:
        """Close the workspace activity panel."""
        self.app.close_workspace_activity()  # type: ignore[attr-defined]

    def dismiss(self, result: object = None) -> None:
        """Dismiss this panel and pass the result to the app."""
        self.app.dismiss_workspace_activity(self, result)  # type: ignore[attr-defined]
