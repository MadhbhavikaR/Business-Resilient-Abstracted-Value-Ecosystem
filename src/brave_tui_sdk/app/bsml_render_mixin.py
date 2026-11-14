"""BSML markup loading, validation, rendering, and event dispatch.

Host contract: the class that mixes this in must provide `registry`
(a `ComponentRegistry`), `event_handlers` (a mapping of event name to
callable), and `handle_event(UIEvent)`. Textual widgets rendered by this
mixin bubble their messages to the host, so the host must be an ancestor
of the rendered widgets.
"""

from __future__ import annotations

from collections.abc import Iterable
from datetime import date
import json

from textual import events
from textual.app import ComposeResult
from textual.widget import Widget
from textual.widgets import Button, Checkbox, Input, RadioSet, Select, Static, Switch, TextArea

from brave_tui_sdk.app.bsml_form_mixin import BsmlFormMixin
from brave_tui_sdk.app.builtin_components import apply_identity
from brave_tui_sdk.app.editable_grid_widget import EditableGridWidget
from brave_tui_sdk.app.navigation_widgets import (
    AccordionMarkupWidget,
    CommandPaletteWidget,
    ListMarkupWidget,
    TabsMarkupWidget,
    TreeMarkupWidget,
)
from brave_tui_sdk.app.table_widget import TableWidget
from brave_tui_sdk.events.ui_event import UIEvent
from brave_tui_sdk.parser.markup_error import MarkupError
from brave_tui_sdk.parser.markup_parsing_service import parse_markup
from brave_tui_sdk.parser.ui_node import UINode


