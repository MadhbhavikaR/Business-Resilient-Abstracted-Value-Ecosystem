"""Safe YAML loading that rejects duplicate keys instead of keeping the last value."""

from __future__ import annotations

from typing import Any

import yaml

from brave_core_sdk.extension_cli.duplicate_yaml_key_error import DuplicateYamlKeyError


class StrictYamlLoader(yaml.SafeLoader):
    """``SafeLoader`` that raises ``DuplicateYamlKeyError`` on a repeated mapping key."""

    def construct_mapping(self, node: yaml.MappingNode, deep: bool = False) -> dict[Any, Any]:
        """Reject a repeated scalar key, then build the mapping as ``SafeLoader`` does."""
        # Check before the parent call. The parent flattens merge keys (<<) into the node.
        first_lines: dict[str, int] = {}
        for key_node, _ in node.value:
            if key_node.tag == "tag:yaml.org,2002:merge" or not isinstance(key_node, yaml.ScalarNode):
                continue
            key = key_node.value
            line = key_node.start_mark.line + 1
            if key in first_lines:
                raise DuplicateYamlKeyError(key, line, first_lines[key])
            first_lines[key] = line
        return super().construct_mapping(node, deep=deep)


def load_strict_yaml(text: str) -> Any:
    """Parse YAML text with ``StrictYamlLoader``.

    Raises:
        DuplicateYamlKeyError: If any mapping repeats a key.
        yaml.YAMLError: If the text is not valid YAML.

    """
    return yaml.load(text, Loader=StrictYamlLoader)
