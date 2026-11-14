"""Tests for the SDK local path completion provider."""

from brave_core_sdk import LocalPathCompletionProvider


def test_local_path_provider_lists_directories_before_files(tmp_path, monkeypatch):
    (tmp_path / "demo-dir").mkdir()
    (tmp_path / "demo-wheel.whl").write_text("placeholder", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    provider = LocalPathCompletionProvider(command_token="/extension:install")

    items = provider.complete("/extension:install", " local:de")

    assert [item.value for item in items] == ["local:demo-dir/", "local:demo-wheel.whl"]
    assert [item.description for item in items] == ["Local folder", "Local file"]


def test_local_path_provider_ignores_other_commands_and_schemes(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    provider = LocalPathCompletionProvider(command_token="/extension:install")

    assert provider.complete("/login", " local:") == ()
    assert provider.complete("/extension:install", " remote:") == ()


def test_local_path_provider_stops_after_trailing_whitespace(tmp_path, monkeypatch):
    (tmp_path / "demo-dir").mkdir()
    monkeypatch.chdir(tmp_path)
    provider = LocalPathCompletionProvider(command_token="/extension:install")

    assert provider.complete("/extension:install", " local:demo-dir ") == ()


def test_local_path_provider_returns_nothing_for_missing_directory(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    provider = LocalPathCompletionProvider(command_token="/extension:install")

    assert provider.complete("/extension:install", " local:missing/") == ()
