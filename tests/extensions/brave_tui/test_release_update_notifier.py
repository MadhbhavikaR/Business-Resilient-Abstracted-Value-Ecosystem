"""Tests for release update notifier helper behavior."""

from brave_tui.tui_runtime_pkg.brave_tui_release_update_notifier import ReleaseUpdateNotifier


class TestReleaseUpdateNotifier:
    """Verify deterministic helper contracts without network calls."""

    def test_set_repository_ignores_blank_values(self) -> None:
        notifier = ReleaseUpdateNotifier(repository="owner/repo")

        notifier.set_repository("   ")

        assert notifier._repository == "owner/repo"

    def test_set_repository_applies_non_blank_value(self) -> None:
        notifier = ReleaseUpdateNotifier(repository="owner/repo")

        notifier.set_repository("new-owner/new-repo")

        assert notifier._repository == "new-owner/new-repo"

    def test_version_key_extracts_numeric_tokens(self) -> None:
        notifier = ReleaseUpdateNotifier()

        assert notifier._version_key("v1.12.3") == (1, 12, 3)
        assert notifier._version_key("release") == (0,)

    def test_is_newer_version_uses_numeric_ordering(self) -> None:
        notifier = ReleaseUpdateNotifier()

        assert notifier._is_newer_version("v1.10.0", "v1.2.9") is True
        assert notifier._is_newer_version("v2.0.0", "v2.0.0") is False
