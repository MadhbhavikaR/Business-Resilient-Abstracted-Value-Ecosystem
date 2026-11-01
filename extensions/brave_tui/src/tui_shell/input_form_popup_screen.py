"""Schema-driven input popup screen for extension-facing SDK workflows."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
import re
from typing import Any

from textual.app import ComposeResult
from textual.containers import Horizontal
from textual.events import Key
from textual.screen import ModalScreen
from textual.widget import Widget
from textual.widgets import (
    Button,
    Checkbox,
    Collapsible,
    Input,
    RadioButton,
    RadioSet,
    Select,
    SelectionList,
    Static,
    TabbedContent,
    TabPane,
    TextArea,
)
from tui_components.feedback import update_static_text
from tui_shell.activity_screens_contract import screen_text
from tui_shell.screen_asset_loader import load_screen_css


FieldValues = dict[str, object]
FieldValidatorResult = str | dict[str, object]
FieldValidator = Callable[[FieldValues], FieldValidatorResult]


class InputFormPopupScreen(ModalScreen[FieldValues | None]):
    """Collects typed values from Textual-first controls declared in a schema."""

    DEFAULT_CSS = load_screen_css("input_form_popup_screen.tcss")

    def __init__(
        self,
        schema: dict[str, object],
        validator: FieldValidator | None = None,
    ) -> None:
        super().__init__()
        self.id = "input-form-popup"
        self._schema = dict(schema or {})
        self._title = str(
            self._schema.get("title") or screen_text("input-form-title-default", "Input")
        ).strip()
        self._message = str(self._schema.get("message") or "").strip()
        self._submit_label = str(
            self._schema.get("submit_label")
            or screen_text("input-form-submit-label-default", "Submit")
        ).strip()
        self._cancel_label = str(
            self._schema.get("cancel_label")
            or screen_text("input-form-cancel-label-default", "Cancel")
        ).strip()
        self._layout = str(self._schema.get("layout") or "stack").strip().lower()
        self._validator = validator
        self._fields = self._normalize_fields(self._schema.get("fields"))
        self._sections = self._normalize_sections(self._schema.get("sections"))
        self._field_by_name = {
            str(field.get("name")): field
            for field in self._all_fields()
            if str(field.get("name") or "").strip()
        }
        self._field_focus_order = [
            self._field_widget_id(name) for name in self._field_by_name if name
        ]
        self._field_feedback_defaults = self._build_field_feedback_defaults()

        self._suspend_choice_sync = False
        self._dismiss_key = self._key_setting("input-form-key-dismiss", "escape")
        self._accept_suggestion_key = self._key_setting(
            "input-form-key-accept-suggestion",
            "tab",
        )
        self._submit_key = self._key_setting("input-form-key-submit", "enter")
        self._submit_alt_key = self._key_setting("input-form-key-submit-alt", "ctrl+enter")

    def compose(self) -> ComposeResult:
        yield Static(self._title, id="input-form-title")
        if self._message:
            yield Static(self._message, id="input-form-message")

        if self._layout == "tabs" and self._sections:
            first_section = str(self._sections[0].get("id") or "section-1")
            with TabbedContent(initial=f"input-form-tab-{first_section}"):
                for section in self._sections:
                    section_id = str(section.get("id") or "section")
                    section_title = str(section.get("label") or section_id)
                    with TabPane(section_title, id=f"input-form-tab-{section_id}"):
                        for widget in self._widgets_for_fields(section.get("fields", [])):
                            yield widget
        elif self._layout == "accordion" and self._sections:
            for section in self._sections:
                section_id = str(section.get("id") or "section")
                section_title = str(section.get("label") or section_id)
                children = self._widgets_for_fields(section.get("fields", []))
                yield Collapsible(
                    *children,
                    title=section_title,
                    collapsed=bool(section.get("collapsed", True)),
                    id=f"input-form-section-{section_id}",
                )
        else:
            fields = self._all_fields() if self._sections else self._fields
            for widget in self._widgets_for_fields(fields):
                yield widget

        yield Static("", id="input-form-feedback")
        with Horizontal(id="input-form-actions"):
            yield Button(self._submit_label, id="input-form-submit", variant="primary")
            yield Static("", id="input-form-actions-spacer")
            yield Button(self._cancel_label, id="input-form-cancel")

    def on_mount(self) -> None:
        self._fit_workspace_bounds()
        self.call_after_refresh(self._fit_workspace_bounds)
        for widget_id in self._field_focus_order:
            matches = self.query(f"#{widget_id}")
            if matches:
                focus_target = matches.first()
                if hasattr(focus_target, "focus"):
                    focus_target.focus()
                break
        self._refresh_validation_feedback(show_required=False)

    def on_key(self, event: Key) -> None:
        key = event.key.lower()
        if key == self._dismiss_key:
            self.dismiss(None)
            event.stop()
            return
        if key == self._accept_suggestion_key and self._apply_active_input_suggestion():
            event.stop()
            return
        if key == self._submit_key:
            focused = self.focused
            if isinstance(focused, TextArea):
                return
            self._submit()
            event.stop()
            return
        if key == self._submit_alt_key:
            self._submit()
            event.stop()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "input-form-submit":
            self._submit()
            return
        if event.button.id == "input-form-cancel":
            self.dismiss(None)

    def on_select_changed(self, event: Select.Changed) -> None:
        if self._suspend_choice_sync:
            return
        widget_id = str(getattr(event.select, "id", "") or "")
        if not widget_id.startswith("input-form-"):
            return
        if widget_id.endswith("-choices"):
            if self.focused is not event.select:
                return
            base_id = widget_id.removesuffix("-choices")
            if not self.query(f"#{base_id}"):
                return
            field = self.query_one(f"#{base_id}", Input)
            value = event.value
            if value in (Select.BLANK, Select.NULL):
                return
            field.value = str(value)
            field.cursor_position = len(field.value)
            field_name = self._field_name_for_widget_id(base_id)
            self._refresh_validation_feedback(target_field=field_name, show_required=True)
            return
        field_name = self._field_name_for_widget_id(widget_id)
        self._refresh_validation_feedback(target_field=field_name, show_required=True)

    def on_checkbox_changed(self, event: Checkbox.Changed) -> None:
        field_name = self._field_name_for_widget_id(str(getattr(event.checkbox, "id", "") or ""))
        self._refresh_validation_feedback(target_field=field_name, show_required=True)

    def on_radio_set_changed(self, event: RadioSet.Changed) -> None:
        field_name = self._field_name_for_widget_id(str(getattr(event.radio_set, "id", "") or ""))
        self._refresh_validation_feedback(target_field=field_name, show_required=True)

    def on_selection_list_selected_changed(
        self,
        event: SelectionList.SelectedChanged,
    ) -> None:
        field_name = self._field_name_for_widget_id(
            str(getattr(event.selection_list, "id", "") or "")
        )
        self._refresh_validation_feedback(target_field=field_name, show_required=True)

    def on_text_area_changed(self, event: TextArea.Changed) -> None:
        field_name = self._field_name_for_widget_id(str(getattr(event.text_area, "id", "") or ""))
        self._refresh_validation_feedback(target_field=field_name, show_required=True)

    def _apply_active_input_suggestion(self) -> bool:
        focused = self.focused
        if not isinstance(focused, Input):
            return False

        widget_id = str(getattr(focused, "id", "") or "")
        if not widget_id or widget_id.endswith("-choices"):
            return False
        if not self.query(f"#{widget_id}-choices"):
            return False

        options = self.query_one(f"#{widget_id}-choices", Select)
        selected = options.value
        if selected in (None, Select.BLANK, Select.NULL):
            return False

        focused.value = str(selected)
        focused.cursor_position = len(focused.value)
        return True

    def on_input_changed(self, event: Input.Changed) -> None:
        widget_id = str(getattr(event.input, "id", "") or "")
        if not widget_id.startswith("input-form-") or widget_id.endswith("-choices"):
            return
        field_name = self._field_name_for_widget_id(widget_id)
        field = self._field_by_name.get(field_name)
        if field is None:
            return

        if self.query(f"#{widget_id}-choices"):
            self._refresh_input_suggestions(field_name, event.value)
        self._refresh_validation_feedback(target_field=field_name, show_required=True)

    def _widgets_for_fields(self, fields: list[dict[str, object]]) -> list[Widget]:
        widgets: list[Widget] = []
        for field in fields:
            name = str(field.get("name") or "").strip()
            if not name:
                continue
            kind = self._field_kind(field)
            label = str(field.get("label") or name)

            if kind != "checkbox":
                widgets.append(Static(label, classes="input-form-label"))

            field_widgets = self._widget_for_field(field)
            widgets.extend(field_widgets)

            widgets.append(
                Static(
                    "",
                    id=self._field_feedback_id(name),
                    classes=("input-form-field-feedback input-form-field-feedback-suggestion"),
                )
            )
        return widgets

    def _field_tooltip_text(self, field: dict[str, object]) -> str:
        title = str(field.get("title") or "").strip()
        tooltip = str(field.get("tooltip") or "").strip()
        warning = str(field.get("warning") or "").strip()
        error = str(field.get("error") or "").strip()
        suggestion = str(field.get("suggestion") or field.get("help") or "").strip()

        parts: list[str] = []
        if title:
            parts.append(title)
        if tooltip:
            parts.append(tooltip)
        if warning:
            parts.append(f"Warning: {warning}")
        if error:
            parts.append(f"Error: {error}")
        if suggestion:
            parts.append(f"Tip: {suggestion}")
        return "\n".join(parts).strip()

    def _widget_for_field(self, field: dict[str, object]) -> list[Widget]:  # noqa: C901, PLR0911, PLR0912, PLR0915
        name = str(field.get("name") or "").strip()
        kind = self._field_kind(field)
        placeholder = str(field.get("placeholder") or "")
        widget_id = self._field_widget_id(name)
        value = field.get("value")
        tooltip_text = self._field_tooltip_text(field)

        if kind in {"textarea", "multiline"}:
            widget = TextArea(
                text=str(value or ""),
                placeholder=placeholder,
                id=widget_id,
                classes="input-form-textarea",
            )
            if tooltip_text:
                widget.tooltip = tooltip_text
            return [widget]

        if kind == "checkbox":
            label = str(field.get("label") or name)
            widget = Checkbox(label, value=self._as_bool(value), id=widget_id)
            if tooltip_text:
                widget.tooltip = tooltip_text
            return [widget]

        if kind == "select":
            options = self._select_options(field)
            selected = self._select_value(field)
            widget = Select(
                options,
                allow_blank=not bool(field.get("required", False)),
                value=selected,
                id=widget_id,
            )
            if tooltip_text:
                widget.tooltip = tooltip_text
            return [widget]

        if kind == "radio":
            options = self._option_items(field)
            selected_value = str(value) if value is not None else ""
            buttons: list[RadioButton] = []
            for index, item in enumerate(options):
                option_value = str(item["value"])
                buttons.append(
                    RadioButton(
                        str(item["label"]),
                        value=option_value == selected_value,
                        id=f"{widget_id}-opt-{index}",
                    )
                )
            widget = RadioSet(*buttons, id=widget_id)
            if tooltip_text:
                widget.tooltip = tooltip_text
            return [widget]

        if kind == "multiselect":
            options = self._option_items(field)
            selected_values = {str(item) for item in self._list_value(value)}
            entries: list[tuple[str, str, bool]] = []
            for item in options:
                option_value = str(item["value"])
                entries.append(
                    (
                        str(item["label"]),
                        option_value,
                        option_value in selected_values,
                    )
                )
            widget = SelectionList(
                *entries,
                id=widget_id,
                classes="input-form-multiselect",
            )
            if tooltip_text:
                widget.tooltip = tooltip_text
            return [widget]

        if kind == "combo":
            options = self._select_options(field)
            input_widget = Input(
                value=str(value or ""),
                placeholder=placeholder,
                id=widget_id,
            )
            choices_widget = Select(
                options,
                prompt=screen_text("input-form-combo-prompt", "Suggestions"),
                allow_blank=True,
                value=Select.NULL,
                id=f"{widget_id}-choices",
                classes="input-form-combo-choices",
            )
            if tooltip_text:
                input_widget.tooltip = tooltip_text
                choices_widget.tooltip = tooltip_text
            return [input_widget, choices_widget]

        if kind in {"path", "file", "directory", "dir"}:
            input_widget = Input(
                value=str(value or ""),
                placeholder=placeholder,
                id=widget_id,
            )
            choices_widget = Select(
                [],
                prompt=screen_text("input-form-path-prompt", "Path suggestions"),
                allow_blank=True,
                value=Select.NULL,
                id=f"{widget_id}-choices",
                classes="input-form-combo-choices",
            )
            if tooltip_text:
                input_widget.tooltip = tooltip_text
                choices_widget.tooltip = tooltip_text
            return [input_widget, choices_widget]

        widget = Input(
            value=str(value or ""),
            placeholder=placeholder,
            password=kind == "password",
            id=widget_id,
        )
        if tooltip_text:
            widget.tooltip = tooltip_text
        return [widget]

        is_password = kind == "password"
        return [
            Input(
                value=str(value or ""),
                placeholder=placeholder,
                password=is_password,
                id=widget_id,
            )
        ]

    def _submit(self) -> None:
        values: FieldValues = {}
        for name, field in self._field_by_name.items():
            values[name] = self._collect_field_value(name, field)

        has_errors = self._refresh_validation_feedback(values=values, show_required=True)
        if has_errors:
            self._set_feedback(
                screen_text(
                    "input-form-feedback-resolve-errors",
                    "Resolve field errors before submitting.",
                )
            )
            return

        message = self._validate_builtin(values)
        if message:
            self._set_feedback(message)
            return

        validator_issues = self._external_validator_issues(values)
        if validator_issues["global"]["severity"] == "error":
            self._set_feedback(str(validator_issues["global"]["message"] or ""))
            return
        if validator_issues["global"]["message"]:
            self._set_feedback(str(validator_issues["global"]["message"]))
        else:
            self._set_feedback("")

        if any(
            issue.get("severity") == "error"
            for issue in validator_issues["fields"].values()
            if isinstance(issue, dict)
        ):
            self._set_feedback(
                screen_text(
                    "input-form-feedback-resolve-errors",
                    "Resolve field errors before submitting.",
                )
            )
            return

        self.dismiss(values)

    def _collect_field_value(self, name: str, field: dict[str, object]) -> object:  # noqa: C901, PLR0911, PLR0912
        kind = self._field_kind(field)
        widget_id = self._field_widget_id(name)

        if kind in {"textarea", "multiline"}:
            return self.query_one(f"#{widget_id}", TextArea).text
        if kind == "checkbox":
            return bool(self.query_one(f"#{widget_id}", Checkbox).value)
        if kind == "select":
            value = self.query_one(f"#{widget_id}", Select).value
            if value in (Select.BLANK, Select.NULL):
                return ""
            return str(value)
        if kind == "radio":
            widget = self.query_one(f"#{widget_id}", RadioSet)
            index = int(widget.pressed_index)
            options = self._option_items(field)
            if index < 0 or index >= len(options):
                return ""
            return str(options[index]["value"])
        if kind == "multiselect":
            widget = self.query_one(f"#{widget_id}", SelectionList)
            return [str(item) for item in list(widget.selected)]
        if kind == "combo":
            text_value = self.query_one(f"#{widget_id}", Input).value.strip()
            if text_value:
                return text_value
            selected = self.query_one(f"#{widget_id}-choices", Select).value
            if selected in (Select.BLANK, Select.NULL):
                return ""
            return str(selected)

        raw = self.query_one(f"#{widget_id}", Input).value.strip()
        if kind == "number":
            if raw == "":
                return None
            if "." not in raw and "e" not in raw.lower():
                try:
                    return int(raw)
                except ValueError:
                    return raw
            try:
                return float(raw)
            except ValueError:
                return raw
        return raw

    def _validate_builtin(self, values: FieldValues) -> str:  # noqa: C901, PLR0911
        for name, field in self._field_by_name.items():
            label = str(field.get("label") or name)
            required = bool(field.get("required", False))
            value = values.get(name)
            if required:
                if isinstance(value, bool) and not value:
                    return f"{label} must be selected"
                if value in (None, "", [], ()):
                    return f"{label} is required"

            kind = self._field_kind(field)
            if kind == "number" and value not in (None, ""):
                if not isinstance(value, (int, float)):
                    return f"{label} must be a number"
                min_value = field.get("min")
                max_value = field.get("max")
                if isinstance(min_value, (int, float)) and float(value) < float(min_value):
                    return f"{label} must be >= {min_value}"
                if isinstance(max_value, (int, float)) and float(value) > float(max_value):
                    return f"{label} must be <= {max_value}"

            pattern = str(field.get("regex") or field.get("pattern") or "").strip()
            if pattern and value not in (None, "", [], ()):
                text_value = value if isinstance(value, str) else str(value)
                try:
                    matches = re.fullmatch(pattern, text_value) is not None
                except re.error:
                    return f"{label} has invalid regex pattern"
                if not matches:
                    return f"{label} does not match required format"

        return ""

    def _set_feedback(self, message: str) -> None:
        update_static_text(self, "input-form-feedback", message)

    def _field_feedback_id(self, name: str) -> str:
        return f"{self._field_widget_id(name)}-feedback"

    def _build_field_feedback_defaults(self) -> dict[str, dict[str, str]]:
        defaults: dict[str, dict[str, str]] = {}
        for name, field in self._field_by_name.items():
            warning = str(field.get("warning") or "").strip()
            suggestion = str(
                field.get("suggestion") or field.get("tooltip") or field.get("help") or ""
            ).strip()
            if warning:
                defaults[name] = {"severity": "warning", "message": warning}
            elif suggestion:
                defaults[name] = {"severity": "suggestion", "message": suggestion}
            else:
                defaults[name] = {"severity": "suggestion", "message": ""}
        return defaults

    def _refresh_validation_feedback(
        self,
        target_field: str | None = None,
        values: FieldValues | None = None,
        show_required: bool = True,
    ) -> bool:
        active_values = values or {
            name: self._collect_field_value(name, field)
            for name, field in self._field_by_name.items()
        }
        validator_issues = self._external_validator_issues(active_values)
        field_overrides = validator_issues["fields"]
        global_issue = validator_issues["global"]
        has_errors = False

        field_names = [target_field] if target_field else list(self._field_by_name)
        for name in field_names:
            if not name or name not in self._field_by_name:
                continue
            field = self._field_by_name[name]
            label = str(field.get("label") or name)
            value = active_values.get(name)
            builtin_message = self._validate_builtin_field(
                label=label,
                field=field,
                value=value,
                show_required=show_required,
            )
            if builtin_message:
                self._set_field_feedback(name, builtin_message, "error")
                has_errors = True
                continue

            override = field_overrides.get(name)
            if isinstance(override, dict):
                severity = str(override.get("severity", "error")).strip().lower()
                message = str(override.get("message", "")).strip()
            else:
                severity = "error"
                message = str(override or "").strip()
            if message:
                self._set_field_feedback(name, message, severity)
                if severity == "error":
                    has_errors = True
                continue

            default_feedback = self._field_feedback_defaults.get(name, {})
            self._set_field_feedback(
                name,
                str(default_feedback.get("message", "")),
                str(default_feedback.get("severity", "suggestion")),
            )

        global_message = str(global_issue.get("message", "")).strip()
        global_severity = str(global_issue.get("severity", "error")).strip().lower()
        if global_message:
            self._set_feedback(global_message)
            if global_severity == "error":
                has_errors = True
        else:
            self._set_feedback("")
        return has_errors

    def _set_field_feedback(self, name: str, message: str, severity: str) -> None:
        severity_key = severity.strip().lower()
        if severity_key not in {"error", "warning", "suggestion"}:
            severity_key = "suggestion"
        feedback = self.query_one(f"#{self._field_feedback_id(name)}", Static)
        update_static_text(self, self._field_feedback_id(name), message)
        feedback.remove_class("input-form-field-feedback-error")
        feedback.remove_class("input-form-field-feedback-warning")
        feedback.remove_class("input-form-field-feedback-suggestion")
        feedback.add_class(f"input-form-field-feedback-{severity_key}")

    def _validate_builtin_field(  # noqa: C901, PLR0911
        self,
        label: str,
        field: dict[str, object],
        value: object,
        show_required: bool,
    ) -> str:
        required = bool(field.get("required", False))
        if show_required and required:
            if isinstance(value, bool) and not value:
                return f"{label} must be selected"
            if value in (None, "", [], ()):
                return f"{label} is required"

        kind = self._field_kind(field)
        if kind == "number" and value not in (None, ""):
            if not isinstance(value, (int, float)):
                return f"{label} must be a number"
            min_value = field.get("min")
            max_value = field.get("max")
            if isinstance(min_value, (int, float)) and float(value) < float(min_value):
                return f"{label} must be >= {min_value}"
            if isinstance(max_value, (int, float)) and float(value) > float(max_value):
                return f"{label} must be <= {max_value}"

        pattern = str(field.get("regex") or field.get("pattern") or "").strip()
        if pattern and value not in (None, "", [], ()):
            text_value = value if isinstance(value, str) else str(value)
            try:
                matches = re.fullmatch(pattern, text_value) is not None
            except re.error:
                return f"{label} has invalid regex pattern"
            if not matches:
                return f"{label} does not match required format"
        return ""

    def _external_validator_issues(self, values: FieldValues) -> dict[str, Any]:  # noqa: C901
        issues: dict[str, Any] = {
            "global": {"severity": "suggestion", "message": ""},
            "fields": {},
        }
        if self._validator is None:
            return issues
        result = self._validator(values)
        if isinstance(result, str):
            message = result.strip()
            if message:
                issues["global"] = {"severity": "error", "message": message}
            return issues
        if not isinstance(result, dict):
            return issues

        global_message = str(result.get("message") or "").strip()
        global_severity = str(result.get("severity") or "error").strip().lower()
        if global_message:
            issues["global"] = {"severity": global_severity, "message": global_message}

        raw_fields = result.get("fields")
        if not isinstance(raw_fields, dict):
            return issues
        for key, field_issue in raw_fields.items():
            field_name = str(key).strip()
            if not field_name or field_name not in self._field_by_name:
                continue
            if isinstance(field_issue, dict):
                issues["fields"][field_name] = {
                    "severity": str(field_issue.get("severity") or "error").strip().lower(),
                    "message": str(field_issue.get("message") or "").strip(),
                }
            else:
                text = str(field_issue or "").strip()
                if text:
                    issues["fields"][field_name] = {"severity": "error", "message": text}
        return issues

    def _refresh_input_suggestions(self, field_name: str, raw_text: str) -> None:
        field = self._field_by_name.get(field_name)
        if field is None:
            return

        kind = self._field_kind(field)
        if kind == "combo":
            options = self._filtered_options_for_text(field, raw_text)
        elif kind in {"path", "file", "directory", "dir"}:
            options = self._path_suggestions(raw_text, kind)
        else:
            return

        choices = self.query_one(f"#{self._field_widget_id(field_name)}-choices", Select)
        self._suspend_choice_sync = True
        try:
            choices.set_options(options)

            current = choices.value
            allowed = {value for _label, value in options}
            if current in allowed:
                return
            if options:
                choices.value = options[0][1]
            else:
                choices.value = Select.NULL
        finally:
            self._suspend_choice_sync = False

    def _filtered_options_for_text(
        self,
        field: dict[str, object],
        raw_text: str,
    ) -> list[tuple[str, str]]:
        normalized = raw_text.strip().casefold()
        options = self._select_options(field)
        if not normalized:
            return options
        return [
            (label, value)
            for label, value in options
            if normalized in label.casefold() or normalized in value.casefold()
        ]

    def _path_suggestions(self, raw_text: str, kind: str) -> list[tuple[str, str]]:
        source = str(raw_text or "")
        if source.strip() and source[-1].isspace():
            return []
        prefix = source.strip()
        if prefix:
            expanded = Path(prefix).expanduser()
            if prefix.endswith("/"):
                base_dir = expanded
                name_prefix = ""
            else:
                base_dir = expanded.parent
                name_prefix = expanded.name
        else:
            base_dir = Path.cwd()
            name_prefix = ""

        if not base_dir.exists() or not base_dir.is_dir():
            return []

        suggestions: list[tuple[str, str]] = []
        try:
            entries = sorted(
                base_dir.iterdir(),
                key=lambda item: (not item.is_dir(), item.name.lower()),
            )
        except OSError:
            return []

        for entry in entries:
            if name_prefix and not entry.name.lower().startswith(name_prefix.lower()):
                continue
            if kind in {"directory", "dir"} and not entry.is_dir():
                continue

            display = self._format_path_display(entry, prefix)
            value = f"{display}/" if entry.is_dir() else display
            suggestions.append((value, value))
            if len(suggestions) >= 25:
                break
        return suggestions

    def _format_path_display(self, path: Path, raw_prefix: str) -> str:
        if raw_prefix.startswith("/"):
            return str(path)

        if raw_prefix.startswith("~"):
            home = Path.home()
            try:
                relative = path.relative_to(home)
                return f"~/{relative}"
            except ValueError:
                return str(path)

        cwd = Path.cwd()
        try:
            return str(path.relative_to(cwd))
        except ValueError:
            return str(path)

    def _field_kind(self, field: dict[str, object]) -> str:
        kind = str(field.get("kind") or "text").strip().lower()
        if kind == "datetime-local":
            return "datetime"
        if kind in {"filepath", "file-path", "folder", "folder-path"}:
            return "path"
        return kind

    def _field_widget_id(self, name: str) -> str:
        safe = "".join(ch if ch.isalnum() or ch in {"-", "_"} else "-" for ch in name)
        return f"input-form-{safe}"

    def _field_name_for_widget_id(self, widget_id: str) -> str:
        for name in self._field_by_name:
            if self._field_widget_id(name) == widget_id:
                return name
        return ""

    def _select_options(self, field: dict[str, object]) -> list[tuple[str, str]]:
        return [(str(item["label"]), str(item["value"])) for item in self._option_items(field)]

    def _select_value(self, field: dict[str, object]) -> object:
        value = field.get("value")
        if value in (None, ""):
            return Select.NULL
        return str(value)

    def _option_items(self, field: dict[str, object]) -> list[dict[str, object]]:
        raw = field.get("options")
        if not isinstance(raw, list):
            return []
        normalized: list[dict[str, object]] = []
        for item in raw:
            if isinstance(item, dict):
                label = str(item.get("label") or item.get("value") or "")
                value = str(item.get("value") or item.get("label") or "")
                if label and value:
                    normalized.append({"label": label, "value": value})
                continue
            label = str(item)
            if label:
                normalized.append({"label": label, "value": label})
        return normalized

    def _normalize_fields(self, value: object) -> list[dict[str, object]]:
        if not isinstance(value, list):
            return []
        return [dict(item) for item in value if isinstance(item, dict)]

    def _normalize_sections(self, value: object) -> list[dict[str, object]]:
        if not isinstance(value, list):
            return []
        sections: list[dict[str, object]] = []
        for index, item in enumerate(value):
            if not isinstance(item, dict):
                continue
            section_id = str(item.get("id") or f"section-{index + 1}").strip()
            fields = self._normalize_fields(item.get("fields"))
            sections.append(
                {
                    "id": section_id,
                    "label": str(item.get("label") or section_id),
                    "collapsed": bool(item.get("collapsed", True)),
                    "fields": fields,
                }
            )
        return sections

    def _all_fields(self) -> list[dict[str, object]]:
        if not self._sections:
            return list(self._fields)
        combined: list[dict[str, object]] = []
        for section in self._sections:
            section_fields = section.get("fields", [])
            if isinstance(section_fields, list):
                combined.extend(section_fields)
        return combined

    def _as_bool(self, value: object) -> bool:
        if isinstance(value, bool):
            return value
        if isinstance(value, (int, float)):
            return bool(value)
        text = str(value or "").strip().lower()
        return text in {"1", "true", "yes", "y", "on"}

    def _list_value(self, value: object) -> list[object]:
        if isinstance(value, list):
            return value
        if value in (None, ""):
            return []
        return [value]

    def _fit_workspace_bounds(self) -> None:
        fit_modal_bounds = getattr(self.app, "_fit_workspace_modal_bounds", None)
        if callable(fit_modal_bounds):
            fit_modal_bounds(self)
        workspace_padding = getattr(self.app, "_workspace_modal_padding", None)
        if callable(workspace_padding):
            padding = workspace_padding()
            if padding is not None:
                self.styles.padding = padding

    @staticmethod
    def _key_setting(element_id: str, default: str) -> str:
        return screen_text(element_id, default).strip().lower() or default
