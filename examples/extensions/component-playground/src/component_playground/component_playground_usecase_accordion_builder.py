"""Build BSML accordions from use case descriptors."""

from __future__ import annotations

from collections.abc import Sequence
from html import escape

from component_playground.playground_models.component_playground_sdk_use_case_descriptor import (
    UseCaseDescriptor,
)


class UseCaseAccordionBuilder:
    """Render use cases as accordion items with a live form and source tabs.

    Each item shows the live form on the left and TCSS, Screen py, BSML, and Usage
    tabs on the right. Only the first item starts expanded.
    """

    def __init__(
        self,
        accordion_id: str = "usecases",
        item_class: str = "",
        split_class: str = "",
        show_description: bool = False,
    ) -> None:
        self._accordion_id = escape(accordion_id)
        self._item_class = escape(item_class)
        self._split_class = escape(split_class)
        self._show_description = show_description

    def layout(self, usecases: Sequence[UseCaseDescriptor]) -> dict[str, object]:
        """Return a workspace layout node that renders the accordion."""
        return {"type": "bsml", "value": self.markup(usecases)}

    def markup(self, usecases: Sequence[UseCaseDescriptor]) -> str:
        """Return the BSML accordion for the given use cases."""
        items = "".join(self._item(usecase, expanded=index == 0) for index, usecase in enumerate(usecases))
        return f'<accordion id="{self._accordion_id}">{items}</accordion>'

    def _item(self, usecase: UseCaseDescriptor, *, expanded: bool) -> str:
        key = escape(usecase.key)
        collapsed = "false" if expanded else "true"
        caption = (
            f'<p id="uc-{key}-description">{escape(usecase.description)}</p>'
            if self._show_description
            else ""
        )
        live = f'<form id="uc-{key}-form">{caption}{usecase.bsml}</form>'
        code = (
            f'<tabs id="uc-{key}-code">'
            f'<tab label="TCSS"><pre>{escape(usecase.tcss)}</pre></tab>'
            f'<tab label="Screen py"><pre>{escape(usecase.python_logic)}</pre></tab>'
            f'<tab label="BSML"><pre>{escape(usecase.bsml)}</pre></tab>'
            f'<tab label="Usage"><pre>{escape(usecase.usage)}</pre></tab>'
            "</tabs>"
        )
        item_attrs = self._class_attr(self._item_class)
        split_attrs = self._class_attr(self._split_class)
        return (
            f'<accordion-item id="uc-{key}" title="{escape(usecase.title)}" '
            f'collapsed="{collapsed}"{item_attrs}>'
            f'<hstack id="uc-{key}-split"{split_attrs}>'
            f"<vstack>{live}</vstack><vstack>{code}</vstack></hstack>"
            "</accordion-item>"
        )

    @staticmethod
    def _class_attr(class_names: str) -> str:
        """Return a ` class="..."` attribute, or an empty string when none are set."""
        return f' class="{class_names}"' if class_names else ""
