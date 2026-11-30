"""BSML schema generation and validation helpers."""

from __future__ import annotations

from datetime import date, time

from brave_tui_sdk.parser.markup_error import MarkupError
from brave_tui_sdk.parser.markup_parser import MarkupParser
from brave_tui_sdk.parser.ui_node import UINode
from brave_tui_sdk.registry.component_registry import ComponentRegistry
from brave_tui_sdk.registry.component_spec import ComponentSpec
from brave_tui_sdk.screen_components.component_validation_catalog import (
    component_validation_errors,
)


class BsmlSchemaValidator:
    """Validate BSML documents against the supported SDK structure."""

    _SYNTHETIC_ROOT = "bsml-root"
    _BOOLEAN_ATTRIBUTES = frozenset(
        {
            "hide",
            "show",
            "hidden",
            "disabled",
            "readonly",
            "required",
            "checked",
            "selected",
            "password",
            "allow-blank",
            "reversed",
            "collapsed",
            "sortable",
            "highlight",
            "auto-scroll",
            "show-percentage",
            "show-eta",
            "secret",
        }
    )
    _BOOLEAN_LITERALS = frozenset({"", "1", "0", "true", "false", "yes", "no", "on", "off"})
    _EVENT_ATTRIBUTES = frozenset(
        {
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
        """Initialize the validator with a runtime component registry.

        Args:
            registry: Registry of runtime components that BSML tags must match.

        Raises:
            TypeError: If ``registry`` is not a ``ComponentRegistry``.

        """
        if not isinstance(registry, ComponentRegistry):
            raise TypeError("registry must be a ComponentRegistry")
        self._runtime_registry = registry
        self._screen_registry = self._create_screen_registry()

    def schema_xsd(self) -> str:
        """Return an XML Schema document for the current registry."""
        tags = sorted(self._runtime_registry.tags())
        child_choice = "".join(
            f'      <xs:element ref="{tag}" minOccurs="0" maxOccurs="unbounded"/>\n' for tag in tags
        )
        attr_group_lines = ['  <xs:attributeGroup name="commonAttrs">']
        for attr in sorted(MarkupParser.COMMON_ATTRIBUTES):
            attr_group_lines.append(f'    <xs:attribute name="{attr}" type="xs:string"/>')
        attr_group_lines.append("  </xs:attributeGroup>\n")

        types: list[str] = []
        elements: list[str] = []
        for tag in tags:
            spec = self._runtime_registry.require(tag)
            type_name = self._type_name(tag)
            types.append(self._render_complex_type(type_name, spec, child_choice))
            elements.append(f'  <xs:element name="{tag}" type="{type_name}"/>')

        return (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema" '
            'elementFormDefault="qualified">\n'
            + "\n".join(attr_group_lines)
            + "\n"
            + "\n".join(types)
            + "\n"
            + "\n".join(elements)
            + "\n"
            + '  <xs:element name="bsml">\n'
            + "    <xs:complexType>\n"
            + '      <xs:choice minOccurs="0" maxOccurs="unbounded">\n'
            + "".join(
                f'        <xs:element ref="{tag}" minOccurs="0" maxOccurs="unbounded"/>\n' for tag in tags
            )
            + "      </xs:choice>\n"
            + "    </xs:complexType>\n"
            + "  </xs:element>\n"
            + "</xs:schema>\n"
        )

    def validate_document(self, markup: str, source: str = "<markup>") -> None:
        """Validate one BSML document and raise MarkupError on violations."""
        runtime_message: str
        try:
            self.validate_runtime_document(markup, source=source)
            return
        except MarkupError as runtime_error:
            runtime_message = str(runtime_error)

        try:
            self.validate_screen_document(markup, source=source)
            return
        except MarkupError as screen_error:
            raise MarkupError(
                f"{source}: document failed runtime and screen BSML schemas. "
                f"runtime error: {runtime_message}. "
                f"screen error: {screen_error}"
            ) from screen_error

    def validate_runtime_document(self, markup: str, source: str = "<markup>") -> None:
        """Validate one BSML document against runtime component schemas only."""
        if not isinstance(markup, str):
            raise TypeError("markup must be a string")
        tree = MarkupParser(self._runtime_registry.copy()).parse(markup)
        self._validate_runtime_structure(
            tree,
            registry=self._runtime_registry,
            parent_tag=self._SYNTHETIC_ROOT,
            ancestor_tags=frozenset(),
            source=source,
        )
        self._validate_attribute_values(tree, registry=self._runtime_registry, source=source)

    def validate_screen_document(self, markup: str, source: str = "<markup>") -> None:
        """Validate one BSML document against screen template schemas only."""
        if not isinstance(markup, str):
            raise TypeError("markup must be a string")

        tree = MarkupParser(self._screen_registry.copy()).parse(markup)
        self._validate_runtime_structure(
            tree,
            registry=self._screen_registry,
            parent_tag=self._SYNTHETIC_ROOT,
            ancestor_tags=frozenset(),
            source=source,
        )
        self._validate_attribute_values(tree, registry=self._screen_registry, source=source)

    @staticmethod
    def _type_name(tag: str) -> str:
        return f"{tag.replace('-', '_')}_type"

    @staticmethod
    def _render_complex_type(type_name: str, spec: ComponentSpec, child_choice: str) -> str:
        lines = [f'  <xs:complexType name="{type_name}" mixed="true">']
        if not spec.void:
            lines.extend(
                [
                    '    <xs:choice minOccurs="0" maxOccurs="unbounded">',
                    child_choice.rstrip("\n"),
                    "    </xs:choice>",
                ]
            )
        lines.append('    <xs:attributeGroup ref="commonAttrs"/>')
        for attr in sorted(spec.allowed_attributes):
            if attr in MarkupParser.COMMON_ATTRIBUTES:
                continue
            lines.append(f'    <xs:attribute name="{attr}" type="xs:string"/>')
        lines.append("  </xs:complexType>\n")
        return "\n".join(lines)

    def _validate_runtime_structure(
        self,
        nodes: list[UINode | str],
        *,
        registry: ComponentRegistry,
        parent_tag: str,
        ancestor_tags: frozenset[str],
        source: str,
    ) -> None:
        for child in nodes:
            if not isinstance(child, UINode):
                continue
            tag = child.tag.strip().lower()
            spec = registry.require(tag)
            self._validate_parent_constraints(spec, parent_tag, ancestor_tags, source)
            self._validate_runtime_structure(
                child.children,
                registry=registry,
                parent_tag=tag,
                ancestor_tags=ancestor_tags | {tag},
                source=source,
            )

    def _validate_parent_constraints(
        self,
        spec: ComponentSpec,
        parent_tag: str,
        ancestor_tags: frozenset[str],
        source: str,
    ) -> None:
        schema = spec.schema()
        allowed_parents = schema["allowed_parents"]
        required_ancestor_tags = schema["required_ancestor_tags"]
        if allowed_parents and parent_tag not in allowed_parents:
            expected = ", ".join(sorted(allowed_parents))
            raise MarkupError(
                f"{source}: <{spec.tag}> must be a direct child of one of: {expected} "
                f"(found under <{parent_tag}>)"
            )
        if required_ancestor_tags and not (required_ancestor_tags & ancestor_tags):
            expected = ", ".join(sorted(required_ancestor_tags))
            raise MarkupError(f"{source}: <{spec.tag}> must be nested within one of: {expected}.")

    def _validate_attribute_values(
        self, nodes: list[UINode | str], *, registry: ComponentRegistry, source: str
    ) -> None:
        for child in nodes:
            if not isinstance(child, UINode):
                continue
            self._validate_node_attribute_values(child, registry=registry, source=source)
            self._validate_attribute_values(child.children, registry=registry, source=source)

    def _validate_node_attribute_values(
        self, node: UINode, *, registry: ComponentRegistry, source: str
    ) -> None:
        tag = node.tag.strip().lower()
        spec = registry.require(tag)
        schema = spec.schema()
        enum_contracts = schema["attribute_enum_contracts"]
        type_contracts = schema["attribute_type_contracts"]
        self._validate_event_attributes(node, source=source)
        for attr, raw_value in node.attrs.items():
            value = raw_value.strip()
            lower_value = value.lower()
            if attr in self._BOOLEAN_ATTRIBUTES and lower_value not in self._BOOLEAN_LITERALS:
                allowed = ", ".join(sorted(self._BOOLEAN_LITERALS))
                raise MarkupError(f"{source}: <{tag}> attribute {attr!r} must be one of: {allowed}.")
            allowed_values = enum_contracts.get(attr)
            if allowed_values is not None and lower_value not in allowed_values:
                expected = ", ".join(sorted(allowed_values))
                raise MarkupError(f"{source}: <{tag}> attribute {attr!r} must be one of: {expected}.")
            attr_type = type_contracts.get(attr)
            if attr_type is not None:
                self._validate_attribute_type(
                    raw_value,
                    attr_type=attr_type,
                    attr=attr,
                    source=source,
                )
        component_errors = component_validation_errors(tag, node.attrs)
        if component_errors:
            rendered_errors = "; ".join(component_errors)
            raise MarkupError(f"{source}: <{tag}> component schema validation failed: {rendered_errors}")

    def _validate_event_attributes(self, node: UINode, *, source: str) -> None:
        event_attrs = [attr for attr in node.attrs if attr in self._EVENT_ATTRIBUTES]
        if not event_attrs:
            return
        if not node.element_id:
            raise MarkupError(f"{source}: elements with events must declare an 'id' attribute.")
        for event_attr in event_attrs:
            event_name = node.attrs[event_attr].strip()
            if not event_name:
                raise MarkupError(f"{source}: <{node.tag}> attribute {event_attr!r} must not be empty.")
            if event_attr in {"on-row-select", "on-sort"} and node.tag != "table":
                raise MarkupError(
                    f"{source}: <{node.tag}> attribute {event_attr!r} is supported only on <table>."
                )

    def _validate_attribute_type(
        self, raw_value: str | None, *, attr_type: str, attr: str, source: str
    ) -> None:
        if attr_type == "month":
            self._validate_optional_month(raw_value, source=source)
            return
        if attr_type == "date":
            self._validate_optional_iso_date(raw_value, attr, source=source)
            return
        if attr_type == "time":
            self._validate_optional_time(raw_value, attr, source=source)
            return
        if attr_type == "float":
            self._validate_optional_float(raw_value, attr, source=source)
            return
        raise MarkupError(f"{source}: unsupported schema attribute type {attr_type!r}.")

    @staticmethod
    def _validate_optional_month(raw_value: str | None, *, source: str) -> None:
        value = (raw_value or "").strip()
        if not value:
            return
        try:
            date.fromisoformat(f"{value}-01")
        except ValueError as exc:
            raise MarkupError(f"{source}: calendar-picker month must use YYYY-MM format.") from exc

    @staticmethod
    def _validate_optional_iso_date(raw_value: str | None, attr: str, *, source: str) -> None:
        value = (raw_value or "").strip()
        if not value:
            return
        try:
            date.fromisoformat(value)
        except ValueError as exc:
            raise MarkupError(f"{source}: {attr} must use YYYY-MM-DD format.") from exc

    @staticmethod
    def _validate_optional_time(raw_value: str | None, attr: str, *, source: str) -> None:
        value = (raw_value or "").strip()
        if not value:
            return
        try:
            parsed = time.fromisoformat(value)
        except ValueError as exc:
            raise MarkupError(f"{source}: {attr} must use HH:MM or HH:MM:SS format.") from exc
        if parsed.tzinfo is not None:
            raise MarkupError(f"{source}: {attr} must use HH:MM or HH:MM:SS format.")

    @staticmethod
    def _validate_optional_float(raw_value: str | None, attr: str, *, source: str) -> None:
        value = (raw_value or "").strip()
        if not value:
            return
        try:
            float(value)
        except ValueError as exc:
            raise MarkupError(f"{source}: {attr} must be numeric.") from exc

    @staticmethod
    def _create_screen_registry() -> ComponentRegistry:
        registry = ComponentRegistry()

        def _factory(node: UINode, app: object) -> object:
            del node, app
            return object()

        screen_tags: dict[str, tuple[bool, frozenset[str]]] = {
            "tui": (False, frozenset({"id"})),
            "workspace": (False, frozenset({"id", "class"})),
            "header": (False, frozenset({"id", "class"})),
            "footer": (False, frozenset({"id", "class"})),
            "screen": (False, frozenset({"id"})),
            "template": (False, frozenset({"id"})),
            "section": (False, frozenset({"id", "class"})),
            "div": (False, frozenset({"id", "class"})),
            "h1": (False, frozenset({"id"})),
            "h2": (False, frozenset({"id"})),
            "p": (False, frozenset({"id"})),
            "text": (False, frozenset({"id"})),
            "label": (False, frozenset({"id", "for"})),
            "canvas-diagram": (False, frozenset({"id"})),
            "heading": (False, frozenset({"id", "level"})),
            "code": (False, frozenset({"id"})),
            "button": (False, frozenset({"id", "command"})),
            "input": (True, frozenset({"id", "secret", "placeholder"})),
        }
        for tag, (void, attrs) in screen_tags.items():
            attribute_enum_contracts: dict[str, frozenset[str]] = {}
            if tag == "heading":
                attribute_enum_contracts["level"] = frozenset({"1", "2", "3", "4", "5", "6"})
            registry.register(
                ComponentSpec(
                    tag=tag,
                    factory=_factory,
                    void=void,
                    allowed_attributes=attrs,
                    attribute_enum_contracts=attribute_enum_contracts,
                )
            )
        return registry
