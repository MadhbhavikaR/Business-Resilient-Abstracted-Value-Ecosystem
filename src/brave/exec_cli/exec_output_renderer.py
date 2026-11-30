"""Text and JSON output for ``brave exec``."""

from __future__ import annotations

import json

from brave.exec_cli.catalog_entry import CatalogEntry
from brave_core_sdk import CliResult


class ExecOutputRenderer:
    """Format command results and the command list."""

    @staticmethod
    def render_result(name: str, result: CliResult, as_json: bool) -> str:
        """Return the text body, or a JSON envelope when ``as_json`` is True."""
        if not as_json:
            return result.text
        return json.dumps(
            {
                "command": name,
                "exit_code": result.exit_code,
                "text": result.text,
                "data": result.data,
            },
            default=str,
            sort_keys=True,
        )

    @staticmethod
    def render_list(entries: list[CatalogEntry], as_json: bool) -> str:
        """Return one line per command, or a JSON array when ``as_json`` is True."""
        if as_json:
            return json.dumps(
                [
                    {
                        "name": entry.command.name,
                        "extension": entry.extension_name,
                        "summary": entry.command.summary,
                        "parameters": [
                            {
                                "name": parameter.name,
                                "required": parameter.required,
                                "positional": parameter.positional,
                                "default": parameter.default,
                                "choices": list(parameter.choices or ()),
                                "description": parameter.description,
                            }
                            for parameter in entry.command.parameters
                        ],
                    }
                    for entry in entries
                ],
                sort_keys=True,
            )
        if not entries:
            return "no commands available. fix: start an extension that declares cli_commands(config)"
        width = max(len(entry.command.name) for entry in entries)
        return "\n".join(
            f"{entry.command.name.ljust(width)}  {entry.extension_name}  {entry.command.summary}"
            for entry in entries
        )
