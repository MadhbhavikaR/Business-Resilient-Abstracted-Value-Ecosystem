"""Typed workspace layout nodes serialize to the host format and reject bad input."""

import pytest

from brave_tui_sdk import BsmlNode, ButtonNode, ContainerNode, MarkdownNode
from brave_tui_sdk.workspace_layout import to_host_layout


def test_container_serializes_children_to_host_dicts() -> None:
    node = ContainerNode(
        direction="horizontal",
        children=[MarkdownNode("left"), ButtonNode(label="Next", command="/ext:next")],
    )

    assert to_host_layout(node) == {
        "type": "container",
        "direction": "horizontal",
        "children": [
            {"type": "markdown", "value": "left"},
            {"type": "button", "label": "Next", "command": "/ext:next"},
        ],
    }


def test_bsml_node_keeps_event_handlers() -> None:
    def on_submit(event: object) -> None:
        return None

    host = to_host_layout(BsmlNode(value="<form/>", event_handlers={"onsubmit": on_submit}))

    assert host["event_handlers"] == {"onsubmit": on_submit}


def test_plain_dict_with_unknown_type_is_rejected() -> None:
    with pytest.raises(ValueError, match="'table' is not supported.*fix:"):
        to_host_layout({"type": "table", "value": "x"})


def test_plain_dict_missing_key_is_rejected() -> None:
    with pytest.raises(ValueError, match="'button' is missing command"):
        to_host_layout({"type": "button", "label": "Next"})


def test_container_rejects_unknown_direction() -> None:
    with pytest.raises(ValueError, match="direction 'diagonal' is not supported"):
        to_host_layout(ContainerNode(direction="diagonal", children=[]))


def test_non_node_value_is_rejected() -> None:
    with pytest.raises(ValueError, match="is not a workspace layout node"):
        to_host_layout("markdown")  # type: ignore[arg-type]
