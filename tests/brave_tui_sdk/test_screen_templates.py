"""Tests for strict BSML screen template bindings."""

from __future__ import annotations

from pathlib import Path

import pytest

from brave_tui_sdk.screen_templates import BsmlTemplateEngine, BsmlTemplateError


def test_render_template_supports_text_attr_if_and_for(tmp_path: Path) -> None:
    screens = tmp_path / "screens"
    screens.mkdir()
    template = screens / "demo.bsml"
    template.write_text(
        "\n".join(
            [
                '<template id="{{meta.id}}">',
                "Hello {{user.name}}",
                '<if when="flags.show">Visible</if>',
                '<for each="item in items">- {{item.label}}</for>',
                "</template>",
            ]
        ),
        encoding="utf-8",
    )

    engine = BsmlTemplateEngine(screens)
    rendered = engine.render_template(
        "demo.bsml",
        {
            "meta": {"id": "demo"},
            "user": {"name": "Ada"},
            "flags": {"show": True},
            "items": [{"label": "one"}, {"label": "two"}],
        },
    )

    assert "Hello Ada" in rendered
    assert "Visible" in rendered
    assert "- one- two" in rendered


def test_render_template_raises_on_missing_binding(tmp_path: Path) -> None:
    screens = tmp_path / "screens"
    screens.mkdir()
    (screens / "demo.bsml").write_text(
        "<template>Missing {{unknown.value}}</template>",
        encoding="utf-8",
    )
    engine = BsmlTemplateEngine(screens)

    with pytest.raises(BsmlTemplateError, match="missing binding value"):
        engine.render_template("demo.bsml", {})
