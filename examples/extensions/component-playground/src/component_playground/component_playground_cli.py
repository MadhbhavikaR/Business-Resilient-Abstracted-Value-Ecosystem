"""Headless CLI commands for the component playground extension."""

from __future__ import annotations

from brave_core_sdk import CliCommand, CliResult

from component_playground.playground_models.component_page_descriptor import ComponentPageDescriptor


class ComponentPlaygroundCliCommands:
    """Build the component playground CLI commands from the same page list the TUI uses."""

    def __init__(self, pages: tuple[ComponentPageDescriptor, ...]) -> None:
        self._pages = pages

    def commands(self) -> tuple[CliCommand, ...]:
        return (
            CliCommand(
                name="component-playground:components",
                summary="List the component types the playground documents",
                handler=self._list_components,
            ),
        )

    def _list_components(self, _args: dict[str, str]) -> CliResult:
        components = [
            {
                "component_type": page.component_type,
                "usecases": [usecase.title for usecase in page.usecases],
            }
            for page in self._pages
        ]
        lines = []
        for item in components:
            lines.append(item["component_type"])
            for title in item["usecases"]:
                lines.append(f"  - {title}")
        return CliResult(text="\n".join(lines), data={"components": components})
