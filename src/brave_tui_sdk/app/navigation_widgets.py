"""Navigation and overlay-oriented markup widgets."""

from __future__ import annotations

from typing import TYPE_CHECKING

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

if TYPE_CHECKING:
    from textual.widgets.tree import TreeNode

    from brave_tui_sdk.app.brave_app import BraveApp


class NavigationWidgets:
    """Namespace for navigation widget implementations."""

    class ListMarkupWidget(Vertical):
        """HTML list wrapper (ul/ol/menu + li) with selection events."""

        class ItemSelected(Message):
            """Emitted when one list item is selected."""

            def __init__(self, list_id: str | None, item_id: str | None, value: str) -> None:
                """Store the list, item, and value of the selected entry.

                Args:
                    list_id: The ``id`` of the list widget, or ``None``.
                    item_id: The ``id`` of the selected ``<li>``, or ``None``.
                    value: The text of the selected entry.

                """
                super().__init__()
                self.list_id = list_id
                self.item_id = item_id
                self.value = value

        def __init__(self, node: UINode, app: BraveApp) -> None:
            """Build the list items from the ``<li>`` children of a list node.

            Ordered lists (``<ol>``) prefix each label with its 1-based index.

            Args:
                node: The parsed ``ul``, ``ol``, or ``menu`` markup node.
                app: The app used to bind each item widget to its markup node.

            """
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
                self._app.bind_widget_to_node(row, child)
                self._entries.append((child.element_id, label))
                items.append(row)
            self._list = ListView(*items, id=f"{node.element_id}-list" if node.element_id else None)

        def compose(self) -> ComposeResult:
            """Yield the native ListView."""
            yield self._list

        def on_list_view_selected(self, event: ListView.Selected) -> None:
            """Post an ``ItemSelected`` message for the chosen list entry.

            Args:
                event: The selected event from the native ListView.

            """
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
                """Store the tree, item, and label of the selected node.

                Args:
                    tree_id: The ``id`` of the tree widget, or ``None``.
                    item_id: The ``id`` of the selected ``tree-item``, or ``None``.
                    label: The label of the selected node.

                """
                super().__init__()
                self.tree_id = tree_id
                self.item_id = item_id
                self.label = label

        def __init__(self, node: UINode) -> None:
            """Build the native Tree from the ``tree-item`` children of a node.

            Args:
                node: The parsed tree markup node. Its ``label`` attribute names the root.

            """
            super().__init__()
            self._node = node
            self._id_by_label: dict[str, str | None] = {}
            root_label = node.attrs.get("label", "Root")
            self._tree = Tree(root_label, id=f"{node.element_id}-tree" if node.element_id else None)
            self._populate(self._tree.root, node.children)

        def compose(self) -> ComposeResult:
            """Yield the native Tree."""
            yield self._tree

        def _populate(self, branch: TreeNode, children: list[UINode | str]) -> None:
            for child in children:
                if not isinstance(child, UINode) or child.tag != "tree-item":
                    continue
                label = child.attrs.get("label", text_content(child) or "item")
                node = branch.add(label)
                self._id_by_label[label] = child.element_id
                self._populate(node, child.children)

        def on_tree_node_selected(self, event: Tree.NodeSelected) -> None:
            """Post an ``ItemSelected`` message for the selected tree node.

            Args:
                event: The node-selected event from the native Tree.

            """
            label = str(event.node.label)
            self.post_message(self.ItemSelected(self.id, self._id_by_label.get(label), label))

    class AccordionMarkupWidget(Vertical):
        """Accordion wrapper using native Collapsible widgets."""

        class ItemExpanded(Message):
            """Emitted when an accordion item is expanded by the user."""

            def __init__(self, accordion_id: str | None, item_id: str, title: str) -> None:
                """Store the accordion and item identifiers and the section title.

                Args:
                    accordion_id: The ``id`` of the accordion node, or ``None``.
                    item_id: The ``id`` of the expanded ``accordion-item``.
                        Empty if the item has no ``id``.
                    title: The title of the expanded section.

                """
                super().__init__()
                self.accordion_id = accordion_id
                self.item_id = item_id
                self.title = title

        def __init__(self, node: UINode, app: BraveApp) -> None:
            """Store the accordion markup node and the app that renders its items.

            Args:
                node: The parsed accordion markup node.
                app: The app used to render each ``accordion-item`` body.

            """
            super().__init__()
            self._node = node
            self._app = app
            self._sections: dict[Collapsible, tuple[str, str]] = {}

        def on_collapsible_expanded(self, event: Collapsible.Expanded) -> None:
            """Post an ``ItemExpanded`` message for a section the user expanded.

            The event stops here, so it does not bubble further.

            Args:
                event: The expanded event from a native Collapsible section.

            """
            entry = self._sections.get(event.collapsible)
            if entry is None:
                return
            event.stop()
            item_id, title = entry
            self.post_message(self.ItemExpanded(self._node.element_id, item_id, title))

        def compose(self) -> ComposeResult:
            """Yield one collapsible section for each ``accordion-item`` child.

            A section starts collapsed unless its ``collapsed`` attribute is
            ``0``, ``false``, or ``off``.
            """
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
                if child.element_id:
                    section.id = child.element_id
                self._sections[section] = (child.element_id or "", title)
                yield section

    class CommandPaletteWidget(Vertical):
        """Simple command-palette widget using OptionList."""

        class CommandSelected(Message):
            """Emitted when a command option is selected."""

            def __init__(self, palette_id: str | None, value: str) -> None:
                """Store the palette identifier and the selected command value.

                Args:
                    palette_id: The ``id`` of the palette widget, or ``None``.
                    value: The ``value`` of the selected ``command-option``.

                """
                super().__init__()
                self.palette_id = palette_id
                self.value = value

        def __init__(self, node: UINode) -> None:
            """Build the native OptionList from the ``command-option`` children.

            Args:
                node: The parsed command palette markup node.

            """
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
            """Yield the native OptionList."""
            yield self._options

        def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
            """Post a ``CommandSelected`` message for the chosen option.

            Args:
                event: The option-selected event from the native OptionList.

            """
            index = int(getattr(event.option_index, "value", event.option_index))
            if index < 0 or index >= len(self._values):
                return
            self.post_message(self.CommandSelected(self.id, self._values[index]))

    class TabsMarkupWidget(Vertical):
        """Tabs / tab wrapper with active-tab change events."""

        class TabChanged(Message):
            """Emitted when active tab changes."""

            def __init__(self, tabs_id: str | None, tab_id: str, label: str) -> None:
                """Store the tabs identifier, active tab ID, and tab label.

                Args:
                    tabs_id: The ``id`` of the tabs widget, or ``None``.
                    tab_id: The ``id`` of the newly active tab.
                    label: The label of the newly active tab.

                """
                super().__init__()
                self.tabs_id = tabs_id
                self.tab_id = tab_id
                self.label = label

        def __init__(self, node: UINode, app: BraveApp) -> None:
            """Build the native Tabs and ContentSwitcher from the ``tab`` children.

            Each tab without an ``id`` gets a generated ID. The first tab is active.

            Args:
                node: The parsed tabs markup node.
                app: The app used to render each tab's pane.

            """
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
            """Yield the native Tabs and one pane for each tab in a ContentSwitcher."""
            yield self._tabs_widget
            with self._switcher:
                for tab_id, _label, child in self._tabs:
                    pane = MarkupContainer(child, self._app)
                    pane.id = tab_id
                    yield pane

        def on_tabs_tab_activated(self, event: Tabs.TabActivated) -> None:
            """Show the activated tab's pane and post a ``TabChanged`` message.

            Args:
                event: The tab-activated event from the native Tabs.

            """
            tab = event.tab
            if tab.id is None:
                return
            self._switcher.current = tab.id
            self.post_message(self.TabChanged(self.id, tab.id, tab.label.plain))

    class DialogMarkupWidget(Vertical):
        """Simple bounded dialog container rendered inline."""

        DEFAULT_CSS = """
        DialogMarkupWidget {
            width: 1fr;
            height: auto;
            padding: 0 1;
            border: round $accent;
        }
        DialogMarkupWidget > .dialog-title {
            width: 1fr;
            color: $accent;
            text-style: bold;
        }
        """

        def __init__(self, node: UINode, app: BraveApp) -> None:
            """Store the dialog markup node and the app that renders its content.

            Args:
                node: The parsed dialog markup node.
                app: The app used to render the dialog body.

            """
            super().__init__()
            self._node = node
            self._app = app

        def compose(self) -> ComposeResult:
            """Yield the optional title and the dialog body."""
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
