# Textual Widgets: Agent-Ready Reference

> Generated for Textual `8.2.8` from the installed Python API, with canonical documentation links for every requested widget. Use the links when exact version-specific behavior or full examples are required.

## Agent operating instructions

1. Prefer built-in widgets before creating a custom `Widget`.
2. Build UI structure in `compose()` and return/yield widgets via `ComposeResult`.
3. Use stable `id` values for lookup and TCSS selectors; use `classes` for reusable styling.
4. Handle widget messages with `on_<widget>_<message>()` methods or `@on(...)`.
5. Read reactive state from the widget, and update it rather than rebuilding the UI when possible.
6. Put visual styling in TCSS. Keep application logic in Python.
7. For runtime-created children, use `mount`; for removal, use `remove`; for visibility-only changes, consider `display` or `ContentSwitcher`.
8. Treat `Toast` as notification output: call `App.notify(...)` instead of importing or constructing `Toast`.

## Minimal application pattern

```python
from textual.app import App, ComposeResult
from textual.widgets import Button, Footer, Header, Static


class WidgetApp(App[None]):
    CSS = """
    Screen { align: center middle; }
    #status { width: 40; padding: 1 2; border: round $accent; }
    """

    def compose(self) -> ComposeResult:
        yield Header()
        yield Static("Ready", id="status")
        yield Button("Run", id="run", variant="primary")
        yield Footer()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "run":
            self.query_one("#status", Static).update("Running")


if __name__ == "__main__":
    WidgetApp().run()
```

## Quick selection guide

| Need | Use |
|---|---|
| Trigger an action | `Button` |
| Boolean choice | `Checkbox` or `Switch` |
| Exactly one choice | `RadioSet` or `Select` |
| Multiple choices | `SelectionList` |
| Single-line text | `Input` or `MaskedInput` |
| Multiline editing | `TextArea` |
| Tabular data | `DataTable` |
| Hierarchy | `Tree` or `DirectoryTree` |
| Rendered prose | `Markdown` or `MarkdownViewer` |
| Logs | `Log` for text; `RichLog` for Rich renderables |
| Switch views | `ContentSwitcher` or `TabbedContent` |
| Progress | `ProgressBar` or `LoadingIndicator` |
| Notification | `App.notify(...)` / `Toast` |

## Widget index

