"""Shared helper methods used by built-in component factories."""

from __future__ import annotations

from textual.widget import Widget

from brave_tui_sdk.parser.ui_node import UINode


class BuiltinComponentHelpers:
    """Shared helper methods used by built-in component factories."""

    @staticmethod
    def bool_attr(value: str | None, *, default: bool = False) -> bool:
        """Parse a boolean attribute value.

        An empty attribute (present with no value) counts as true. The values
        ``1``, ``true``, ``yes``, and ``on`` count as true, ignoring case and
        surrounding whitespace. Any other value counts as false.

        Args:
            value: The raw attribute value, or ``None`` if the attribute is absent.
            default: The result to return when ``value`` is ``None``.

        Returns:
            The parsed boolean value.

        """
        if value is None:
            return default
        if value.strip() == "":
            return True
        return value.strip().lower() in {"1", "true", "yes", "on"}

    @classmethod
    def text_content(cls, node: UINode) -> str:
        """Return all descendant text in document order."""
        return "".join(
            child if isinstance(child, str) else cls.text_content(child) for child in node.children
        ).strip()

    @staticmethod
    def tooltip_from_attrs(attrs: dict[str, str]) -> str:
        """Build tooltip text from the feedback attributes of an element.

        Non-empty values are joined with newlines, in this order: ``title``,
        ``tooltip``, ``warning`` (prefixed ``Warning:``), ``error`` (prefixed
        ``Error:``), and ``suggestion`` or ``help`` (prefixed ``Tip:``).

        Args:
            attrs: The element attributes.

        Returns:
            The tooltip text, or an empty string if no feedback attribute is set.

        """
        parts: list[str] = []
        title = attrs.get("title", "").strip()
        if title:
            parts.append(title)
        tooltip = attrs.get("tooltip", "").strip()
        if tooltip:
            parts.append(tooltip)
        warning = attrs.get("warning", "").strip()
        if warning:
            parts.append(f"Warning: {warning}")
        error = attrs.get("error", "").strip()
        if error:
            parts.append(f"Error: {error}")
        suggestion = attrs.get("suggestion", "").strip() or attrs.get("help", "").strip()
        if suggestion:
            parts.append(f"Tip: {suggestion}")
        return "\n".join(parts).strip()

    @classmethod
    def apply_identity(cls, widget: Widget, node: UINode) -> Widget:
        """Apply the element ID and CSS classes to a native Textual widget."""
        if node.element_id:
            widget.id = node.element_id
        for class_name in node.attrs.get("class", "").split():
            widget.add_class(class_name)
        tooltip_text = cls.tooltip_from_attrs(node.attrs)
        if tooltip_text:
            widget.tooltip = tooltip_text
        if "disabled" in node.attrs:
            widget.disabled = True
        if "readonly" in node.attrs and hasattr(widget, "read_only"):
            widget.read_only = cls.bool_attr(node.attrs.get("readonly"), default=True)
        if "hidden" in node.attrs:
            widget.display = not cls.bool_attr(node.attrs.get("hidden"), default=True)
        elif "hide" in node.attrs and cls.bool_attr(node.attrs.get("hide"), default=True):
            widget.display = False
        elif "show" in node.attrs:
            widget.display = cls.bool_attr(node.attrs.get("show"), default=True)
        return widget


_bool_attr = BuiltinComponentHelpers.bool_attr
text_content = BuiltinComponentHelpers.text_content
_tooltip_from_attrs = BuiltinComponentHelpers.tooltip_from_attrs
apply_identity = BuiltinComponentHelpers.apply_identity
