"""Safe XML parsing for BSML screen documents."""

from __future__ import annotations

from xml.etree.ElementTree import Element

from defusedxml.ElementTree import ParseError, fromstring

__all__ = ["Element", "ParseError", "parse_bsml_root"]


def parse_bsml_root(text: str) -> Element:
    """Parse BSML text while rejecting entity-expansion and external-entity payloads."""
    return fromstring(text)
