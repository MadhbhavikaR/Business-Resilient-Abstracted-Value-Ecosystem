"""Form-control state, feedback, submit, and reset behaviour for BSML apps.

Host contract: the class that mixes this in must provide the rendered-node
indexes (`_node_by_widget_key`, `widget_by_id`, `_feedback_by_control_key`,
`_initial_control_values`), `_node_for_widget`, and `_emit_event`.
"""

from __future__ import annotations

from collections.abc import Iterable
import json

from textual.widget import Widget
from textual.widgets import (
    Checkbox,
    Input,
    RadioButton,
    RadioSet,
    Select,
    Static,
    Switch,
    TextArea,
)

from brave_tui_sdk.app.control_constraint_validator import ControlConstraintValidator
from brave_tui_sdk.events.ui_event import UIEvent
from brave_tui_sdk.parser.ui_node import UINode


class BsmlFormMixin:
    """Reads, writes, validates, and submits BSML form controls."""

    CONTROL_TAGS = frozenset(
        {
            "input",
            "textarea",
            "checkbox",
            "switch",
            "dropdown",
            "radio-group",
            "date-picker",
            "time-picker",
            "calendar-picker",
        }
    )
    _node_by_widget_key: dict[int, UINode]
    widget_by_id: dict[str, Widget]
    _feedback_by_control_key: dict[int, Static]
    _initial_control_values: dict[int, object | None]

    def _collect_form_controls(self, form_node: UINode) -> list[tuple[UINode, Widget]]:
        controls: list[tuple[UINode, Widget]] = []

        def visit(items: Iterable[UINode | str]) -> None:
            for item in items:
                if not isinstance(item, UINode):
                    continue
                if item.tag in self.CONTROL_TAGS:
                    widget = self.widget_by_id.get(item.element_id or "")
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
            button_value = button.data.get("value") if isinstance(button.data, dict) else button.label.plain
            if button_value == value:
                selected_button = button
                break
        for button in widget.query(RadioButton):
            button.value = bool(selected_button is not None and button is selected_button)

    def _capture_initial_control_values(self) -> None:
        for widget_key, node in self._node_by_widget_key.items():
            widget = self.widget_by_id.get(node.element_id or "")
            if widget is None or node.tag not in self.CONTROL_TAGS:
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
        if show_required and not ControlConstraintValidator.validate_required(node, value):
            return "required"
        return ControlConstraintValidator.validate_constraints(node, value)

    def _refresh_feedback_for_widget(self, widget: Widget, *, show_required: bool) -> None:
        node = self._node_for_widget(widget)
        if node is None or node.tag not in self.CONTROL_TAGS:
            return
        error = self._control_validation_error(node, widget, show_required=show_required)
        if error:
            self._set_control_feedback(node, "error", error)
            return
        severity, message = self._default_feedback(node)
        self._set_control_feedback(node, severity, message)

    def _initialize_control_feedback(self) -> None:
        for widget_key, node in self._node_by_widget_key.items():
            if node.tag not in self.CONTROL_TAGS:
                continue
            widget = self.widget_by_id.get(node.element_id or "")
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
