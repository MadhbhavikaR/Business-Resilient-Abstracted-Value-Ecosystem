"""Controller wiring for input-form screen assets."""

from dataclasses import replace
from pathlib import Path

from brave_tui.tui_dashboard.workspace.components.input_form.brave_tui_input_form_model import (
    InputFormScreenModel,
)


class InputFormScreenViewController:
    """Controller for input-form state transitions and asset locations."""

    def root_path(self) -> Path:
        return Path(__file__).resolve().parent

    def bsml_path(self) -> Path:
        return self.root_path() / "brave_tui_input_form.bsml"

    def tcss_path(self) -> Path:
        return self.root_path() / "brave_tui_input_form.tcss"

    @staticmethod
    def apply_field_count(state: InputFormScreenModel, field_count: int) -> InputFormScreenModel:
        return replace(state, field_count=max(0, field_count))

    @staticmethod
    def apply_submit_label(state: InputFormScreenModel, submit_label: str) -> InputFormScreenModel:
        return replace(state, submit_label=submit_label.strip())

    @staticmethod
    def apply_required_flag(
        state: InputFormScreenModel,
        has_required_fields: bool,
    ) -> InputFormScreenModel:
        return replace(state, has_required_fields=bool(has_required_fields))
