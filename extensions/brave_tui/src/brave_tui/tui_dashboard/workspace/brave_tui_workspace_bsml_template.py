"""Fill BSML placeholders from a workspace screen model."""

from __future__ import annotations

import re
from xml.etree.ElementTree import tostring
from xml.sax.saxutils import escape

from brave_tui_sdk.parser.bsml_xml import ParseError, parse_bsml_root

_PLACEHOLDER = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}")


class BraveTuiWorkspaceBsmlTemplate:
    """Fill a ``<screen>`` BSML document and return the markup of its children."""

    @staticmethod
    def render(template: str, model: dict[str, object]) -> str:
        """Return the child markup of the ``<screen>`` root, filled from ``model``.

        Args:
            template: BSML text with a ``<screen>`` root and ``${key}`` placeholders.
            model: Values keyed by placeholder name.

        Raises:
            ValueError: If a placeholder has no value, the document is not well
                formed, or the root is not ``<screen>``.

        """

        def _replace(match: re.Match[str]) -> str:
            key = match.group(1)
            if key not in model:
                raise ValueError(
                    f"BSML placeholder ${{{key}}} has no model value. fix: add '{key}' to the model."
                )
            return escape(BraveTuiWorkspaceBsmlTemplate._to_text(model[key]), {'"': "&quot;"})

        filled = _PLACEHOLDER.sub(_replace, template)
        try:
            root = parse_bsml_root(filled)
        except ParseError as exc:
            raise ValueError(f"BSML screen is not well formed: {exc}. fix: correct the BSML file.") from exc
        if root.tag != "screen":
            raise ValueError(f"BSML screen root is <{root.tag}>. fix: use <screen> as the root.")
        return "".join(tostring(child, encoding="unicode") for child in root)

    @staticmethod
    def _to_text(value: object) -> str:
        if value is None:
            return ""
        if isinstance(value, bool):
            return "true" if value else "false"
        return str(value)
