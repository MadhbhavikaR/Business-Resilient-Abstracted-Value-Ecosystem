"""Sphinx configuration for BRAVE API documentation."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

project = "BRAVE API Docs"
author = "BRAVE"

extensions = [
    "sphinx.ext.autodoc",
    "sphinx.ext.autosummary",
    "sphinx.ext.napoleon",
    "sphinx.ext.viewcode",
]

templates_path = ["_templates"]
exclude_patterns = ["_build", "Thumbs.db", ".DS_Store"]

autosummary_generate = True
autodoc_member_order = "bysource"
autodoc_typehints = "description"
napoleon_google_docstring = True
napoleon_numpy_docstring = False

html_theme = "alabaster"
html_title = "BRAVE API Documentation"
html_short_title = "BRAVE API"
html_static_path = ["_static"]
html_css_files = ["brave.css"]
html_theme_options = {
    "description": "Business Resilient Abstracted Value Ecosystem",
    "fixed_sidebar": True,
    "page_width": "1200px",
    "sidebar_width": "280px",
    "font_family": "Inter, -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif",
    "head_font_family": "Inter, -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif",
    "code_font_family": "JetBrains Mono, Fira Code, Menlo, Monaco, monospace",
}
