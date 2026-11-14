"""Controller wiring for command_center screen assets."""

from pathlib import Path


class CommandCenterScreenViewController:
    """Controller for command_center assets."""

    def root_path(self) -> Path:
        return Path(__file__).resolve().parent

    def bsml_path(self) -> Path:
        return self.root_path() / "brave_tui_command_center.bsml"

    def tcss_path(self) -> Path:
        return self.root_path() / "brave_tui_command_center.tcss"
