"""Tests for the extension contract base class."""

import pytest

from brave.core.extensions import CliExtensionContract, CliInvocation, ExtensionContract
from doubles.core.extensions.echo_extension import EchoExtension


def test_defaults():
    ext = ExtensionContract("catalog")
    assert ext.name == "catalog"
    assert ext.version == "0.1.0"
    assert ext.capabilities == frozenset()
    assert ext.input_types == ()
    assert ext.output_types == ()
    assert ext.prerequisites == ()


def test_metadata_stored_immutably():
    ext = ExtensionContract(
        "lineage",
        version="2.0",
        capabilities=["lineage.build"],
        input_types=("raw.data",),
        output_types=("lineage.graph",),
        prerequisites=("catalog.search",),
    )
    assert ext.capabilities == frozenset({"lineage.build"})
    assert ext.input_types == ("raw.data",)
    assert ext.output_types == ("lineage.graph",)
    assert ext.prerequisites == ("catalog.search",)


def test_empty_name_rejected():
    with pytest.raises(ValueError, match="name"):
        ExtensionContract("")
    with pytest.raises(ValueError, match="name"):
        ExtensionContract("   ")


def test_non_string_name_rejected():
    with pytest.raises(ValueError, match="name"):
        ExtensionContract(123)  # type: ignore[arg-type]


def test_empty_version_rejected():
    with pytest.raises(ValueError, match="version"):
        ExtensionContract("catalog", version="")


def test_hooks_are_noop_by_default():
    ext = ExtensionContract("catalog")
    assert ext.on_initialize() is None
    assert ext.on_activate() is None
    assert ext.on_stop() is None


def test_hooks_can_be_overridden():
    calls = []
    ext = EchoExtension(calls)
    ext.on_initialize({"k": "v"})
    ext.on_activate()
    ext.on_stop()
    assert calls == [("initialize", {"k": "v"}), ("activate", None), ("stop", None)]


def test_provide_services_defaults_to_empty_dict():
    ext = ExtensionContract("catalog")
    assert ext.provide_services(None) == {}


def test_cli_contract_defaults_to_cli_first_for_non_tui_extensions():
    ext = ExtensionContract("catalog")
    contract = ext.cli_contract()
    assert isinstance(contract, CliExtensionContract)
    assert contract.extension_name == "catalog"
    assert contract.strategy == "cli-first"
    assert contract.invocations == (
        CliInvocation(
            command="brave extension run <extension-directory>",
            summary="Run extension entrypoint via BRAVE command runtime.",
        ),
    )
