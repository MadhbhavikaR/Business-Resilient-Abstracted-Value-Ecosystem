"""Tests for the harness-neutral ``mcp_servers`` contract."""

from __future__ import annotations

from types import SimpleNamespace

import pytest
from brave_agents_sdk.harness_error import HarnessError
from brave_agents_sdk.harness_extension import HarnessExtension
from brave_agents_sdk.harness_mcp_server import HarnessMcpServer, parse_mcp_servers
from brave_agents_sdk.harness_outcome import HarnessOutcome
from brave_agents_sdk.harness_service import HarnessService
from brave_agents_sdk.harness_status import HarnessStatus
from doubles.brave_agents_sdk.recording_adapter import RecordingAdapter


def _no_secrets(reference: str) -> str:
    raise AssertionError(f"unexpected secret lookup: {reference}")


def test_parse_resolves_secret_refs_into_env() -> None:
    raw = [
        {
            "name": "sar",
            "command": "sar-mcp",
            "args": ["--stdio"],
            "env": {"REGION": "uk"},
            "secret_refs": {"SAR_BASE64": "auth:sar"},
        }
    ]

    servers = parse_mcp_servers(raw, lambda ref: "resolved-" + ref)

    assert servers == (
        HarnessMcpServer(
            name="sar",
            command="sar-mcp",
            args=("--stdio",),
            env={"REGION": "uk", "SAR_BASE64": "resolved-auth:sar"},
        ),
    )


@pytest.mark.parametrize(
    ("entry", "message"),
    [
        ({"name": "a", "command": "c", "extra": 1}, "unknown keys"),
        ({"command": "c"}, "name must be a non-empty string"),
        ({"name": "a"}, "command must be a non-empty string"),
        ({"name": "a", "command": "c", "args": "x"}, "must be a list of strings"),
        ({"name": "a", "command": "c", "env": {"K": 1}}, "must map strings to strings"),
        (
            {"name": "a", "command": "c", "env": {"K": "1"}, "secret_refs": {"K": "auth:x"}},
            "in both env and secret_refs",
        ),
    ],
)
def test_parse_rejects_invalid_entries_with_fix_line(entry: dict, message: str) -> None:
    with pytest.raises(ValueError, match=message) as info:
        parse_mcp_servers([entry], _no_secrets)

    assert "fix:" in str(info.value)


def test_parse_rejects_duplicate_names() -> None:
    raw = [{"name": "a", "command": "c"}, {"name": "a", "command": "d"}]

    with pytest.raises(ValueError, match="used twice"):
        parse_mcp_servers(raw, _no_secrets)


def test_empty_list_needs_no_support_and_no_resolver() -> None:
    adapter = RecordingAdapter(HarnessOutcome(status=HarnessStatus.COMPLETED))

    HarnessService(adapter).invoke(prompt="p", timeout_seconds=1, mcp_servers=[])

    assert adapter.last_request is not None
    assert adapter.last_request.mcp_servers == ()


def test_invoke_passes_parsed_servers_to_supporting_harness() -> None:
    adapter = RecordingAdapter(HarnessOutcome(status=HarnessStatus.COMPLETED), supports_mcp_servers=True)
    service = HarnessService(adapter, secret_resolver=lambda ref: "value")

    service.invoke(
        prompt="p",
        timeout_seconds=1,
        mcp_servers=[{"name": "sar", "command": "sar-mcp", "secret_refs": {"TOKEN": "auth:sar"}}],
    )

    assert adapter.last_request is not None
    assert adapter.last_request.mcp_servers == (
        HarnessMcpServer(name="sar", command="sar-mcp", env={"TOKEN": "value"}),
    )


def test_unsupported_harness_fails_explicitly_with_fix_line() -> None:
    adapter = RecordingAdapter(HarnessOutcome(status=HarnessStatus.COMPLETED))
    service = HarnessService(adapter)

    with pytest.raises(HarnessError, match="does not support mcp_servers") as info:
        service.invoke(prompt="p", timeout_seconds=1, mcp_servers=[{"name": "a", "command": "c"}])

    assert "fix:" in str(info.value)
    assert adapter.last_request is None


def test_secret_ref_without_auth_service_fails_explicitly() -> None:
    adapter = RecordingAdapter(HarnessOutcome(status=HarnessStatus.COMPLETED), supports_mcp_servers=True)
    service = HarnessService(adapter)

    with pytest.raises(HarnessError, match="auth:sar") as info:
        service.invoke(
            prompt="p",
            timeout_seconds=1,
            mcp_servers=[{"name": "a", "command": "c", "secret_refs": {"TOKEN": "auth:sar"}}],
        )

    assert "fix:" in str(info.value)
    assert adapter.last_request is None


class _FakeAuth:
    def __init__(self) -> None:
        self.providers: list[str] = []

    def get_access_token(self, provider: str) -> str:
        self.providers.append(provider)
        return "token-for-" + provider


class _StubExtension(HarnessExtension):
    def create_adapter(self, resolver):
        raise AssertionError("not used by these tests")


class _StartableExtension(HarnessExtension):
    def create_adapter(self, resolver):
        return object()


def _extension_with_auth(auth: _FakeAuth | None) -> _StubExtension:
    extension = _StubExtension("stub", "stub-cli")
    extension._host_services = {} if auth is None else {"auth": auth}
    return extension


def test_provide_services_starts_without_auth_service() -> None:
    extension = _StartableExtension("stub", "stub-cli")
    extension.on_initialize({})

    extension.provide_services(SimpleNamespace(services={}))


def test_auth_reference_resolves_when_auth_service_registers_after_start() -> None:
    extension = _StartableExtension("stub", "stub-cli")
    extension.on_initialize({})
    host_services: dict[str, object] = {}
    extension.provide_services(SimpleNamespace(services=host_services))
    auth = _FakeAuth()
    host_services["auth"] = auth

    assert extension._resolve_secret_ref("auth:sar") == "token-for-sar"
    assert auth.providers == ["sar"]


def test_auth_provider_reference_resolves_through_auth_service() -> None:
    auth = _FakeAuth()

    value = _extension_with_auth(auth)._resolve_secret_ref("auth:sar")

    assert value == "token-for-sar"
    assert auth.providers == ["sar"]


@pytest.mark.parametrize("reference", ["env:TOKEN", "auth:", "sar"])
def test_unsupported_secret_reference_fails_with_fix_line(reference: str) -> None:
    with pytest.raises(HarnessError, match="not supported") as info:
        _extension_with_auth(_FakeAuth())._resolve_secret_ref(reference)

    assert "fix:" in str(info.value)


def test_auth_reference_without_auth_extension_fails_with_fix_line() -> None:
    with pytest.raises(HarnessError, match="needs the auth service") as info:
        _extension_with_auth(None)._resolve_secret_ref("auth:sar")

    assert "fix:" in str(info.value)
