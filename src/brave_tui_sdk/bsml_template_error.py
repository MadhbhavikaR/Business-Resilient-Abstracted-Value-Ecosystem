"""BSML template exception contracts."""

from __future__ import annotations


class BsmlTemplateError(ValueError):
    """Raised when a BSML component/template is invalid or cannot bind."""
