"""Tests for auth popup screen text catalog module."""

from pathlib import Path

import pytest

from auth_popup_screen_text_catalog import AuthPopupScreenTextCatalog


class _FakeViewController:
    def __init__(self, paths: dict[str, Path]) -> None:
        self._paths = paths

    def bsml_paths(self) -> dict[str, Path]:
        return self._paths


@pytest.fixture(autouse=True)
def _clear_catalog_cache() -> None:
    AuthPopupScreenTextCatalog.bsml_values.cache_clear()


class TestAuthPopupScreenTextCatalog:
    """Verify BSML extraction and fallback behavior."""

    def test_bsml_values_extract_text_and_placeholder(self, monkeypatch, tmp_path) -> None:
        bsml_file = tmp_path / "screen.bsml"
        bsml_file.write_text(
            "<screen><input id='client-id' placeholder='Client ID'/>"
            "<label id='title'>Device login</label></screen>",
            encoding="utf-8",
        )
        monkeypatch.setattr(
            AuthPopupScreenTextCatalog,
            "_VIEW_CONTROLLER",
            _FakeViewController({"device": bsml_file}),
        )

        values = AuthPopupScreenTextCatalog.bsml_values()

        assert values["client-id.placeholder"] == "Client ID"
        assert values["title"] == "Device login"

    def test_screen_text_and_placeholder_fallback_to_defaults(self, monkeypatch, tmp_path) -> None:
        bsml_file = tmp_path / "screen.bsml"
        bsml_file.write_text("<screen><label id='title'>Sign in</label></screen>", encoding="utf-8")
        monkeypatch.setattr(
            AuthPopupScreenTextCatalog,
            "_VIEW_CONTROLLER",
            _FakeViewController({"device": bsml_file}),
        )

        assert AuthPopupScreenTextCatalog.screen_text("title", "Default title") == "Sign in"
        assert AuthPopupScreenTextCatalog.screen_text("missing", "Default title") == "Default title"
        assert (
            AuthPopupScreenTextCatalog.screen_placeholder("missing", "Default placeholder")
            == "Default placeholder"
        )

    def test_bsml_values_raises_on_invalid_markup(self, monkeypatch, tmp_path) -> None:
        bsml_file = tmp_path / "broken.bsml"
        bsml_file.write_text("<screen><label id='title'>broken", encoding="utf-8")
        monkeypatch.setattr(
            AuthPopupScreenTextCatalog,
            "_VIEW_CONTROLLER",
            _FakeViewController({"broken": bsml_file}),
        )

        with pytest.raises(ValueError, match="Invalid auth BSML view contract"):
            AuthPopupScreenTextCatalog.bsml_values()
