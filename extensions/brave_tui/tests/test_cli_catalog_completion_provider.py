"""Tests for live CLI catalog completion in the TUI runtime."""

from brave.engine import ServiceRegistry
from brave_core_sdk import CliCommand, CliParameter, CliResult, CompletionItem
from brave_tui_sdk.sdk_runtime import TuiSdkRuntime
from brave_tui.tui_runtime_pkg.brave_tui_cli_catalog_completion_provider import CliCatalogCompletionProvider
from brave_tui.tui_runtime_pkg.brave_tui_tui_runtime import TuiRuntime


def _handler(_inputs):
    return CliResult(text="ok")


def _deploy_command() -> CliCommand:
    return CliCommand(
        name="deploy",
        summary="Deploy the build",
        handler=_handler,
        parameters=(
            CliParameter(name="target", description="Deploy target.", choices=("dev", "prod")),
            CliParameter(name="dry_run", description="Only report the plan."),
        ),
    )


def test_cli_catalog_provider_suggests_flags_and_choices():
    provider = CliCatalogCompletionProvider(commands=lambda: (_deploy_command(),))

    flags = provider.complete("/deploy", " --")
    choices = provider.complete("/deploy", " --target ")

    assert [item.value for item in flags] == ["--target", "--dry-run"]
    assert [item.value for item in choices] == ["--target dev", "--target prod"]


def test_cli_catalog_provider_reads_commands_on_each_call():
    current: list[CliCommand] = []
    provider = CliCatalogCompletionProvider(commands=lambda: tuple(current))

    assert provider.complete("/deploy", " --") == ()
    current.append(_deploy_command())
    assert [item.value for item in provider.complete("/deploy", " --")] == ["--target", "--dry-run"]


def test_cli_catalog_provider_logs_and_skips_invalid_catalog(caplog):
    def _broken():
        raise ValueError("command 'deploy' is declared twice")

    provider = CliCatalogCompletionProvider(commands=_broken)

    assert provider.complete("/deploy", " --") == ()
    assert "cli completion skipped" in caplog.text


def test_runtime_merges_cli_catalog_suggestions_with_builtin_providers(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path), "interactive": False})
    services = ServiceRegistry()
    services.add("cli.commands", lambda: (_deploy_command(),))
    runtime.bind_services(services)

    suggestions = runtime.command_argument_suggestions("/deploy", " --target ")

    assert suggestions == [
        ("/deploy --target dev", "Deploy target."),
        ("/deploy --target prod", "Deploy target."),
    ]


def test_runtime_without_cli_catalog_service_returns_no_cli_suggestions(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path), "interactive": False})
    runtime.bind_services(ServiceRegistry())

    assert runtime.command_argument_suggestions("/deploy", " --") == []


def test_sdk_runtime_registers_completion_provider(tmp_path):
    runtime = TuiRuntime({"home_root": str(tmp_path), "interactive": False})

    class _Provider:
        def complete(self, command_token, suffix_text):
            if command_token != "/deploy":
                return ()
            return (CompletionItem(value="staging", description="Staging target"),)

    TuiSdkRuntime(runtime).register_completion_provider(_Provider())

    assert ("/deploy staging", "Staging target") in runtime.command_argument_suggestions("/deploy", " ")
