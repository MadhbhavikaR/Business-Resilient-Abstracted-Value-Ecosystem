"""Controller wiring for workspace screen assets."""

from pathlib import Path


class WorkspaceScreenViewController:
    """Controller owning workspace BSML and TCSS paths."""

    def root_path(self) -> Path:
        return Path(__file__).resolve().parent

    def bsml_path(self) -> Path:
        return self.root_path() / "brave_tui_workspace.bsml"

    def tcss_path(self) -> Path:
        return self.root_path() / "brave_tui_workspace.tcss"
