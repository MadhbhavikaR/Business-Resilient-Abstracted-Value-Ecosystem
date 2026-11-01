"""Factories and default registry for built-in markup components."""

from __future__ import annotations

from collections.abc import Callable

from textual.widget import Widget
from textual.widgets import (
    Button,
    Checkbox,
    Input,
    RadioButton,
    RadioSet,
    Select,
    Static,
    Switch,
    TextArea,
)

from brave_tui_sdk.app.builtin_component_helpers import (
    _bool_attr,
    apply_identity,
    text_content,
)
from brave_tui_sdk.app.editable_grid_widget import EditableGridWidget
from brave_tui_sdk.app.feedback_widgets import (
    build_alert_widget,
    build_badge_widget,
    build_log_viewer_widget,
    build_progress_widget,
    build_sparkline_widget,
    build_spinner_widget,
)
from brave_tui_sdk.app.grid_markup_container import GridMarkupContainer
from brave_tui_sdk.app.horizontal_markup_container import HorizontalMarkupContainer
from brave_tui_sdk.app.label_widget import LabelWidget
from brave_tui_sdk.app.markup_container import MarkupContainer
from brave_tui_sdk.app.navigation_widgets import (
    AccordionMarkupWidget,
    CommandPaletteWidget,
    DialogMarkupWidget,
    ListMarkupWidget,
    TabsMarkupWidget,
    TreeMarkupWidget,
)
from brave_tui_sdk.app.picker_widgets import (
    CalendarPickerSelect,
    DatePickerInput,
    TimePickerInput,
)
from brave_tui_sdk.app.table_widget import TableWidget
from brave_tui_sdk.parser.ui_node import UINode
from brave_tui_sdk.registry.component_registry import ComponentRegistry
from brave_tui_sdk.registry.component_spec import ComponentSpec


def _iter_required_children(
    node: UINode,
    *,
    parent_tag: str,
    child_tag: str,
) -> list[UINode]:
    children: list[UINode] = []
    for child in node.children:
        if isinstance(child, str):
            if child.strip():
                raise ValueError(f"<{parent_tag}> accepts only <{child_tag}> children.")
            continue
        if child.tag != child_tag:
            raise ValueError(f"<{parent_tag}> accepts only <{child_tag}> children.")
        children.append(child)
    if not children:
        raise ValueError(f"<{parent_tag}> requires at least one <{child_tag}> child.")
    return children



