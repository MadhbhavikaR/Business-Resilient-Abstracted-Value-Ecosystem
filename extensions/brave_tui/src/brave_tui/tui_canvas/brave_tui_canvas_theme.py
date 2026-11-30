"""Named colour themes for the canvas."""

from __future__ import annotations

from dataclasses import dataclass

_THEMES: dict[str, tuple[bool, dict[str, str]]] = {
    "default": (
        False,
        {
            "node": "cyan",
            "selected": "bold reverse",
            "edge": "white",
            "arrow": "bold white",
            "label": "magenta",
            "subgraph": "blue",
            "title": "bold blue",
        },
    ),
    "monochrome": (
        False,
        {"selected": "reverse"},
    ),
    "ascii": (
        True,
        {"selected": "reverse"},
    ),
    "high-contrast": (
        False,
        {
            "node": "bold bright_white",
            "selected": "reverse bold",
            "edge": "bright_white",
            "arrow": "bold bright_white",
            "label": "bold bright_yellow",
            "subgraph": "bright_white",
            "title": "bold bright_white",
        },
    ),
}


@dataclass(frozen=True)
class CanvasTheme:
    """Rich style for each drawing role.

    Attributes:
        name: Theme name.
        ascii_only: True when the theme forces the ASCII character set.
        styles: Rich style text per role. A missing role uses no style.
    """

    name: str
    ascii_only: bool
    styles: dict[str, str]

    @classmethod
    def named(cls, name: str) -> CanvasTheme:
        """Return the theme with the given name.

        Args:
            name: One of ``default``, ``monochrome``, ``ascii``, or ``high-contrast``.

        Raises:
            ValueError: The theme name is unknown.
        """
        if name not in _THEMES:
            choices = ", ".join(_THEMES)
            raise ValueError(f"unknown theme {name!r}. fix: use one of {choices}.")
        ascii_only, styles = _THEMES[name]
        return cls(name=name, ascii_only=ascii_only, styles=dict(styles))

    @staticmethod
    def names() -> tuple[str, ...]:
        """Return the theme names in display order."""
        return tuple(_THEMES)

    def style(self, role: str) -> str:
        """Return the Rich style text for a drawing role.

        Args:
            role: One of the drawing roles, for example ``node`` or ``edge``.
        """
        return self.styles.get(role, "")
