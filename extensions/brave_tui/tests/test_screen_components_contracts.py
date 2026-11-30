"""Contract tests for reusable screen components."""

from __future__ import annotations

import asyncio
from pathlib import Path
from defusedxml import ElementTree as ET

from brave_tui_sdk.app.brave_app import BraveApp
from brave_tui_sdk.app.builtin_components import create_default_registry
from brave_tui_sdk.parser.bsml_schema_validator import BsmlSchemaValidator
from brave_tui_sdk.screen_components.accordion.accordion_screen import AccordionComponentScreen
from brave_tui_sdk.screen_components.alert.alert_screen import AlertComponentScreen
from brave_tui_sdk.screen_components.badge.badge_screen import BadgeComponentScreen
from brave_tui_sdk.screen_components.breadcrump.breadcrump_component_screen import BreadcrumpComponentScreen
from brave_tui_sdk.screen_components.command_palette.command_palette_screen import (
    CommandPaletteComponentScreen,
)
from brave_tui_sdk.screen_components.dialog.dialog_screen import DialogComponentScreen
from brave_tui_sdk.screen_components.dropdown.dropdown_screen import DropdownComponentScreen
from brave_tui_sdk.screen_components.form_field.form_field_screen import FormFieldComponentScreen
from brave_tui_sdk.screen_components.list.list_screen import ListComponentScreen
from brave_tui_sdk.screen_components.log_viewer.log_viewer_screen import LogViewerComponentScreen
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

_COMPONENT_ROOT = Path(__file__).resolve().parents[3] / "src" / "brave_tui_sdk" / "screen_components"

_SCREEN_VALIDATORS: dict[str, object] = {
    "accordion": AccordionComponentScreen(),
    "alert": AlertComponentScreen(),
    "badge": BadgeComponentScreen(),
    "breadcrump": BreadcrumpComponentScreen(),
    "command_palette": CommandPaletteComponentScreen(),
    "dialog": DialogComponentScreen(),
    "dropdown": DropdownComponentScreen(),
    "form_field": FormFieldComponentScreen(),
    "list": ListComponentScreen(),
    "log_viewer": LogViewerComponentScreen(),
    "notification_toast": NotificationToastComponentScreen(),
    "progress_bar": ProgressBarComponentScreen(),
    "markdown": MarkdownComponentScreen(),
    "sparkline": SparklineComponentScreen(),
    "spinner": SpinnerComponentScreen(),
    "status": StatusComponentScreen(),
    "table": TableComponentScreen(),
    "tabs": TabsComponentScreen(),
    "text_box": TextBoxComponentScreen(),
    "tree_view": TreeViewComponentScreen(),
}


def _component_markup(component: str) -> str:
    return (_COMPONENT_ROOT / component / f"{component}.bsml").read_text(encoding="utf-8")


def test_each_component_bsml_validates_against_runtime_schema() -> None:
    validator = BsmlSchemaValidator(create_default_registry())
    for component in sorted(_SCREEN_VALIDATORS):
        validator.validate_runtime_document(
            _component_markup(component),
            source=f"{component}.bsml",
        )


def test_each_component_screen_validates_its_root_attributes() -> None:
    for component, validator in sorted(_SCREEN_VALIDATORS.items()):
        root = ET.fromstring(_component_markup(component))
        errors = validator.validate_attributes(root.attrib)
        assert errors == [], f"{component} attribute errors: {errors}"


def test_each_component_markup_mounts_in_brave_app() -> None:
    async def _run() -> None:
        for component in sorted(_SCREEN_VALIDATORS):
            markup = _component_markup(component)

            class _ComponentApp(BraveApp):
                pass

            _ComponentApp.markup = markup
            _ComponentApp.css = ""
            app = _ComponentApp()
            async with app.run_test() as pilot:
                await pilot.pause()

    asyncio.run(_run())