- [Button](#button)
- [Checkbox](#checkbox)
- [Collapsible](#collapsible)
- [ContentSwitcher](#contentswitcher)
- [DataTable](#datatable)
- [Digits](#digits)
- [DirectoryTree](#directorytree)
- [Footer](#footer)
- [Header](#header)
- [Input](#input)
- [Label](#label)
- [Link](#link)
- [ListItem](#listitem)
- [ListView](#listview)
- [LoadingIndicator](#loadingindicator)
- [Log](#log)
- [MarkdownViewer](#markdownviewer)
- [Markdown](#markdown)
- [MaskedInput](#maskedinput)
- [OptionList](#optionlist)
- [Placeholder](#placeholder)
- [Pretty](#pretty)
- [ProgressBar](#progressbar)
- [RadioButton](#radiobutton)
- [RadioSet](#radioset)
- [RichLog](#richlog)
- [Rule](#rule)
- [Select](#select)
- [SelectionList](#selectionlist)
- [Sparkline](#sparkline)
- [Static](#static)
- [Switch](#switch)
- [TabbedContent](#tabbedcontent)
- [Tabs](#tabs)
- [TextArea](#textarea)
- [Toast](#toast)
- [Tree](#tree)

## Widget reference

### Button

- **Purpose:** Trigger an action. Handle `Button.Pressed`.
- **Documentation:** [https://textual.textualize.io/widgets/button/](https://textual.textualize.io/widgets/button/)
- **Import:** `from textual.widgets import Button`
- **Constructor:** `Button(label: 'ContentText | None' = None, variant: 'ButtonVariant' = 'default', *, name: 'str | None' = None, id: 'str | None' = None, classes: 'str | None' = None, disabled: 'bool' = False, tooltip: 'RenderableType | None' = None, action: 'str | None' = None, compact: 'bool' = False, flat: 'bool' = False)`
- **API summary:** A simple clickable button. Clicking the button will send a [Button.Pressed][textual.widgets.Button.Pressed] message, unless the `action` parameter is provided.
- **Reactive/state attributes:** `expand`, `shrink`, `auto_links`, `disabled`, `hover_style`, `highlight_link_id`, `loading`, `virtual_size`, `has_focus`, `mouse_hover`, `scroll_x`, `scroll_y`, `scroll_target_x`, `scroll_target_y`, `show_vertical_scrollbar`, `show_horizontal_scrollbar`, `label`, `variant`, `compact`, `flat`
- **Messages declared by widget:** `Button.Pressed`
- **Bindings:**
  - `Binding(key='enter', action='press', description='Press button', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
- **Typical use:** `yield Button("Save", id="save", variant="primary")`

### Checkbox

- **Purpose:** Independent boolean choice. Read or bind `value`.
- **Documentation:** [https://textual.textualize.io/widgets/checkbox/](https://textual.textualize.io/widgets/checkbox/)
- **Import:** `from textual.widgets import Checkbox`
- **Constructor:** `Checkbox(label: 'ContentText' = '', value: 'bool' = False, button_first: 'bool' = True, *, name: 'str | None' = None, id: 'str | None' = None, classes: 'str | None' = None, disabled: 'bool' = False, tooltip: 'RenderableType | None' = None, compact: 'bool' = False) -> 'None'`
- **API summary:** A check box widget that represents a boolean value.
- **Reactive/state attributes:** `expand`, `shrink`, `auto_links`, `disabled`, `hover_style`, `highlight_link_id`, `loading`, `virtual_size`, `has_focus`, `mouse_hover`, `scroll_x`, `scroll_y`, `scroll_target_x`, `scroll_target_y`, `show_vertical_scrollbar`, `show_horizontal_scrollbar`, `value`, `compact`
- **Messages declared by widget:** `Checkbox.Changed`
- **Bindings:**
  - `Binding(key='enter,space', action='toggle_button', description='Toggle', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
- **Typical use:** `yield Checkbox("Enable cache", value=True, id="cache")`

### Collapsible

- **Purpose:** Show or hide a titled content region.
- **Documentation:** [https://textual.textualize.io/widgets/collapsible/](https://textual.textualize.io/widgets/collapsible/)
- **Import:** `from textual.widgets import Collapsible`
- **Constructor:** `Collapsible(*children: 'Widget', title: 'str' = 'Toggle', collapsed: 'bool' = True, collapsed_symbol: 'str' = '▶', expanded_symbol: 'str' = '▼', name: 'str | None' = None, id: 'str | None' = None, classes: 'str | None' = None, disabled: 'bool' = False) -> 'None'`
- **API summary:** A collapsible container.
- **Reactive/state attributes:** `expand`, `shrink`, `auto_links`, `disabled`, `hover_style`, `highlight_link_id`, `loading`, `virtual_size`, `has_focus`, `mouse_hover`, `scroll_x`, `scroll_y`, `scroll_target_x`, `scroll_target_y`, `show_vertical_scrollbar`, `show_horizontal_scrollbar`, `collapsed`, `title`
- **Messages declared by widget:** `Collapsible.Toggled`, `Collapsible.Expanded`, `Collapsible.Collapsed`
- **Typical use:** `yield Collapsible(Static("Details"), title="Advanced")`

### ContentSwitcher

- **Purpose:** Keep multiple child views mounted while displaying one by ID.
- **Documentation:** [https://textual.textualize.io/widgets/content-switcher/](https://textual.textualize.io/widgets/content-switcher/)
- **Import:** `from textual.widgets import ContentSwitcher`
- **Constructor:** `ContentSwitcher(*children: 'Widget', name: 'str | None' = None, id: 'str | None' = None, classes: 'str | None' = None, disabled: 'bool' = False, initial: 'str | None' = None) -> 'None'`
- **API summary:** A widget for switching between different children. Note: All child widgets that are to be switched between need a unique ID. Children that have no ID will be hidden and ignored.
- **Reactive/state attributes:** `expand`, `shrink`, `auto_links`, `disabled`, `hover_style`, `highlight_link_id`, `loading`, `virtual_size`, `has_focus`, `mouse_hover`, `scroll_x`, `scroll_y`, `scroll_target_x`, `scroll_target_y`, `show_vertical_scrollbar`, `show_horizontal_scrollbar`, `current`
- **Typical use:** `yield ContentSwitcher(Static("Home", id="home"), Static("Settings", id="settings"), initial="home")`

### DataTable

- **Purpose:** Display and interact with tabular data; add columns and rows after mount.
- **Documentation:** [https://textual.textualize.io/widgets/data-table/](https://textual.textualize.io/widgets/data-table/)
- **Import:** `from textual.widgets import DataTable`
- **Constructor:** `DataTable(*, show_header: 'bool' = True, show_row_labels: 'bool' = True, fixed_rows: 'int' = 0, fixed_columns: 'int' = 0, zebra_stripes: 'bool' = False, header_height: 'int' = 1, show_cursor: 'bool' = True, cursor_foreground_priority: "Literal['renderable', 'css']" = 'css', cursor_background_priority: "Literal['renderable', 'css']" = 'renderable', cursor_type: 'CursorType' = 'cell', cell_padding: 'int' = 1, name: 'str | None' = None, id: 'str | None' = None, classes: 'str | None' = None, disabled: 'bool' = False) -> 'None'`
- **API summary:** A tabular widget that contains data.
- **Reactive/state attributes:** `expand`, `shrink`, `auto_links`, `disabled`, `hover_style`, `highlight_link_id`, `loading`, `virtual_size`, `has_focus`, `mouse_hover`, `scroll_x`, `scroll_y`, `scroll_target_x`, `scroll_target_y`, `show_vertical_scrollbar`, `show_horizontal_scrollbar`, `show_header`, `show_row_labels`, `fixed_rows`, `fixed_columns`, `zebra_stripes`, `header_height`, `show_cursor`, `cursor_type`, `cell_padding`, `cursor_coordinate`, `hover_coordinate`
- **Messages declared by widget:** `DataTable.CellHighlighted`, `DataTable.CellSelected`, `DataTable.RowHighlighted`, `DataTable.RowSelected`, `DataTable.ColumnHighlighted`, `DataTable.ColumnSelected`, `DataTable.HeaderSelected`, `DataTable.RowLabelSelected`
- **Bindings:**
  - `Binding(key='enter', action='select_cursor', description='Select', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='up', action='cursor_up', description='Cursor up', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='down', action='cursor_down', description='Cursor down', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='right', action='cursor_right', description='Cursor right', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='left', action='cursor_left', description='Cursor left', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='pageup', action='page_up', description='Page up', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='pagedown', action='page_down', description='Page down', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='ctrl+home', action='scroll_top', description='Top', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='ctrl+end', action='scroll_bottom', description='Bottom', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='home', action='scroll_home', description='Home', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='end', action='scroll_end', description='End', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
- **Typical use:** `yield DataTable(id="results")  # add columns/rows in on_mount`

### Digits

- **Purpose:** Render large clock-style digits.
- **Documentation:** [https://textual.textualize.io/widgets/digits/](https://textual.textualize.io/widgets/digits/)
- **Import:** `from textual.widgets import Digits`
- **Constructor:** `Digits(value: 'str' = '', *, name: 'str | None' = None, id: 'str | None' = None, classes: 'str | None' = None, disabled: 'bool' = False) -> 'None'`
- **API summary:** A widget to display numerical values using a 3x3 grid of unicode characters.
- **Reactive/state attributes:** `expand`, `shrink`, `auto_links`, `disabled`, `hover_style`, `highlight_link_id`, `loading`, `virtual_size`, `has_focus`, `mouse_hover`, `scroll_x`, `scroll_y`, `scroll_target_x`, `scroll_target_y`, `show_vertical_scrollbar`, `show_horizontal_scrollbar`
- **Typical use:** `yield Digits("12:45")`

### DirectoryTree

- **Purpose:** Browse a filesystem directory tree.
- **Documentation:** [https://textual.textualize.io/widgets/directory-tree/](https://textual.textualize.io/widgets/directory-tree/)
- **Import:** `from textual.widgets import DirectoryTree`
- **Constructor:** `DirectoryTree(path: 'str | Path', *, name: 'str | None' = None, id: 'str | None' = None, classes: 'str | None' = None, disabled: 'bool' = False) -> 'None'`
- **API summary:** A Tree widget that presents files and directories.
- **Reactive/state attributes:** `expand`, `shrink`, `auto_links`, `disabled`, `hover_style`, `highlight_link_id`, `loading`, `virtual_size`, `has_focus`, `mouse_hover`, `scroll_x`, `scroll_y`, `scroll_target_x`, `scroll_target_y`, `show_vertical_scrollbar`, `show_horizontal_scrollbar`, `show_root`, `show_guides`, `guide_depth`
- **Messages declared by widget:** `DirectoryTree.FileSelected`, `DirectoryTree.DirectorySelected`
- **Bindings:**
  - `Binding(key='shift+left', action='cursor_parent', description='Cursor to parent', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='shift+right', action='cursor_parent_next_sibling', description='Cursor to next ancestor', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='shift+up', action='cursor_previous_sibling', description='Cursor to previous sibling', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='shift+down', action='cursor_next_sibling', description='Cursor to next sibling', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='enter', action='select_cursor', description='Select', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='space', action='toggle_node', description='Toggle', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='shift+space', action='toggle_expand_all', description='Expand or collapse all', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='up', action='cursor_up', description='Cursor Up', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='down', action='cursor_down', description='Cursor Down', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
- **Typical use:** `yield DirectoryTree(".")`

### Footer

- **Purpose:** Display active key bindings from the app or focused widget.
- **Documentation:** [https://textual.textualize.io/widgets/footer/](https://textual.textualize.io/widgets/footer/)
- **Import:** `from textual.widgets import Footer`
- **Constructor:** `Footer(*children: 'Widget', name: 'str | None' = None, id: 'str | None' = None, classes: 'str | None' = None, disabled: 'bool' = False, show_command_palette: 'bool' = True, compact: 'bool' = False) -> 'None'`
- **API summary:** A scrollable container with vertical layout, and auto scrollbars on both axis.
- **Reactive/state attributes:** `expand`, `shrink`, `auto_links`, `disabled`, `hover_style`, `highlight_link_id`, `loading`, `virtual_size`, `has_focus`, `mouse_hover`, `scroll_x`, `scroll_y`, `scroll_target_x`, `scroll_target_y`, `show_vertical_scrollbar`, `show_horizontal_scrollbar`, `compact`, `_bindings_ready`, `show_command_palette`, `combine_groups`
- **Bindings:**
  - `Binding(key='up', action='scroll_up', description='Scroll Up', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='down', action='scroll_down', description='Scroll Down', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='left', action='scroll_left', description='Scroll Left', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='right', action='scroll_right', description='Scroll Right', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='home', action='scroll_home', description='Scroll Home', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='end', action='scroll_end', description='Scroll End', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='pageup', action='page_up', description='Page Up', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='pagedown', action='page_down', description='Page Down', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='ctrl+pageup', action='page_left', description='Page Left', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='ctrl+pagedown', action='page_right', description='Page Right', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
- **Typical use:** `yield Footer()`

### Header

- **Purpose:** Display app title, subtitle, clock, and optional icon.
- **Documentation:** [https://textual.textualize.io/widgets/header/](https://textual.textualize.io/widgets/header/)
- **Import:** `from textual.widgets import Header`
- **Constructor:** `Header(show_clock: 'bool' = False, *, name: 'str | None' = None, id: 'str | None' = None, classes: 'str | None' = None, icon: 'str | None' = None, time_format: 'str | None' = None)`
- **API summary:** A header widget with icon and clock.
- **Reactive/state attributes:** `expand`, `shrink`, `auto_links`, `disabled`, `hover_style`, `highlight_link_id`, `loading`, `virtual_size`, `has_focus`, `mouse_hover`, `scroll_x`, `scroll_y`, `scroll_target_x`, `scroll_target_y`, `show_vertical_scrollbar`, `show_horizontal_scrollbar`, `tall`, `icon`, `time_format`
- **Typical use:** `yield Header(show_clock=True)`

### Input

- **Purpose:** Single-line text entry with validation and suggestions.
- **Documentation:** [https://textual.textualize.io/widgets/input/](https://textual.textualize.io/widgets/input/)
- **Import:** `from textual.widgets import Input`
- **Constructor:** `Input(value: 'str | None' = None, placeholder: 'str' = '', highlighter: 'Highlighter | None' = None, password: 'bool' = False, *, restrict: 'str | None' = None, type: 'InputType' = 'text', max_length: 'int' = 0, suggester: 'Suggester | None' = None, validators: 'Validator | Iterable[Validator] | None' = None, validate_on: 'Iterable[InputValidationOn] | None' = None, valid_empty: 'bool' = False, select_on_focus: 'bool' = True, name: 'str | None' = None, id: 'str | None' = None, classes: 'str | None' = None, disabled: 'bool' = False, tooltip: 'RenderableType | None' = None, compact: 'bool' = False) -> 'None'`
- **API summary:** A text input widget.
- **Reactive/state attributes:** `expand`, `shrink`, `auto_links`, `disabled`, `hover_style`, `highlight_link_id`, `loading`, `virtual_size`, `has_focus`, `mouse_hover`, `scroll_x`, `scroll_y`, `scroll_target_x`, `scroll_target_y`, `show_vertical_scrollbar`, `show_horizontal_scrollbar`, `cursor_blink`, `value`, `selection`, `placeholder`, `_cursor_visible`, `password`, `_suggestion`, `compact`
- **Messages declared by widget:** `Input.Changed`, `Input.Submitted`, `Input.Blurred`
- **Bindings:**
  - `Binding(key='left', action='cursor_left', description='Move cursor left', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='shift+left', action='cursor_left(True)', description='Move cursor left and select', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='ctrl+left', action='cursor_left_word', description='Move cursor left a word', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='ctrl+shift+left', action='cursor_left_word(True)', description='Move cursor left a word and select', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='right', action='cursor_right', description='Move cursor right or accept the completion suggestion', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='shift+right', action='cursor_right(True)', description='Move cursor right and select', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='ctrl+right', action='cursor_right_word', description='Move cursor right a word', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='ctrl+shift+right', action='cursor_right_word(True)', description='Move cursor right a word and select', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='backspace', action='delete_left', description='Delete character left', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='ctrl+shift+a', action='select_all', description='Select all', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='home,ctrl+a', action='home', description='Go to start', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='end,ctrl+e', action='end', description='Go to end', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
- **Typical use:** `yield Input(placeholder="Search", id="query")`

### Label

- **Purpose:** Lightweight label text, often paired with an input/control.
- **Documentation:** [https://textual.textualize.io/widgets/label/](https://textual.textualize.io/widgets/label/)
- **Import:** `from textual.widgets import Label`
- **Constructor:** `Label(content: 'VisualType' = '', *, variant: 'LabelVariant | None' = None, expand: 'bool' = False, shrink: 'bool' = False, markup: 'bool' = True, name: 'str | None' = None, id: 'str | None' = None, classes: 'str | None' = None, disabled: 'bool' = False) -> 'None'`
- **API summary:** A simple label widget for displaying text-oriented renderables.
- **Reactive/state attributes:** `expand`, `shrink`, `auto_links`, `disabled`, `hover_style`, `highlight_link_id`, `loading`, `virtual_size`, `has_focus`, `mouse_hover`, `scroll_x`, `scroll_y`, `scroll_target_x`, `scroll_target_y`, `show_vertical_scrollbar`, `show_horizontal_scrollbar`
- **Typical use:** `yield Label("Name")`

### Link

- **Purpose:** Clickable URL or action-like hyperlink.
- **Documentation:** [https://textual.textualize.io/widgets/link/](https://textual.textualize.io/widgets/link/)
- **Import:** `from textual.widgets import Link`
- **Constructor:** `Link(text: 'str', *, url: 'str | None' = None, tooltip: 'str | None' = None, name: 'str | None' = None, id: 'str | None' = None, classes: 'str | None' = None, disabled: 'bool' = False) -> 'None'`
- **API summary:** A simple, clickable link that opens a URL.
- **Reactive/state attributes:** `expand`, `shrink`, `auto_links`, `disabled`, `hover_style`, `highlight_link_id`, `loading`, `virtual_size`, `has_focus`, `mouse_hover`, `scroll_x`, `scroll_y`, `scroll_target_x`, `scroll_target_y`, `show_vertical_scrollbar`, `show_horizontal_scrollbar`, `text`, `url`
- **Bindings:**
  - `Binding(key='enter', action='open_link', description='Open link', show=True, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
- **Typical use:** `yield Link("Textual docs", url="https://textual.textualize.io/")`

### ListItem

- **Purpose:** A child row used inside `ListView`.
- **Documentation:** [https://textual.textualize.io/widgets/list-item/](https://textual.textualize.io/widgets/list-item/)
- **Import:** `from textual.widgets import ListItem`
- **Constructor:** `ListItem(*children: 'Widget', name: 'str | None' = None, id: 'str | None' = None, classes: 'str | None' = None, disabled: 'bool' = False, markup: 'bool' = True) -> 'None'`
- **API summary:** A widget that is an item within a `ListView`. A `ListItem` is designed for use within a [ListView][textual.widgets._list_view.ListView], please see `ListView`'s documentation for more details on use.
- **Reactive/state attributes:** `expand`, `shrink`, `auto_links`, `disabled`, `hover_style`, `highlight_link_id`, `loading`, `virtual_size`, `has_focus`, `mouse_hover`, `scroll_x`, `scroll_y`, `scroll_target_x`, `scroll_target_y`, `show_vertical_scrollbar`, `show_horizontal_scrollbar`, `highlighted`
- **Messages declared by widget:** `ListItem._ChildClicked`
- **Typical use:** `yield ListItem(Label("First item"))  # inside ListView`

### ListView

- **Purpose:** Keyboard-selectable vertical list of `ListItem` children.
- **Documentation:** [https://textual.textualize.io/widgets/list-view/](https://textual.textualize.io/widgets/list-view/)
- **Import:** `from textual.widgets import ListView`
- **Constructor:** `ListView(*children: 'ListItem', initial_index: 'int | None' = 0, name: 'str | None' = None, id: 'str | None' = None, classes: 'str | None' = None, disabled: 'bool' = False) -> 'None'`
- **API summary:** A vertical list view widget. Displays a vertical list of `ListItem`s which can be highlighted and selected using the mouse or keyboard. Attributes: index: The index in the list that's currently highlighted.
- **Reactive/state attributes:** `expand`, `shrink`, `auto_links`, `disabled`, `hover_style`, `highlight_link_id`, `loading`, `virtual_size`, `has_focus`, `mouse_hover`, `scroll_x`, `scroll_y`, `scroll_target_x`, `scroll_target_y`, `show_vertical_scrollbar`, `show_horizontal_scrollbar`, `index`
- **Messages declared by widget:** `ListView.Highlighted`, `ListView.Selected`
- **Bindings:**
  - `Binding(key='enter', action='select_cursor', description='Select', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='up', action='cursor_up', description='Cursor up', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='down', action='cursor_down', description='Cursor down', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
- **Typical use:** `yield ListView(ListItem(Label("One")), ListItem(Label("Two")))`

### LoadingIndicator

- **Purpose:** Animated indicator for an indeterminate wait.
- **Documentation:** [https://textual.textualize.io/widgets/loading-indicator/](https://textual.textualize.io/widgets/loading-indicator/)
- **Import:** `from textual.widgets import LoadingIndicator`
- **Constructor:** `LoadingIndicator(name: 'str | None' = None, id: 'str | None' = None, classes: 'str | None' = None, disabled: 'bool' = False)`
- **API summary:** Display an animated loading indicator.
- **Reactive/state attributes:** `expand`, `shrink`, `auto_links`, `disabled`, `hover_style`, `highlight_link_id`, `loading`, `virtual_size`, `has_focus`, `mouse_hover`, `scroll_x`, `scroll_y`, `scroll_target_x`, `scroll_target_y`, `show_vertical_scrollbar`, `show_horizontal_scrollbar`
- **Typical use:** `yield LoadingIndicator()`

### Log

- **Purpose:** Fast plain-text append-only log output.
- **Documentation:** [https://textual.textualize.io/widgets/log/](https://textual.textualize.io/widgets/log/)
- **Import:** `from textual.widgets import Log`
- **Constructor:** `Log(highlight: 'bool' = False, max_lines: 'int | None' = None, auto_scroll: 'bool' = True, name: 'str | None' = None, id: 'str | None' = None, classes: 'str | None' = None, disabled: 'bool' = False) -> 'None'`
- **API summary:** A widget to log text.
- **Reactive/state attributes:** `expand`, `shrink`, `auto_links`, `disabled`, `hover_style`, `highlight_link_id`, `loading`, `virtual_size`, `has_focus`, `mouse_hover`, `scroll_x`, `scroll_y`, `scroll_target_x`, `scroll_target_y`, `show_vertical_scrollbar`, `show_horizontal_scrollbar`
- **Bindings:**
  - `Binding(key='up', action='scroll_up', description='Scroll Up', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='down', action='scroll_down', description='Scroll Down', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='left', action='scroll_left', description='Scroll Left', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='right', action='scroll_right', description='Scroll Right', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='home', action='scroll_home', description='Scroll Home', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='end', action='scroll_end', description='Scroll End', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='pageup', action='page_up', description='Page Up', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='pagedown', action='page_down', description='Page Down', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='ctrl+pageup', action='page_left', description='Page Left', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='ctrl+pagedown', action='page_right', description='Page Right', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
- **Typical use:** `yield Log(id="log")  # then query_one("#log", Log).write_line("Ready")`

### MarkdownViewer

- **Purpose:** Scrollable Markdown document viewer with navigation support.
- **Documentation:** [https://textual.textualize.io/widgets/markdown-viewer/](https://textual.textualize.io/widgets/markdown-viewer/)
- **Import:** `from textual.widgets import MarkdownViewer`
- **Constructor:** `MarkdownViewer(markdown: 'str | None' = None, *, show_table_of_contents: 'bool' = True, name: 'str | None' = None, id: 'str | None' = None, classes: 'str | None' = None, parser_factory: 'Callable[[], MarkdownIt] | None' = None, open_links: 'bool' = True)`
- **API summary:** A Markdown viewer widget.
- **Reactive/state attributes:** `expand`, `shrink`, `auto_links`, `disabled`, `hover_style`, `highlight_link_id`, `loading`, `virtual_size`, `has_focus`, `mouse_hover`, `scroll_x`, `scroll_y`, `scroll_target_x`, `scroll_target_y`, `show_vertical_scrollbar`, `show_horizontal_scrollbar`, `show_table_of_contents`, `top_block`
- **Messages declared by widget:** `MarkdownViewer.NavigatorUpdated`
- **Bindings:**
  - `Binding(key='up', action='scroll_up', description='Scroll Up', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='down', action='scroll_down', description='Scroll Down', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='left', action='scroll_left', description='Scroll Left', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='right', action='scroll_right', description='Scroll Right', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='home', action='scroll_home', description='Scroll Home', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='end', action='scroll_end', description='Scroll End', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='pageup', action='page_up', description='Page Up', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='pagedown', action='page_down', description='Page Down', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='ctrl+pageup', action='page_left', description='Page Left', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='ctrl+pagedown', action='page_right', description='Page Right', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
- **Typical use:** `yield MarkdownViewer("# Help\nUse the app.")`

### Markdown

- **Purpose:** Render Markdown content as Textual widgets.
- **Documentation:** [https://textual.textualize.io/widgets/markdown/](https://textual.textualize.io/widgets/markdown/)
- **Import:** `from textual.widgets import Markdown`
- **Constructor:** `Markdown(markdown: 'str | None' = None, *, name: 'str | None' = None, id: 'str | None' = None, classes: 'str | None' = None, parser_factory: 'Callable[[], MarkdownIt] | None' = None, open_links: 'bool' = True)`
- **API summary:** A Widget is the base class for Textual widgets. See also [static][textual.widgets._static.Static] for starting point for your own widgets.
- **Reactive/state attributes:** `expand`, `shrink`, `auto_links`, `disabled`, `hover_style`, `highlight_link_id`, `loading`, `virtual_size`, `has_focus`, `mouse_hover`, `scroll_x`, `scroll_y`, `scroll_target_x`, `scroll_target_y`, `show_vertical_scrollbar`, `show_horizontal_scrollbar`
- **Messages declared by widget:** `Markdown.TableOfContentsUpdated`, `Markdown.TableOfContentsSelected`, `Markdown.LinkClicked`
- **Typical use:** `yield Markdown("# Status\n**Ready**")`

### MaskedInput

- **Purpose:** Single-line input constrained by a mask.
- **Documentation:** [https://textual.textualize.io/widgets/masked-input/](https://textual.textualize.io/widgets/masked-input/)
- **Import:** `from textual.widgets import MaskedInput`
- **Constructor:** `MaskedInput(template: 'str', value: 'str | None' = None, placeholder: 'str' = '', *, validators: 'Validator | Iterable[Validator] | None' = None, validate_on: 'Iterable[InputValidationOn] | None' = None, valid_empty: 'bool' = False, select_on_focus: 'bool' = True, name: 'str | None' = None, id: 'str | None' = None, classes: 'str | None' = None, disabled: 'bool' = False, tooltip: 'RenderableType | None' = None, compact: 'bool' = False) -> 'None'`
- **API summary:** A masked text input widget.
- **Reactive/state attributes:** `expand`, `shrink`, `auto_links`, `disabled`, `hover_style`, `highlight_link_id`, `loading`, `virtual_size`, `has_focus`, `mouse_hover`, `scroll_x`, `scroll_y`, `scroll_target_x`, `scroll_target_y`, `show_vertical_scrollbar`, `show_horizontal_scrollbar`, `cursor_blink`, `value`, `selection`, `placeholder`, `_cursor_visible`, `password`, `_suggestion`, `compact`
- **Bindings:**
  - `Binding(key='left', action='cursor_left', description='Move cursor left', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='shift+left', action='cursor_left(True)', description='Move cursor left and select', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='ctrl+left', action='cursor_left_word', description='Move cursor left a word', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='ctrl+shift+left', action='cursor_left_word(True)', description='Move cursor left a word and select', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='right', action='cursor_right', description='Move cursor right or accept the completion suggestion', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='shift+right', action='cursor_right(True)', description='Move cursor right and select', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='ctrl+right', action='cursor_right_word', description='Move cursor right a word', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='ctrl+shift+right', action='cursor_right_word(True)', description='Move cursor right a word and select', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='backspace', action='delete_left', description='Delete character left', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='ctrl+shift+a', action='select_all', description='Select all', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='home,ctrl+a', action='home', description='Go to start', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='end,ctrl+e', action='end', description='Go to end', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
- **Typical use:** `yield MaskedInput(template="0000-00-00", placeholder="YYYY-MM-DD")`

### OptionList

- **Purpose:** Efficient option picker for rich prompt content.
- **Documentation:** [https://textual.textualize.io/widgets/option-list/](https://textual.textualize.io/widgets/option-list/)
- **Import:** `from textual.widgets import OptionList`
- **Constructor:** `OptionList(*content: 'OptionListContent', name: 'str | None' = None, id: 'str | None' = None, classes: 'str | None' = None, disabled: 'bool' = False, markup: 'bool' = True, compact: 'bool' = False)`
- **API summary:** A navigable list of options.
- **Reactive/state attributes:** `expand`, `shrink`, `auto_links`, `disabled`, `hover_style`, `highlight_link_id`, `loading`, `virtual_size`, `has_focus`, `mouse_hover`, `scroll_x`, `scroll_y`, `scroll_target_x`, `scroll_target_y`, `show_vertical_scrollbar`, `show_horizontal_scrollbar`, `highlighted`, `_mouse_hovering_over`, `compact`
- **Messages declared by widget:** `OptionList.OptionMessage`, `OptionList.OptionHighlighted`, `OptionList.OptionSelected`
- **Bindings:**
  - `Binding(key='down', action='cursor_down', description='Down', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='end', action='last', description='Last', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='enter', action='select', description='Select', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='home', action='first', description='First', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='pagedown', action='page_down', description='Page Down', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='pageup', action='page_up', description='Page Up', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='up', action='cursor_up', description='Up', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
- **Typical use:** `yield OptionList("Open", "Save", "Quit")`

### Placeholder

- **Purpose:** Development placeholder for incomplete layouts.
- **Documentation:** [https://textual.textualize.io/widgets/placeholder/](https://textual.textualize.io/widgets/placeholder/)
- **Import:** `from textual.widgets import Placeholder`
- **Constructor:** `Placeholder(label: 'str | None' = None, variant: 'PlaceholderVariant' = 'default', *, name: 'str | None' = None, id: 'str | None' = None, classes: 'str | None' = None, disabled: 'bool' = False) -> 'None'`
- **API summary:** A simple placeholder widget to use before you build your custom widgets. This placeholder has a couple of variants that show different data. Clicking the placeholder cycles through the available variants, but a placeholder can also be initialised in a specific variant. The variants available are: | Variant | Placeholder shows | |---------|------------------------------------------------| | default | Identifier label or the ID of the placeholder. | | size | Size of the placeholder. | | text | Lorem Ipsum text. |
- **Reactive/state attributes:** `expand`, `shrink`, `auto_links`, `disabled`, `hover_style`, `highlight_link_id`, `loading`, `virtual_size`, `has_focus`, `mouse_hover`, `scroll_x`, `scroll_y`, `scroll_target_x`, `scroll_target_y`, `show_vertical_scrollbar`, `show_horizontal_scrollbar`, `variant`
- **Typical use:** `yield Placeholder("Work in progress")`

### Pretty

- **Purpose:** Render Python objects with Rich pretty formatting.
- **Documentation:** [https://textual.textualize.io/widgets/pretty/](https://textual.textualize.io/widgets/pretty/)
- **Import:** `from textual.widgets import Pretty`
- **Constructor:** `Pretty(object: 'Any', *, name: 'str | None' = None, id: 'str | None' = None, classes: 'str | None' = None) -> 'None'`
- **API summary:** A pretty-printing widget. Used to pretty-print any object.
- **Reactive/state attributes:** `expand`, `shrink`, `auto_links`, `disabled`, `hover_style`, `highlight_link_id`, `loading`, `virtual_size`, `has_focus`, `mouse_hover`, `scroll_x`, `scroll_y`, `scroll_target_x`, `scroll_target_y`, `show_vertical_scrollbar`, `show_horizontal_scrollbar`
- **Typical use:** `yield Pretty({"status": "ready", "count": 3})`

### ProgressBar

- **Purpose:** Determinate progress with bar, percentage, and ETA displays.
- **Documentation:** [https://textual.textualize.io/widgets/progress-bar/](https://textual.textualize.io/widgets/progress-bar/)
- **Import:** `from textual.widgets import ProgressBar`
- **Constructor:** `ProgressBar(total: 'float | None' = None, *, show_bar: 'bool' = True, show_percentage: 'bool' = True, show_eta: 'bool' = True, name: 'str | None' = None, id: 'str | None' = None, classes: 'str | None' = None, disabled: 'bool' = False, clock: 'Clock | None' = None, gradient: 'Gradient | None' = None)`
- **API summary:** A progress bar widget.
- **Reactive/state attributes:** `expand`, `shrink`, `auto_links`, `disabled`, `hover_style`, `highlight_link_id`, `loading`, `virtual_size`, `has_focus`, `mouse_hover`, `scroll_x`, `scroll_y`, `scroll_target_x`, `scroll_target_y`, `show_vertical_scrollbar`, `show_horizontal_scrollbar`, `progress`, `total`, `percentage`, `_display_eta`, `gradient`
- **Typical use:** `yield ProgressBar(total=100, id="progress")`

### RadioButton

- **Purpose:** One radio option, normally grouped in `RadioSet`.
- **Documentation:** [https://textual.textualize.io/widgets/radio-button/](https://textual.textualize.io/widgets/radio-button/)
- **Import:** `from textual.widgets import RadioButton`
- **Constructor:** `RadioButton(label: 'ContentText' = '', value: 'bool' = False, button_first: 'bool' = True, *, name: 'str | None' = None, id: 'str | None' = None, classes: 'str | None' = None, disabled: 'bool' = False, tooltip: 'RenderableType | None' = None, compact: 'bool' = False) -> 'None'`
- **API summary:** A radio button widget that represents a boolean value. Note: A `RadioButton` is best used within a [RadioSet][textual.widgets.RadioSet].
- **Reactive/state attributes:** `expand`, `shrink`, `auto_links`, `disabled`, `hover_style`, `highlight_link_id`, `loading`, `virtual_size`, `has_focus`, `mouse_hover`, `scroll_x`, `scroll_y`, `scroll_target_x`, `scroll_target_y`, `show_vertical_scrollbar`, `show_horizontal_scrollbar`, `value`, `compact`
- **Messages declared by widget:** `RadioButton.Changed`
- **Bindings:**
  - `Binding(key='enter,space', action='toggle_button', description='Toggle', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
- **Typical use:** `yield RadioButton("Small")  # normally inside RadioSet`

### RadioSet

- **Purpose:** Mutually exclusive group of radio buttons.
- **Documentation:** [https://textual.textualize.io/widgets/radio-set/](https://textual.textualize.io/widgets/radio-set/)
- **Import:** `from textual.widgets import RadioSet`
- **Constructor:** `RadioSet(*buttons: 'str | RadioButton', name: 'str | None' = None, id: 'str | None' = None, classes: 'str | None' = None, disabled: 'bool' = False, tooltip: 'RenderableType | None' = None, compact: 'bool' = False) -> 'None'`
- **API summary:** Widget for grouping a collection of radio buttons into a set. When a collection of [`RadioButton`][textual.widgets.RadioButton]s are grouped with this widget, they will be treated as a mutually-exclusive grouping. If one button is turned on, the previously-on button will be turned off.
- **Reactive/state attributes:** `expand`, `shrink`, `auto_links`, `disabled`, `hover_style`, `highlight_link_id`, `loading`, `virtual_size`, `has_focus`, `mouse_hover`, `scroll_x`, `scroll_y`, `scroll_target_x`, `scroll_target_y`, `show_vertical_scrollbar`, `show_horizontal_scrollbar`, `compact`
- **Messages declared by widget:** `RadioSet.Changed`
- **Bindings:**
  - `Binding(key='down,right', action='next_button', description='Next option', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='enter,space', action='toggle_button', description='Toggle', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='up,left', action='previous_button', description='Previous option', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
- **Typical use:** `yield RadioSet("Small", "Medium", "Large")`

### RichLog

- **Purpose:** Scrollable append-only log for Rich renderables and markup.
- **Documentation:** [https://textual.textualize.io/widgets/rich-log/](https://textual.textualize.io/widgets/rich-log/)
- **Import:** `from textual.widgets import RichLog`
- **Constructor:** `RichLog(*, max_lines: 'int | None' = None, min_width: 'int' = 78, wrap: 'bool' = False, highlight: 'bool' = False, markup: 'bool' = False, auto_scroll: 'bool' = True, name: 'str | None' = None, id: 'str | None' = None, classes: 'str | None' = None, disabled: 'bool' = False) -> 'None'`
- **API summary:** A widget for logging Rich renderables and text.
- **Reactive/state attributes:** `expand`, `shrink`, `auto_links`, `disabled`, `hover_style`, `highlight_link_id`, `loading`, `virtual_size`, `has_focus`, `mouse_hover`, `scroll_x`, `scroll_y`, `scroll_target_x`, `scroll_target_y`, `show_vertical_scrollbar`, `show_horizontal_scrollbar`
- **Bindings:**
  - `Binding(key='up', action='scroll_up', description='Scroll Up', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='down', action='scroll_down', description='Scroll Down', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='left', action='scroll_left', description='Scroll Left', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='right', action='scroll_right', description='Scroll Right', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='home', action='scroll_home', description='Scroll Home', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='end', action='scroll_end', description='Scroll End', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='pageup', action='page_up', description='Page Up', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='pagedown', action='page_down', description='Page Down', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='ctrl+pageup', action='page_left', description='Page Left', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='ctrl+pagedown', action='page_right', description='Page Right', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
- **Typical use:** `yield RichLog(markup=True, id="events")`

### Rule

- **Purpose:** Horizontal or vertical separator.
- **Documentation:** [https://textual.textualize.io/widgets/rule/](https://textual.textualize.io/widgets/rule/)
- **Import:** `from textual.widgets import Rule`
- **Constructor:** `Rule(orientation: 'RuleOrientation' = 'horizontal', line_style: 'LineStyle' = 'solid', *, name: 'str | None' = None, id: 'str | None' = None, classes: 'str | None' = None, disabled: 'bool' = False) -> 'None'`
- **API summary:** A rule widget to separate content, similar to a `<hr>` HTML tag.
- **Reactive/state attributes:** `expand`, `shrink`, `auto_links`, `disabled`, `hover_style`, `highlight_link_id`, `loading`, `virtual_size`, `has_focus`, `mouse_hover`, `scroll_x`, `scroll_y`, `scroll_target_x`, `scroll_target_y`, `show_vertical_scrollbar`, `show_horizontal_scrollbar`, `orientation`, `line_style`
- **Typical use:** `yield Rule()`

### Select

- **Purpose:** Compact drop-down choice control.
- **Documentation:** [https://textual.textualize.io/widgets/select/](https://textual.textualize.io/widgets/select/)
- **Import:** `from textual.widgets import Select`
- **Constructor:** `Select(options: 'Iterable[tuple[RenderableType, SelectType]]', *, prompt: 'str' = 'Select', allow_blank: 'bool' = True, value: 'SelectType | NoSelection' = Select.NULL, type_to_search: 'bool' = True, name: 'str | None' = None, id: 'str | None' = None, classes: 'str | None' = None, disabled: 'bool' = False, tooltip: 'RenderableType | None' = None, compact: 'bool' = False)`
- **API summary:** Widget to select from a list of possible options. A Select displays the current selection. When activated with ++enter++ the widget displays an overlay with a list of all possible options.
- **Reactive/state attributes:** `expand`, `shrink`, `auto_links`, `disabled`, `hover_style`, `highlight_link_id`, `loading`, `virtual_size`, `has_focus`, `mouse_hover`, `scroll_x`, `scroll_y`, `scroll_target_x`, `scroll_target_y`, `show_vertical_scrollbar`, `show_horizontal_scrollbar`, `compact`
- **Messages declared by widget:** `Select.Changed`
- **Bindings:**
  - `Binding(key='enter,down,space,up', action='show_overlay', description='Show menu', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
- **Typical use:** `yield Select([("Development", "dev"), ("Production", "prod")], prompt="Environment")`

### SelectionList

- **Purpose:** List supporting one or more independently selected options.
- **Documentation:** [https://textual.textualize.io/widgets/selection-list/](https://textual.textualize.io/widgets/selection-list/)
- **Import:** `from textual.widgets import SelectionList`
- **Constructor:** `SelectionList(*selections: 'Selection[SelectionType] | tuple[ContentText, SelectionType] | tuple[ContentText, SelectionType, bool]', name: 'str | None' = None, id: 'str | None' = None, classes: 'str | None' = None, disabled: 'bool' = False, compact: 'bool' = False)`
- **API summary:** A vertical selection list that allows making multiple selections.
- **Reactive/state attributes:** `expand`, `shrink`, `auto_links`, `disabled`, `hover_style`, `highlight_link_id`, `loading`, `virtual_size`, `has_focus`, `mouse_hover`, `scroll_x`, `scroll_y`, `scroll_target_x`, `scroll_target_y`, `show_vertical_scrollbar`, `show_horizontal_scrollbar`, `highlighted`, `_mouse_hovering_over`, `compact`
- **Messages declared by widget:** `SelectionList.SelectionMessage`, `SelectionList.SelectionHighlighted`, `SelectionList.SelectionToggled`, `SelectionList.SelectedChanged`
- **Bindings:**
  - `Binding(key='space', action='select', description='Toggle option', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
- **Typical use:** `yield SelectionList(("Read", "read", True), ("Write", "write", False))`

### Sparkline

- **Purpose:** Compact chart for a sequence of numeric values.
- **Documentation:** [https://textual.textualize.io/widgets/sparkline/](https://textual.textualize.io/widgets/sparkline/)
- **Import:** `from textual.widgets import Sparkline`
- **Constructor:** `Sparkline(data: 'Sequence[float] | None' = None, *, min_color: 'Color | str | None' = None, max_color: 'Color | str | None' = None, summary_function: 'Callable[[Sequence[float]], float] | None' = None, name: 'str | None' = None, id: 'str | None' = None, classes: 'str | None' = None, disabled: 'bool' = False) -> 'None'`
- **API summary:** A sparkline widget to display numerical data.
- **Reactive/state attributes:** `expand`, `shrink`, `auto_links`, `disabled`, `hover_style`, `highlight_link_id`, `loading`, `virtual_size`, `has_focus`, `mouse_hover`, `scroll_x`, `scroll_y`, `scroll_target_x`, `scroll_target_y`, `show_vertical_scrollbar`, `show_horizontal_scrollbar`, `data`, `summary_function`
- **Typical use:** `yield Sparkline([3, 5, 2, 8, 7, 9])`

### Static

- **Purpose:** General-purpose cached display widget; call `update` to change content.
- **Documentation:** [https://textual.textualize.io/widgets/static/](https://textual.textualize.io/widgets/static/)
- **Import:** `from textual.widgets import Static`
- **Constructor:** `Static(content: 'VisualType' = '', *, expand: 'bool' = False, shrink: 'bool' = False, markup: 'bool' = True, name: 'str | None' = None, id: 'str | None' = None, classes: 'str | None' = None, disabled: 'bool' = False) -> 'None'`
- **API summary:** A widget to display simple static content, or use as a base class for more complex widgets.
- **Reactive/state attributes:** `expand`, `shrink`, `auto_links`, `disabled`, `hover_style`, `highlight_link_id`, `loading`, `virtual_size`, `has_focus`, `mouse_hover`, `scroll_x`, `scroll_y`, `scroll_target_x`, `scroll_target_y`, `show_vertical_scrollbar`, `show_horizontal_scrollbar`
- **Typical use:** `yield Static("Ready", id="status")`

### Switch

- **Purpose:** Compact boolean toggle.
- **Documentation:** [https://textual.textualize.io/widgets/switch/](https://textual.textualize.io/widgets/switch/)
- **Import:** `from textual.widgets import Switch`
- **Constructor:** `Switch(value: 'bool' = False, *, animate: 'bool' = True, name: 'str | None' = None, id: 'str | None' = None, classes: 'str | None' = None, disabled: 'bool' = False, tooltip: 'RenderableType | None' = None)`
- **API summary:** A switch widget that represents a boolean value. Can be toggled by clicking on it or through its [bindings][textual.widgets.Switch.BINDINGS]. The switch widget also contains [component classes][textual.widgets.Switch.COMPONENT_CLASSES] that enable more customization.
- **Reactive/state attributes:** `expand`, `shrink`, `auto_links`, `disabled`, `hover_style`, `highlight_link_id`, `loading`, `virtual_size`, `has_focus`, `mouse_hover`, `scroll_x`, `scroll_y`, `scroll_target_x`, `scroll_target_y`, `show_vertical_scrollbar`, `show_horizontal_scrollbar`, `value`, `_slider_position`
- **Messages declared by widget:** `Switch.Changed`
- **Bindings:**
  - `Binding(key='enter,space', action='toggle_switch', description='Toggle', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
- **Typical use:** `yield Switch(value=True, id="enabled")`

### TabbedContent

- **Purpose:** Content panes with an integrated tab strip.
- **Documentation:** [https://textual.textualize.io/widgets/tabbed-content/](https://textual.textualize.io/widgets/tabbed-content/)
- **Import:** `from textual.widgets import TabbedContent`
- **Constructor:** `TabbedContent(*titles: 'ContentType', initial: 'str' = '', name: 'str | None' = None, id: 'str | None' = None, classes: 'str | None' = None, disabled: 'bool' = False)`
- **API summary:** A container with associated tabs to toggle content visibility.
- **Reactive/state attributes:** `expand`, `shrink`, `auto_links`, `disabled`, `hover_style`, `highlight_link_id`, `loading`, `virtual_size`, `has_focus`, `mouse_hover`, `scroll_x`, `scroll_y`, `scroll_target_x`, `scroll_target_y`, `show_vertical_scrollbar`, `show_horizontal_scrollbar`, `active`
- **Messages declared by widget:** `TabbedContent.TabActivated`, `TabbedContent.Cleared`
- **Typical use:** `yield TabbedContent("Overview", "Details")  # use TabPane for explicit pane content`

### Tabs

- **Purpose:** Tab strip only; coordinate content yourself.
- **Documentation:** [https://textual.textualize.io/widgets/tabs/](https://textual.textualize.io/widgets/tabs/)
- **Import:** `from textual.widgets import Tabs`
- **Constructor:** `Tabs(*tabs: 'Tab | ContentText', active: 'str | None' = None, name: 'str | None' = None, id: 'str | None' = None, classes: 'str | None' = None, disabled: 'bool' = False)`
- **API summary:** A row of tabs.
- **Reactive/state attributes:** `expand`, `shrink`, `auto_links`, `disabled`, `hover_style`, `highlight_link_id`, `loading`, `virtual_size`, `has_focus`, `mouse_hover`, `scroll_x`, `scroll_y`, `scroll_target_x`, `scroll_target_y`, `show_vertical_scrollbar`, `show_horizontal_scrollbar`, `active`
- **Messages declared by widget:** `Tabs.TabMessage`, `Tabs.TabActivated`, `Tabs.TabDisabled`, `Tabs.TabEnabled`, `Tabs.TabHidden`, `Tabs.TabShown`, `Tabs.Cleared`
- **Bindings:**
  - `Binding(key='left', action='previous_tab', description='Previous tab', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='right', action='next_tab', description='Next tab', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
- **Typical use:** `yield Tabs("Home", "Settings")`

### TextArea

- **Purpose:** Multiline text editor with language/highlighting features.
- **Documentation:** [https://textual.textualize.io/widgets/text-area/](https://textual.textualize.io/widgets/text-area/)
- **Import:** `from textual.widgets import TextArea`
- **Constructor:** `TextArea(text: 'str' = '', *, language: 'str | None' = None, theme: 'str' = 'css', soft_wrap: 'bool' = True, tab_behavior: "Literal['focus', 'indent']" = 'focus', read_only: 'bool' = False, show_cursor: 'bool' = True, show_line_numbers: 'bool' = False, line_number_start: 'int' = 1, max_checkpoints: 'int' = 50, name: 'str | None' = None, id: 'str | None' = None, classes: 'str | None' = None, disabled: 'bool' = False, tooltip: 'RenderableType | None' = None, compact: 'bool' = False, highlight_cursor_line: 'bool' = True, placeholder: 'str | Content' = '') -> 'None'`
- **API summary:** A base class for a Widget that handles its own scrolling (i.e. doesn't rely on the compositor to render children). !!! note This is the typically wrong class for making something scrollable. If you want to make something scroll, set its `overflow` style to auto or scroll. Or use one of the pre-defined scrolling containers such as [VerticalScroll][textual.containers.VerticalScroll].
- **Reactive/state attributes:** `expand`, `shrink`, `auto_links`, `disabled`, `hover_style`, `highlight_link_id`, `loading`, `virtual_size`, `has_focus`, `mouse_hover`, `scroll_x`, `scroll_y`, `scroll_target_x`, `scroll_target_y`, `show_vertical_scrollbar`, `show_horizontal_scrollbar`, `language`, `theme`, `selection`, `show_line_numbers`, `line_number_start`, `indent_width`, `match_cursor_bracket`, `cursor_blink`, `soft_wrap`, `read_only`, `show_cursor`, `compact`, `highlight_cursor_line`, `_cursor_visible`, `suggestion`, `hide_suggestion_on_blur`, `placeholder`
- **Messages declared by widget:** `TextArea.Changed`, `TextArea.SelectionChanged`
- **Bindings:**
  - `Binding(key='up', action='cursor_up', description='Cursor up', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='down', action='cursor_down', description='Cursor down', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='left', action='cursor_left', description='Cursor left', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='right', action='cursor_right', description='Cursor right', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='ctrl+left', action='cursor_word_left', description='Cursor word left', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='ctrl+right', action='cursor_word_right', description='Cursor word right', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='home,ctrl+a', action='cursor_line_start', description='Cursor line start', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='end,ctrl+e', action='cursor_line_end', description='Cursor line end', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='pageup', action='cursor_page_up', description='Cursor page up', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='pagedown', action='cursor_page_down', description='Cursor page down', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='ctrl+shift+left', action='cursor_word_left(True)', description='Cursor left word select', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='ctrl+shift+right', action='cursor_word_right(True)', description='Cursor right word select', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
- **Typical use:** `yield TextArea.code_editor("print(\"hello\")", language="python")`

### Toast

- **Purpose:** Transient notification produced through `App.notify`; not normally instantiated directly.
- **Documentation:** [https://textual.textualize.io/widgets/toast/](https://textual.textualize.io/widgets/toast/)
- **Import/use:** Call `self.notify(...)`; `Toast` is an internal presentation widget in this installed version.
- **Typical use:** `self.notify("Saved", title="Success")`

### Tree

- **Purpose:** Hierarchical expandable data browser.
- **Documentation:** [https://textual.textualize.io/widgets/tree/](https://textual.textualize.io/widgets/tree/)
- **Import:** `from textual.widgets import Tree`
- **Constructor:** `Tree(label: 'TextType', data: 'TreeDataType | None' = None, *, name: 'str | None' = None, id: 'str | None' = None, classes: 'str | None' = None, disabled: 'bool' = False) -> 'None'`
- **API summary:** A widget for displaying and navigating data in a tree.
- **Reactive/state attributes:** `expand`, `shrink`, `auto_links`, `disabled`, `hover_style`, `highlight_link_id`, `loading`, `virtual_size`, `has_focus`, `mouse_hover`, `scroll_x`, `scroll_y`, `scroll_target_x`, `scroll_target_y`, `show_vertical_scrollbar`, `show_horizontal_scrollbar`, `show_root`, `show_guides`, `guide_depth`
- **Messages declared by widget:** `Tree.NodeCollapsed`, `Tree.NodeExpanded`, `Tree.NodeHighlighted`, `Tree.NodeSelected`
- **Bindings:**
  - `Binding(key='shift+left', action='cursor_parent', description='Cursor to parent', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='shift+right', action='cursor_parent_next_sibling', description='Cursor to next ancestor', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='shift+up', action='cursor_previous_sibling', description='Cursor to previous sibling', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='shift+down', action='cursor_next_sibling', description='Cursor to next sibling', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='enter', action='select_cursor', description='Select', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='space', action='toggle_node', description='Toggle', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='shift+space', action='toggle_expand_all', description='Expand or collapse all', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='up', action='cursor_up', description='Cursor Up', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
  - `Binding(key='down', action='cursor_down', description='Cursor Down', show=False, key_display=None, priority=False, tooltip='', id=None, system=False, group=None)`
- **Typical use:** `tree = Tree("Root"); tree.root.add("Child"); yield tree`

## Common event-handling patterns

```python
from textual import on
from textual.widgets import Button, Checkbox, Input, Select


@on(Button.Pressed, "#save")
def save(self) -> None:
    self.notify("Saved")


def on_checkbox_changed(self, event: Checkbox.Changed) -> None:
    enabled = event.value


def on_input_changed(self, event: Input.Changed) -> None:
    current_text = event.value


def on_select_changed(self, event: Select.Changed) -> None:
    selected_value = event.value
```

## DataTable setup pattern

```python
from textual.widgets import DataTable


def on_mount(self) -> None:
    table = self.query_one(DataTable)
    table.add_columns("Name", "Status", "Count")
    table.add_rows(
        [
            ("Alpha", "Ready", 3),
            ("Beta", "Running", 7),
        ]
    )
    table.cursor_type = "row"
    table.zebra_stripes = True
```

## Content switching pattern

```python
from textual.widgets import ContentSwitcher, Static


def compose(self) -> ComposeResult:
    yield ContentSwitcher(
        Static("Dashboard", id="dashboard"),
        Static("Settings", id="settings"),
        initial="dashboard",
        id="main_views",
    )


def show_settings(self) -> None:
    self.query_one("#main_views", ContentSwitcher).current = "settings"
```

## TCSS targeting pattern

```css
Screen {
    layout: vertical;
    padding: 1 2;
}

#save {
    width: 18;
}

.field {
    margin-bottom: 1;
}

Input:focus {
    border: heavy $accent;
}
```

## Validation checklist for generated Textual code

- Every yielded child has the correct parent/container.
- IDs are unique within a screen.
- Message handlers use the widget message type and current attribute names.
- `query_one` includes an expected type where practical.
- Dynamic table/list/tree population occurs after mount or in response to an event.
- Long-running work uses a worker so the UI remains responsive.
- TCSS selectors match the class names, IDs, and pseudo-classes actually used.
- Notification code calls `App.notify`, not `Toast(...)`.
- If installed Textual differs from `8.2.8`, verify constructor signatures against the linked documentation.

## Source note

Canonical widget documentation follows the URL pattern requested by the user. API signatures and class metadata in this file were generated by introspecting Textual 8.2.8. Documentation pages may track a newer release, so agents should check the project version before relying on a version-sensitive signature.
