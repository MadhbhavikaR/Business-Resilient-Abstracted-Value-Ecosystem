"""Tests for the extension contract base class."""

import pytest

from brave.core.bus.output import Output as CoreOutput
from brave.core.extensions import CliExtensionContract, CliInvocation, ExtensionContract
from brave.core.extensions.cli_contract import CliExtensionContract as CoreCliExtensionContract
from brave.core.extensions.cli_contract import CliInvocation as CoreCliInvocation
from brave.core.extensions.contract import ExtensionContract as CoreExtensionContract
from brave_core_sdk import CliExtensionContract as SdkCliExtensionContract
from brave_core_sdk import CliInvocation as SdkCliInvocation
from brave_core_sdk import ExtensionContract as SdkExtensionContract
from brave_core_sdk import Output as SdkOutput


class EchoExtension(ExtensionContract):
    def __init__(self, calls):
        super().__init__(
            "echo",
            capabilities=["echo.run"],
            input_types=("job.request",),
            output_types=("job.result",),
        )
        self.calls = calls

    def on_initialize(self, config=None):
        self.calls.append(("initialize", config))

    def on_activate(self):
        self.calls.append(("activate", None))

    def on_stop(self):
        self.calls.append(("stop", None))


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
            command="brave extension run catalog",
            summary="Run extension entrypoint via BRAVE command runtime.",
        ),
    )


def test_core_contract_paths_re_export_sdk_types():
    assert CoreOutput is SdkOutput
    assert CoreCliInvocation is SdkCliInvocation
    assert CoreCliExtensionContract is SdkCliExtensionContract
    assert CoreExtensionContract is SdkExtensionContract
