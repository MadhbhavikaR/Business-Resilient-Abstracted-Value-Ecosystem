"""MSAL device code grant for the auth extension (Microsoft identity platform)."""

from __future__ import annotations

from collections.abc import Callable
import logging
import time
import webbrowser


_log = logging.getLogger(__name__)
_RESERVED_MSAL_SCOPES = {"openid", "profile", "offline_access"}


class DeviceFlowClient:
    """Acquires Microsoft tokens via the msal device code grant."""

    AUTHORITY_TEMPLATE = "https://login.microsoftonline.com/{tenant}"

    def __init__(self, provider_config: dict[str, object]) -> None:
        self._config = provider_config

    @staticmethod
    def _coerce_bool(value: object, default: bool) -> bool:
        if value is None:
            return default
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            normalized = value.strip().lower()
            if normalized in {"1", "true", "yes", "on"}:
                return True
            if normalized in {"0", "false", "no", "off"}:
                return False
        raise ValueError(f"verify_ssl must be boolean-like, got {value!r}")

    @property
    def scopes(self) -> str:
        return str(self._config.get("scope") or "")

    def _scope_list(self) -> list[str]:
        return [
            part
            for part in self.scopes.split()
            if part and part.strip().lower() not in _RESERVED_MSAL_SCOPES
        ]

    def initiate_flow(self, app=None) -> dict[str, object]:
        """Start a device code flow and return the msal flow mapping plus ``app``."""
        import msal  # lazy: keeps client_credentials providers stdlib-only

        if app is None:
            authority = self.AUTHORITY_TEMPLATE.format(tenant=str(self._config["tenant_id"]))
            verify_ssl = self._coerce_bool(self._config.get("verify_ssl"), default=False)
            app = msal.PublicClientApplication(
                str(self._config["client_id"]),
                authority=authority,
                verify=verify_ssl,
            )
        flow = dict(app.initiate_device_flow(scopes=self._scope_list()) or {})
        if not str(flow.get("user_code") or ""):
            raise ValueError(
                f"device code initiation failed: "
                f"{flow.get('error_description') or flow.get('error')}"
            )

        if bool(self._config.get("open_browser", True)):
            target = str(
                flow.get("verification_uri_complete")
                or flow.get("verification_uri")
                or ""
            )
            if target:
                try:
                    webbrowser.open(target)
                except (webbrowser.Error, OSError) as exc:
                    _log.debug(
                        "auth device flow browser launch failed for target %s: %s",
                        target,
                        exc,
                    )

        return {
            "app": app,
            **{k: v for k, v in flow.items() if isinstance(v, (str, int, float))},
        }

    def acquire_token(
        self,
        flow: dict[str, object],
        timeout: float | None = 1800.0,
        is_cancelled: Callable[[], bool] | None = None,
    ) -> dict[str, object]:
        """Wait for sign-in completion and return successful msal result mapping."""
        app = flow["app"]  # type: ignore[index]
        deadline = None if timeout is None else time.monotonic() + float(timeout)
        while True:
            if callable(is_cancelled) and is_cancelled():
                raise InterruptedError("device code flow cancelled by user")

            result = dict(app.acquire_token_by_device_flow(flow) or {})
            if "access_token" in result:
                return result

            code = str(result.get("error") or "").lower()
            description = str(result.get("error_description") or "")
            if code and "authorization_pending" not in code:
                raise ValueError(f"device code flow failed: {description or code}")

            if deadline is None:
                continue

            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError("timed out waiting for device code sign-in")

            interval = flow.get("interval")
            try:
                sleep_for = max(0.0, float(interval)) if interval is not None else 5.0
            except (TypeError, ValueError):
                sleep_for = 5.0
            time.sleep(min(sleep_for, remaining))
