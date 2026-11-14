"""pi add-on wiring: service, check command, and CLI contract."""

import pytest
from agents_harness_pi.agents_harness_pi_extension import PiHarnessExtension
from brave_agents_sdk.harness_service import HarnessService


def _initialized() -> PiHarnessExtension:
    extension = PiHarnessExtension()
    extension.on_initialize(None)
    return extension


def test_identity_matches_the_folder_name() -> None:
    extension = PiHarnessExtension()

    assert extension.name == "agents-harness-pi"
    assert extension.capabilities == frozenset({"agents.invoke.pi"})


def test_provide_services_exports_the_harness_service() -> None:
    services = _initialized().provide_services(object())

    assert set(services) == {"agents.invoke.pi"}
    assert isinstance(services["agents.invoke.pi"], HarnessService)


def test_cli_exposes_only_the_check_command() -> None:
    commands = _initialized().cli_commands()

    assert [command.name for command in commands] == ["pi:check"]


def test_provide_services_before_initialize_fails_with_fix_line() -> None:
    with pytest.raises(RuntimeError, match="fix: call on_initialize before provide_services"):
        PiHarnessExtension().provide_services(object())
