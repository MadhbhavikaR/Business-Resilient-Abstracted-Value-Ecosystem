"""Controller wiring for settings screen assets."""

from dataclasses import replace
from pathlib import Path

from brave_tui.tui_dashboard.workspace.components.settings.brave_tui_settings_model import SettingsScreenModel


class SettingsScreenViewController:
    """Controller for settings screen state transitions and asset locations."""

    def root_path(self) -> Path:
        return Path(__file__).resolve().parent

    def bsml_path(self) -> Path:
        return self.root_path() / "brave_tui_settings.bsml"

    def tcss_path(self) -> Path:
        return self.root_path() / "brave_tui_settings.tcss"

    @staticmethod
    def apply_query(state: SettingsScreenModel, query: str) -> SettingsScreenModel:
        return replace(state, search_query=query.strip().lower(), page_index=0)

    @staticmethod
    def apply_selected_key(state: SettingsScreenModel, key: str) -> SettingsScreenModel:
        return replace(state, selected_key=key.strip())

    @staticmethod
    def apply_page_index(state: SettingsScreenModel, page_index: int) -> SettingsScreenModel:
        return replace(state, page_index=max(0, page_index))
