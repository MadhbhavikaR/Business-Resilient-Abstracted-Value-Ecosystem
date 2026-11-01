"""Workspace preview renderer for extension-owned fields."""

from __future__ import annotations

from textual.widget import Widget
from textual.widgets import (
    Button,
    Checkbox,
    Collapsible,
    DataTable,
    Input,
    RadioButton,
    RadioSet,
    Select,
    SelectionList,
    Static,
    TabbedContent,
    TabPane,
    TextArea,
    Tree,
)
from textual.containers import Vertical

class WorkspacePreviewRenderer:
    """Build generic preview widgets from extension payload fields."""

    def _card(self, *children: Widget) -> Widget:
        card = Vertical(*children)
        card.add_class("workspace-preview-card")
        return card

    def _label(self, label: str, *, required: bool = False) -> Static:
        text = f"{label}{' *' if required else ''}"
        widget = Static(text)
        widget.add_class("workspace-preview-label")
        return widget

    def _meta(self, text: str) -> Static:
        widget = Static(text)
        widget.add_class("workspace-preview-meta")
        return widget

    def _feedback_lines(self, preview_field: dict[str, object]) -> list[Widget]:
        feedback: list[Widget] = []
        for key, css_class in (
            ("error", "workspace-preview-feedback-error"),
            ("warning", "workspace-preview-feedback-warning"),
            ("suggestion", "workspace-preview-feedback-suggestion"),
            ("tooltip", "workspace-preview-feedback-suggestion"),
            ("help", "workspace-preview-feedback-suggestion"),
            ("title", "workspace-preview-feedback-suggestion"),
        ):
            message = str(preview_field.get(key, "")).strip()
            if not message:
                continue
            line = Static(message)
            line.add_class("workspace-preview-feedback")
            line.add_class(css_class)
            feedback.append(line)
        return feedback

    def _with_feedback(self, card: Widget, preview_field: dict[str, object]) -> Widget:
        feedback_lines = self._feedback_lines(preview_field)
        if not feedback_lines:
            return card
        wrapper = Vertical(card, *feedback_lines)
        wrapper.add_class("workspace-preview-feedback-group")
        return wrapper

    def build(self, preview_field: object) -> Widget:  # noqa: C901, PLR0911, PLR0912, PLR0915
        if not isinstance(preview_field, dict):
            return Static("Rendered preview unavailable.")
        kind = str(preview_field.get("kind", "text")).strip().lower()
        label = str(preview_field.get("label", preview_field.get("name", "value")))
        value = preview_field.get("value")
        required = bool(preview_field.get("required", False))
        options = preview_field.get("options")

        if kind in {"text", "password", "number", "date-picker", "time-picker", "calendar-picker"}:
            placeholder = str(preview_field.get("placeholder", ""))
            widget = Input(
                value=str(value or ""),
                placeholder=placeholder,
                password=(kind == "password"),
            )
            return self._with_feedback(
                self._card(self._label(label, required=required), widget),
                preview_field,
            )

        if kind == "textarea":
            return self._with_feedback(
                self._card(self._label(label, required=required), TextArea(str(value or ""))),
                preview_field,
            )

        if kind in {"checkbox", "switch"}:
            return self._with_feedback(
                self._card(Checkbox(label, value=bool(value))),
                preview_field,
            )

        if kind == "button":
            return self._with_feedback(
                self._card(self._label(label), Button(str(value or label), variant="primary")),
                preview_field,
            )

        if kind == "radio":
            buttons: list[RadioButton] = []
            selected = str(value or "")
            for option in options or []:
                option_value = str(option)
                buttons.append(RadioButton(option_value, value=(option_value == selected)))
            return self._with_feedback(
                self._card(self._label(label, required=required), RadioSet(*buttons)),
                preview_field,
            )

        if kind in {"select", "combo"}:
            select_options = [(str(option), str(option)) for option in (options or [])]
            widget = Select(options=select_options, value=str(value or Select.BLANK))
            return self._with_feedback(
                self._card(self._label(label, required=required), widget),
                preview_field,
            )

        if kind == "multiselect":
            selection = SelectionList[str]()
            for option in options or []:
                text = str(option)
                selection.add_option((text, text, False))
            return self._with_feedback(
                self._card(self._label(label, required=required), selection),
                preview_field,
            )

        if kind in {"table", "data-grid"}:
            table = DataTable()
            columns = preview_field.get("columns") or ["name", "value"]
            rows = preview_field.get("rows") or [["alpha", "1"], ["beta", "2"]]
            for column in columns:
                table.add_column(str(column))
            for row in rows:
                if isinstance(row, list):
                    table.add_row(*[str(item) for item in row])
            table.cursor_type = "cell" if kind == "data-grid" else "row"
            summary = "Editable grid preview" if kind == "data-grid" else "Read-only table preview"
            return self._with_feedback(
                self._card(self._label(label), self._meta(summary), table),
                preview_field,
            )

        if kind == "tabs":
            tabs = preview_field.get("tabs") or [["Overview", "Overview content"]]
            panes: list[TabPane] = []
            for index, item in enumerate(tabs):
                if isinstance(item, list) and len(item) >= 2:
                    tab_title = str(item[0])
                    tab_body = str(item[1])
                else:
                    tab_title = f"Tab {index + 1}"
                    tab_body = str(item)
                panes.append(TabPane(tab_title, Static(tab_body)))
            tabbed = TabbedContent(*panes)
            return self._with_feedback(
                self._card(self._label(label), self._meta(f"{len(panes)} tab(s)"), tabbed),
                preview_field,
            )

        if kind == "tree-view":
            tree = Tree(str(preview_field.get("tree_root", "root")))
            branch_map: dict[str, object] = (
                preview_field.get("tree", {}) if isinstance(preview_field.get("tree"), dict) else {}
            )
            if branch_map:
                for branch_name, values in branch_map.items():
                    branch = tree.root.add(str(branch_name))
                    if isinstance(values, list):
                        for item in values:
                            branch.add_leaf(str(item))
                    else:
                        branch.add_leaf(str(values))
            else:
                branch = tree.root.add(str(preview_field.get("tree_branch", "group")))
                for item in preview_field.get("tree_items", ["alpha", "beta"]):
                    branch.add_leaf(str(item))
            tree.root.expand_all()
            return self._with_feedback(self._card(self._label(label), tree), preview_field)

        if kind == "accordion":
            primary = Collapsible(Static("Primary details"), title="Primary", collapsed=True)
            secondary = Collapsible(Static("Secondary details"), title="Secondary", collapsed=True)
            return self._with_feedback(
                self._card(self._label(label), primary, secondary),
                preview_field,
            )

        if kind == "command-palette":
            selection = SelectionList[str]()
            for item in preview_field.get("options", ["/status", "/help"]):
                text = str(item)
                selection.add_option((text, text, False))
            return self._with_feedback(
                self._card(
                    self._label(label),
                    self._meta("Type to filter, Enter to run"),
                    selection,
                ),
                preview_field,
            )

        if kind in {"dialog", "modal"}:
            title = str(preview_field.get("title", f"{kind.title()} Title"))
            body = str(preview_field.get("body", "Body content preview"))
            actions = preview_field.get("actions") or ["Cancel", "Confirm"]
            action_text = " | ".join(str(item) for item in actions)
            return self._with_feedback(
                self._card(
                    self._label(label),
                    self._meta(f"[{title}]"),
                    Static(body),
                    self._meta(f"Actions: {action_text}"),
                ),
                preview_field,
            )

        if kind == "spinner":
            frame = str(preview_field.get("frame", "⠋"))
            text = str(preview_field.get("text", "Loading"))
            return self._with_feedback(
                self._card(self._label(label), Static(f"{frame} {text}")),
                preview_field,
            )

        if kind in {"badge", "status", "alert", "toast", "notification"}:
            prefix_map = {
                "badge": "[badge]",
                "status": "[status]",
                "alert": "[alert]",
                "toast": "[toast]",
                "notification": "[notification]",
            }
            prefix = prefix_map.get(kind, "[info]")
            return self._with_feedback(
                self._card(self._label(label), self._meta(f"{prefix} {str(value or 'Preview')}")),
                preview_field,
            )

        if kind == "progress":
            raw_value = preview_field.get("value", 42)
            raw_size = preview_field.get("size", 24)
            try:
                percent = max(0, min(100, int(float(raw_value))))
            except (TypeError, ValueError):
                percent = 0
            try:
                size = max(0, int(raw_size))
            except (TypeError, ValueError):
                size = 24
            if size < 3:
                bar = f"{percent}%"
            else:
                fill = round((percent / 100) * size)
                bar = f"[{'#' * fill}{'-' * (size - fill)}] {percent}%"
            return self._with_feedback(
                self._card(self._label(label), Static(bar), self._meta(f"width={size}")),
                preview_field,
            )

        if kind == "log-viewer":
            logs = "\n".join(str(item) for item in preview_field.get("lines", ["INFO ready"]))
            return self._with_feedback(
                self._card(self._label(label), TextArea(logs)),
                preview_field,
            )

        if kind == "sparkline":
            numbers = [str(item) for item in preview_field.get("data", [1, 3, 2, 5])]
            return self._with_feedback(
                self._card(self._label(label), Static(" ".join(numbers))),
                preview_field,
            )

        if kind == "list":
            selection = SelectionList[str]()
            for item in preview_field.get("items", ["item-1", "item-2"]):
                text = str(item)
                selection.add_option((text, text, False))
            return self._with_feedback(
                self._card(self._label(label), selection),
                preview_field,
            )

        return self._with_feedback(
            self._card(self._label(label), Static(str(value or "Preview"))),
            preview_field,
        )
