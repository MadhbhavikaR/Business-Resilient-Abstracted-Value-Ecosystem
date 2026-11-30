"""Headless CLI that validates input for any auth mode popup."""

from __future__ import annotations

from collections.abc import Mapping

from brave_core_sdk import CliCommand, CliParameter, CliResult

from brave_auth.brave_auth_mode_popup.brave_auth_mode_popup_factory import AuthModePopupFactory


class AuthModePopupCli:
    """Route ``auth:popup:mode`` input to the CLI of the chosen auth kind."""

    def command(self) -> CliCommand:
        """Return the ``auth:popup:mode`` command."""
        kind_parameter = CliParameter(
            name="kind",
            description="Auth popup kind to validate.",
            required=True,
            choices=AuthModePopupFactory.kinds(),
        )
        return CliCommand(
            name="auth:popup:mode",
            summary="Validate input for an auth mode popup. Pass kind and the kind inputs.",
            parameters=(kind_parameter, *AuthModePopupFactory.merged_parameters()),
            handler=self.run,
        )

    def run(self, args: Mapping[str, str]) -> CliResult:
        """Validate the input for the requested kind."""
        kind = str(args.get("kind", "")).strip()
        return AuthModePopupFactory.cli_for(kind).run(args)
