"""Strict parser for the supported HTML-inspired markup subset."""

from __future__ import annotations

from html.parser import HTMLParser

from brave_tui_sdk.parser.markup_error import MarkupError
from brave_tui_sdk.parser.ui_node import UINode
from brave_tui_sdk.registry.component_registry import ComponentRegistry


class MarkupParser(HTMLParser):
    """Parse markup into a tree validated against a component registry."""

    COMMON_ATTRIBUTES = frozenset(
        {
            "id",
            "class",
            "hide",
            "show",
            "hidden",
            "title",
            "tooltip",
            "help",
            "suggestion",
            "warning",
            "error",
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

    def __init__(self, registry: ComponentRegistry) -> None:
        """Create a parser that validates tags against a component registry.

        Args:
            registry: Registry that defines the supported tags and their attributes.

        """
        super().__init__(convert_charrefs=True)
        self.registry = registry
        self.roots: list[UINode | str] = []
        self.stack: list[UINode] = []
        self._parsed = False

    def parse(self, markup: str) -> list[UINode | str]:
        """Parse a markup document into a list of root nodes and text.

        Args:
            markup: Markup source text to parse.

        Returns:
            Top-level ``UINode`` objects and text strings, in document order.

        Raises:
            TypeError: If ``markup`` is not a string.
            MarkupError: If the parser was already used, the markup is invalid,
                or an element is left unclosed.

        """
        if not isinstance(markup, str):
            raise TypeError("markup must be a string")
        if self._parsed:
            raise MarkupError("A MarkupParser instance can parse only one document.")
        self._parsed = True
        try:
            self.feed(markup)
            self.close()
        except MarkupError:
            raise
        except Exception as exc:
            raise MarkupError(f"Could not parse markup: {exc}") from exc
        if self.stack:
            raise MarkupError(f"Unclosed element <{self.stack[-1].tag}>.")
        return self.roots

    def _append(self, item: UINode | str) -> None:
        target = self.stack[-1].children if self.stack else self.roots
        target.append(item)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        """Validate an opening tag and add its node to the tree.

        Args:
            tag: Tag name from the markup.
            attrs: Attribute name and value pairs. A value of None becomes an empty string.

        Raises:
            MarkupError: If the tag is unsupported, or an attribute is unsupported or
                duplicated.

        """
        spec = self.registry.get(tag)
        if spec is None:
            raise MarkupError(f"Unsupported element <{tag}>.")
        allowed = self.COMMON_ATTRIBUTES | spec.allowed_attributes
        attr_map: dict[str, str] = {}
        for key, value in attrs:
            raw_key = key.lower()
            if raw_key not in allowed and not raw_key.startswith("data-"):
                raise MarkupError(f"Unsupported attribute {key!r} on <{tag}>.")
            if raw_key in attr_map:
                raise MarkupError(f"Duplicate attribute {key!r} on <{tag}>.")
            attr_map[raw_key] = "" if value is None else value
        node = UINode(tag.lower(), attr_map)
        self._append(node)
        if not spec.void:
            self.stack.append(node)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        """Handle a self-closing tag such as ``<tag />``.

        Args:
            tag: Tag name from the markup.
            attrs: Attribute name and value pairs.

        Raises:
            MarkupError: If the tag or its attributes are invalid.
            ValueError: If the tag is not registered.

        """
        self.handle_starttag(tag, attrs)
        if not self.registry.require(tag).void:
            self.handle_endtag(tag)

    def handle_endtag(self, tag: str) -> None:
        """Validate a closing tag and close the current open element.

        Args:
            tag: Tag name from the closing markup.

        Raises:
            MarkupError: If the tag is unsupported, is a void element, has no open
                element to close, or does not match the open element.

        """
        spec = self.registry.get(tag)
        if spec is None:
            raise MarkupError(f"Unsupported closing element </{tag}>.")
        if spec.void:
            raise MarkupError(f"Void element <{tag}> must not have a closing tag.")
        if not self.stack:
            raise MarkupError(f"Unexpected closing tag </{tag}>.")
        if self.stack[-1].tag != tag.lower():
            raise MarkupError(f"Mismatched closing tag </{tag}>; expected </{self.stack[-1].tag}>.")
        self.stack.pop()

    def handle_data(self, data: str) -> None:
        """Add non-empty text content to the current element or root list.

        Args:
            data: Text content from the markup.

        """
        if data:
            self._append(data)

    def unknown_decl(self, data: str) -> None:
        """Reject unsupported markup declarations such as ``<![CDATA[...]]>``.

        Args:
            data: Raw body of the declaration.

        Raises:
            MarkupError: Always, because declarations are not supported.

        """
        raise MarkupError(f"Unsupported markup declaration: {data!r}.")


__all__ = [
    "MarkupParser",
]
