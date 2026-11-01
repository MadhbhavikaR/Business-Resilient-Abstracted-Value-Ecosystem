"""Tests for ExtensionMetadata normalization helper."""

from __future__ import annotations

import pytest

from brave_core_sdk.extension_metadata import ExtensionMetadata


def test_extension_metadata_normalizes_iterables() -> None:
    metadata = ExtensionMetadata.from_inputs(
        name="catalog",
        version="1.2.0",
        capabilities=["catalog.search"],
        input_types=("catalog.input",),
        output_types=["catalog.output"],
        prerequisites=["auth.login"],
    )

    assert metadata.name == "catalog"
    assert metadata.version == "1.2.0"
    assert metadata.capabilities == frozenset({"catalog.search"})
    assert metadata.input_types == ("catalog.input",)
    assert metadata.output_types == ("catalog.output",)
    assert metadata.prerequisites == ("auth.login",)


def test_extension_metadata_validates_name_and_version() -> None:
    with pytest.raises(ValueError, match="name must be a non-empty string"):
        ExtensionMetadata.from_inputs(
            name="",
            version="1.0.0",
            capabilities=(),
            input_types=(),
            output_types=(),
            prerequisites=(),
        )

    with pytest.raises(ValueError, match="version must be a non-empty string"):
        ExtensionMetadata.from_inputs(
            name="catalog",
            version="",
            capabilities=(),
            input_types=(),
            output_types=(),
            prerequisites=(),
        )
