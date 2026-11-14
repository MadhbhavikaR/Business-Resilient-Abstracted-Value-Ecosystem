from textual.app import App, ComposeResult

from brave_tui_sdk.screen_components.breadcrump.breadcrump_screen import Breadcrumb


class _HostApp(App[None]):
    def compose(self) -> ComposeResult:
        yield Breadcrumb("Extensions", "Installed", widget_id="crumb")
        yield Breadcrumb(widget_id="empty-crumb")