class BuiltinComponentRegistryFactory:
    """Builds the default component registry for markup rendering."""

    @staticmethod
    def create_default_registry() -> ComponentRegistry:  # noqa: C901, PLR0915
        """Create the built-in component registry."""
        registry = ComponentRegistry()

        def register(
            tag: str,
            factory: Callable[[UINode, object], Widget],
            *,
            void: bool = False,
            container: bool = False,
            attrs: frozenset[str] = frozenset(),
            allowed_parents: frozenset[str] = frozenset(),
            required_ancestor_tags: frozenset[str] = frozenset(),
            attribute_enum_contracts: dict[str, frozenset[str]] | None = None,
            attribute_type_contracts: dict[str, str] | None = None,
        ) -> None:
            registry.register(
                ComponentSpec(
                    tag=tag,
                    factory=factory,
                    void=void,
                    container=container,
                    allowed_attributes=attrs,
                    allowed_parents=allowed_parents,
                    required_ancestor_tags=required_ancestor_tags,
                    attribute_enum_contracts=attribute_enum_contracts or {},
                    attribute_type_contracts=attribute_type_contracts or {},
                )
            )

        def container_factory(node: UINode, app) -> Widget:
            return MarkupContainer(node, app)

        def horizontal_factory(node: UINode, app) -> Widget:
            return HorizontalMarkupContainer(node, app)

        def vertical_factory(node: UINode, app) -> Widget:
            return MarkupContainer(node, app)

        def grid_factory(node: UINode, app) -> Widget:
            return GridMarkupContainer(node, app)

        def text_factory(node: UINode, app) -> Widget:
            del app
            return Static(" " if node.tag == "br" else text_content(node))

        def metadata_factory(node: UINode, app) -> Widget:
            del node, app
            return Static("")

        def horizontal_rule_factory(node: UINode, app) -> Widget:
            del node, app
            return Static("─" * 40)

        def label_factory(node: UINode, app) -> Widget:
            return LabelWidget(text_content(node), node.attrs.get("for"), app)

        def button_factory(node: UINode, app) -> Widget:
            del app
            label = text_content(node) or node.attrs.get("value", "")
            return Button(label)

        def input_factory(node: UINode, app) -> Widget:
            del app
            input_type = node.attrs.get("type", "text").strip().lower()
            if input_type == "radio":
                checked = _bool_attr(node.attrs.get("checked"), default=False)
                label = node.attrs.get("label", "").strip() or node.attrs.get("value", "").strip()
                return Checkbox(label=label, value=checked)
            password = input_type == "password"
            password = password or _bool_attr(node.attrs.get("password"))
            return Input(
                value=node.attrs.get("value", ""),
                placeholder=node.attrs.get("placeholder", ""),
                password=password,
            )

        def textarea_factory(node: UINode, app) -> Widget:
            del app
            widget = TextArea(text_content(node) or node.attrs.get("value", ""))
            if "readonly" in node.attrs:
                widget.read_only = _bool_attr(node.attrs.get("readonly"), default=True)
            return widget

        def checkbox_factory(node: UINode, app) -> Widget:
            del app
            label = text_content(node)
            checked = _bool_attr(node.attrs.get("value")) or _bool_attr(node.attrs.get("checked"))
            return Checkbox(label=label, value=checked)

        def switch_factory(node: UINode, app) -> Widget:
            del app
            checked = _bool_attr(node.attrs.get("value")) or _bool_attr(node.attrs.get("checked"))
            return Switch(value=checked)

        def date_picker_factory(node: UINode, app) -> Widget:
            del app
            return DatePickerInput(
                value=node.attrs.get("value", ""),
                placeholder=node.attrs.get("placeholder", ""),
            )

        def time_picker_factory(node: UINode, app) -> Widget:
            del app
            return TimePickerInput(
                value=node.attrs.get("value", ""),
                placeholder=node.attrs.get("placeholder", ""),
            )

        def calendar_picker_factory(node: UINode, app) -> Widget:
            del app
            allow_blank = _bool_attr(node.attrs.get("allow-blank"), default=False)
            selected_value: str | object = Select.NULL
            if "value" in node.attrs:
                selected_value = node.attrs["value"]
            return CalendarPickerSelect(
                month=node.attrs.get("month"),
                value=selected_value,
                allow_blank=allow_blank,
                prompt=node.attrs.get("prompt", "Select date"),
            )

        def select_factory(node: UINode, app) -> Widget:
            options: list[tuple[str, str]] = []
            selected_value: str | object = Select.NULL
            allow_blank = _bool_attr(node.attrs.get("allow-blank"), default=True)
            for child in _iter_required_children(
                node,
                parent_tag="select",
                child_tag="option",
            ):
                label = text_content(child) or child.attrs.get("label", "")
                value = child.attrs.get("value", label)
                if not label:
                    raise ValueError("<option> requires label text or label attribute.")
                options.append((label, value))
                if _bool_attr(child.attrs.get("selected")):
                    selected_value = value
            if selected_value is Select.NULL and "value" in node.attrs:
                selected_value = node.attrs["value"]
            return Select(
                options=options,
                prompt=node.attrs.get("prompt", "Select"),
                allow_blank=allow_blank,
                value=selected_value,
            )

        def radio_group_factory(node: UINode, app) -> Widget:
            buttons: list[RadioButton] = []
            for child in _iter_required_children(
                node,
                parent_tag="radio-group",
                child_tag="radio",
            ):
                label = text_content(child)
                checked = _bool_attr(child.attrs.get("checked"))
                button = RadioButton(label=label, value=checked)
                apply_identity(button, child)
                app._bind_widget_to_node(button, child)  # noqa: SLF001 - internal SDK wiring
                button.data = {"value": child.attrs.get("value", label)}
                buttons.append(button)
            return RadioSet(*buttons)

        def option_placeholder_factory(node: UINode, app) -> Widget:
            del node, app
            raise ValueError("<option> must be a child of <select>.")

        def radio_placeholder_factory(node: UINode, app) -> Widget:
            del node, app
            raise ValueError("<radio> must be a child of <radio-group>.")

        def table_factory(node: UINode, app) -> Widget:
            del app
            return TableWidget(node)

        def editable_grid_factory(node: UINode, app) -> Widget:
            del app
            return EditableGridWidget(node)

        def list_factory(node: UINode, app) -> Widget:
            return ListMarkupWidget(node, app)

        def tree_factory(node: UINode, app) -> Widget:
            del app
            return TreeMarkupWidget(node)

        def accordion_factory(node: UINode, app) -> Widget:
            return AccordionMarkupWidget(node, app)

        def command_palette_factory(node: UINode, app) -> Widget:
            del app
            return CommandPaletteWidget(node)

        def tabs_factory(node: UINode, app) -> Widget:
            return TabsMarkupWidget(node, app)

        def dialog_factory(node: UINode, app) -> Widget:
            return DialogMarkupWidget(node, app)

        def progress_factory(node: UINode, app) -> Widget:
            del app
            return build_progress_widget(node)

        def spinner_factory(node: UINode, app) -> Widget:
            del app
            return build_spinner_widget(node)

        def badge_factory(node: UINode, app) -> Widget:
            del app
            return build_badge_widget(node)

        def alert_factory(node: UINode, app) -> Widget:
            del app
            return build_alert_widget(node)

        def log_viewer_factory(node: UINode, app) -> Widget:
            del app
            return build_log_viewer_widget(node)

        def sparkline_factory(node: UINode, app) -> Widget:
            del app
            return build_sparkline_widget(node)

        def cell_placeholder_factory(node: UINode, app) -> Widget:
            del node, app
            raise ValueError("<cell> must be a child of <row>.")

        def tab_placeholder_factory(node: UINode, app) -> Widget:
            del node, app
            raise ValueError("<tab> must be a child of <tabs>.")

        def accordion_item_placeholder_factory(node: UINode, app) -> Widget:
            del node, app
            raise ValueError("<accordion-item> must be a child of <accordion>.")

        def tree_item_placeholder_factory(node: UINode, app) -> Widget:
            del node, app
            raise ValueError("<tree-item> must be a child of <tree-view>.")

        def list_item_placeholder_factory(node: UINode, app) -> Widget:
            del node, app
            raise ValueError("<li> must be a child of <ul>, <ol>, or <menu>.")

        def command_option_placeholder_factory(node: UINode, app) -> Widget:
            del node, app
            raise ValueError("<command-option> must be a child of <command-palette>.")

        def line_placeholder_factory(node: UINode, app) -> Widget:
            del node, app
            raise ValueError("<line> must be a child of <log-viewer>.")

        def table_child_placeholder_factory(node: UINode, app) -> Widget:
            del node, app
            raise ValueError(
                "<caption>, <colgroup>, <col>, <thead>, <tbody>, <tfoot>, <tr>, <th>, and <td> "
                "must be used only inside <table>."
            )

        for tag in ("div", "section", "main", "form", "header", "hgroup", "center"):
            register(tag, container_factory, container=True)
        register("row", horizontal_factory, container=True, attrs=frozenset({"id"}))
        register("hstack", horizontal_factory, container=True)
        register(
            "column",
            vertical_factory,
            container=True,
            attrs=frozenset({"key", "label", "format", "sortable"}),
            attribute_enum_contracts={
                "format": frozenset({"text", "int", "float", "bool", "json"})
            },
        )
        register("vstack", vertical_factory, container=True)
        register("grid", grid_factory, container=True)
        for tag in (
            "span",
            "p",
            "h1",
            "h2",
            "h3",
            "h4",
            "h5",
            "h6",
            "pre",
            "b",
            "cite",
            "code",
            "em",
            "i",
            "s",
            "small",
            "strong",
            "sub",
            "sup",
            "u",
            "marquee",
            "title",
        ):
            register(tag, text_factory)
        register(
            "link",
            metadata_factory,
            void=True,
            attrs=frozenset({"rel", "href", "type", "media", "sizes"}),
        )
        register("hr", horizontal_rule_factory, void=True)
        register("label", label_factory, attrs=frozenset({"for"}))
        register("br", text_factory, void=True)
        register(
            "button",
            button_factory,
            attrs=frozenset({"disabled", "type", "name", "value"}),
            attribute_enum_contracts={"type": frozenset({"button", "submit", "reset"})},
        )
        register(
            "input",
            input_factory,
            void=True,
            attrs=frozenset(
                {
                    "value",
                    "placeholder",
                    "type",
                    "password",
                    "disabled",
                    "name",
                    "required",
                    "readonly",
                    "checked",
                    "minlength",
                    "maxlength",
                    "size",
                }
            ),
            attribute_enum_contracts={"type": frozenset({"text", "password", "radio"})},
        )
        register(
            "textarea",
            textarea_factory,
            attrs=frozenset({"value", "disabled", "name", "required", "readonly"}),
        )
        register(
            "checkbox",
            checkbox_factory,
            attrs=frozenset({"value", "checked", "disabled", "name", "required"}),
        )
        register(
            "switch",
            switch_factory,
            void=True,
            attrs=frozenset({"value", "checked", "disabled", "name", "required"}),
        )
        register(
            "date-picker",
            date_picker_factory,
            void=True,
            attrs=frozenset(
                {
                    "value",
                    "placeholder",
                    "min",
                    "max",
                    "disabled",
                    "name",
                    "required",
                    "readonly",
                }
            ),
            attribute_type_contracts={"value": "date", "min": "date", "max": "date"},
        )
        register(
            "time-picker",
            time_picker_factory,
            void=True,
            attrs=frozenset(
                {
                    "value",
                    "placeholder",
                    "min",
                    "max",
                    "disabled",
                    "name",
                    "required",
                    "readonly",
                }
            ),
            attribute_type_contracts={"value": "time", "min": "time", "max": "time"},
        )
        register(
            "calendar-picker",
            calendar_picker_factory,
            void=True,
            attrs=frozenset(
                {
                    "value",
                    "month",
                    "prompt",
                    "allow-blank",
                    "min",
                    "max",
                    "disabled",
                    "name",
                    "required",
                    "readonly",
                }
            ),
            attribute_type_contracts={
                "month": "month",
                "value": "date",
                "min": "date",
                "max": "date",
            },
        )
        register(
            "select",
            select_factory,
            attrs=frozenset(
                {"prompt", "allow-blank", "value", "disabled", "name", "required", "readonly"}
            ),
        )
        register(
            "option",
            option_placeholder_factory,
            attrs=frozenset({"value", "label", "selected", "disabled"}),
            allowed_parents=frozenset({"select"}),
        )
        register(
            "radio-group",
            radio_group_factory,
            attrs=frozenset({"disabled", "name", "required", "readonly"}),
        )
        register(
            "radio",
            radio_placeholder_factory,
            attrs=frozenset({"value", "checked", "disabled", "name", "required"}),
            allowed_parents=frozenset({"radio-group"}),
        )
        register(
            "table",
            table_factory,
            attrs=frozenset({"on-row-select", "on-sort", "name", "disabled", "border"}),
        )
        register(
            "data-grid",
            editable_grid_factory,
            attrs=frozenset({"onchange", "name", "disabled"}),
        )
        register(
            "cell",
            cell_placeholder_factory,
            attrs=frozenset({"column"}),
            allowed_parents=frozenset({"row"}),
            required_ancestor_tags=frozenset({"table", "data-grid"}),
        )
        register(
            "tabs",
            tabs_factory,
            container=True,
            attrs=frozenset({"name", "disabled", "onchange"}),
        )
        register(
            "tab",
            tab_placeholder_factory,
            container=True,
            attrs=frozenset({"label"}),
            allowed_parents=frozenset({"tabs"}),
        )
        register("tree-view", tree_factory, container=True, attrs=frozenset({"label", "onchange"}))
        register(
            "tree-item",
            tree_item_placeholder_factory,
            container=True,
            attrs=frozenset({"label"}),
            allowed_parents=frozenset({"tree-view", "tree-item"}),
        )
        register("ul", list_factory, container=True, attrs=frozenset({"onchange"}))
        register(
            "ol",
            list_factory,
            container=True,
            attrs=frozenset({"onchange", "start", "reversed", "type"}),
            attribute_enum_contracts={"type": frozenset({"1", "a", "A", "i", "I"})},
        )
        register("menu", list_factory, container=True, attrs=frozenset({"onchange"}))
        register(
            "li",
            list_item_placeholder_factory,
            container=True,
            attrs=frozenset({"value"}),
            allowed_parents=frozenset({"ul", "ol", "menu"}),
        )
        register("accordion", accordion_factory, container=True, attrs=frozenset())
        register(
            "accordion-item",
            accordion_item_placeholder_factory,
            container=True,
            attrs=frozenset({"title", "collapsed"}),
            allowed_parents=frozenset({"accordion"}),
        )
        register("dialog", dialog_factory, container=True, attrs=frozenset({"title"}))
        register("modal", dialog_factory, container=True, attrs=frozenset({"title"}))
        register(
            "command-palette",
            command_palette_factory,
            container=True,
            attrs=frozenset({"onchange"}),
        )
        register(
            "command-option",
            command_option_placeholder_factory,
            container=True,
            attrs=frozenset({"label", "value"}),
            allowed_parents=frozenset({"command-palette"}),
        )
        register("toast", badge_factory, attrs=frozenset({"text", "severity"}))
        register("notification", badge_factory, attrs=frozenset({"text", "severity"}))
        register(
            "progress",
            progress_factory,
            void=True,
            attrs=frozenset({"total", "value", "show-percentage", "show-eta"}),
            attribute_type_contracts={"total": "float", "value": "float"},
        )
        register("spinner", spinner_factory, void=True, attrs=frozenset())
        register("badge", badge_factory, attrs=frozenset({"text"}))
        register("status", badge_factory, attrs=frozenset({"text"}))
        register("alert", alert_factory, attrs=frozenset({"text", "severity"}))
        register(
            "log-viewer",
            log_viewer_factory,
            container=True,
            attrs=frozenset({"highlight", "auto-scroll"}),
        )
        register(
            "line",
            line_placeholder_factory,
            container=True,
            attrs=frozenset(),
            allowed_parents=frozenset({"log-viewer"}),
        )
        register(
            "caption",
            table_child_placeholder_factory,
            container=True,
            required_ancestor_tags=frozenset({"table"}),
        )
        register(
            "colgroup",
            table_child_placeholder_factory,
            container=True,
            attrs=frozenset({"span"}),
            required_ancestor_tags=frozenset({"table"}),
        )
        register(
            "col",
            table_child_placeholder_factory,
            void=True,
            attrs=frozenset({"span", "key", "label", "format", "sortable"}),
            required_ancestor_tags=frozenset({"table"}),
            attribute_enum_contracts={
                "format": frozenset({"text", "int", "float", "bool", "json"})
            },
        )
        register(
            "thead",
            table_child_placeholder_factory,
            container=True,
            required_ancestor_tags=frozenset({"table"}),
        )
        register(
            "tbody",
            table_child_placeholder_factory,
            container=True,
            required_ancestor_tags=frozenset({"table"}),
        )
        register(
            "tfoot",
            table_child_placeholder_factory,
            container=True,
            required_ancestor_tags=frozenset({"table"}),
        )
        register(
            "tr",
            table_child_placeholder_factory,
            container=True,
            attrs=frozenset({"id"}),
            required_ancestor_tags=frozenset({"table"}),
        )
        register(
            "th",
            table_child_placeholder_factory,
            container=True,
            attrs=frozenset({"key", "scope", "headers"}),
            required_ancestor_tags=frozenset({"table"}),
        )
        register(
            "td",
            table_child_placeholder_factory,
            container=True,
            attrs=frozenset({"column", "headers"}),
            required_ancestor_tags=frozenset({"table"}),
        )
        register("sparkline", sparkline_factory, void=True, attrs=frozenset({"data"}))
        return registry

create_default_registry = BuiltinComponentRegistryFactory.create_default_registry
