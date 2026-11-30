"""Typed layout nodes for ``show_workspace_layout_page``.

Each node class serializes to the host node format. The host reads a dict with a
``type`` key and per-type keys. ``to_host_layout`` checks plain dicts too, so an
unknown type or a missing key fails in the extension, not as a blank panel.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field

DIRECTIONS = ("vertical", "horizontal")


@dataclass(frozen=True)
class MarkdownNode:
    """Render Markdown text."""

    value: str

    def to_host(self) -> dict[str, object]:
        """Return the host dict for this node."""
        return {"type": "markdown", "value": self.value}


@dataclass(frozen=True)
class TextNode:
    """Render plain text."""

    value: str

    def to_host(self) -> dict[str, object]:
        """Return the host dict for this node."""
        return {"type": "text", "value": self.value}


@dataclass(frozen=True)
class CodeNode:
    """Render a code block."""

    value: str
    language: str = ""

    def to_host(self) -> dict[str, object]:
        """Return the host dict for this node."""
        return {"type": "code", "value": self.value, "language": self.language}


@dataclass(frozen=True)
class PreviewNode:
    """Render the value of a named field."""

    field: str

    def to_host(self) -> dict[str, object]:
        """Return the host dict for this node."""
        return {"type": "preview", "field": self.field}


@dataclass(frozen=True)
class BsmlNode:
    """Render BSML markup. ``event_handlers`` maps an event name to a callable."""

    value: str
    event_handlers: Mapping[str, Callable[..., object]] = field(default_factory=dict)

    def to_host(self) -> dict[str, object]:
        """Return the host dict for this node."""
        return {
            "type": "bsml",
            "value": self.value,
            "event_handlers": dict(self.event_handlers),
        }


@dataclass(frozen=True)
class ButtonNode:
    """Render a button. The host runs ``command`` as a command-center command."""

    label: str
    command: str
    variant: str = ""

    def to_host(self) -> dict[str, object]:
        """Return the host dict for this node."""
        node: dict[str, object] = {"type": "button", "label": self.label, "command": self.command}
        if self.variant:
            node["variant"] = self.variant
        return node


@dataclass(frozen=True)
class ContainerNode:
    """Lay out child nodes in a row or a column."""

    children: Sequence[WorkspaceLayoutNode]
    direction: str = "vertical"

    def to_host(self) -> dict[str, object]:
        """Return the host dict for this node."""
        return {
            "type": "container",
            "direction": _checked_direction(self.direction),
            "children": [to_host_layout(child) for child in self.children],
        }


@dataclass(frozen=True)
class ScrollNode:
    """Scroll a single child node."""

    child: WorkspaceLayoutNode

    def to_host(self) -> dict[str, object]:
        """Return the host dict for this node."""
        return {"type": "scroll", "child": to_host_layout(self.child)}


@dataclass(frozen=True)
class CollapsibleNode:
    """Show a titled section that the user can fold."""

    title: str
    child: WorkspaceLayoutNode
    collapsed: bool = False

    def to_host(self) -> dict[str, object]:
        """Return the host dict for this node."""
        return {
            "type": "collapsible",
            "title": self.title,
            "collapsed": self.collapsed,
            "child": to_host_layout(self.child),
        }


WorkspaceLayoutNode = (
    MarkdownNode
    | TextNode
    | CodeNode
    | PreviewNode
    | BsmlNode
    | ButtonNode
    | ContainerNode
    | ScrollNode
    | CollapsibleNode
)

_REQUIRED_KEYS: dict[str, tuple[str, ...]] = {
    "markdown": ("value",),
    "text": ("value",),
    "code": ("value", "language"),
    "preview": ("field",),
    "bsml": ("value",),
    "button": ("label", "command"),
    "container": ("children",),
    "scroll": ("child",),
    "collapsible": ("title", "child"),
}


def to_host_layout(layout: WorkspaceLayoutNode | Mapping[str, object]) -> dict[str, object]:
    """Return the host dict for a typed node. Check a plain dict first.

    Raise ``ValueError`` with a ``fix:`` line for an unknown type, a missing key,
    or a bad container direction.
    """
    if isinstance(layout, Mapping):
        return _checked_mapping(layout)
    if not hasattr(layout, "to_host"):
        raise ValueError(
            f"brave-tui-sdk: layout node {type(layout).__name__} is not a workspace layout node. "
            "fix: use a MarkdownNode, ContainerNode, or another workspace layout node."
        )
    return layout.to_host()


def _checked_mapping(layout: Mapping[str, object]) -> dict[str, object]:
    node_type = str(layout.get("type", "markdown")).lower()
    required = _REQUIRED_KEYS.get(node_type)
    if required is None:
        raise ValueError(
            f"brave-tui-sdk: layout node type {node_type!r} is not supported. "
            f"fix: use one of {', '.join(sorted(_REQUIRED_KEYS))}."
        )
    missing = [key for key in required if key not in layout]
    if missing:
        raise ValueError(
            f"brave-tui-sdk: layout node {node_type!r} is missing {', '.join(missing)}. "
            f"fix: add the key to the {node_type} node."
        )
    if node_type in ("container",):
        _checked_direction(str(layout.get("direction", "vertical")))
        children = layout["children"]
        if not isinstance(children, (list, tuple)):
            raise ValueError(
                "brave-tui-sdk: container children must be a list. fix: pass a list of nodes."
            )
        return {
            **layout,
            "type": node_type,
            "children": [to_host_layout(child) for child in children],  # type: ignore[arg-type]
        }
    if node_type in ("scroll", "collapsible"):
        return {**layout, "type": node_type, "child": to_host_layout(layout["child"])}  # type: ignore[arg-type]
    return {**layout, "type": node_type}


def _checked_direction(direction: str) -> str:
    if direction not in DIRECTIONS:
        raise ValueError(
            f"brave-tui-sdk: container direction {direction!r} is not supported. "
            f"fix: use one of {', '.join(DIRECTIONS)}."
        )
    return direction
