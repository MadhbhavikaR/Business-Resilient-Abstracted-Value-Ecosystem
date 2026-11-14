"""Tag-to-component attribute validation catalog."""

from __future__ import annotations

from collections.abc import Callable, Mapping

from brave_tui_sdk.screen_components.accordion.accordion_screen import AccordionComponentScreen
from brave_tui_sdk.screen_components.alert.alert_screen import AlertComponentScreen
from brave_tui_sdk.screen_components.badge.badge_screen import BadgeComponentScreen
from brave_tui_sdk.screen_components.command_palette.command_palette_screen import (
    CommandPaletteComponentScreen,
)
from brave_tui_sdk.screen_components.dialog.dialog_screen import DialogComponentScreen
from brave_tui_sdk.screen_components.dropdown.dropdown_screen import DropdownComponentScreen
from brave_tui_sdk.screen_components.list.list_screen import ListComponentScreen
from brave_tui_sdk.screen_components.log_viewer.log_viewer_screen import (
    LogViewerComponentScreen,
)
from brave_tui_sdk.screen_components.notification_toast.notification_toast_screen import (
    NotificationToastComponentScreen,
)
from brave_tui_sdk.screen_components.progress_bar.progress_bar_screen import (
    ProgressBarComponentScreen,
)
from brave_tui_sdk.screen_components.markdown.markdown_screen import MarkdownComponentScreen
from brave_tui_sdk.screen_components.sparkline.sparkline_screen import SparklineComponentScreen
from brave_tui_sdk.screen_components.spinner.spinner_screen import SpinnerComponentScreen
from brave_tui_sdk.screen_components.status.status_screen import StatusComponentScreen
from brave_tui_sdk.screen_components.table.table_screen import TableComponentScreen
from brave_tui_sdk.screen_components.tabs.tabs_screen import TabsComponentScreen
from brave_tui_sdk.screen_components.text_box.text_box_screen import TextBoxComponentScreen
from brave_tui_sdk.screen_components.tree_view.tree_view_screen import TreeViewComponentScreen

AttributeValidator = Callable[[Mapping[str, str]], list[str]]

_VALIDATORS_BY_TAG: dict[str, AttributeValidator] = {
    "accordion": AccordionComponentScreen().validate_attributes,
    "alert": AlertComponentScreen().validate_attributes,
    "badge": BadgeComponentScreen().validate_attributes,
    "command-palette": CommandPaletteComponentScreen().validate_attributes,
    "dialog": DialogComponentScreen().validate_attributes,
    "modal": DialogComponentScreen().validate_attributes,
    "dropdown": DropdownComponentScreen().validate_attributes,
    "ul": ListComponentScreen().validate_attributes,
    "menu": ListComponentScreen().validate_attributes,
    "log-viewer": LogViewerComponentScreen().validate_attributes,
    "toast": NotificationToastComponentScreen().validate_attributes,
    "notification": NotificationToastComponentScreen().validate_attributes,
    "progress": ProgressBarComponentScreen().validate_attributes,
    "markdown": MarkdownComponentScreen().validate_attributes,
    "sparkline": SparklineComponentScreen().validate_attributes,
    "spinner": SpinnerComponentScreen().validate_attributes,
    "status": StatusComponentScreen().validate_attributes,
    "table": TableComponentScreen().validate_attributes,
    "tabs": TabsComponentScreen().validate_attributes,
    "textarea": TextBoxComponentScreen().validate_attributes,
    "tree-view": TreeViewComponentScreen().validate_attributes,
}


def component_validation_errors(tag: str, attrs: Mapping[str, str]) -> list[str]:
    """Return component-specific schema errors for one parsed BSML node."""
    validator = _VALIDATORS_BY_TAG.get(tag.strip().lower())
    if validator is None:
        return []
    return validator(attrs)
