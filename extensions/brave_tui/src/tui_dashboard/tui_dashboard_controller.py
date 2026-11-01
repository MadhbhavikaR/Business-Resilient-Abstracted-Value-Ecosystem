"""Controller wiring for BRAVE TUI dashboard screen assets."""

from pathlib import Path


class TuiDashboardViewController:
    """Controller owning the BRAVE TUI dashboard view contract."""

    def root_path(self) -> Path:
        return Path(__file__).resolve().parent

    def bsml_path(self) -> Path:
        return self.root_path() / "tui_dashboard.bsml"

    def tcss_path(self) -> Path:
        return self.root_path() / "tui_dashboard.tcss"
