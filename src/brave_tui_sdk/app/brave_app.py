"""Public Textual application adapter."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from datetime import date, time
import json
from typing import Any

from textual.app import App, ComposeResult
from textual import events
from textual.css.query import NoMatches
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

from brave_tui_sdk.app.builtin_components import apply_identity, create_default_registry
from brave_tui_sdk.app.editable_grid_widget import EditableGridWidget
from brave_tui_sdk.app.navigation_widgets import (
    CommandPaletteWidget,
    ListMarkupWidget,
    TabsMarkupWidget,
    TreeMarkupWidget,
)
from brave_tui_sdk.app.table_widget import TableWidget
from brave_tui_sdk.events.ui_event import UIEvent
from brave_tui_sdk.parser.markup_error import MarkupError
from brave_tui_sdk.parser.markup_parser import parse_markup
from brave_tui_sdk.parser.ui_node import UINode
from brave_tui_sdk.registry.component_registry import ComponentRegistry

EventHandler = Callable[[UIEvent], None]
BASE_CSS = """
Screen { overflow-y: auto; }
.bsml-field-feedback { margin: 0 0 1 0; }
.bsml-field-feedback-error { color: #ff6b6b; }
.bsml-field-feedback-warning { color: #ffd166; }
.bsml-field-feedback-suggestion { color: #7bd88f; }
"""


class BraveApp(App[None]):
    """Build an interactive Textual application from markup and Textual CSS."""

    markup = "<p>BRAVE TUI SDK</p>"
    css = ""
    TITLE = "BRAVE TUI"
    CSS = BASE_CSS
    COMPONENTS = create_default_registry()
    _CONTROL_TAGS = frozenset(
        {
            "input",
            "textarea",
            "checkbox",
            "switch",
            "select",
            "radio-group",
            "date-picker",
            "time-picker",
            "calendar-picker",
        }
    )
    _CHANGE_EVENT_TAGS = _CONTROL_TAGS | frozenset(
        {"table", "data-grid", "ul", "ol", "menu", "tree-view", "command-palette", "tabs"}
    )
    _FOCUSABLE_LABEL_TARGET_TAGS = frozenset(
        {
            "input",
            "textarea",
            "button",
            "checkbox",
            "switch",
            "select",
            "radio-group",
            "radio",
            "date-picker",
            "time-picker",
            "calendar-picker",
        }
    )
    _EVENT_ATTR_KEYS = frozenset(
        {
            "onclick",
            "ondblclick",
            "oninput",
            "onchange",
            "onfocus",
            "onkeydown",
            "onkeyup",
            "onsubmit",
            "onreset",
            "oninvalid",
            "onmouseover",
            "onmouseout",
            "onmouseenter",
            "onmouseleave",
            "onload",
            "onscroll",
            "on-row-select",
            "on-sort",
        }
    )

    def __init__(
        self,
        *,
        event_handlers: Mapping[str, EventHandler] | None = None,
        registry: ComponentRegistry | None = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(**kwargs)
        self.registry = (registry or self.COMPONENTS).copy()
        self.event_handlers = dict(event_handlers or {})
        self._node_by_id: dict[str, UINode] = {}
        self._widget_by_id: dict[str, Widget] = {}
        self._node_by_widget_key: dict[int, UINode] = {}
        self._parent_by_node_key: dict[int, UINode | None] = {}
        self._event_bindings: dict[str, dict[str, str]] = {}
        self._event_by_id: dict[str, str] = {}
        self._change_event_by_id: dict[str, str] = {}
        self._row_select_event_by_id: dict[str, str] = {}
        self._sort_event_by_id: dict[str, str] = {}
        self._initial_control_values: dict[int, object | None] = {}
        self._feedback_by_control_key: dict[int, Static] = {}
        self._tree = parse_markup(self.markup, self.registry)
        self._index_nodes(self._tree, parent=None)
        self._validate_attribute_values(self._tree)
        self._validate_structure(self._tree, parent=None)
        self._validate_label_targets(self._tree)
        self.CSS = f"{BASE_CSS}\n{self.css}"

    def on_mount(self) -> None:
        self._capture_initial_control_values()
        self._initialize_control_feedback()
        for element_id, binding in self._event_bindings.items():
            if "onload" in binding:
                self._dispatch_bound_event(
                    element_id,
                    "onload",
                    self._event_payload(element_id, {"trigger": "load"}),
                )

    def _bool_attr(self, value: str | None, *, default: bool = False) -> bool:
        if value is None:
            return default
        if value.strip() == "":
            return True
        return value.strip().lower() in {"true", "1", "yes", "on"}

    def _index_nodes(self, items: Iterable[UINode | str], parent: UINode | None) -> None:
        for item in items:
            if not isinstance(item, UINode):
                continue
            self._parent_by_node_key[id(item)] = parent
            event_keys = [key for key in self._EVENT_ATTR_KEYS if key in item.attrs]
            if item.element_id:
                if item.element_id in self._node_by_id:
                    raise MarkupError(f"Duplicate element id {item.element_id!r}.")
                self._node_by_id[item.element_id] = item
                if event_keys:
                    binding = self._event_bindings.setdefault(item.element_id, {})
                    for event_key in event_keys:
                        event_name = item.attrs[event_key].strip()
                        if not event_name:
                            raise MarkupError(f"The {event_key} event name must not be empty.")
                        if event_key in {"on-row-select", "on-sort"} and item.tag != "table":
                            raise MarkupError(
                                f"The {event_key} attribute is supported only on <table>."
                            )
                        binding[event_key] = event_name

                    self._event_by_id[item.element_id] = binding.get("onclick", "")
                    self._change_event_by_id[item.element_id] = binding.get("onchange", "")
                    self._row_select_event_by_id[item.element_id] = binding.get("on-row-select", "")
                    self._sort_event_by_id[item.element_id] = binding.get("on-sort", "")
            elif event_keys:
                raise MarkupError("Elements with events must have an id.")
            self._index_nodes(item.children, parent=item)

    def _validate_attribute_values(self, items: Iterable[UINode | str]) -> None:
        for item in items:
            if not isinstance(item, UINode):
                continue
            if item.tag == "input":
                input_type = item.attrs.get("type", "text").strip().lower()
                if input_type not in {"text", "password", "radio"}:
                    raise MarkupError(
                        f"Unsupported input type {input_type!r}; "
                        "use 'text', 'password', or 'radio'."
                    )
                password_value = item.attrs.get("password")
                if password_value is not None and password_value.strip().lower() not in {
                    "true",
                    "false",
                    "1",
                    "0",
                    "yes",
                    "no",
                    "on",
                    "off",
                }:
                    raise MarkupError(
                        "The password attribute must be one of: true, false, 1, 0, "
                        "yes, no, on, off."
                    )
            if item.tag == "calendar-picker":
                month_value = item.attrs.get("month")
                if month_value:
                    try:
                        date.fromisoformat(f"{month_value}-01")
                    except ValueError as exc:
                        raise MarkupError("calendar-picker month must use YYYY-MM format.") from exc
            self._validate_attribute_values(item.children)

    def _validate_structure(self, items: Iterable[UINode | str], parent: UINode | None) -> None:  # noqa: C901, PLR0912
        for item in items:
            if not isinstance(item, UINode):
                continue
            if item.tag == "option" and (parent is None or parent.tag != "select"):
                raise MarkupError("<option> must be a child of <select>.")
            if item.tag == "radio" and (parent is None or parent.tag != "radio-group"):
                raise MarkupError("<radio> must be a child of <radio-group>.")
            is_data_row = parent is not None and parent.tag in {"table", "data-grid"}
            if item.tag == "row" and is_data_row and not item.attrs.get("id", "").strip():
                raise MarkupError(
                    "<row> requires id attribute for stable identity in tables/grids."
                )
            if item.tag == "cell" and (parent is None or parent.tag != "row"):
                raise MarkupError("<cell> must be a child of <row>.")
            if item.tag == "cell":
                grandparent = (
                    self._parent_by_node_key.get(id(parent)) if parent is not None else None
                )
                if grandparent is None or grandparent.tag not in {"table", "data-grid"}:
                    raise MarkupError(
                        "<cell> must belong to a <row> inside <table> or <data-grid>."
                    )
            if item.tag == "tree-item" and (
                parent is None or parent.tag not in {"tree-view", "tree-item"}
            ):
                raise MarkupError("<tree-item> must be a child of <tree-view> or <tree-item>.")
            if item.tag == "li" and (parent is None or parent.tag not in {"ul", "ol", "menu"}):
                raise MarkupError("<li> must be a child of <ul>, <ol>, or <menu>.")
            if item.tag == "tr" and (
                parent is None or parent.tag not in {"table", "thead", "tbody", "tfoot"}
            ):
                raise MarkupError("<tr> must be a child of <table>, <thead>, <tbody>, or <tfoot>.")
            if item.tag in {"th", "td"} and (parent is None or parent.tag != "tr"):
                raise MarkupError("<th> and <td> must be children of <tr>.")
            if item.tag in {"thead", "tbody", "tfoot", "caption", "colgroup"} and (
                parent is None or parent.tag != "table"
            ):
                raise MarkupError(f"<{item.tag}> must be a child of <table>.")
            if item.tag == "col" and (parent is None or parent.tag != "colgroup"):
                raise MarkupError("<col> must be a child of <colgroup>.")
            if item.tag == "accordion-item" and (parent is None or parent.tag != "accordion"):
                raise MarkupError("<accordion-item> must be a child of <accordion>.")
            if item.tag == "command-option" and (parent is None or parent.tag != "command-palette"):
                raise MarkupError("<command-option> must be a child of <command-palette>.")
            if item.tag == "tab" and (parent is None or parent.tag != "tabs"):
                raise MarkupError("<tab> must be a child of <tabs>.")
            if item.tag == "line" and (parent is None or parent.tag != "log-viewer"):
                raise MarkupError("<line> must be a child of <log-viewer>.")
            if item.tag == "select" and not any(
                isinstance(child, UINode) and child.tag == "option" for child in item.children
            ):
                raise MarkupError("<select> requires at least one <option> child.")
            if item.tag == "radio-group" and not any(
                isinstance(child, UINode) and child.tag == "radio" for child in item.children
            ):
                raise MarkupError("<radio-group> requires at least one <radio> child.")
            if item.tag in {"table", "data-grid"}:
                has_contract_columns = any(
                    isinstance(child, UINode) and child.tag == "column" for child in item.children
                )
                has_contract_rows = any(
                    isinstance(child, UINode) and child.tag == "row" for child in item.children
                )
                has_html_rows = any(
                    isinstance(child, UINode)
                    and (
                        child.tag == "tr"
                        or (
                            child.tag in {"thead", "tbody", "tfoot"}
                            and any(
                                isinstance(nested, UINode) and nested.tag == "tr"
                                for nested in child.children
                            )
                        )
                    )
                    for child in item.children
                )
                if not (has_contract_columns or has_html_rows):
                    raise MarkupError(f"<{item.tag}> requires at least one <column> child.")
                if not (has_contract_rows or has_html_rows):
                    raise MarkupError(f"<{item.tag}> requires at least one <row> child.")
            if item.tag == "tabs" and not any(
                isinstance(child, UINode) and child.tag == "tab" for child in item.children
            ):
                raise MarkupError("<tabs> requires at least one <tab> child.")
            self._validate_structure(item.children, parent=item)

    def _validate_label_targets(self, items: Iterable[UINode | str]) -> None:
        for item in items:
            if not isinstance(item, UINode):
                continue
            if item.tag == "label" and "for" in item.attrs:
                target = self._node_by_id.get(item.attrs["for"])
                if target is None:
                    raise MarkupError(
                        f"Label target {item.attrs['for']!r} does not match an element id."
                    )
                if target.tag not in self._FOCUSABLE_LABEL_TARGET_TAGS:
                    raise MarkupError(
                        f"Label target {item.attrs['for']!r} is not a focusable control."
                    )
            self._validate_label_targets(item.children)

    def compose(self) -> ComposeResult:
        for item in self._tree:
            yield from self._render_item(item)

    def _render_item(self, item: UINode | str) -> Iterable[Widget]:
        if isinstance(item, str):
            if item.strip():
                yield Static(item)
            return
        spec = self.registry.require(item.tag)
        try:
            widget = spec.factory(item, self)
        except Exception as exc:  # pragma: no cover - delegated factory failure path
            raise RuntimeError(f"Factory for <{item.tag}> failed: {exc}") from exc
        if not isinstance(widget, Widget):
            raise TypeError(
                f"Factory for <{item.tag}> must return a Textual Widget, "
                f"not {type(widget).__name__}."
            )
        apply_identity(widget, item)
        self._bind_widget_to_node(widget, item)
        if item.tag in self._CONTROL_TAGS:
            feedback = Static("", classes="bsml-field-feedback bsml-field-feedback-suggestion")
            feedback.display = False
            self._feedback_by_control_key[id(item)] = feedback
            yield widget
            yield feedback
            return
        yield widget

    def _bind_widget_to_node(self, widget: Widget, node: UINode) -> None:
        self._node_by_widget_key[id(widget)] = node
        if node.element_id:
            self._widget_by_id[node.element_id] = widget

    def _node_for_widget(self, widget: Widget) -> UINode | None:
        return self._node_by_widget_key.get(id(widget))

    def _find_ancestor_form(self, node: UINode | None) -> UINode | None:
        cursor = node
        while cursor is not None:
            if cursor.tag == "form":
                return cursor
            cursor = self._parent_by_node_key.get(id(cursor))
        return None

    def on_button_pressed(self, event: Button.Pressed) -> None:
        node = self._node_for_widget(event.button)
        if node is not None and node.tag == "button":
            action = node.attrs.get("type", "button").strip().lower()
            if action in {"submit", "reset"}:
                form = self._find_ancestor_form(node)
                if form is not None:
                    if action == "submit":
                        self._submit_form(form)
                    else:
                        self._reset_form(form)
                    return

        element_id = event.button.id
        if not element_id:
            return
        self._dispatch_bound_event(element_id, "onclick")

    def on_input_changed(self, event: Input.Changed) -> None:
        self._refresh_feedback_for_widget(event.input, show_required=True)
        element_id = event.input.id
        if element_id:
            self._dispatch_change_event(element_id, event.value)
            key_payload = self._event_payload(
                element_id,
                {"key": "", "character": "", "trigger": "input-change"},
            )
            self._dispatch_bound_event(element_id, "onkeydown", key_payload)
            self._dispatch_bound_event(element_id, "onkeyup", key_payload)

    def on_text_area_changed(self, event: TextArea.Changed) -> None:
        self._refresh_feedback_for_widget(event.text_area, show_required=True)
        element_id = event.text_area.id
        if element_id:
            self._dispatch_change_event(element_id, event.text_area.text)
            key_payload = self._event_payload(
                element_id,
                {"key": "", "character": "", "trigger": "input-change"},
            )
            self._dispatch_bound_event(element_id, "onkeydown", key_payload)
            self._dispatch_bound_event(element_id, "onkeyup", key_payload)

    def on_checkbox_changed(self, event: Checkbox.Changed) -> None:
        self._refresh_feedback_for_widget(event.checkbox, show_required=True)
        element_id = event.checkbox.id
        if element_id:
            self._dispatch_change_event(element_id, self._stringify_value(event.value))

    def on_switch_changed(self, event: Switch.Changed) -> None:
        self._refresh_feedback_for_widget(event.switch, show_required=True)
        element_id = event.switch.id
        if element_id:
            self._dispatch_change_event(element_id, self._stringify_value(event.value))

    def on_select_changed(self, event: Select.Changed) -> None:
        self._refresh_feedback_for_widget(event.select, show_required=True)
        element_id = event.select.id
        if element_id:
            value = "" if event.value == Select.BLANK else self._stringify_value(event.value)
            self._dispatch_change_event(element_id, value)

    def on_radio_set_changed(self, event: RadioSet.Changed) -> None:
        self._refresh_feedback_for_widget(event.radio_set, show_required=True)
        element_id = event.radio_set.id
        if not element_id:
            return
        selected = event.pressed.data if isinstance(event.pressed.data, dict) else {}
        value = selected.get("value", event.pressed.label.plain)
        self._dispatch_change_event(element_id, self._stringify_value(value))

    def on_table_widget_row_selected(self, event: TableWidget.RowSelected) -> None:
        if not event.table_id:
            return
        event_name = self._row_select_event_by_id.get(event.table_id)
        if not event_name:
            return
        payload = json.dumps({"row_id": event.row_id}, sort_keys=True)
        self._emit_event(UIEvent(name=event_name, element_id=event.table_id, value=payload))

    def on_table_widget_sorted(self, event: TableWidget.Sorted) -> None:
        if not event.table_id:
            return
        event_name = self._sort_event_by_id.get(event.table_id)
        if not event_name:
            return
        payload = json.dumps(
            {"column_key": event.column_key, "reverse": bool(event.reverse)},
            sort_keys=True,
        )
        self._emit_event(UIEvent(name=event_name, element_id=event.table_id, value=payload))

    def on_editable_grid_widget_cell_committed(
        self, event: EditableGridWidget.CellCommitted
    ) -> None:
        if not event.grid_id:
            return
        payload = json.dumps(
            {
                "row_id": event.row_id,
                "column_key": event.column_key,
                "value": event.value,
            },
            sort_keys=True,
        )
        self._dispatch_change_event(event.grid_id, payload)

    def on_editable_grid_widget_cell_commit_failed(
        self, event: EditableGridWidget.CellCommitFailed
    ) -> None:
        if not event.grid_id:
            return
        payload = json.dumps(
            {
                "row_id": event.row_id,
                "column_key": event.column_key,
                "value": event.value,
                "reason": event.reason,
            },
            sort_keys=True,
        )
        self._dispatch_change_event(event.grid_id, payload)

    def on_list_markup_widget_item_selected(self, event: ListMarkupWidget.ItemSelected) -> None:
        if not event.list_id:
            return
        self._dispatch_change_event(event.list_id, event.value)

    def on_tree_markup_widget_item_selected(self, event: TreeMarkupWidget.ItemSelected) -> None:
        if not event.tree_id:
            return
        self._dispatch_change_event(event.tree_id, event.value)

    def on_command_palette_widget_command_selected(
        self, event: CommandPaletteWidget.CommandSelected
    ) -> None:
        if not event.palette_id:
            return
        self._dispatch_change_event(event.palette_id, event.value)

    def on_tabs_markup_widget_tab_changed(self, event: TabsMarkupWidget.TabChanged) -> None:
        if not event.tabs_id:
            return
        payload = json.dumps({"tab_id": event.tab_id, "label": event.label}, sort_keys=True)
        self._dispatch_change_event(event.tabs_id, payload)

    def _dispatch_change_event(self, element_id: str, value: str) -> None:
        self._dispatch_bound_event(element_id, "oninput", value)
        self._dispatch_bound_event(element_id, "onchange", value)

    def _dispatch_bound_event(
        self, element_id: str | None, event_key: str, value: str | None = None
    ) -> None:
        if not element_id:
            return
        event_name = self._event_bindings.get(element_id, {}).get(event_key)
        if not event_name:
            return
        self._emit_event(UIEvent(name=event_name, element_id=element_id, value=value))

    def _element_id_from_event_control(self, event: events.Event) -> str | None:
        control = getattr(event, "control", None)
        if isinstance(control, Widget):
            return control.id
        return None

    def _tooltip_hint(self, element_id: str | None) -> str:
        if not element_id:
            return ""
        node = self._node_by_id.get(element_id)
        if node is None:
            return ""
        return (
            node.attrs.get("tooltip", "").strip()
            or node.attrs.get("title", "").strip()
            or node.attrs.get("help", "").strip()
        )

    def _event_payload(self, element_id: str | None, details: dict[str, object]) -> str | None:
        payload = dict(details)
        tooltip = self._tooltip_hint(element_id)
        if tooltip:
            payload.setdefault("tooltip", tooltip)
        if not payload:
            return None
        return json.dumps(payload, sort_keys=True)

    def on_focus(self, event: events.Focus) -> None:
        element_id = self._element_id_from_event_control(event)
        self._dispatch_bound_event(
            element_id,
            "onfocus",
            self._event_payload(element_id, {"trigger": "focus"}),
        )

    def on_descendant_focus(self, event: events.DescendantFocus) -> None:
        element_id = self._element_id_from_event_control(event)
        self._dispatch_bound_event(
            element_id,
            "onfocus",
            self._event_payload(element_id, {"trigger": "focus"}),
        )

    def on_click(self, event: events.Click) -> None:
        element_id = self._element_id_from_event_control(event)
        if not element_id:
            return
        control = getattr(event, "control", None)
        payload = self._event_payload(
            element_id,
            {"x": int(event.x), "y": int(event.y), "button": int(event.button)},
        )
        if not isinstance(control, Button):
            self._dispatch_bound_event(element_id, "onclick", payload)
        if int(getattr(event, "chain", 1)) >= 2:
            self._dispatch_bound_event(element_id, "ondblclick", payload)

    def on_key(self, event: events.Key) -> None:
        element_id = self._element_id_from_event_control(event)
        if element_id is None and isinstance(self.focused, Widget):
            element_id = self.focused.id
        payload = self._event_payload(
            element_id,
            {"key": event.key, "character": event.character or ""},
        )
        self._dispatch_bound_event(element_id, "onkeydown", payload)
        # Textual does not expose a dedicated key-release event; emit the same payload.
        self._dispatch_bound_event(element_id, "onkeyup", payload)

    def on_enter(self, event: events.Enter) -> None:
        element_id = self._element_id_from_event_control(event)
        payload = self._event_payload(element_id, {"trigger": "enter"})
        self._dispatch_bound_event(element_id, "onmouseenter", payload)
        self._dispatch_bound_event(element_id, "onmouseover", payload)

    def on_leave(self, event: events.Leave) -> None:
        element_id = self._element_id_from_event_control(event)
        payload = self._event_payload(element_id, {"trigger": "leave"})
        self._dispatch_bound_event(element_id, "onmouseleave", payload)
        self._dispatch_bound_event(element_id, "onmouseout", payload)

    def _dispatch_scroll(self, event: events.MouseEvent, direction: str) -> None:
        element_id = self._element_id_from_event_control(event)
        payload = self._event_payload(
            element_id,
            {
                "direction": direction,
                "delta_x": int(event.delta_x),
                "delta_y": int(event.delta_y),
            },
        )
        self._dispatch_bound_event(element_id, "onscroll", payload)

    def on_mouse_scroll_up(self, event: events.MouseScrollUp) -> None:
        self._dispatch_scroll(event, "up")

    def on_mouse_scroll_down(self, event: events.MouseScrollDown) -> None:
        self._dispatch_scroll(event, "down")

    def on_mouse_scroll_left(self, event: events.MouseScrollLeft) -> None:
        self._dispatch_scroll(event, "left")

    def on_mouse_scroll_right(self, event: events.MouseScrollRight) -> None:
        self._dispatch_scroll(event, "right")

    def _emit_event(self, event: UIEvent) -> None:
        callback = self.event_handlers.get(event.name)
        if callback is None:
            self.handle_event(event)
        else:
            callback(event)

    def _collect_form_controls(self, form_node: UINode) -> list[tuple[UINode, Widget]]:
        controls: list[tuple[UINode, Widget]] = []

        def visit(items: Iterable[UINode | str]) -> None:
            for item in items:
                if not isinstance(item, UINode):
                    continue
                if item.tag in self._CONTROL_TAGS:
                    widget = self._widget_by_id.get(item.element_id or "")
                    if widget is not None:
                        controls.append((item, widget))
                visit(item.children)

        visit(form_node.children)
        return controls

    def _control_value(self, node: UINode, widget: Widget) -> object | None:
        value: object | None
        if isinstance(widget, Input):
            value = widget.value
        elif isinstance(widget, TextArea):
            value = widget.text
        elif isinstance(widget, Checkbox):
            value = self._checkbox_value(node, widget)
        elif isinstance(widget, Switch):
            value = bool(widget.value)
        elif isinstance(widget, Select):
            value = None if widget.value == Select.BLANK else widget.value
        elif isinstance(widget, RadioSet):
            value = self._radio_set_value(widget)
        else:
            raise ValueError(f"Unsupported control widget {type(widget).__name__}.")
        return value

    def _set_control_value(self, node: UINode, widget: Widget, value: object | None) -> None:
        if isinstance(widget, Input):
            widget.value = "" if value is None else str(value)
            return
        if isinstance(widget, TextArea):
            widget.text = "" if value is None else str(value)
            return
        if isinstance(widget, Checkbox):
            self._set_checkbox_value(node, widget, value)
            return
        if isinstance(widget, Switch):
            widget.value = bool(value)
            return
        if isinstance(widget, Select):
            widget.value = Select.BLANK if value is None or value == "" else value
            return
        if isinstance(widget, RadioSet):
            self._set_radio_set_value(widget, value)
            return
        raise ValueError(f"Unsupported control widget {type(widget).__name__}.")

    def _checkbox_value(self, node: UINode, widget: Checkbox) -> object | None:
        if node.tag == "input" and node.attrs.get("type", "text").strip().lower() == "radio":
            return node.attrs.get("value") if bool(widget.value) else None
        return bool(widget.value)

    def _set_checkbox_value(self, node: UINode, widget: Checkbox, value: object | None) -> None:
        if node.tag == "input" and node.attrs.get("type", "text").strip().lower() == "radio":
            expected = node.attrs.get("value")
            widget.value = bool(expected is not None and value == expected)
            return
        widget.value = bool(value)

    @staticmethod
    def _radio_set_value(widget: RadioSet) -> object | None:
        pressed = widget.pressed_button
        if pressed is None:
            for button in widget.query(RadioButton):
                if button.value:
                    pressed = button
                    break
        if pressed is None:
            return None
        if isinstance(pressed.data, dict) and "value" in pressed.data:
            return pressed.data["value"]
        return pressed.label.plain

    @staticmethod
    def _set_radio_set_value(widget: RadioSet, value: object | None) -> None:
        selected_button: RadioButton | None = None
        for button in widget.query(RadioButton):
            button_value = (
                button.data.get("value")
                if isinstance(button.data, dict)
                else button.label.plain
            )
            if button_value == value:
                selected_button = button
                break
        for button in widget.query(RadioButton):
            button.value = bool(selected_button is not None and button is selected_button)

    def _validate_required(self, node: UINode, value: object | None) -> bool:
        if not self._bool_attr(node.attrs.get("required")):
            return True
        if node.tag in {"checkbox", "switch"}:
            return bool(value)
        if node.tag == "input" and node.attrs.get("type", "text").strip().lower() == "radio":
            return bool(value)
        if value is None:
            return False
        return str(value).strip() != ""

    def _validate_control_constraints(self, node: UINode, value: object | None) -> str | None:  # noqa: C901, PLR0911, PLR0912
        if value in (None, ""):
            return None
        text_value = str(value).strip()
        if node.tag == "input":
            min_length = node.attrs.get("minlength", "").strip()
            if min_length:
                try:
                    min_value = int(min_length)
                except ValueError:
                    return "invalid minlength value on control"
                if len(text_value) < min_value:
                    return f"must be at least {min_value} characters"
            max_length = node.attrs.get("maxlength", "").strip()
            if max_length:
                try:
                    max_value = int(max_length)
                except ValueError:
                    return "invalid maxlength value on control"
                if len(text_value) > max_value:
                    return f"must be at most {max_value} characters"
        if node.tag in {"date-picker", "calendar-picker"}:
            try:
                parsed = date.fromisoformat(text_value)
            except ValueError:
                return "invalid date format, expected YYYY-MM-DD"
            min_value = node.attrs.get("min", "").strip()
            max_value = node.attrs.get("max", "").strip()
            if min_value:
                try:
                    if parsed < date.fromisoformat(min_value):
                        return f"must be on or after {min_value}"
                except ValueError:
                    return "invalid minimum date format on control"
            if max_value:
                try:
                    if parsed > date.fromisoformat(max_value):
                        return f"must be on or before {max_value}"
                except ValueError:
                    return "invalid maximum date format on control"
            if node.tag == "calendar-picker":
                month_value = node.attrs.get("month", "").strip()
                if month_value and not parsed.isoformat().startswith(f"{month_value}-"):
                    return f"must be in month {month_value}"
            return None

        if node.tag == "time-picker":
            try:
                parsed_time = time.fromisoformat(text_value)
            except ValueError:
                return "invalid time format, expected HH:MM or HH:MM:SS"
            min_value = node.attrs.get("min", "").strip()
            max_value = node.attrs.get("max", "").strip()
            if min_value:
                try:
                    if parsed_time < time.fromisoformat(min_value):
                        return f"must be at or after {min_value}"
                except ValueError:
                    return "invalid minimum time format on control"
            if max_value:
                try:
                    if parsed_time > time.fromisoformat(max_value):
                        return f"must be at or before {max_value}"
                except ValueError:
                    return "invalid maximum time format on control"
            return None
        return None

    def _stringify_value(self, value: object | None) -> str:
        if value is None:
            return ""
        if isinstance(value, bool):
            return "true" if value else "false"
        return str(value)

    def _capture_initial_control_values(self) -> None:
        for widget_key, node in self._node_by_widget_key.items():
            widget = self._widget_by_id.get(node.element_id or "")
            if widget is None or node.tag not in self._CONTROL_TAGS:
                continue
            self._initial_control_values[widget_key] = self._control_value(node, widget)

    def _default_feedback(self, node: UINode) -> tuple[str, str]:
        error = node.attrs.get("error", "").strip()
        if error:
            return ("error", error)
        warning = node.attrs.get("warning", "").strip()
        if warning:
            return ("warning", warning)
        suggestion = (
            node.attrs.get("suggestion", "").strip()
            or node.attrs.get("tooltip", "").strip()
            or node.attrs.get("help", "").strip()
            or node.attrs.get("title", "").strip()
        )
        if suggestion:
            return ("suggestion", suggestion)
        return ("suggestion", "")

    def _set_control_feedback(self, node: UINode, severity: str, message: str) -> None:
        feedback = self._feedback_by_control_key.get(id(node))
        if feedback is None:
            return
        severity_key = severity.strip().lower()
        if severity_key not in {"error", "warning", "suggestion"}:
            severity_key = "suggestion"
        feedback.update(message)
        feedback.display = bool(message.strip())
        feedback.remove_class("bsml-field-feedback-error")
        feedback.remove_class("bsml-field-feedback-warning")
        feedback.remove_class("bsml-field-feedback-suggestion")
        feedback.add_class(f"bsml-field-feedback-{severity_key}")

    def _control_validation_error(
        self,
        node: UINode,
        widget: Widget,
        *,
        show_required: bool,
    ) -> str | None:
        value = self._control_value(node, widget)
        if show_required and not self._validate_required(node, value):
            return "required"
        return self._validate_control_constraints(node, value)

    def _refresh_feedback_for_widget(self, widget: Widget, *, show_required: bool) -> None:
        node = self._node_for_widget(widget)
        if node is None or node.tag not in self._CONTROL_TAGS:
            return
        error = self._control_validation_error(node, widget, show_required=show_required)
        if error:
            self._set_control_feedback(node, "error", error)
            return
        severity, message = self._default_feedback(node)
        self._set_control_feedback(node, severity, message)

    def _initialize_control_feedback(self) -> None:
        for widget_key, node in self._node_by_widget_key.items():
            if node.tag not in self._CONTROL_TAGS:
                continue
            widget = self._widget_by_id.get(node.element_id or "")
            if widget is None or id(widget) != widget_key:
                continue
            severity, message = self._default_feedback(node)
            self._set_control_feedback(node, severity, message)

    def _submit_form(self, form_node: UINode) -> None:
        values: dict[str, object | None] = {}
        errors: dict[str, str] = {}
        controls = self._collect_form_controls(form_node)
        for control_node, widget in controls:
            value = self._control_value(control_node, widget)
            validation_error = self._control_validation_error(
                control_node,
                widget,
                show_required=True,
            )
            if validation_error:
                key = control_node.attrs.get("name") or control_node.element_id or control_node.tag
                errors[key] = validation_error
                self._set_control_feedback(control_node, "error", validation_error)
            else:
                severity, message = self._default_feedback(control_node)
                self._set_control_feedback(control_node, severity, message)
            field_name = control_node.attrs.get("name")
            if field_name:
                values[field_name] = value

        form_id = form_node.element_id
        if errors:
            invalid_event_name = form_node.attrs.get("oninvalid", "").strip()
            if invalid_event_name:
                self._emit_event(
                    UIEvent(
                        name=invalid_event_name,
                        element_id=form_id,
                        value=json.dumps({"errors": errors, "values": values}, sort_keys=True),
                    )
                )
            return

        submit_event_name = form_node.attrs.get("onsubmit", "").strip()
        if submit_event_name:
            self._emit_event(
                UIEvent(
                    name=submit_event_name,
                    element_id=form_id,
                    value=json.dumps(values, sort_keys=True),
                )
            )

    def _reset_form(self, form_node: UINode) -> None:
        for control_node, widget in self._collect_form_controls(form_node):
            initial = self._initial_control_values.get(id(widget))
            self._set_control_value(control_node, widget, initial)
            severity, message = self._default_feedback(control_node)
            self._set_control_feedback(control_node, severity, message)

        reset_event_name = form_node.attrs.get("onreset", "").strip()
        if reset_event_name:
            self._emit_event(UIEvent(name=reset_event_name, element_id=form_node.element_id))

    def handle_event(self, event: UIEvent) -> None:
        del event

    def set_text(self, element_id: str, value: str) -> None:
        if not isinstance(value, str):
            raise TypeError("value must be a string")
        widget = self._widget_by_id.get(element_id)
        if widget is None:
            raise KeyError(f"No rendered element with id {element_id!r}.")
        if isinstance(widget, Static):
            widget.update(value)
        elif isinstance(widget, Input):
            widget.value = value
        elif isinstance(widget, TextArea):
            widget.text = value
        elif isinstance(widget, Button):
            widget.label = value
        elif isinstance(widget, Checkbox):
            widget.label = value
        else:
            raise ValueError(f"Element {element_id!r} does not support text updates.")

    def set_footer_message(self, text: str) -> None:
        """Optional helper hook for host shells embedding this app."""
        if self.is_mounted:
            try:
                self.query_one("#footer").update(str(text))
            except NoMatches:
                pass
