"""Smoke tests for the minimal-extension extension."""

from minimal_extension.extension import MinimalExtension


def test_extension_name_matches_manifest() -> None:
    """The contract name must match the manifest name."""
    assert MinimalExtension().name == "minimal-extension"