class BsmlRenderMixin(BsmlFormMixin):
    """Turns parsed BSML into validated, bound, and event-dispatching widgets."""

    _CHANGE_EVENT_TAGS = BsmlFormMixin.CONTROL_TAGS | frozenset(
        {"table", "data-grid", "ul", "ol", "menu", "tree-view", "command-palette", "tabs"}
    )
    _FOCUSABLE_LABEL_TARGET_TAGS = frozenset(
        {
            "input",
            "textarea",
            "button",
            "checkbox",
            "switch",
            "dropdown",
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

    registry: object
    event_handlers: dict[str, object]

    def _load_bsml(self, markup: str) -> None:
        """Parse, index, and validate markup. Call before `compose`."""
        self._node_by_id: dict[str, UINode] = {}
        self.widget_by_id: dict[str, Widget] = {}
        self._node_by_widget_key: dict[int, UINode] = {}
        self._parent_by_node_key: dict[int, UINode | None] = {}
        self._event_bindings: dict[str, dict[str, str]] = {}
        self._event_by_id: dict[str, str] = {}
        self._change_event_by_id: dict[str, str] = {}
        self._row_select_event_by_id: dict[str, str] = {}
        self._sort_event_by_id: dict[str, str] = {}
        self._initial_control_values: dict[int, object | None] = {}
        self._feedback_by_control_key: dict[int, Static] = {}
        self._tree = parse_markup(markup, self.registry)
        self._index_nodes(self._tree, parent=None)
        self._validate_attribute_values(self._tree)
        self._validate_structure(self._tree, parent=None)
        self._validate_label_targets(self._tree)

    def _activate_bsml(self) -> None:
        """Capture initial control state and dispatch `onload` bindings. Call after mount."""
        self._capture_initial_control_values()
        self._initialize_control_feedback()
        for element_id, binding in self._event_bindings.items():
            if "onload" in binding:
                self._dispatch_bound_event(
                    element_id,
                    "onload",
                    self._event_payload(element_id, {"trigger": "load"}),
                )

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
                            raise MarkupError(f"The {event_key} attribute is supported only on <table>.")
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
                        f"Unsupported input type {input_type!r}; use 'text', 'password', or 'radio'."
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
                        "The password attribute must be one of: true, false, 1, 0, yes, no, on, off."
                    )
            if item.tag == "calendar-picker":
                month_value = item.attrs.get("month")
                if month_value:
                    try:
                        date.fromisoformat(f"{month_value}-01")
                    except ValueError as exc:
                        raise MarkupError("calendar-picker month must use YYYY-MM format.") from exc
            self._validate_attribute_values(item.children)

    _TABLE_TAGS = frozenset({"table", "data-grid"})
    _PARENT_RULES: dict[str, tuple[frozenset[str], str]] = {
        "dropdown-option": (
            frozenset({"dropdown"}),
            "<dropdown-option> must be a child of <dropdown>.",
        ),
        "radio": (frozenset({"radio-group"}), "<radio> must be a child of <radio-group>."),
        "tree-item": (
            frozenset({"tree-view", "tree-item"}),
            "<tree-item> must be a child of <tree-view> or <tree-item>.",
        ),
        "li": (frozenset({"ul", "ol", "menu"}), "<li> must be a child of <ul>, <ol>, or <menu>."),
        "tr": (
            frozenset({"table", "thead", "tbody", "tfoot"}),
            "<tr> must be a child of <table>, <thead>, <tbody>, or <tfoot>.",
        ),
        "th": (frozenset({"tr"}), "<th> and <td> must be children of <tr>."),
        "td": (frozenset({"tr"}), "<th> and <td> must be children of <tr>."),
        "thead": (frozenset({"table"}), "<thead> must be a child of <table>."),
        "tbody": (frozenset({"table"}), "<tbody> must be a child of <table>."),
        "tfoot": (frozenset({"table"}), "<tfoot> must be a child of <table>."),
        "caption": (frozenset({"table"}), "<caption> must be a child of <table>."),
        "colgroup": (frozenset({"table"}), "<colgroup> must be a child of <table>."),
        "col": (frozenset({"colgroup"}), "<col> must be a child of <colgroup>."),
        "accordion-item": (
            frozenset({"accordion"}),
            "<accordion-item> must be a child of <accordion>.",
        ),
        "command-option": (
            frozenset({"command-palette"}),
            "<command-option> must be a child of <command-palette>.",
        ),
        "tab": (frozenset({"tabs"}), "<tab> must be a child of <tabs>."),
        "line": (frozenset({"log-viewer"}), "<line> must be a child of <log-viewer>."),
    }
    _REQUIRED_CHILD_RULES: dict[str, tuple[str, str]] = {
        "dropdown": (
            "dropdown-option",
            "<dropdown> requires at least one <dropdown-option> child.",
        ),
        "radio-group": ("radio", "<radio-group> requires at least one <radio> child."),
        "tabs": ("tab", "<tabs> requires at least one <tab> child."),
    }

    def _validate_structure(self, items: Iterable[UINode | str], parent: UINode | None) -> None:
        for item in items:
            if not isinstance(item, UINode):
                continue
            self._check_parent_rule(item, parent)
            self._check_required_children(item)
            self._validate_structure(item.children, parent=item)

    def _check_parent_rule(self, item: UINode, parent: UINode | None) -> None:
        rule = self._PARENT_RULES.get(item.tag)
        if rule is not None:
            allowed_parents, message = rule
            if parent is None or parent.tag not in allowed_parents:
                raise MarkupError(message)
        if item.tag == "row" and parent is not None and parent.tag in self._TABLE_TAGS:
            if not item.attrs.get("id", "").strip():
                raise MarkupError("<row> requires id attribute for stable identity in tables/grids.")
        if item.tag == "cell":
            self._check_cell_placement(parent)

    def _check_cell_placement(self, parent: UINode | None) -> None:
        if parent is None or parent.tag != "row":
            raise MarkupError("<cell> must be a child of <row>.")
        grandparent = self._parent_by_node_key.get(id(parent))
        if grandparent is None or grandparent.tag not in self._TABLE_TAGS:
            raise MarkupError("<cell> must belong to a <row> inside <table> or <data-grid>.")

    def _check_required_children(self, item: UINode) -> None:
        rule = self._REQUIRED_CHILD_RULES.get(item.tag)
        if rule is not None:
            child_tag, message = rule
            if not self._has_child(item, {child_tag}):
                raise MarkupError(message)
        if item.tag in self._TABLE_TAGS:
            self._check_table_contract(item)

    def _check_table_contract(self, item: UINode) -> None:
        has_contract_columns = self._has_child(item, {"column"})
        has_contract_rows = self._has_child(item, {"row"})
        has_html_rows = any(
            isinstance(child, UINode)
            and (
                child.tag == "tr"
                or (child.tag in {"thead", "tbody", "tfoot"} and self._has_child(child, {"tr"}))
            )
            for child in item.children
        )
        if not (has_contract_columns or has_html_rows):
            raise MarkupError(f"<{item.tag}> requires at least one <column> child.")
        if not (has_contract_rows or has_html_rows):
            raise MarkupError(f"<{item.tag}> requires at least one <row> child.")

    @staticmethod
    def _has_child(item: UINode, tags: set[str]) -> bool:
        return any(isinstance(child, UINode) and child.tag in tags for child in item.children)

    def _validate_label_targets(self, items: Iterable[UINode | str]) -> None:
        for item in items:
            if not isinstance(item, UINode):
                continue
            if item.tag == "label" and "for" in item.attrs:
                target = self._node_by_id.get(item.attrs["for"])
                if target is None:
                    raise MarkupError(f"Label target {item.attrs['for']!r} does not match an element id.")
                if target.tag not in self._FOCUSABLE_LABEL_TARGET_TAGS:
                    raise MarkupError(f"Label target {item.attrs['for']!r} is not a focusable control.")
            self._validate_label_targets(item.children)

    def compose(self) -> ComposeResult:
        """Yield the widgets for each top-level node in the BSML tree."""
        for item in self._tree:
            yield from self.render_item(item)

    def render_item(self, item: UINode | str) -> Iterable[Widget]:
        """Yield widgets for one child item. Text children become `Static` widgets."""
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
                f"Factory for <{item.tag}> must return a Textual Widget, not {type(widget).__name__}."
            )
        apply_identity(widget, item)
        self.bind_widget_to_node(widget, item)
        if item.tag in self.CONTROL_TAGS:
            feedback = Static("", classes="bsml-field-feedback bsml-field-feedback-suggestion")
            feedback.display = False
            self._feedback_by_control_key[id(item)] = feedback
            yield widget
            yield feedback
            return
        yield widget

    def bind_widget_to_node(self, widget: Widget, node: UINode) -> None:
        """Map a rendered widget to its BSML node for later lookups."""
        self._node_by_widget_key[id(widget)] = node
        if node.element_id:
            self.widget_by_id[node.element_id] = widget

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
        """Run the form action of a button, or dispatch its ``onclick`` binding.

        A ``<button>`` with ``type="submit"`` or ``type="reset"`` submits or resets
        its ancestor form when it has one. Otherwise, the button's ``onclick``
        binding runs.

        Args:
            event: The button-pressed event from Textual.

        """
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
        """Refresh field feedback and dispatch change and key events for an input.

        Args:
            event: The input-changed event from Textual.

        """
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
        """Refresh field feedback and dispatch change and key events for a text area.

        Args:
            event: The text-area-changed event from Textual.

        """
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
        """Refresh field feedback and dispatch the new checkbox value.

        Args:
            event: The checkbox-changed event from Textual.

        """
        self._refresh_feedback_for_widget(event.checkbox, show_required=True)
        element_id = event.checkbox.id
        if element_id:
            self._dispatch_change_event(element_id, self._stringify_value(event.value))

    def on_switch_changed(self, event: Switch.Changed) -> None:
        """Refresh field feedback and dispatch the new switch value.

        Args:
            event: The switch-changed event from Textual.

        """
        self._refresh_feedback_for_widget(event.switch, show_required=True)
        element_id = event.switch.id
        if element_id:
            self._dispatch_change_event(element_id, self._stringify_value(event.value))

    def on_select_changed(self, event: Select.Changed) -> None:
        """Refresh field feedback and dispatch the selected value.

        A blank selection dispatches an empty string.

        Args:
            event: The select-changed event from Textual.

        """
        self._refresh_feedback_for_widget(event.select, show_required=True)
        element_id = event.select.id
        if element_id:
            value = "" if event.value == Select.BLANK else self._stringify_value(event.value)
            self._dispatch_change_event(element_id, value)

    def on_radio_set_changed(self, event: RadioSet.Changed) -> None:
        """Refresh field feedback and dispatch the value of the pressed radio button.

        The value comes from the button's ``data["value"]`` entry. If that entry
        is missing, the button label is used.

        Args:
            event: The radio-set-changed event from Textual.

        """
        self._refresh_feedback_for_widget(event.radio_set, show_required=True)
        element_id = event.radio_set.id
        if not element_id:
            return
        selected = event.pressed.data if isinstance(event.pressed.data, dict) else {}
        value = selected.get("value", event.pressed.label.plain)
        self._dispatch_change_event(element_id, self._stringify_value(value))

    def on_table_widget_row_selected(self, event: TableWidget.RowSelected) -> None:
        """Emit the row-select event bound to a table as JSON with the row ID.

        Args:
            event: The row-selected message from a ``TableWidget``.

        """
        if not event.table_id:
            return
        event_name = self._row_select_event_by_id.get(event.table_id)
        if not event_name:
            return
        payload = json.dumps({"row_id": event.row_id}, sort_keys=True)
        self._emit_event(UIEvent(name=event_name, element_id=event.table_id, value=payload))

    def on_table_widget_sorted(self, event: TableWidget.Sorted) -> None:
        """Emit the sort event bound to a table as JSON with the column and direction.

        Args:
            event: The sorted message from a ``TableWidget``.

        """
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

    def on_editable_grid_widget_cell_committed(self, event: EditableGridWidget.CellCommitted) -> None:
        """Dispatch a committed grid cell as JSON with the row, column, and value.

        Args:
            event: The cell-committed message from an ``EditableGridWidget``.

        """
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

    def on_editable_grid_widget_cell_commit_failed(self, event: EditableGridWidget.CellCommitFailed) -> None:
        """Dispatch a failed grid cell commit as JSON with the value and reason.

        Args:
            event: The cell-commit-failed message from an ``EditableGridWidget``.

        """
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
        """Dispatch the selected list item value to the list's change bindings.

        Args:
            event: The item-selected message from a ``ListMarkupWidget``.

        """
        if not event.list_id:
            return
        self._dispatch_change_event(event.list_id, event.value)

    def on_tree_markup_widget_item_selected(self, event: TreeMarkupWidget.ItemSelected) -> None:
        """Dispatch the selected tree item value to the tree's change bindings.

        Args:
            event: The item-selected message from a ``TreeMarkupWidget``.

        """
        if not event.tree_id:
            return
        self._dispatch_change_event(event.tree_id, event.label)

    def on_command_palette_widget_command_selected(self, event: CommandPaletteWidget.CommandSelected) -> None:
        """Dispatch the selected palette command to the palette's change bindings.

        Args:
            event: The command-selected message from a ``CommandPaletteWidget``.

        """
        if not event.palette_id:
            return
        self._dispatch_change_event(event.palette_id, event.value)

    def on_tabs_markup_widget_tab_changed(self, event: TabsMarkupWidget.TabChanged) -> None:
        """Dispatch the active tab ID and label as JSON to the tabs' change bindings.

        Args:
            event: The tab-changed message from a ``TabsMarkupWidget``.

        """
        if not event.tabs_id:
            return
        payload = json.dumps({"tab_id": event.tab_id, "label": event.label}, sort_keys=True)
        self._dispatch_change_event(event.tabs_id, payload)

    def on_accordion_markup_widget_item_expanded(self, event: AccordionMarkupWidget.ItemExpanded) -> None:
        """Dispatch the expanded accordion item as JSON to its change bindings.

        Args:
            event: The item-expanded message from an ``AccordionMarkupWidget``.

        """
        if not event.accordion_id:
            return
        payload = json.dumps({"item_id": event.item_id, "title": event.title}, sort_keys=True)
        self._dispatch_change_event(event.accordion_id, payload)

    def _dispatch_change_event(self, element_id: str, value: str) -> None:
        self._dispatch_bound_event(element_id, "oninput", value)
        self._dispatch_bound_event(element_id, "onchange", value)

    def _dispatch_bound_event(self, element_id: str | None, event_key: str, value: str | None = None) -> None:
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
        """Dispatch the ``onfocus`` binding of the focused element.

        Args:
            event: The focus event from Textual.

        """
        element_id = self._element_id_from_event_control(event)
        self._dispatch_bound_event(
            element_id,
            "onfocus",
            self._event_payload(element_id, {"trigger": "focus"}),
        )

    def on_descendant_focus(self, event: events.DescendantFocus) -> None:
        """Dispatch the ``onfocus`` binding of a focused descendant element.

        Args:
            event: The descendant-focus event from Textual.

        """
        element_id = self._element_id_from_event_control(event)
        self._dispatch_bound_event(
            element_id,
            "onfocus",
            self._event_payload(element_id, {"trigger": "focus"}),
        )

    def on_click(self, event: events.Click) -> None:
        """Dispatch the ``onclick`` and ``ondblclick`` bindings for a click.

        ``onclick`` is skipped for ``Button`` widgets, because button presses
        already dispatch it. ``ondblclick`` runs when the click chain is 2 or more.

        Args:
            event: The click event from Textual.

        """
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
        """Dispatch the ``onkeydown`` and ``onkeyup`` bindings for a key press.

        The key is taken from the event control, or from the focused widget
        when the event has no control.

        Args:
            event: The key event from Textual.

        """
        element_id = self._element_id_from_event_control(event)
        if element_id is None and isinstance(self.app.focused, Widget):
            element_id = self.app.focused.id
        payload = self._event_payload(
            element_id,
            {"key": event.key, "character": event.character or ""},
        )
        self._dispatch_bound_event(element_id, "onkeydown", payload)
        # Textual does not expose a dedicated key-release event; emit the same payload.
        self._dispatch_bound_event(element_id, "onkeyup", payload)

    def on_enter(self, event: events.Enter) -> None:
        """Dispatch the mouse-enter bindings for an element.

        Args:
            event: The enter event from Textual.

        """
        element_id = self._element_id_from_event_control(event)
        payload = self._event_payload(element_id, {"trigger": "enter"})
        self._dispatch_bound_event(element_id, "onmouseenter", payload)
        self._dispatch_bound_event(element_id, "onmouseover", payload)

    def on_leave(self, event: events.Leave) -> None:
        """Dispatch the mouse-leave bindings for an element.

        Args:
            event: The leave event from Textual.

        """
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
        """Dispatch the ``onscroll`` binding for an upward scroll.

        Args:
            event: The mouse-scroll-up event from Textual.

        """
        self._dispatch_scroll(event, "up")

    def on_mouse_scroll_down(self, event: events.MouseScrollDown) -> None:
        """Dispatch the ``onscroll`` binding for a downward scroll.

        Args:
            event: The mouse-scroll-down event from Textual.

        """
        self._dispatch_scroll(event, "down")

    def on_mouse_scroll_left(self, event: events.MouseScrollLeft) -> None:
        """Dispatch the ``onscroll`` binding for a leftward scroll.

        Args:
            event: The mouse-scroll-left event from Textual.

        """
        self._dispatch_scroll(event, "left")

    def on_mouse_scroll_right(self, event: events.MouseScrollRight) -> None:
        """Dispatch the ``onscroll`` binding for a rightward scroll.

        Args:
            event: The mouse-scroll-right event from Textual.

        """
        self._dispatch_scroll(event, "right")

    def _emit_event(self, event: UIEvent) -> None:
        callback = self.event_handlers.get(event.name)
        if callback is None:
            self.handle_event(event)
        else:
            callback(event)

    def _stringify_value(self, value: object | None) -> str:
        if value is None:
            return ""
        if isinstance(value, bool):
            return "true" if value else "false"
        return str(value)
