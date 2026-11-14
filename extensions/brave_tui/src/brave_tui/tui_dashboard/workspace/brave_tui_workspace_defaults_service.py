"""Workspace default text service backed by BSML contracts."""

from brave_tui.tui_dashboard.brave_tui_screen_contract_service import (
    required_screen_format,
    required_screen_text,
)


class WorkspaceDefaultsService:
    """Exposes workspace default UI text."""

    def title_default(self) -> str:
        return required_screen_text("workspace-title-default")

    def tree_root_default(self) -> str:
        return required_screen_text("workspace-tree-root-default")

    def tree_json_root_default(self) -> str:
        return required_screen_text("workspace-tree-json-root-default")

    def nav_previous_label(self) -> str:
        return required_screen_text("workspace-nav-previous-label")

    def nav_next_label(self) -> str:
        return required_screen_text("workspace-nav-next-label")

    def layout_node_invalid(self) -> str:
        return required_screen_text("workspace-layout-node-invalid")

    def layout_button_default(self) -> str:
        return required_screen_text("workspace-layout-button-default")

    def layout_collapsible_default(self) -> str:
        return required_screen_text("workspace-layout-collapsible-default")

    def layout_node_unsupported(self, *, node_type: str) -> str:
        return required_screen_format("workspace-layout-node-unsupported", node_type=node_type)

    def layout_bsml_invalid(self, *, error: str) -> str:
        return required_screen_format("workspace-layout-bsml-invalid", error=error)
