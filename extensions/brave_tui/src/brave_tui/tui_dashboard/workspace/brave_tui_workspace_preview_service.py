"""Workspace preview renderer for extension-owned fields."""

from __future__ import annotations

from collections.abc import Callable, Iterable

from textual.containers import Vertical
from textual.widget import Widget
from textual.widgets import (
    Button,
    Checkbox,
    Collapsible,
    DataTable,
    Input,
    ProgressBar,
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

from brave_tui.tui_dashboard.brave_tui_screen_contract_service import (
    required_screen_format,
    required_screen_text,
)

PreviewField = dict[str, object]
PreviewBuilder = Callable[[PreviewField, str], Widget]


class WorkspacePreviewRenderer:
    """Build generic preview widgets from extension payload fields.

    Each preview kind maps to one builder through a registry. Adding a kind
    means adding a builder and one registration, not editing a shared chain.
    """

    def __init__(self) -> None:
        self._builders: dict[str, PreviewBuilder] = {}
        self._register(
            ("text", "password", "number", "date-picker", "time-picker", "calendar-picker"),
            self._build_input,
        )
        self._register(("textarea",), self._build_textarea)
        self._register(("checkbox", "switch"), self._build_checkbox)
        self._register(("button",), self._build_button)
        self._register(("radio",), self._build_radio)
        self._register(("dropdown", "combo"), self._build_dropdown)
        self._register(("multiselect",), self._build_multiselect)
        self._register(("table", "data-grid"), self._build_table)
        self._register(("tabs",), self._build_tabs)
        self._register(("tree-view",), self._build_tree)
        self._register(("accordion",), self._build_accordion)
        self._register(("command-palette",), self._build_command_palette)
        self._register(("dialog", "modal"), self._build_dialog)
        self._register(("spinner",), self._build_spinner)
        self._register(("badge", "status", "alert", "toast", "notification"), self._build_badge)
        self._register(("progress",), self._build_progress)
        self._register(("log-viewer",), self._build_log_viewer)
        self._register(("sparkline",), self._build_sparkline)
        self._register(("list",), self._build_list)

    def build(self, preview_field: object) -> Widget:
        if not isinstance(preview_field, dict):
            return Static(required_screen_text("workspace-preview-unavailable"))
        kind = str(preview_field.get("kind", "text")).strip().lower()
        builder = self._builders.get(kind, self._build_value)
        return self._with_feedback(builder(preview_field, kind), preview_field)

    def _register(self, kinds: Iterable[str], builder: PreviewBuilder) -> None:
        for kind in kinds:
            self._builders[kind] = builder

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

    @staticmethod
    def _label_text(field: PreviewField) -> str:
        return str(field.get("label", field.get("name", "value")))

    @staticmethod
    def _is_required(field: PreviewField) -> bool:
        return bool(field.get("required", False))

    def _field_label(self, field: PreviewField, *, required: bool = False) -> Static:
        return self._label(self._label_text(field), required=required)

    @staticmethod
    def _options(field: PreviewField) -> list[object]:
        return list(field.get("options") or [])

    @staticmethod
    def _selection_list(items: Iterable[object]) -> SelectionList[str]:
        selection = SelectionList[str]()
        for item in items:
            text = str(item)
            selection.add_option((text, text, False))
        return selection

    def _feedback_lines(self, preview_field: PreviewField) -> list[Widget]:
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

    def _with_feedback(self, card: Widget, preview_field: PreviewField) -> Widget:
        feedback_lines = self._feedback_lines(preview_field)
        if not feedback_lines:
            return card
        wrapper = Vertical(card, *feedback_lines)
        wrapper.add_class("workspace-preview-feedback-group")
        return wrapper

    def _build_input(self, field: PreviewField, kind: str) -> Widget:
        widget = Input(
            value=str(field.get("value") or ""),
            placeholder=str(field.get("placeholder", "")),
            password=(kind == "password"),
        )
        return self._card(self._field_label(field, required=self._is_required(field)), widget)

    def _build_textarea(self, field: PreviewField, kind: str) -> Widget:
        return self._card(
            self._field_label(field, required=self._is_required(field)),
            TextArea(str(field.get("value") or "")),
        )

    def _build_checkbox(self, field: PreviewField, kind: str) -> Widget:
        return self._card(Checkbox(self._label_text(field), value=bool(field.get("value"))))

    def _build_button(self, field: PreviewField, kind: str) -> Widget:
        label = self._label_text(field)
        button = Button(str(field.get("value") or label), variant="primary")
        return self._card(self._field_label(field), button)

    def _build_radio(self, field: PreviewField, kind: str) -> Widget:
        selected = str(field.get("value") or "")
        buttons = [
            RadioButton(str(option), value=(str(option) == selected)) for option in self._options(field)
        ]
        return self._card(
            self._field_label(field, required=self._is_required(field)),
            RadioSet(*buttons),
        )

    def _build_dropdown(self, field: PreviewField, kind: str) -> Widget:
        select_options = [(str(option), str(option)) for option in self._options(field)]
        widget = Select(options=select_options, value=str(field.get("value") or Select.BLANK))
        return self._card(self._field_label(field, required=self._is_required(field)), widget)

    def _build_multiselect(self, field: PreviewField, kind: str) -> Widget:
        selection = self._selection_list(self._options(field))
        return self._card(
            self._field_label(field, required=self._is_required(field)),
            selection,
        )

    def _build_table(self, field: PreviewField, kind: str) -> Widget:
        table = DataTable()
        columns = field.get("columns") or ["name", "value"]
        rows = field.get("rows") or [["alpha", "1"], ["beta", "2"]]
        for column in columns:
            table.add_column(str(column))
        for row in rows:
            if isinstance(row, list):
                table.add_row(*[str(item) for item in row])
        table.cursor_type = "cell" if kind == "data-grid" else "row"
        summary = (
            required_screen_text("workspace-preview-table-summary-editable")
            if kind == "data-grid"
            else required_screen_text("workspace-preview-table-summary-readonly")
        )
        return self._card(self._field_label(field), self._meta(summary), table)

    def _build_tabs(self, field: PreviewField, kind: str) -> Widget:
        tabs = field.get("tabs") or [["Overview", "Overview content"]]
        panes: list[TabPane] = []
        for index, item in enumerate(tabs):
            if isinstance(item, list) and len(item) >= 2:
                tab_title = str(item[0])
                tab_body = str(item[1])
            else:
                tab_title = required_screen_format(
                    "workspace-preview-tab-default-title",
                    index=index + 1,
                )
                tab_body = (
                    str(item)
                    if str(item).strip()
                    else required_screen_text("workspace-preview-tab-default-body")
                )
            panes.append(TabPane(tab_title, Static(tab_body)))
        return self._card(
            self._field_label(field),
            self._meta(
                required_screen_format(
                    "workspace-preview-tab-count-meta",
                    count=len(panes),
                )
            ),
            TabbedContent(*panes),
        )

    def _build_tree(self, field: PreviewField, kind: str) -> Widget:
        tree = Tree(
            str(
                field.get(
                    "tree_root",
                    required_screen_text("workspace-preview-tree-root-default"),
                )
            )
        )
        branch_map = field.get("tree") if isinstance(field.get("tree"), dict) else {}
        if branch_map:
            for branch_name, values in branch_map.items():
                branch = tree.root.add(str(branch_name))
                if isinstance(values, list):
                    for item in values:
                        branch.add_leaf(str(item))
                else:
                    branch.add_leaf(str(values))
        else:
            branch = tree.root.add(
                str(
                    field.get(
                        "tree_branch",
                        required_screen_text("workspace-preview-tree-branch-default"),
                    )
                )
            )
            for item in field.get(
                "tree_items",
                self._csv_setting("workspace-preview-tree-items-default"),
            ):
                branch.add_leaf(str(item))
        tree.root.expand_all()
        return self._card(self._field_label(field), tree)

    def _build_accordion(self, field: PreviewField, kind: str) -> Widget:
        primary = Collapsible(
            Static(required_screen_text("workspace-preview-accordion-primary-details")),
            title=required_screen_text("workspace-preview-accordion-primary-title"),
            collapsed=True,
        )
        secondary = Collapsible(
            Static(required_screen_text("workspace-preview-accordion-secondary-details")),
            title=required_screen_text("workspace-preview-accordion-secondary-title"),
            collapsed=True,
        )
        return self._card(self._field_label(field), primary, secondary)

    def _build_command_palette(self, field: PreviewField, kind: str) -> Widget:
        selection = self._selection_list(
            field.get(
                "options",
                self._csv_setting("workspace-preview-command-palette-options-default"),
            )
        )
        return self._card(
            self._field_label(field),
            self._meta(required_screen_text("workspace-preview-command-palette-meta")),
            selection,
        )

    def _build_dialog(self, field: PreviewField, kind: str) -> Widget:
        title = str(
            field.get(
                "title",
                required_screen_format(
                    "workspace-preview-dialog-title-default",
                    kind=kind.title(),
                ),
            )
        )
        body = str(
            field.get(
                "body",
                required_screen_text("workspace-preview-dialog-body-default"),
            )
        )
        actions = field.get("actions") or self._csv_setting("workspace-preview-dialog-actions-default")
        action_text = " | ".join(str(item) for item in actions)
        return self._card(
            self._field_label(field),
            self._meta(f"[{title}]"),
            Static(body),
            self._meta((f"{required_screen_text('workspace-preview-dialog-actions-prefix')} {action_text}")),
        )

    def _build_spinner(self, field: PreviewField, kind: str) -> Widget:
        frame = str(
            field.get(
                "frame",
                required_screen_text("workspace-preview-spinner-frame-default"),
            )
        )
        text = str(
            field.get(
                "text",
                required_screen_text("workspace-preview-spinner-text-default"),
            )
        )
        return self._card(self._field_label(field), Static(f"{frame} {text}"))

    def _build_badge(self, field: PreviewField, kind: str) -> Widget:
        prefix_map = {
            "badge": required_screen_text("workspace-preview-kind-badge-prefix"),
            "status": required_screen_text("workspace-preview-kind-status-prefix"),
            "alert": required_screen_text("workspace-preview-kind-alert-prefix"),
            "toast": required_screen_text("workspace-preview-kind-toast-prefix"),
            "notification": required_screen_text("workspace-preview-kind-notification-prefix"),
        }
        prefix = prefix_map.get(
            kind,
            required_screen_text("workspace-preview-kind-generic-prefix"),
        )
        default_value = required_screen_text("workspace-preview-value-default")
        value = field.get("value")
        return self._card(
            self._field_label(field),
            self._meta(f"{prefix} {str(value or default_value)}"),
        )

    def _build_progress(self, field: PreviewField, kind: str) -> Widget:
        raw_value = field.get(
            "value",
            required_screen_text("workspace-preview-progress-default-value"),
        )
        raw_size = field.get(
            "size",
            required_screen_text("workspace-preview-progress-default-size"),
        )
        try:
            percent = max(0, min(100, int(float(raw_value))))
        except (TypeError, ValueError):
            percent = 0
        try:
            size = max(0, int(raw_size))
        except (TypeError, ValueError):
            size = 24
        bar_widget = ProgressBar(total=100, show_eta=False)
        bar_widget.update(progress=percent)
        if size > 0:
            bar_widget.styles.width = size
        bar_widget.add_class("workspace-preview-progress")
        return self._card(
            self._field_label(field),
            bar_widget,
            self._meta(required_screen_format("workspace-preview-progress-width-meta", size=size)),
        )

    def _build_log_viewer(self, field: PreviewField, kind: str) -> Widget:
        logs = "\n".join(
            str(item)
            for item in field.get(
                "lines",
                [required_screen_text("workspace-preview-log-lines-default")],
            )
        )
        return self._card(self._field_label(field), TextArea(logs))

    def _build_sparkline(self, field: PreviewField, kind: str) -> Widget:
        numbers = [
            str(item)
            for item in field.get(
                "data",
                self._csv_setting("workspace-preview-sparkline-data-default"),
            )
        ]
        return self._card(self._field_label(field), Static(" ".join(numbers)))

    def _build_list(self, field: PreviewField, kind: str) -> Widget:
        selection = self._selection_list(
            field.get(
                "items",
                self._csv_setting("workspace-preview-list-items-default"),
            )
        )
        return self._card(self._field_label(field), selection)

    def _build_value(self, field: PreviewField, kind: str) -> Widget:
        value = field.get("value")
        return self._card(
            self._field_label(field),
            Static(str(value or required_screen_text("workspace-preview-value-default"))),
        )

    @staticmethod
    def _csv_setting(element_id: str) -> list[str]:
        return [item.strip() for item in required_screen_text(element_id).split(",") if item.strip()]
