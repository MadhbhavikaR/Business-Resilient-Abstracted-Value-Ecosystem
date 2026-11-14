"""Controller wiring for help screen assets."""

from dataclasses import replace
from pathlib import Path

from brave_tui.tui_dashboard.workspace.components.help.brave_tui_help_model import HelpScreenModel


class HelpScreenViewController:
    """Controller for help screen state transitions and asset locations."""

    def root_path(self) -> Path:
        return Path(__file__).resolve().parent

    def bsml_path(self) -> Path:
        return self.root_path() / "brave_tui_help.bsml"

    def tcss_path(self) -> Path:
        return self.root_path() / "brave_tui_help.tcss"

    @staticmethod
    def apply_query(state: HelpScreenModel, query: str) -> HelpScreenModel:
        return replace(state, search_query=query.strip().lower(), page_index=0)

    @staticmethod
    def apply_selected_topic(state: HelpScreenModel, topic: str) -> HelpScreenModel:
        return replace(state, selected_topic=topic.strip())
