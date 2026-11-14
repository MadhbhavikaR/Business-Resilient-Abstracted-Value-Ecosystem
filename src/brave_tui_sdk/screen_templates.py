"""Strict BSML screen template rendering with declarative bindings."""

from __future__ import annotations

from pathlib import Path
import re

from brave_tui_sdk.bsml_template_error import BsmlTemplateError
from brave_tui_sdk.parser.bsml_xml import Element, ParseError, parse_bsml_root
from brave_tui_sdk.rendered_bsml_component import RenderedBsmlComponent

_BINDING_RE = re.compile(r"\{\{\s*([a-zA-Z0-9_.-]+)\s*\}\}")


class BsmlTemplateEngine:
    """Render BSML component/template files with strict variable bindings."""

    def __init__(self, screens_root: Path) -> None:
        """Create a template engine that reads files from a screens directory.

        Args:
            screens_root: Directory that holds the BSML component and template files.

        """
        self._screens_root = screens_root

    def render_component(
        self,
        relative_file: str,
        context: dict[str, object] | None = None,
    ) -> RenderedBsmlComponent:
        """Render a BSML component file into its tag, text, and attributes.

        Args:
            relative_file: Path of the component file, relative to the screens root.
            context: Values for ``{{ name }}`` bindings. Defaults to an empty mapping.

        Returns:
            The rendered component with its lowercase tag, resolved text, and
            interpolated attributes.

        Raises:
            BsmlTemplateError: If the file is empty or invalid, a binding is missing,
                or the component has no text content.

        """
        root = self._read_root(relative_file)
        resolved = self._render_text(root, context or {})
        attrs = {str(key): self._interpolate(str(value), context or {}) for key, value in root.attrib.items()}
        if not resolved:
            raise BsmlTemplateError(
                f"BSML component has no text content: {self._screens_root / relative_file}"
            )
        return RenderedBsmlComponent(tag=root.tag.strip().lower(), text=resolved, attrs=attrs)

    def render_template(self, relative_file: str, context: dict[str, object]) -> str:
        """Render a BSML ``<template>`` file to a markup string.

        Args:
            relative_file: Path of the template file, relative to the screens root.
            context: Values for ``{{ name }}`` bindings and ``<for>`` loops.

        Returns:
            The rendered markup, stripped of leading and trailing whitespace.

        Raises:
            BsmlTemplateError: If the file is empty or invalid, its root is not
                ``<template>``, a binding is missing, or the output is empty.

        """
        root = self._read_root(relative_file)
        if root.tag.strip().lower() != "template":
            raise BsmlTemplateError(
                f"BSML template root must be <template>: {self._screens_root / relative_file}"
            )
        rendered = self._render_text(root, context)
        if not rendered:
            raise BsmlTemplateError(
                f"BSML template has no text content: {self._screens_root / relative_file}"
            )
        return rendered

    def _read_root(self, relative_file: str) -> Element:
        screen_file = self._screens_root / relative_file
        source = screen_file.read_text(encoding="utf-8").strip()
        if not source:
            raise BsmlTemplateError(f"empty BSML file at {screen_file}")
        try:
            # Parses only developer-owned BSML files shipped with the repo.
            return parse_bsml_root(source)
        except ParseError as exc:
            raise BsmlTemplateError(f"invalid BSML at {screen_file}: {exc}") from exc

    def _render_text(self, node: Element, context: dict[str, object]) -> str:
        parts: list[str] = [self._interpolate(node.text or "", context)]
        for child in list(node):
            parts.append(self._render_child(child, context))
            parts.append(self._interpolate(child.tail or "", context))
        return "".join(parts).strip()

    def _render_child(self, child: Element, context: dict[str, object]) -> str:
        tag = child.tag.strip().lower()
        if tag == "if":
            when_expr = str(child.attrib.get("when", "")).strip()
            if not when_expr:
                raise BsmlTemplateError("BSML <if> requires non-empty 'when' attribute")
            return self._render_text(child, context) if self._truthy(when_expr, context) else ""
        if tag == "for":
            each_expr = str(child.attrib.get("each", "")).strip()
            item_name, source_name = self._parse_each(each_expr)
            iterable = self._resolve(source_name, context)
            if not isinstance(iterable, list):
                value_type = type(iterable).__name__
                raise BsmlTemplateError(
                    f'BSML <for each="{each_expr}"> must resolve to a list, got {value_type}'
                )
            rendered: list[str] = []
            for index, item in enumerate(iterable):
                scoped = dict(context)
                scoped[item_name] = item
                scoped[f"{item_name}_index"] = index
                rendered.append(self._render_text(child, scoped))
            return "".join(rendered)
        return self._render_element(child, context)

    def _render_element(self, node: Element, context: dict[str, object]) -> str:
        attrs = " ".join(
            f'{key}="{self._interpolate(str(value), context)}"' for key, value in node.attrib.items()
        )
        open_tag = f"<{node.tag}{(' ' + attrs) if attrs else ''}>"
        close_tag = f"</{node.tag}>"
        body = self._render_text(node, context)
        return f"{open_tag}{body}{close_tag}"

    def _interpolate(self, text: str, context: dict[str, object]) -> str:
        def replace(match: re.Match[str]) -> str:
            value = self._resolve(match.group(1), context)
            return str(value)

        return _BINDING_RE.sub(replace, text)

    def _resolve(self, path: str, context: dict[str, object]) -> object:
        parts = [part for part in path.strip().split(".") if part]
        if not parts:
            raise BsmlTemplateError("empty binding path")
        current: object = context
        for part in parts:
            if isinstance(current, dict) and part in current:
                current = current[part]
                continue
            raise BsmlTemplateError(f"missing binding value for '{path}'")
        return current

    def _truthy(self, path: str, context: dict[str, object]) -> bool:
        value = self._resolve(path, context)
        return bool(value)

    def _parse_each(self, each_expr: str) -> tuple[str, str]:
        parts = each_expr.split(" in ")
        if len(parts) != 2:
            raise BsmlTemplateError("BSML <for> each attribute must follow 'item in items' syntax")
        item_name = parts[0].strip()
        source_name = parts[1].strip()
        if not item_name or not source_name:
            raise BsmlTemplateError("BSML <for> each attribute must include item and source names")
        return item_name, source_name


__all__ = [
    "BsmlTemplateEngine",
    "BsmlTemplateError",
    "RenderedBsmlComponent",
]
