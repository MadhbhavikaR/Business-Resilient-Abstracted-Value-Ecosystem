"""The generated extension, as a value that the templates read."""

from __future__ import annotations

from dataclasses import dataclass

from brave_site_extender.brave_site_extender_operation import SiteOperation


@dataclass(frozen=True)
class GeneratedExtension:
    """Hold everything the generated files need.

    Attributes:
        name: Extension name, for example ``orders-api``.
        package: Python package name, for example ``orders_api``.
        class_prefix: PascalCase prefix of the generated classes, for example ``OrdersApi``.
        base_url: Base URL of the captured API.
        start_path: First page of the captured flow.
        pages: Pairs of page path and page title.
        transitions: Triples of source page, target page, and trigger.
        operations: Planned API operations, in capture order.
    """

    name: str
    package: str
    class_prefix: str
    base_url: str
    start_path: str
    pages: tuple[tuple[str, str], ...]
    transitions: tuple[tuple[str, str, str], ...]
    operations: tuple[SiteOperation, ...]

    def input_name(self, operation: SiteOperation, parameter: str) -> str:
        """Return the workflow input name for one parameter of one operation."""
        return f"{operation.name}__{parameter}"
