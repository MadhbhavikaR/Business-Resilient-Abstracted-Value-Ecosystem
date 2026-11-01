"""Tests for activity screens contract module."""

import xml.etree.ElementTree as ET

import pytest

from tui_shell.activity_screens_contract import ActivityScreensContract


class TestActivityScreensContract:
    """Verify activity screen text fallback and formatting behavior."""

    def test_screen_text_uses_value_or_default(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(
            ActivityScreensContract,
            "values",
            staticmethod(lambda: {"logs.title": "Recent logs"}),
        )

        assert ActivityScreensContract.screen_text("logs.title", "Logs") == "Recent logs"
        assert ActivityScreensContract.screen_text("missing.id", "Fallback") == "Fallback"

    def test_screen_format_falls_back_when_template_keys_missing(
        self,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.setattr(
            ActivityScreensContract,
            "values",
            staticmethod(
                lambda: {
                    "ok.template": "Unread: {count}",
                    "bad.template": "Unread: {missing}",
                }
            ),
        )

        assert (
            ActivityScreensContract.screen_format("ok.template", "Default: {count}", count=3)
            == "Unread: 3"
        )
        assert (
            ActivityScreensContract.screen_format("bad.template", "Default: {count}", count=3)
            == "Default: 3"
        )

    def test_values_raises_value_error_on_parse_error(
        self,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        ActivityScreensContract.values.cache_clear()
        monkeypatch.setattr(ET, "fromstring", lambda _text: (_ for _ in ()).throw(ET.ParseError()))

        with pytest.raises(ValueError, match="Invalid BSML contract"):
            ActivityScreensContract.values()
