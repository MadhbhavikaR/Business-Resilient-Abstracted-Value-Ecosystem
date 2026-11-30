"""Optional TUI commands for the brave-proxy extension."""

from __future__ import annotations

from typing import Any

from brave_proxy.brave_proxy_service import BraveProxyService
from brave_proxy.brave_proxy_settings import BraveProxySettings
from brave_proxy.brave_proxy_settings_screen import BraveProxySettingsScreen

PREFLIGHT_COMMAND = "/proxy:preflight"
ENV_COMMAND = "/proxy:env"
SETTINGS_COMMAND = "/proxy:settings"


class BraveProxyTui:
    """Register the proxy slash commands with the TUI SDK."""

    def __init__(
        self, sdk: Any, service: BraveProxyService, settings_screen: BraveProxySettingsScreen
    ) -> None:
        self._sdk = sdk
        self._service = service
        self._settings_screen = settings_screen

    def register(self) -> None:
        """Register ``/proxy:preflight``, ``/proxy:env``, and ``/proxy:settings``."""
        self._sdk.commands.register(
            PREFLIGHT_COMMAND,
            description="Check an auth provider through the proxy policy",
            handler=lambda app, args: self._open_preflight_form(app),
        )
        self._sdk.commands.register(
            ENV_COMMAND,
            description="Show the proxy environment variables for an extension",
            handler=lambda app, args: self._show_env(args),
        )
        self._sdk.commands.register(
            SETTINGS_COMMAND,
            description="Move extensions between the proxy whitelist and blacklist",
            handler=lambda app, args: self._settings_screen.open(),
        )

    def _open_preflight_form(self, _app: object) -> None:
        schema = {
            "title": "Proxy preflight",
            "submit_label": "Run",
            "fields": [
                {
                    "name": "extension",
                    "label": "Extension",
                    "kind": "dropdown",
                    "options": [{"label": name, "value": name} for name in self._listed_extensions()],
                    "required": True,
                },
                {
                    "name": "provider",
                    "label": "Provider",
                    "kind": "dropdown",
                    "options": [{"label": name, "value": name} for name in self._provider_names()],
                    "required": False,
                },
                {
                    "name": "probe_target",
                    "label": "Probe target",
                    "kind": "text",
                    "value": "/",
                    "required": False,
                },
                {
                    "name": "purpose",
                    "label": "Purpose",
                    "kind": "dropdown",
                    "options": [{"label": p, "value": p} for p in BraveProxySettings.PURPOSES],
                    "value": BraveProxySettings.DEFAULT_PURPOSE,
                    "required": True,
                },
            ],
        }
        try:
            self._sdk.runtime.open_input_form_popup(schema, on_done=self._on_preflight_done)
        except RuntimeError as exc:
            self._sdk.runtime.show_bottom_panel(
                "Proxy preflight",
                f"The form popup is not available: {exc}\nfix: run proxy:preflight from the CLI instead",
            )

    def _on_preflight_done(self, values: dict[str, Any] | None) -> None:
        if values is None:
            return
        try:
            result = self._service.preflight(dict(values))
            text = _format_preflight(result)
        except (ValueError, RuntimeError) as exc:
            text = str(exc)
        self._sdk.runtime.show_bottom_panel("Proxy preflight", text)

    def _show_env(self, args: list[str]) -> None:
        if not args or not args[0].strip():
            self._sdk.runtime.show_bottom_panel("Proxy environment", "usage: /proxy:env <extension>")
            return
        try:
            result = self._service.env({"extension": args[0].strip()})
            if result["proxied"]:
                text = "\n".join(f"{key}={value}" for key, value in result["env"].items())
            else:
                text = f"extension '{result['extension']}' is blacklisted. No proxy is applied."
        except ValueError as exc:
            text = str(exc)
        self._sdk.runtime.show_bottom_panel("Proxy environment", text)

    def _listed_extensions(self) -> list[str]:
        return list(self._service.lists.whitelist()) + list(self._service.lists.blacklist())

    def _provider_names(self) -> list[str]:
        return list(self._service.provider_names())


def _format_preflight(result: dict[str, object]) -> str:
    lines = [f"{key}: {value}" for key, value in result.items()]
    return "\n".join(lines)
