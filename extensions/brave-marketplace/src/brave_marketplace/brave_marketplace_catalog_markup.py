"""Builds the BSML markup for the marketplace catalog table."""

from __future__ import annotations

from collections.abc import Sequence
from xml.sax.saxutils import escape

INSTALL_LABEL = "Install"
REMOVE_LABEL = "Remove"
TOGGLE_ID_PREFIX = "toggle-"
COLUMNS = ("name", "description", "version", "source", "status")


class BraveMarketplaceCatalogMarkup:
    """Render one table row per catalog extension, with a status button per row."""

    def render(self, rows: Sequence[dict[str, object]], loaded: frozenset[str], feedback: str) -> str:
        header = "".join(
            f'<span class="brave-marketplace-col-{column}"><strong>{column}</strong></span>'
            for column in COLUMNS
        )
        body = "".join(self._row(index, row, loaded) for index, row in enumerate(rows))
        return (
            '<screen id="brave-marketplace-catalog-screen">\n'
            '  <section id="brave-marketplace-catalog">\n'
            '    <h2 id="brave-marketplace-title">Marketplace catalog</h2>\n'
            '    <p id="brave-marketplace-hint">Press Install or Remove on a row. Close: Esc</p>\n'
            '    <section id="brave-marketplace-table">\n'
            f'      <row class="brave-marketplace-catalog-row brave-marketplace-catalog-header">'
            f"{header}</row>\n"
            f"{body}"
            "    </section>\n"
            f'    <p id="brave-marketplace-feedback">{_text(feedback)}</p>\n'
            '    <button id="close">Close</button>\n'
            "  </section>\n"
            "</screen>\n"
        )

    def _row(self, index: int, row: dict[str, object], loaded: frozenset[str]) -> str:
        name = str(row.get("name", ""))
        installed = name in loaded
        label = REMOVE_LABEL if installed else INSTALL_LABEL
        source = str(row.get("source_name") or row.get("source") or "")
        cells = (
            f'<span class="brave-marketplace-col-name">{_text(name)}</span>'
            f'<span class="brave-marketplace-col-description">{_text(str(row.get("description", "")))}</span>'
            f'<span class="brave-marketplace-col-version">{_text(str(row.get("version", "")))}</span>'
            f'<span class="brave-marketplace-col-source">{_text(source)}</span>'
        )
        button = (
            f'<button id="{TOGGLE_ID_PREFIX}{index}" class="brave-marketplace-col-status">{label}</button>'
        )
        return f'      <row class="brave-marketplace-catalog-row">{cells}{button}</row>\n'


def _text(value: str) -> str:
    # The workspace host substitutes ${key} placeholders, so a literal $ must stay escaped.
    return escape(value).replace("$", "&#36;")
