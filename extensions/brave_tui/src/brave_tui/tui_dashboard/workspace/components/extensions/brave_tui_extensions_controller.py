"""Controller wiring for extensions screen assets."""

from dataclasses import replace
from pathlib import Path

from brave_tui.tui_dashboard.workspace.components.extensions.brave_tui_extensions_model import (
    ExtensionsScreenModel,
)


class ExtensionsScreenViewController:
    """Controller for extensions state transitions and asset locations."""

    def root_path(self) -> Path:
        return Path(__file__).resolve().parent

    def bsml_path(self) -> Path:
        return self.root_path() / "brave_tui_extensions.bsml"

    def tcss_path(self) -> Path:
        return self.root_path() / "brave_tui_extensions.tcss"

    @staticmethod
    def apply_selected_extension(
        state: ExtensionsScreenModel,
        extension_name: str,
    ) -> ExtensionsScreenModel:
        return replace(state, selected_extension=extension_name)

    @staticmethod
    def apply_source_count(
        state: ExtensionsScreenModel,
        source_count: int,
    ) -> ExtensionsScreenModel:
        return replace(state, source_count=max(0, source_count))

    @staticmethod
    def start_inline_edit(
        state: ExtensionsScreenModel,
        *,
        row: int,
        column: int,
        field: str,
    ) -> ExtensionsScreenModel:
        return replace(
            state,
            editing_row=max(0, row),
            editing_column=max(0, column),
            editing_field=field.strip(),
        )

    @staticmethod
    def stop_inline_edit(state: ExtensionsScreenModel) -> ExtensionsScreenModel:
        return replace(state, editing_row=-1, editing_column=-1, editing_field="")
