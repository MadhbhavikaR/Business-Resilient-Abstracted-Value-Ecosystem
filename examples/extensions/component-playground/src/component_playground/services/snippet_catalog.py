"""Curated snippets rendered as extension-authoring references."""

from __future__ import annotations

from brave_tui_sdk.screen_templates import BsmlTemplateEngine
from component_playground.playground_models.snippet_descriptor import SnippetDescriptor


class SnippetCatalog:
    """Curated snippets rendered as extension-authoring references."""

    def __init__(self, templates: BsmlTemplateEngine) -> None:
        self._templates = templates
        self._snippets: dict[str, SnippetDescriptor] = {}
        self._register_defaults()

    def keys(self) -> list[str]:
        return sorted(self._snippets)

    def descriptor(self, key: str) -> SnippetDescriptor:
        normalized = key.strip()
        if normalized not in self._snippets:
            raise KeyError(f"unknown snippet '{key}'")
        return self._snippets[normalized]

    def rendered_markdown_for(self, key: str) -> str:
        descriptor = self.descriptor(key)
        return "\n".join(
            [
                f"# {descriptor.title}",
                "",
                "## Rendered Preview",
                descriptor.rendered_preview,
            ]
        )

    def code_markdown_for(self, key: str) -> str:
        descriptor = self.descriptor(key)
        return "\n".join(
            [
                f"# {descriptor.title}",
                "",
                "",
                "## SDK Source Reference",
                "```python",
                descriptor.source_code,
                "```",
            ]
        )

    def markdown_for(self, key: str) -> str:
        return "\n\n".join([self.rendered_markdown_for(key), self.code_markdown_for(key)])

    def overview_markdown(self) -> str:
        lines: list[str] = []
        for key in self.keys():
            descriptor = self.descriptor(key)
            lines.append(f"- `{key}`: {descriptor.title}")
        return self._screen_template_text(
            relative_file="components/overview-template.bsml",
            values={"snippet_lines": "\n".join(lines)},
        )

    def _register_defaults(self) -> None:
        self._add(
            SnippetDescriptor(
                key="status-footer",
                title=self._screen_component_text("components/snippet-status-footer-title.bsml"),
                rendered_preview=self._screen_component_text("components/snippet-status-footer-preview.bsml"),
                source_code=self._screen_component_text("components/snippet-status-footer-source.bsml"),
            )
        )
        self._add(
            SnippetDescriptor(
                key="workspace-page",
                title=self._screen_component_text("components/snippet-workspace-page-title.bsml"),
                rendered_preview=self._screen_component_text(
                    "components/snippet-workspace-page-preview.bsml"
                ),
                source_code=self._screen_component_text("components/snippet-workspace-page-source.bsml"),
            )
        )
        self._add(
            SnippetDescriptor(
                key="capability-provider",
                title=self._screen_component_text("components/snippet-capability-title.bsml"),
                rendered_preview=self._screen_component_text("components/snippet-capability-preview.bsml"),
                source_code=self._screen_component_text("components/snippet-capability-source.bsml"),
            )
        )

    def _add(self, descriptor: SnippetDescriptor) -> None:
        self._snippets[descriptor.key] = descriptor

    def _screen_template_text(
        self,
        relative_file: str,
        values: dict[str, str],
    ) -> str:
        return self._templates.render_template(relative_file, values)

    def _screen_component_text(self, relative_file: str) -> str:
        return self._templates.render_component(relative_file).text
