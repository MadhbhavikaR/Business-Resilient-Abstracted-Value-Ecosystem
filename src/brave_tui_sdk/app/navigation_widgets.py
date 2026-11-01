"""Navigation and overlay-oriented markup widgets."""

from __future__ import annotations

from textual.app import ComposeResult
from textual.containers import Vertical
from textual.message import Message
from textual.widgets import (
    Collapsible,
    ContentSwitcher,
    ListItem,
    ListView,
    OptionList,
    Static,
    Tab,
    Tabs,
    Tree,
)
from textual.widgets.option_list import Option

from brave_tui_sdk.app.markup_container import MarkupContainer
from brave_tui_sdk.app.navigation_widget_text_helper import (
    NavigationWidgetTextHelper,
    text_content,
)
from brave_tui_sdk.parser.ui_node import UINode


class NavigationWidgets:
    """Namespace for navigation widget implementations."""

    class ListMarkupWidget(Vertical):
        """HTML list wrapper (ul/ol/menu + li) with selection events."""

        class ItemSelected(Message):
            """Emitted when one list item is selected."""

            def __init__(self, list_id: str | None, item_id: str | None, value: str) -> None:
                super().__init__()
                self.list_id = list_id
                self.item_id = item_id
                self.value = value

        def __init__(self, node: UINode, app) -> None:
            super().__init__()
            self._node = node
            self._app = app
            is_ordered = node.tag == "ol"
            self._entries: list[tuple[str | None, str]] = []
            items: list[ListItem] = []
            index = 0
            for child in node.children:
                if not isinstance(child, UINode):
                    continue
                if child.tag != "li":
                    continue
                index += 1
                label = text_content(child)
                if is_ordered:
                    label = f"{index}. {label}"
                row = ListItem(Static(label))
                self._app._bind_widget_to_node(row, child)  # noqa: SLF001
                self._entries.append((child.element_id, label))
                items.append(row)
            self._list = ListView(*items, id=f"{node.element_id}-list" if node.element_id else None)

        def compose(self) -> ComposeResult:
            yield self._list

        def on_list_view_selected(self, event: ListView.Selected) -> None:
            index = int(getattr(event, "index", -1))
            if index < 0 or index >= len(self._entries):
                return
            item_id, value = self._entries[index]
            self.post_message(self.ItemSelected(self.id, item_id, value))

    class TreeMarkupWidget(Vertical):
        """Tree-view / tree-item wrapper with selection events."""

        class ItemSelected(Message):
            """Emitted when one tree item is selected."""

            def __init__(self, tree_id: str | None, item_id: str | None, label: str) -> None:
                super().__init__()
                self.tree_id = tree_id
                self.item_id = item_id
                self.label = label

        def __init__(self, node: UINode) -> None:
            super().__init__()
            self._node = node
            self._id_by_label: dict[str, str | None] = {}
            root_label = node.attrs.get("label", "Root")
            self._tree = Tree(root_label, id=f"{node.element_id}-tree" if node.element_id else None)
            self._populate(self._tree.root, node.children)

        def compose(self) -> ComposeResult:
            yield self._tree

        def _populate(self, branch, children: list[UINode | str]) -> None:  # noqa: ANN001
            for child in children:
                if not isinstance(child, UINode) or child.tag != "tree-item":
                    continue
                label = child.attrs.get("label", text_content(child) or "item")
                node = branch.add(label)
                self._id_by_label[label] = child.element_id
                self._populate(node, child.children)

        def on_tree_node_selected(self, event: Tree.NodeSelected) -> None:
            label = str(event.node.label)
            self.post_message(self.ItemSelected(self.id, self._id_by_label.get(label), label))

    class AccordionMarkupWidget(Vertical):
        """Accordion wrapper using native Collapsible widgets."""

        def __init__(self, node: UINode, app) -> None:
            super().__init__()
            self._node = node
            self._app = app

        def compose(self) -> ComposeResult:
            for child in self._node.children:
                if not isinstance(child, UINode) or child.tag != "accordion-item":
                    continue
                title = child.attrs.get("title", text_content(child) or "Section")
                collapsed = child.attrs.get("collapsed", "").strip().lower() not in {
                    "0",
                    "false",
                    "off",
                }
                body = MarkupContainer(child, self._app)
                section = Collapsible(body, title=title, collapsed=collapsed)
                section.id = child.element_id
                yield section

    class CommandPaletteWidget(Vertical):
        """Simple command-palette widget using OptionList."""

        class CommandSelected(Message):
            """Emitted when a command option is selected."""

            def __init__(self, palette_id: str | None, value: str) -> None:
                super().__init__()
                self.palette_id = palette_id
                self.value = value

        def __init__(self, node: UINode) -> None:
            super().__init__()
            self._node = node
            options: list[Option] = []
            self._values: list[str] = []
            for child in node.children:
                if not isinstance(child, UINode) or child.tag != "command-option":
                    continue
                label = child.attrs.get("label", text_content(child))
                value = child.attrs.get("value", label)
                options.append(Option(prompt=label))
                self._values.append(value)
            self._options = OptionList(
                *options,
                id=f"{node.element_id}-options" if node.element_id else None,
            )

        def compose(self) -> ComposeResult:
            yield self._options

        def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
            index = int(getattr(event.option_index, "value", event.option_index))
            if index < 0 or index >= len(self._values):
                return
            self.post_message(self.CommandSelected(self.id, self._values[index]))

    class TabsMarkupWidget(Vertical):
        """Tabs / tab wrapper with active-tab change events."""

        class TabChanged(Message):
            """Emitted when active tab changes."""

            def __init__(self, tabs_id: str | None, tab_id: str, label: str) -> None:
                super().__init__()
                self.tabs_id = tabs_id
                self.tab_id = tab_id
                self.label = label

        def __init__(self, node: UINode, app) -> None:
            super().__init__()
            self._node = node
            self._app = app
            self._tabs: list[tuple[str, str, UINode]] = []
            for index, child in enumerate(node.children):
                if not isinstance(child, UINode) or child.tag != "tab":
                    continue
                tab_id = child.element_id or f"{node.element_id or 'tabs'}-tab-{index}"
                label = child.attrs.get("label", text_content(child) or f"Tab {index + 1}")
                self._tabs.append((tab_id, label, child))
            rendered_tabs = [Tab(label, id=tab_id) for tab_id, label, _child in self._tabs]
            active = self._tabs[0][0] if self._tabs else None
            self._tabs_widget = Tabs(
                *rendered_tabs,
                active=active,
                id=f"{node.element_id}-tabs" if node.element_id else None,
            )
            self._switcher = ContentSwitcher(
                initial=active,
                id=f"{node.element_id}-content" if node.element_id else None,
            )

        def compose(self) -> ComposeResult:
            yield self._tabs_widget
            with self._switcher:
                for tab_id, _label, child in self._tabs:
                    pane = MarkupContainer(child, self._app)
                    pane.id = tab_id
                    yield pane

        def on_tabs_tab_activated(self, event: Tabs.TabActivated) -> None:
            tab = event.tab
            if tab.id is None:
                return
            self._switcher.current = tab.id
            self.post_message(self.TabChanged(self.id, tab.id, tab.label.plain))

    class DialogMarkupWidget(Vertical):
        """Simple bounded dialog container rendered inline."""

        def __init__(self, node: UINode, app) -> None:
            super().__init__()
            self._node = node
            self._app = app

        def compose(self) -> ComposeResult:
            if "title" in self._node.attrs:
                yield Static(self._node.attrs["title"], classes="dialog-title")
            yield MarkupContainer(self._node, self._app)


ListMarkupWidget = NavigationWidgets.ListMarkupWidget
TreeMarkupWidget = NavigationWidgets.TreeMarkupWidget
AccordionMarkupWidget = NavigationWidgets.AccordionMarkupWidget
CommandPaletteWidget = NavigationWidgets.CommandPaletteWidget
TabsMarkupWidget = NavigationWidgets.TabsMarkupWidget
DialogMarkupWidget = NavigationWidgets.DialogMarkupWidget

__all__ = [
    "AccordionMarkupWidget",
    "CommandPaletteWidget",
    "DialogMarkupWidget",
    "ListMarkupWidget",
    "NavigationWidgetTextHelper",
    "NavigationWidgets",
    "TabsMarkupWidget",
    "TreeMarkupWidget",
    "text_content",
]
