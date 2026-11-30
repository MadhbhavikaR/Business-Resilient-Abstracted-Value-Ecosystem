"""Factories and default registry for built-in markup components."""

from __future__ import annotations

from collections.abc import Callable
from functools import partial
from typing import TYPE_CHECKING

from textual.widget import Widget
from textual.widgets import (
    Button,
    Checkbox,
    Collapsible,
    Input,
    Link,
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
    build_markdown_widget,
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
from brave_tui_sdk.screen_components.diagram_canvas.diagram_canvas_widget import DiagramCanvasWidget

if TYPE_CHECKING:
    from brave_tui_sdk.app.brave_app import BraveApp


def _heading_factory(level: int) -> Callable[[UINode, BraveApp], Widget]:
    """Build a factory for ``h{level}`` that adds the framework heading class."""

    def factory(node: UINode, app: BraveApp) -> Widget:
        del app
        return Static(text_content(node), classes=f"bsml-heading bsml-h{level}")

    return factory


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


def _register_component(
    registry: ComponentRegistry,
    tag: str,
    factory: Callable[[UINode, BraveApp], Widget],
    *,
    void: bool = False,
    container: bool = False,
    attrs: frozenset[str] = frozenset(),
    allowed_parents: frozenset[str] = frozenset(),
    required_ancestor_tags: frozenset[str] = frozenset(),
    attribute_enum_contracts: dict[str, frozenset[str]] | None = None,
    attribute_type_contracts: dict[str, str] | None = None,
) -> None:
    """Add the component spec for a tag to the registry."""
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


def container_factory(node: UINode, app: BraveApp) -> Widget:
    """Build a `container` widget."""
    return MarkupContainer(node, app)


def horizontal_factory(node: UINode, app: BraveApp) -> Widget:
    """Build a horizontal layout widget."""
    return HorizontalMarkupContainer(node, app)


def vertical_factory(node: UINode, app: BraveApp) -> Widget:
    """Build a vertical layout widget."""
    return MarkupContainer(node, app)


def grid_factory(node: UINode, app: BraveApp) -> Widget:
    """Build a grid layout widget."""
    return GridMarkupContainer(node, app)


def text_factory(node: UINode, app: BraveApp) -> Widget:
    """Build a text widget."""
    del app
    return Static(" " if node.tag == "br" else text_content(node))


def metadata_factory(node: UINode, app: BraveApp) -> Widget:
    """Build a metadata text widget."""
    del node, app
    return Static("")


def anchor_factory(node: UINode, app: BraveApp) -> Widget:
    """Build a link widget."""
    del app
    href = node.attrs.get("href", "").strip() or None
    label = text_content(node) or href or "link"
    return Link(text=label, url=href)


def horizontal_rule_factory(node: UINode, app: BraveApp) -> Widget:
    """Build a horizontal rule widget."""
    del node, app
    return Static("─" * 40)


def details_factory(node: UINode, app: BraveApp) -> Widget:
    """Build a collapsible details widget."""
    summary_label = node.attrs.get("title", "").strip()
    content_children: list[UINode | str] = []
    for child in node.children:
        if isinstance(child, UINode) and child.tag == "summary":
            if not summary_label:
                summary_label = text_content(child).strip()
            continue
        content_children.append(child)

    if not summary_label:
        summary_label = "Details"
    collapsed = not _bool_attr(node.attrs.get("open"), default=False)
    content_node = UINode(tag="section", attrs={}, children=content_children)
    content = MarkupContainer(content_node, app)
    return Collapsible(content, title=summary_label, collapsed=collapsed)


def label_factory(node: UINode, app: BraveApp) -> Widget:
    """Build a label widget."""
    return LabelWidget(text_content(node), node.attrs.get("for"), app)


def summary_placeholder_factory(node: UINode, app: BraveApp) -> Widget:
    """Build the placeholder widget for a `summary` child."""
    del node, app
    raise ValueError("<summary> must be a direct child of <details>.")


def button_factory(node: UINode, app: BraveApp) -> Widget:
    """Build a button widget."""
    del app
    label = text_content(node) or node.attrs.get("value", "")
    return Button(label)


def input_factory(node: UINode, app: BraveApp) -> Widget:
    """Build a single-line input widget."""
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


def textarea_factory(node: UINode, app: BraveApp) -> Widget:
    """Build a multi-line text area widget."""
    del app
    widget = TextArea(text_content(node) or node.attrs.get("value", ""))
    if "readonly" in node.attrs:
        widget.read_only = _bool_attr(node.attrs.get("readonly"), default=True)
    return widget


def checkbox_factory(node: UINode, app: BraveApp) -> Widget:
    """Build a checkbox widget."""
    del app
    label = text_content(node)
    checked = _bool_attr(node.attrs.get("value")) or _bool_attr(node.attrs.get("checked"))
    return Checkbox(label=label, value=checked)


def switch_factory(node: UINode, app: BraveApp) -> Widget:
    """Build a switch widget."""
    del app
    checked = _bool_attr(node.attrs.get("value")) or _bool_attr(node.attrs.get("checked"))
    return Switch(value=checked)


def date_picker_factory(node: UINode, app: BraveApp) -> Widget:
    """Build a date picker widget."""
    del app
    return DatePickerInput(
        value=node.attrs.get("value", ""),
        placeholder=node.attrs.get("placeholder", ""),
    )


def time_picker_factory(node: UINode, app: BraveApp) -> Widget:
    """Build a time picker widget."""
    del app
    return TimePickerInput(
        value=node.attrs.get("value", ""),
        placeholder=node.attrs.get("placeholder", ""),
    )


def calendar_picker_factory(node: UINode, app: BraveApp) -> Widget:
    """Build a calendar picker widget."""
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


def dropdown_factory(node: UINode, app: BraveApp) -> Widget:
    """Build a dropdown (select) widget."""
    options: list[tuple[str, str]] = []
    selected_value: str | object = Select.NULL
    allow_blank = _bool_attr(node.attrs.get("allow-blank"), default=True)
    for child in _iter_required_children(
        node,
        parent_tag="dropdown",
        child_tag="dropdown-option",
    ):
        label = text_content(child) or child.attrs.get("label", "")
        value = child.attrs.get("value", label)
        if not label:
            raise ValueError("<dropdown-option> requires label text or label attribute.")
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


def radio_group_factory(node: UINode, app: BraveApp) -> Widget:
    """Build a radio group widget."""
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
        app.bind_widget_to_node(button, child)
        button.data = {"value": child.attrs.get("value", label)}
        buttons.append(button)
    return RadioSet(*buttons)


def dropdown_option_placeholder_factory(node: UINode, app: BraveApp) -> Widget:
    """Build the placeholder widget for a `dropdown` option child."""
    del node, app
    raise ValueError("<dropdown-option> must be a child of <dropdown>.")


def radio_placeholder_factory(node: UINode, app: BraveApp) -> Widget:
    """Build the placeholder widget for a `radio` child."""
    del node, app
    raise ValueError("<radio> must be a child of <radio-group>.")


def table_factory(node: UINode, app: BraveApp) -> Widget:
    """Build a data table widget."""
    del app
    return TableWidget(node)


def editable_grid_factory(node: UINode, app: BraveApp) -> Widget:
    """Build an editable grid widget."""
    del app
    return EditableGridWidget(node)


def canvas_diagram_factory(node: UINode, app: BraveApp) -> Widget:
    """Build an empty diagram canvas. The host fills it with rows and regions."""
    del node, app
    return DiagramCanvasWidget()


def list_factory(node: UINode, app: BraveApp) -> Widget:
    """Build a list widget."""
    return ListMarkupWidget(node, app)


def tree_factory(node: UINode, app: BraveApp) -> Widget:
    """Build a tree widget."""
    del app
    return TreeMarkupWidget(node)


def accordion_factory(node: UINode, app: BraveApp) -> Widget:
    """Build an accordion widget."""
    return AccordionMarkupWidget(node, app)


def command_palette_factory(node: UINode, app: BraveApp) -> Widget:
    """Build a command palette widget."""
    del app
    return CommandPaletteWidget(node)


def tabs_factory(node: UINode, app: BraveApp) -> Widget:
    """Build a tabs widget."""
    return TabsMarkupWidget(node, app)


def dialog_factory(node: UINode, app: BraveApp) -> Widget:
    """Build a dialog widget."""
    return DialogMarkupWidget(node, app)


def cell_placeholder_factory(node: UINode, app: BraveApp) -> Widget:
    """Build the placeholder widget for a table `cell` child."""
    del node, app
    raise ValueError("<cell> must be a child of <row>.")


def tab_placeholder_factory(node: UINode, app: BraveApp) -> Widget:
    """Build the placeholder widget for a `tab` child."""
    del node, app
    raise ValueError("<tab> must be a child of <tabs>.")


def accordion_item_placeholder_factory(node: UINode, app: BraveApp) -> Widget:
    """Build the placeholder widget for an `accordion` item child."""
    del node, app
    raise ValueError("<accordion-item> must be a child of <accordion>.")


def tree_item_placeholder_factory(node: UINode, app: BraveApp) -> Widget:
    """Build the placeholder widget for a `tree` item child."""
    del node, app
    raise ValueError("<tree-item> must be a child of <tree-view>.")


def list_item_placeholder_factory(node: UINode, app: BraveApp) -> Widget:
    """Build the placeholder widget for a `list` item child."""
    del node, app
    raise ValueError("<li> must be a child of <ul>, <ol>, or <menu>.")


def command_option_placeholder_factory(node: UINode, app: BraveApp) -> Widget:
    """Build the placeholder widget for a `command_palette` option child."""
    del node, app
    raise ValueError("<command-option> must be a child of <command-palette>.")


def progress_factory(node: UINode, app: BraveApp) -> Widget:
    """Build a progress bar widget."""
    del app
    return build_progress_widget(node)


def spinner_factory(node: UINode, app: BraveApp) -> Widget:
    """Build a spinner widget."""
    del app
    return build_spinner_widget(node)


def badge_factory(node: UINode, app: BraveApp) -> Widget:
    """Build a badge widget."""
    del app
    return build_badge_widget(node)


def alert_factory(node: UINode, app: BraveApp) -> Widget:
    """Build an alert widget."""
    del app
    return build_alert_widget(node)


def log_viewer_factory(node: UINode, app: BraveApp) -> Widget:
    """Build a log viewer widget."""
    del app
    return build_log_viewer_widget(node)


def sparkline_factory(node: UINode, app: BraveApp) -> Widget:
    """Build a sparkline widget."""
    del app
    return build_sparkline_widget(node)


def markdown_factory(node: UINode, app: BraveApp) -> Widget:
    """Build a Markdown widget."""
    del app
    return build_markdown_widget(node)


def line_placeholder_factory(node: UINode, app: BraveApp) -> Widget:
    """Build the placeholder widget for a `log_viewer` line child."""
    del node, app
    raise ValueError("<line> must be a child of <log-viewer>.")


def table_child_placeholder_factory(node: UINode, app: BraveApp) -> Widget:
    """Build the placeholder widget for a table child node."""
    del node, app
    raise ValueError(
        "<caption>, <colgroup>, <col>, <thead>, <tbody>, <tfoot>, <tr>, <th>, and <td> "
        "must be used only inside <table>."
    )


class BuiltinComponentRegistryFactory:
    """Builds the default component registry for markup rendering."""

    @staticmethod
    def create_default_registry() -> ComponentRegistry:
        """Create the built-in component registry."""
        registry = ComponentRegistry()
        BuiltinComponentRegistryFactory._register_text_components(registry)
        BuiltinComponentRegistryFactory._register_form_components(registry)
        BuiltinComponentRegistryFactory._register_data_and_navigation_components(registry)
        BuiltinComponentRegistryFactory._register_feedback_components(registry)
        return registry

    @staticmethod
    def _register_text_components(registry: ComponentRegistry) -> None:
        """Register layout, text, link, and label components."""
        register = partial(_register_component, registry)

        for tag in ("div", "section", "main", "form", "header", "hgroup", "center", "nav"):
            register(tag, container_factory, container=True)
        register("row", horizontal_factory, container=True, attrs=frozenset({"id"}))
        register("hstack", horizontal_factory, container=True)
        register(
            "column",
            vertical_factory,
            container=True,
            attrs=frozenset({"key", "label", "format", "sortable"}),
            attribute_enum_contracts={"format": frozenset({"text", "int", "float", "bool", "json"})},
        )
        register("vstack", vertical_factory, container=True)
        register("grid", grid_factory, container=True)
        for tag in (
            "span",
            "p",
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
        for level in range(1, 7):
            register(f"h{level}", _heading_factory(level))
        register(
            "link",
            metadata_factory,
            void=True,
            attrs=frozenset({"rel", "href", "type", "media", "sizes"}),
        )
        register(
            "a",
            anchor_factory,
            attrs=frozenset({"href", "title", "target", "rel"}),
        )
        register("hr", horizontal_rule_factory, void=True)
        register(
            "details",
            details_factory,
            container=True,
            attrs=frozenset({"open", "title"}),
        )
        register(
            "summary",
            summary_placeholder_factory,
            attrs=frozenset(),
            allowed_parents=frozenset({"details"}),
        )
        register("label", label_factory, attrs=frozenset({"for"}))
        register("br", text_factory, void=True)

    @staticmethod
    def _register_form_components(registry: ComponentRegistry) -> None:
        """Register button, input, and choice components."""
        register = partial(_register_component, registry)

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
                    "pattern",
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
            "dropdown",
            dropdown_factory,
            attrs=frozenset({"prompt", "allow-blank", "value", "disabled", "name", "required", "readonly"}),
        )
        register(
            "dropdown-option",
            dropdown_option_placeholder_factory,
            attrs=frozenset({"value", "label", "selected", "disabled"}),
            allowed_parents=frozenset({"dropdown"}),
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

    @staticmethod
    def _register_data_and_navigation_components(registry: ComponentRegistry) -> None:
        """Register table, list, tree, tab, and dialog components."""
        register = partial(_register_component, registry)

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
        register("canvas-diagram", canvas_diagram_factory)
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
        register("accordion", accordion_factory, container=True, attrs=frozenset({"onchange"}))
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

    @staticmethod
    def _register_feedback_components(registry: ComponentRegistry) -> None:
        """Register progress, status, alert, log, and markdown components."""
        register = partial(_register_component, registry)

        register("toast", alert_factory, attrs=frozenset({"text", "severity"}))
        register("notification", alert_factory, attrs=frozenset({"text", "severity"}))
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
            attribute_enum_contracts={"format": frozenset({"text", "int", "float", "bool", "json"})},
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
        register(
            "markdown",
            markdown_factory,
            container=True,
            attrs=frozenset({"id", "text"}),
        )


create_default_registry = BuiltinComponentRegistryFactory.create_default_registry
