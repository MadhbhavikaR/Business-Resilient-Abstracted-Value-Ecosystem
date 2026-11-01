"""Release-based update checks for CLI and foundational extensions."""

from __future__ import annotations

import json
import re
import ssl
from urllib.parse import urlparse
from urllib import request

from tui_runtime_pkg.update_action import UpdateAction


class ReleaseUpdateNotifier:
    """Compares current versions to latest GitHub Release wheel assets."""

    _ASSET_PREFIX_CLI = "brave_core-"
    _ASSET_PREFIX_BY_EXTENSION = {
        "http-client": "brave_extension_http_client-",
        "auth": "brave_extension_auth-",
        "brave_tui": "brave_extension_brave_tui-",
    }

    def __init__(
        self,
        repository: str = "lbg-prasad-madhbhavikar/Business-Resilient-Abstracted-Value-Ecosystem",
    ) -> None:
        self._repository = repository

    def set_repository(self, repository: str) -> None:
        candidate = str(repository).strip()
        if candidate:
            self._repository = candidate

    def check(
        self,
        current_cli_version: str | None,
        extension_versions: dict[str, str],
        http_client: object | None = None,
    ) -> list[UpdateAction]:
        payload = self._fetch_latest_release_payload(http_client=http_client)
        tag = str(payload.get("tag_name") or "latest")
        assets = payload.get("assets")
        if not isinstance(assets, list):
            raise ValueError("release payload missing assets list")

        actions: list[UpdateAction] = []
        cli_latest = self._latest_version_for_prefix(assets, self._ASSET_PREFIX_CLI)
        if (
            current_cli_version
            and cli_latest
            and self._is_newer_version(cli_latest, current_cli_version)
        ):
            actions.append(
                UpdateAction(
                    text=(
                        "CLI update available: "
                        f"{current_cli_version} → {cli_latest}. "
                        "Activate action to run installer."
                    ),
                    action_command=f"/updates:install cli --tag {tag}",
                )
            )

        for extension_name, current_version in extension_versions.items():
            prefix = self._ASSET_PREFIX_BY_EXTENSION.get(extension_name)
            if prefix is None:
                continue
            latest = self._latest_version_for_prefix(assets, prefix)
            if not latest or not self._is_newer_version(latest, current_version):
                continue
            actions.append(
                UpdateAction(
                    text=(
                        f"Extension update available ({extension_name}): "
                        f"{current_version} → {latest}. "
                        "Activate action to install."
                    ),
                    action_command=(f"/updates:install extension {extension_name} {latest}"),
                )
            )

        return actions

    def _fetch_latest_release_payload(
        self,
        http_client: object | None = None,
    ) -> dict[str, object]:
        url = f"https://api.github.com/repos/{self._repository}/releases/latest"
        headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": "brave-tui-update-checker",
        }

        raw = ""
        if http_client is not None:
            requester = getattr(http_client, "request", None)
            if callable(requester):
                response = requester("GET", url, headers=headers, allow_redirects=True)
                status = int(getattr(response, "status", 0) or 0)
                if not 200 <= status < 300:
                    raise ValueError(
                        f"latest release check failed with status {status}: {response.text}"
                    )
                raw = str(getattr(response, "text", "") or "")

        if not raw:
            req = request.Request(url, headers=headers)
            parsed_url = urlparse(url)
            if parsed_url.scheme != "https":
                raise ValueError("release URL must use https scheme")
            with request.urlopen(  # noqa: S310 - URL scheme is validated to https above.
                req,
                timeout=5,
                context=ssl.create_default_context(),
                # Controlled BRAVE update endpoint with explicit HTTPS validation.
                # nosec B310
            ) as response:
                raw = response.read().decode("utf-8")
        payload = json.loads(raw)
        if not isinstance(payload, dict):
            raise ValueError("release payload is not an object")
        return payload

    def _latest_version_for_prefix(self, assets: list[object], prefix: str) -> str | None:
        versions: list[str] = []
        for asset in assets:
            if not isinstance(asset, dict):
                continue
            name = str(asset.get("name") or "")
            if not name.startswith(prefix) or not name.endswith(".whl"):
                continue
            matched = re.match(rf"^{re.escape(prefix)}([^-]+)-", name)
            if matched:
                versions.append(matched.group(1))
        if not versions:
            return None
        return max(versions, key=self._version_key)

    def _is_newer_version(self, candidate: str, current: str) -> bool:
        return self._version_key(candidate) > self._version_key(current)

    def _version_key(self, value: str) -> tuple[int, ...]:
        tokens = [int(match) for match in re.findall(r"\d+", value)]
        return tuple(tokens) if tokens else (0,)
