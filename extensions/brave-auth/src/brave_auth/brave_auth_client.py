"""Auth tokens and credentials across interactive and non-interactive auth modes."""

from __future__ import annotations

import base64
import json
import logging
import os
from collections.abc import Callable
from threading import Event
import time

from brave_auth.brave_auth_capture_browser import AuthCaptureBrowser
from brave_auth.brave_auth_capture_consent import AuthCaptureConsent
from brave_auth.brave_auth_capture_origin_policy import AuthCaptureOriginPolicy
from brave_auth.brave_auth_capture_settings import AuthCaptureSettings
from brave_auth.brave_auth_device_flow import DeviceFlowClient
from brave_auth_device_popup.brave_auth_device_popup_controller import AuthDevicePopupController
from brave_auth_device_popup.brave_auth_device_popup_model import AuthDevicePopupModel
from brave_auth.brave_auth_http_gateway import OAuthHttpGateway
from brave_auth.brave_auth_record import TokenRecord
from brave_auth.brave_auth_ui_port import AuthUiPort

log = logging.getLogger(__name__)

_AUTH_TYPES = {
    "device_code",
    "client_credentials",
    "basic",
    "personal_access_token",
    "authorization_header",
    "environment",
    "capture",
}


class OAuthClient:
    """Fetches, caches, and reuses provider auth material for multiple auth types."""

    def __init__(
        self,
        http_client: object,
        secrets_store: object,
        section: dict | None,
        ui: AuthUiPort,
    ) -> None:
        section = section or {}
        providers = section.get("providers") or {}
        if not isinstance(providers, dict):
            raise ValueError("auth config 'providers' must be a mapping of provider settings")
        try:
            skew_seconds = float(section.get("refresh_skew_seconds", 30.0))
        except (TypeError, ValueError) as exc:
            raise ValueError("'refresh_skew_seconds' must be a number") from exc
        self._http = http_client
        self._gateway = OAuthHttpGateway(http_client)
        self._store = secrets_store
        self._providers: dict[str, dict[str, object]] = {}
        for name, cfg in providers.items():
            if not isinstance(cfg, dict):
                raise ValueError(f"auth provider '{name}' settings must be a mapping")
            self._providers[str(name)] = cfg
        self._origin_policy = AuthCaptureOriginPolicy.from_section(section)
        for name, cfg in self._providers.items():
            if cfg.get("auth_type") == "capture":
                settings = AuthCaptureSettings.from_config(name, cfg)
                self._origin_policy.check(name, settings.origin)
        self._skew_seconds = skew_seconds
        self._ui = ui

    def get_access_token(
        self,
        provider: str,
        env: str | None = None,
    ) -> str:
        """Return auth token payload for provider.

        For token-based flows this returns the access token value.
        For ``basic`` this returns the base64(username:password) payload.
        """
        provider = self._provider_name(provider)
        config = self._provider_config(provider, env=env)
        auth_type = self._resolve_auth_type(provider, config)

        if auth_type == "basic":
            username, password = self._basic_credentials(provider)
            return base64.b64encode(f"{username}:{password}".encode("utf-8")).decode("ascii")

        if auth_type == "personal_access_token":
            return self._personal_access_token(provider)

        if auth_type == "authorization_header":
            header = self._authorization_header(provider, config)
            return self._extract_access_payload(header)

        if auth_type == "environment":
            header = self._environment_authorization(provider, config)
            return self._extract_access_payload(header)

        if auth_type == "capture":
            return self._capture_access_token(provider, config)

        return self._oauth_access_token(provider, config)

    def request(self, provider: str, method: str, target: str = "", **kwargs) -> object:
        """Perform an HTTP call with provider auth. Report a 401 response to the caller."""
        headers = dict(kwargs.pop("headers", None) or {})
        env = kwargs.pop("env", None)
        provider = self._provider_name(provider)

        headers["Authorization"] = self._authorization(provider, env=env)
        response = self._gateway.request(method, target, headers=headers, **kwargs)

        if getattr(response, "status", None) == 401:
            self._ui.show_status(f"auth failed (401) for provider '{provider}'")
        return response

    def _capture_access_token(
        self,
        provider: str,
        config: dict[str, object],
    ) -> str:
        """Return the stored captured token, or ask the user and capture a new one.

        A new capture runs only after the user allows it in the consent prompt.
        """
        now = time.time()
        record = self._load_record(provider)
        if record is not None and record.expires_at - self._skew_seconds > now:
            return record.access_token

        settings = AuthCaptureSettings.from_config(provider, config)
        if not AuthCaptureConsent(self._ui.sdk).confirm(provider, settings.origin):
            raise ValueError(
                f"bearer token capture for '{provider}' was declined. "
                f"fix: run the request again and answer yes to the capture prompt"
            )
        self._ui.show_status(f"capturing bearer token for provider '{provider}'")
        grant = AuthCaptureBrowser(settings).capture()
        self._store.set(f"auth.{provider}.token", json.dumps(grant.as_json()))
        self._ui.show_status(f"auth token ready for provider '{provider}'")
        return grant.access_token

    def _oauth_access_token(
        self,
        provider: str,
        config: dict[str, object],
    ) -> str:
        now = time.time()
        record = self._load_record(provider)
        if record is not None and record.expires_at - self._skew_seconds > now:
            log.debug(
                "reusing stored auth token for '%s' (expires in %.0fs)",
                provider,
                record.expires_at - now,
            )
            return record.access_token

        auth_type = self._resolve_auth_type(provider, config)
        grant = None
        refreshed = False
        if auth_type == "device_code":
            grant = self._fetch_device_code_grant(provider, config)
        elif record is not None and record.refresh_token:
            response = self._post(
                config,
                {
                    "grant_type": "refresh_token",
                    "client_id": config["client_id"],
                    "client_secret": self._secret(provider),
                    "refresh_token": record.refresh_token,
                },
            )
            if 200 <= response.status < 300:
                grant = self._parse_response(provider, response)
                refreshed = True
            elif not (400 <= response.status < 500):
                raise ValueError(
                    f"token refresh for '{provider}' failed with status {response.status}: {response.text}"
                )

        if grant is None:
            body = {
                "grant_type": "client_credentials",
                "client_id": config["client_id"],
                "client_secret": self._secret(provider),
            }
            scope = str(config.get("scope") or "")
            if scope:
                body["scope"] = scope
            response = self._post(config, body)
            if not 200 <= response.status < 300:
                raise ValueError(
                    f"token request for '{provider}' failed with status {response.status}: {response.text}"
                )
            grant = self._parse_response(provider, response)

        fetched_at = time.time()
        expires_in = grant.get("expires_in") if isinstance(grant, dict) else None
        lifetime = f", expires in {float(expires_in):.0f}s" if expires_in is not None else ""
        action = (
            "refreshed via stored refresh token"
            if refreshed
            else ("fetched via device code" if auth_type == "device_code" else "fetched")
        )
        log.warning("auth access token for '%s' %s%s", provider, action, lifetime)
        new_record = TokenRecord(
            access_token=grant["access_token"],
            expires_at=fetched_at + float(expires_in) if expires_in is not None else 0.0,
            refresh_token=(None if grant.get("refresh_token") in (None, "") else str(grant["refresh_token"])),
            scope=str(grant.get("scope") or ""),
            obtained_at=fetched_at,
        )
        self._store.set(f"auth.{provider}.token", json.dumps(new_record.as_json()))
        self._ui.show_status(f"auth token ready for provider '{provider}'")
        return new_record.access_token

    def _authorization(
        self,
        provider: str,
        env: str | None = None,
    ) -> str:
        provider = self._provider_name(provider)
        config = self._provider_config(provider, env=env)
        auth_type = self._resolve_auth_type(provider, config)
        if auth_type == "basic":
            username, password = self._basic_credentials(provider)
            token = base64.b64encode(f"{username}:{password}".encode("utf-8")).decode("ascii")
            return f"Basic {token}"
        if auth_type == "personal_access_token":
            return f"Bearer {self._personal_access_token(provider)}"
        if auth_type == "authorization_header":
            return self._authorization_header(provider, config)
        if auth_type == "environment":
            return self._environment_authorization(provider, config)
        if auth_type == "capture":
            return f"Bearer {self._capture_access_token(provider, config)}"
        return f"Bearer {self._oauth_access_token(provider, config)}"

    def _resolve_auth_type(
        self,
        provider: str,
        config: dict[str, object],
    ) -> str:
        stored_key = f"auth.{provider}.auth_type"
        stored_raw = str(self._store.get(stored_key)).strip().lower() if stored_key in self._store else ""
        configured_raw = str(config.get("auth_type") or config.get("flow") or "").strip().lower()

        configured = self._normalize_auth_type(configured_raw)
        if configured_raw and not configured:
            raise ValueError(f"auth provider '{provider}' has unknown 'flow' value '{configured_raw}'")

        stored = self._normalize_auth_type(stored_raw)
        if stored_raw and not stored:
            raise ValueError(
                f"auth provider '{provider}' has unknown stored auth_type '{stored_raw}'. "
                f"fix: run the auth popup again or correct auth.{provider}.auth_type"
            )
        current = configured or stored or "device_code"

        if not self._normalize_auth_type(current):
            raise ValueError(
                f"auth provider '{provider}' has unknown auth_type/flow '{current}' "
                "(expected device_code | client_credentials | basic | personal_access_token | "
                "authorization_header | environment | capture)"
            )
        return current

    def _basic_credentials(self, provider: str) -> tuple[str, str]:
        user_key = f"auth.{provider}.basic.username"
        pass_key = f"auth.{provider}.basic.password"
        username = str(self._store.get(user_key)).strip() if user_key in self._store else ""
        password = str(self._store.get(pass_key)).strip() if pass_key in self._store else ""
        if not username or not password:
            raise ValueError(
                f"basic auth credentials are missing for provider '{provider}'. "
                f"fix: store auth.{provider}.basic.username and auth.{provider}.basic.password"
            )
        return username, password

    def _personal_access_token(self, provider: str) -> str:
        token_key = f"auth.{provider}.personal_access_token.token"
        token = str(self._store.get(token_key)).strip() if token_key in self._store else ""
        if not token:
            raise ValueError(
                f"personal access token is missing for provider '{provider}'. "
                f"fix: store auth.{provider}.personal_access_token.token"
            )
        return token

    def _authorization_header(
        self,
        provider: str,
        config: dict[str, object],
    ) -> str:
        header_key = f"auth.{provider}.authorization_header.value"
        header = str(self._store.get(header_key)).strip() if header_key in self._store else ""
        if not header:
            header = str(config.get("authorization_header") or "").strip()
        if not header:
            raise ValueError(
                f"authorization header is missing for provider '{provider}'. "
                f"fix: store auth.{provider}.authorization_header.value"
            )

        pieces = header.split(None, 1)
        if len(pieces) == 2:
            return header
        return f"Bearer {header}"

    def _environment_authorization(
        self,
        provider: str,
        config: dict[str, object],
    ) -> str:
        provider_key = str(provider).upper()
        header_env = str(
            config.get("authorization_header_env") or f"BRAVE_AUTH__{provider_key}__AUTHORIZATION_HEADER"
        ).strip()
        token_env = str(config.get("token_env") or f"BRAVE_AUTH__{provider_key}__TOKEN").strip()
        username_env = str(config.get("username_env") or f"BRAVE_AUTH__{provider_key}__USERNAME").strip()
        password_env = str(config.get("password_env") or f"BRAVE_AUTH__{provider_key}__PASSWORD").strip()

        header_value = os.environ.get(header_env, "").strip() if header_env else ""
        if header_value:
            return header_value

        token_value = os.environ.get(token_env, "").strip() if token_env else ""
        if token_value:
            return f"Bearer {token_value}"

        username = os.environ.get(username_env, "").strip() if username_env else ""
        password = os.environ.get(password_env, "").strip() if password_env else ""
        if username and password:
            encoded = base64.b64encode(f"{username}:{password}".encode("utf-8")).decode("ascii")
            return f"Basic {encoded}"
        if username or password:
            raise ValueError(
                f"environment auth for provider '{provider}' requires both username and password "
                "when using basic credentials"
            )

        raise ValueError(
            f"environment auth for provider '{provider}' is missing values in "
            f"{header_env}, {token_env}, or ({username_env} and {password_env})"
        )

    def _extract_access_payload(self, authorization_header: str) -> str:
        header = str(authorization_header or "").strip()
        if header.lower().startswith("bearer "):
            token = header[7:].strip()
            return token or header
        return header

    def _fetch_device_code_grant(
        self,
        provider: str,
        config: dict[str, object],
    ) -> dict[str, object]:
        if self._supports_endpoint_device_flow(config):
            return self._fetch_endpoint_device_code_grant(provider, config)

        return self._fetch_msal_device_code_grant(provider, config)

    def _fetch_msal_device_code_grant(
        self,
        provider: str,
        config: dict[str, object],
    ) -> dict[str, object]:
        device_client = DeviceFlowClient(config)
        state = device_client.initiate_flow()
        return self._run_device_sign_in(
            provider=provider,
            state=state,
            poll=lambda is_cancelled: device_client.acquire_token(
                state,
                is_cancelled=is_cancelled,
            ),
        )

    def _fetch_endpoint_device_code_grant(
        self,
        provider: str,
        config: dict[str, object],
    ) -> dict[str, object]:
        device_code_url = str(config.get("device_code_url") or "").strip()
        body = {"client_id": str(config.get("client_id") or "").strip()}
        scope = str(config.get("scope") or "").strip()
        if scope:
            body["scope"] = scope

        response = self._gateway.request(
            "POST",
            device_code_url,
            form_body=body,
            headers={"Accept": "application/json"},
        )
        if not 200 <= response.status < 300:
            raise ValueError(
                f"device code request for '{provider}' failed with status {response.status}: {response.text}"
            )
        state = self._parse_device_code_response(provider, response)
        return self._run_device_sign_in(
            provider=provider,
            state=state,
            poll=lambda is_cancelled: self._poll_device_token_endpoint(
                provider=provider,
                config=config,
                state=state,
                is_cancelled=is_cancelled,
            ),
        )

    def _run_device_sign_in(
        self,
        provider: str,
        state: dict[str, object],
        poll: Callable[[Callable[[], bool]], dict[str, object]],
    ) -> dict[str, object]:
        """Show the device code to the user, then wait for the token.

        With a TUI, the device popup shows the code. Headless runs print the code and URL.
        """
        user_code = str(state.get("user_code") or "")
        verification_url = self._verification_url(state)
        message = str(state.get("message") or "") or (
            f"Complete sign-in in your browser and enter the shown code. Code: {user_code}"
        )
        sdk = self._ui.sdk
        popup: AuthDevicePopupController | None = None
        cancel_event = Event()

        if sdk is None:
            print(message)
            print(f"URL: {verification_url}")
            print(f"Code: {user_code}")
        else:
            popup = AuthDevicePopupController(
                sdk.runtime,
                cancel_event,
                AuthDevicePopupModel(
                    user_code=user_code,
                    verification_url=verification_url,
                    message=message,
                ),
            )
            popup.open()

        try:
            return dict(poll(cancel_event.is_set))
        except InterruptedError as exc:
            self._ui.show_status("auth flow cancelled")
            self._ui.notify_recovery(
                provider,
                "auth device flow cancelled; choose /login to restart sign-in",
            )
            raise ValueError("device code flow cancelled by user") from exc
        finally:
            if popup is not None:
                popup.close()

    def _poll_device_token_endpoint(
        self,
        provider: str,
        config: dict[str, object],
        state: dict[str, object],
        is_cancelled,
    ) -> dict[str, object]:
        token_url = str(config.get("token_url") or "").strip()
        client_id = str(config.get("client_id") or "").strip()
        device_code = str(state.get("device_code") or "").strip()

        deadline = time.monotonic() + max(self._device_timeout_seconds(state), 1.0)
        poll_interval = self._initial_poll_interval(state)

        while True:
            if callable(is_cancelled) and is_cancelled():
                raise InterruptedError("device code flow cancelled by user")

            response = self._gateway.request(
                "POST",
                token_url,
                form_body={
                    "client_id": client_id,
                    "device_code": device_code,
                    "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
                },
                headers={"Accept": "application/json"},
            )
            payload = self._parse_device_token_payload(provider, response)

            if isinstance(payload, dict):
                if isinstance(payload.get("access_token"), str) and payload.get("access_token"):
                    return payload

                error_code = str(payload.get("error") or "").strip().lower()
                if error_code in {"authorization_pending", "slow_down"}:
                    poll_interval = self._advanced_poll_interval(payload, poll_interval, error_code)
                    if time.monotonic() >= deadline:
                        raise TimeoutError("timed out waiting for device code sign-in")
                    time.sleep(min(poll_interval, max(0.1, deadline - time.monotonic())))
                    continue

                if error_code:
                    raise ValueError(
                        f"device code token request for '{provider}' failed: "
                        f"{payload.get('error_description') or error_code}"
                    )

            raise ValueError(
                f"device code token request for '{provider}' failed with status {response.status}: "
                f"{response.text}"
            )

    @staticmethod
    def _device_timeout_seconds(state: dict[str, object]) -> float:
        timeout_value = state.get("expires_in")
        try:
            return float(timeout_value) if timeout_value is not None else 900.0
        except (TypeError, ValueError):
            return 900.0

    @staticmethod
    def _initial_poll_interval(state: dict[str, object]) -> float:
        interval_value = state.get("interval")
        try:
            return max(1.0, float(interval_value)) if interval_value is not None else 5.0
        except (TypeError, ValueError):
            return 5.0

    def _parse_device_token_payload(self, provider: str, response: object) -> dict[str, object] | None:
        try:
            return self._parse_json_object(provider, response, context="device token")
        except ValueError:
            if 200 <= response.status < 300:
                raise
            return None

    @staticmethod
    def _advanced_poll_interval(payload: dict[str, object], poll_interval: float, error_code: str) -> float:
        if error_code == "slow_down":
            poll_interval += 5.0
        interval_update = payload.get("interval")
        if interval_update is not None:
            try:
                poll_interval = max(poll_interval, float(interval_update))
            except (TypeError, ValueError):
                pass
        return poll_interval

    def _parse_device_code_response(self, provider: str, response: object) -> dict[str, object]:
        payload = self._parse_json_object(provider, response, context="device code")
        device_code = str(payload.get("device_code") or "").strip()
        user_code = str(payload.get("user_code") or "").strip()
        if not device_code or not user_code:
            raise ValueError(f"device code response for '{provider}' is missing required values")
        return payload

    def _verification_url(self, state: dict[str, object]) -> str:
        return str(state.get("verification_uri_complete") or state.get("verification_uri") or "")

    def _provider_config(
        self,
        provider: str,
        env: str | None = None,
    ) -> dict[str, object]:
        config = self._providers.get(str(provider))
        if not isinstance(config, dict):
            raise ValueError(f"unknown auth provider '{provider}'")

        config = self._resolve_environment_config(provider, config, env)
        auth_type = self._resolve_auth_type(provider, config)
        required: tuple[str, ...]
        if auth_type == "device_code":
            if self._supports_endpoint_device_flow(config):
                required = ("client_id", "token_url", "device_code_url")
            else:
                required = ("client_id", "tenant_id", "scope")
        elif auth_type == "client_credentials":
            required = ("client_id", "token_url")
        else:
            required = ()

        for key in required:
            value = config.get(key)
            if not (isinstance(value, str) and value.strip()):
                raise ValueError(
                    f"auth provider '{provider}' is missing required setting "
                    f"'extensions.brave-auth.providers.{provider}.{key}' or the plugin defaults"
                )
        return config

    def provider_names(self) -> tuple[str, ...]:
        return tuple(sorted(self._providers))

    def _provider_name(self, provider: str) -> str:
        requested = str(provider or "").strip()
        if not requested:
            raise ValueError("auth provider is required")
        if requested in self._providers:
            return requested

        lower_map = {name.casefold(): name for name in self._providers}
        lower_match = lower_map.get(requested.casefold())
        if lower_match:
            return lower_match

        def _norm(value: str) -> str:
            return "".join(ch for ch in value.lower() if ch.isalnum())

        requested_norm = _norm(requested)
        candidates = [name for name in self._providers if _norm(name) == requested_norm]
        if len(candidates) == 1:
            matched = candidates[0]
            log.warning(
                "auth provider '%s' normalized to configured provider '%s'",
                requested,
                matched,
            )
            return matched

        raise ValueError(
            f"unknown auth provider '{requested}' (available: {', '.join(sorted(self._providers))})"
        )

    def _resolve_environment_config(
        self,
        provider: str,
        config: dict[str, object],
        env: str | None,
    ) -> dict[str, object]:
        requested_env = str(env or "").strip().lower()
        env_block = config.get("env")
        if not isinstance(env_block, dict):
            return dict(config)
        provider_auth_overrides = {
            key: str(config.get(key)).strip()
            for key in ("auth_type", "flow")
            if str(config.get(key) or "").strip()
        }

        default_env = str(config.get("default") or "").strip().lower()
        profile_names = [
            name.strip().lower()
            for name, value in env_block.items()
            if isinstance(value, dict) and str(name).strip() and str(name).strip() != "name"
        ]

        if profile_names:
            selected = requested_env or default_env
            if selected not in profile_names:
                fallback = default_env if default_env in profile_names else profile_names[0]
                if requested_env:
                    log.warning(
                        "auth provider '%s' env '%s' not found; falling back to '%s'",
                        provider,
                        requested_env,
                        fallback,
                    )
                selected = fallback
            profile = env_block.get(selected)
            if not isinstance(profile, dict):
                raise ValueError(f"auth provider '{provider}' has invalid env profile '{selected}'")
            merged = dict(config)
            merged.update(profile)
            merged.update(provider_auth_overrides)
            return merged

        selected_name = str(env_block.get("name") or default_env).strip().lower()
        if requested_env and selected_name and requested_env != selected_name:
            log.warning(
                "auth provider '%s' env '%s' not found; falling back to '%s'",
                provider,
                requested_env,
                selected_name,
            )

        merged = dict(config)
        merged.update(env_block)
        merged.update(provider_auth_overrides)
        return merged

    def _secret(self, provider: str) -> str:
        name = f"auth.{provider}.client_secret"
        if name in self._store:
            value = self._store.get(name)
            if isinstance(value, str) and value:
                return value
        env_name = f"BRAVE_AUTH__{str(provider).upper()}__CLIENT_SECRET"
        from_env = os.environ.get(env_name, "")
        if not from_env:
            raise ValueError(
                f"no client secret for auth provider '{provider}': store it under '{name}' or set {env_name}"
            )
        return from_env

    def _load_record(self, provider: str) -> TokenRecord | None:
        name = f"auth.{provider}.token"
        if name not in self._store:
            return None
        try:
            data = json.loads(self._store.get(name))
        except ValueError as exc:
            raise ValueError(f"stored token record for '{provider}' is corrupt") from exc
        return TokenRecord.from_json(data)

    def _post(self, config: dict[str, object], body: dict[str, str]):
        return self._gateway.post(str(config["token_url"]), form_body=body)

    def _supports_endpoint_device_flow(self, config: dict[str, object]) -> bool:
        value = config.get("device_code_url")
        return isinstance(value, str) and value.strip() != ""

    def _normalize_auth_type(self, auth_type: str) -> str | None:
        normalized = str(auth_type or "").strip().lower()
        alias_map = {
            "pat": "personal_access_token",
        }
        normalized = alias_map.get(normalized, normalized)
        if normalized in _AUTH_TYPES:
            return normalized
        return None

    def _parse_json_object(
        self,
        provider: str,
        response: object,
        *,
        context: str,
    ) -> dict[str, object]:
        try:
            data = response.json  # type: ignore[attr-defined]
        except ValueError as exc:
            raise ValueError(f"{context} endpoint for '{provider}' returned a non-JSON body") from exc
        if not isinstance(data, dict):
            raise ValueError(f"{context} endpoint for '{provider}' did not return an object")
        return data

    def _parse_response(self, provider: str, response: object) -> dict[str, object]:
        data = self._parse_json_object(provider, response, context="token")
        token = data.get("access_token")
        if not (isinstance(token, str) and token):
            raise ValueError(f"token response for '{provider}' is missing 'access_token'")
        expires_in = data.get("expires_in")
        if expires_in is not None:
            try:
                float(expires_in)
            except (TypeError, ValueError) as exc:
                raise ValueError(
                    f"'expires_in' from '{provider}' must be numeric, got {expires_in!r}"
                ) from exc
        return data
