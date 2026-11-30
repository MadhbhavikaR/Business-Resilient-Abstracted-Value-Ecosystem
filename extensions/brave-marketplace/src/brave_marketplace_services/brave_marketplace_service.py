"""Business logic for marketplace catalog pull, install, and uninstall."""

from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import hmac
from importlib.resources import files
import json
import os
from pathlib import Path
import time
from typing import Iterator, Mapping
from urllib.parse import urlparse

import yaml

from brave_core_sdk import ExtensionNameRegistry

MARKETPLACE_CALLER = "brave-marketplace"
_CATALOG_SIGNATURE_ALGORITHM = "HMAC-SHA256"
SOURCE_KINDS = ("extensions", "framework")
_DEFAULT_BOOL_VALUES = ("true", "false")
_DEFAULT_UNINSTALL_MODES = ("keep-settings", "purge")
_CLI_DEFAULTS: dict[str, str] = {
    "list.refresh": "false",
    "pull.refresh": "true",
    "pull.install": "false",
    "install.refresh": "false",
    "uninstall.mode": "keep-settings",
}


class MarketplaceService:
    """Own marketplace catalog workflows and local install tracking."""

    def __init__(self) -> None:
        """Initialize in-memory settings and optional auth service reference."""
        self._config: dict[str, object] = {}
        self._auth_service: object | None = None
        self._http_client: object | None = None

    def on_initialize(self, config: Mapping[str, object] | None) -> None:
        """Load extension settings.

        Args:
            config: Extension settings under ``extensions.brave-marketplace``.

        Raises:
            ValueError: Config has an invalid shape.
        """

        if config is None:
            self._config = {}
            return
        if not isinstance(config, Mapping):
            raise ValueError(
                "marketplace config must be a mapping. fix: set extensions.brave-marketplace as a mapping"
            )
        self._config = {str(key): value for key, value in config.items()}
        self.list_sources()
        self.bool_values()
        self.uninstall_modes()
        for key in _CLI_DEFAULTS:
            self._settings_default(key)

    def bind_services(self, services: object | None) -> None:
        """Bind optional runtime services.

        Args:
            services: Runtime service registry from extension context.
        """

        self._auth_service = None
        self._http_client = None
        if services is None:
            return
        contains = getattr(services, "__contains__", None)
        get_value = getattr(services, "get", None)
        if not callable(contains) or not callable(get_value):
            return
        if contains("auth"):
            self._auth_service = get_value("auth")
        if contains("http.client"):
            self._http_client = get_value("http.client")

    def bool_values(self) -> tuple[str, ...]:
        """Return allowed boolean text values from settings."""

        options = self._command_options()
        raw = options.get("bool_values", _DEFAULT_BOOL_VALUES)
        if not isinstance(raw, list | tuple):
            raise ValueError("command_options.bool_values must be a list. fix: set it to ['true', 'false']")
        values = tuple(str(item).strip().lower() for item in raw if str(item).strip() != "")
        if set(values) != set(_DEFAULT_BOOL_VALUES):
            raise ValueError(
                "command_options.bool_values must contain true and false. fix: set ['true', 'false']"
            )
        return values

    def uninstall_modes(self) -> tuple[str, ...]:
        """Return allowed uninstall mode values from settings."""

        options = self._command_options()
        raw = options.get("uninstall_modes", _DEFAULT_UNINSTALL_MODES)
        if not isinstance(raw, list | tuple):
            raise ValueError(
                "command_options.uninstall_modes must be a list. fix: set it to ['keep-settings', 'purge']"
            )
        values = tuple(str(item).strip().lower() for item in raw if str(item).strip() != "")
        if set(values) != set(_DEFAULT_UNINSTALL_MODES):
            raise ValueError(
                "command_options.uninstall_modes must contain keep-settings and purge. "
                "fix: set ['keep-settings', 'purge']"
            )
        return values

    def cli_default(self, key: str) -> str:
        """Return CLI default for one input key."""

        if key not in _CLI_DEFAULTS:
            raise ValueError(f"unknown CLI default key '{key}'. fix: use a supported default key")
        return _CLI_DEFAULTS[key]

    def resolve_bool(
        self,
        *,
        key: str,
        command_value: object | None,
        cli_value: object | None,
    ) -> bool:
        """Resolve one boolean with command, CLI, then settings precedence."""

        raw = self._resolve_text_precedence(
            key=key,
            command_value=command_value,
            cli_value=cli_value,
        )
        return self._parse_bool(raw, key)

    def parse_uninstall_mode(self, value: object, name: str = "mode") -> str:
        """Validate and normalize uninstall mode text."""

        normalized = str(value).strip().lower()
        if normalized not in self.uninstall_modes():
            raise ValueError(
                f"{name} must be keep-settings or purge. fix: set mode=keep-settings or mode=purge"
            )
        return normalized

    @staticmethod
    def require_text(value: object, name: str) -> str:
        """Validate one required text input."""

        text = str(value or "").strip()
        if text == "":
            raise ValueError(f"missing input '{name}'. fix: set {name}=<value>")
        return text

    def list_sources(self) -> list[dict[str, str]]:
        """Return configured catalog sources."""

        sources = self._source_settings()
        return [
            {
                "name": source["name"],
                "url": source["url"],
                "kind": source["kind"],
                "auth_provider": source["auth_provider"],
                "auth_env": source["auth_env"],
            }
            for source in sources
        ]

    def pull_catalog(self, source: str | None = None, force: bool = True) -> dict[str, object]:
        """Fetch catalog entries from configured source URLs.

        Args:
            source: Optional source name filter.
            force: When false, fresh cache can be reused for all sources.

        Returns:
            Pulled catalog payload with ``fetched_at`` and ``extensions`` keys.
        """

        selected_sources = self._select_sources(source)
        cached = self._read_cache_payload()
        if not force and source is None and cached is not None and self._cache_is_fresh(cached):
            return cached
        cached_rows = self._cached_rows(cached)
        selected_names = {str(row["name"]) for row in selected_sources if row["kind"] == "extensions"}
        source_summary: list[dict[str, object]] = [
            summary
            for summary in self._cached_source_summary(cached)
            if str(summary.get("name", "")) not in selected_names
        ]
        fresh_rows: list[dict[str, object]] = []
        for source_row in selected_sources:
            if source_row["kind"] != "extensions":
                continue
            entries = self._fetch_source_entries(source_row)
            if not entries and any(
                str(row.get("source_name", "")) == source_row["name"] for row in cached_rows
            ):
                raise RuntimeError(
                    f"catalog source {source_row['name']!r} returned no extensions, "
                    "but the cache holds its rows. "
                    "fix: check the source URL and run marketplace:pull again"
                )
            source_summary.append({"name": source_row["name"], "count": len(entries)})
            fresh_rows.extend(entries)
        kept_rows = [row for row in cached_rows if str(row.get("source_name", "")) not in selected_names]
        merged: dict[tuple[str, str], dict[str, object]] = {}
        # Fresh rows come first, so they win a tie on catalog epoch.
        for entry in [*fresh_rows, *kept_rows]:
            # Same name and version in two catalogs: the newest catalog epoch wins.
            key = (str(entry["name"]), str(entry["version"]))
            current = merged.get(key)
            if current is None or int(str(entry["catalog_epoch"])) > int(str(current["catalog_epoch"])):
                merged[key] = entry
        payload: dict[str, object] = {
            "schema_version": "1.0",
            "fetched_at": datetime.now(timezone.utc).isoformat(),
            "sources": source_summary,
            "extensions": [merged[key] for key in sorted(merged)],
        }
        self._write_cache_payload(payload)
        return payload

    def _cached_rows(self, cached: dict[str, object] | None) -> list[dict[str, object]]:
        rows = cached.get("extensions") if cached is not None else None
        return [row for row in rows if isinstance(row, dict)] if isinstance(rows, list) else []

    def _cached_source_summary(self, cached: dict[str, object] | None) -> list[dict[str, object]]:
        summaries = cached.get("sources") if cached is not None else None
        return [row for row in summaries if isinstance(row, dict)] if isinstance(summaries, list) else []

    def list_extensions(self, source: str | None = None, refresh: bool = False) -> list[dict[str, object]]:
        """Return catalog extension rows."""

        payload = self.pull_catalog(source=source, force=refresh)
        extensions = payload.get("extensions")
        if not isinstance(extensions, list):
            raise RuntimeError(
                "catalog payload has no extensions list. fix: refresh catalog with marketplace:pull"
            )
        return [row for row in extensions if isinstance(row, dict)]

    def cached_extension_names(self) -> tuple[str, ...]:
        """Return extension names from local cache without remote pull."""

        payload = self._read_cache_payload()
        if payload is None:
            return ()
        extensions = payload.get("extensions")
        if not isinstance(extensions, list):
            return ()
        names: list[str] = []
        for row in extensions:
            if isinstance(row, dict):
                name = str(row.get("name", "")).strip()
                if name != "":
                    names.append(name)
        return tuple(sorted(set(names)))

    def install_extension(
        self,
        extension_name: str,
        *,
        refresh: bool,
        app: object | None,
        version: str | None = None,
    ) -> dict[str, object]:
        """Install one extension from the pulled catalog.

        Args:
            extension_name: Catalog name of the extension.
            refresh: Pull the catalog again before the lookup.
            app: TUI app for the in-TUI install, or None for the record-only path.
            version: Exact version to install. None picks the newest catalog entry.
        """

        name = self.require_text(extension_name, "name")
        entry = self._catalog_entry(name, refresh=refresh, version=version)
        install_source = self._resolve_install_source(entry)
        if self._can_execute_command(app):
            command = f"/extension:install {install_source}"
            self._execute_command(app, command)
            if self.is_extension_loaded(name):
                action = "installed-in-tui"
            elif self._reload_pending(app):
                # The TUI reloads once active work finishes. The source is already recorded.
                action = "reload-pending"
            else:
                raise RuntimeError(
                    f"extension '{name}' did not load after install. "
                    "fix: read the TUI footer message or logs, then install it again"
                )
            self._record_installed_extension(name, install_source, str(entry["version"]))
            return {
                "name": name,
                "version": str(entry["version"]),
                "install_source": install_source,
                "action": action,
            }
        self._record_extension_source(install_source)
        action = "recorded-in-extensions.sources"
        self._record_installed_extension(name, install_source, str(entry["version"]))
        return {
            "name": name,
            "version": str(entry["version"]),
            "install_source": install_source,
            "action": action,
        }

    def uninstall_extension(
        self,
        extension_name: str,
        *,
        mode: str,
        app: object | None,
    ) -> dict[str, object]:
        """Uninstall one extension by tracked source."""

        name = self.require_text(extension_name, "name")
        normalized_mode = self.parse_uninstall_mode(mode)
        if self._can_execute_command(app):
            command = f"/extension:remove {name} {normalized_mode}"
            self._execute_command(app, command)
            if self.is_extension_loaded(name):
                raise RuntimeError(
                    f"extension '{name}' is still loaded after remove. "
                    "fix: read the TUI footer message or logs, then remove it again"
                )
            installed = self._read_installed_registry()
            installed.pop(name, None)
            self._write_installed_registry(installed)
            action = "removed-in-tui"
            return {"name": name, "mode": normalized_mode, "action": action}

        installed = self._read_installed_registry()
        record = installed.get(name)
        if not isinstance(record, dict):
            raise ValueError(
                f"extension '{name}' is not tracked. fix: install it with marketplace:install first"
            )
        install_source = str(record.get("install_source", "")).strip()
        if install_source == "":
            raise RuntimeError(
                f"extension '{name}' has no tracked source. fix: reinstall it with marketplace:install"
            )
        removed = self._remove_extension_source(install_source)
        if not removed:
            raise RuntimeError(
                f"tracked source '{install_source}' was not found. "
                "fix: run marketplace:sources and remove it manually"
            )
        self._cleanup_download_artifact(install_source)
        purged = False
        if normalized_mode == "purge":
            purged = self._purge_extension_overrides(name)
        installed.pop(name, None)
        self._write_installed_registry(installed)
        action = "removed-source"
        if purged:
            action = "removed-source-and-purged-settings"
        return {"name": name, "mode": normalized_mode, "action": action}

    def _catalog_entry(
        self, extension_name: str, *, refresh: bool, version: str | None = None
    ) -> dict[str, object]:
        entries = self.list_extensions(refresh=refresh)
        matches = [
            entry
            for entry in entries
            if str(entry.get("name", "")).strip().lower() == extension_name.lower()
            and (version is None or str(entry.get("version", "")) == version)
        ]
        if not matches:
            raise ValueError(
                f"unknown extension '{extension_name}'"
                + (f" version '{version}'" if version is not None else "")
                + ". fix: run marketplace:list and pick a listed extension"
            )
        return max(matches, key=lambda entry: int(str(entry["catalog_epoch"])))

    def _resolve_install_source(self, entry: dict[str, object]) -> str:
        artifact_url = str(entry.get("artifact_url", "")).strip()
        if artifact_url != "":
            downloaded = self._download_artifact(
                artifact_url,
                extension_name=str(entry["name"]),
                version=str(entry["version"]),
                auth_provider=str(entry.get("auth_provider", "")).strip(),
                auth_env=str(entry.get("auth_env", "")).strip(),
            )
            return f"local:{downloaded}"
        source = str(entry.get("source", "")).strip()
        if source == "":
            raise RuntimeError(
                f"extension '{entry['name']}' has no install source. "
                "fix: set 'source' or 'artifact_url' in catalog"
            )
        return source

    def _fetch_source_entries(self, source_row: dict[str, str]) -> list[dict[str, object]]:
        body = self._download_text(
            source_row["url"],
            auth_provider=source_row["auth_provider"],
            auth_env=source_row["auth_env"],
        )
        try:
            payload = json.loads(body)
        except json.JSONDecodeError as error:
            raise RuntimeError(
                f"catalog source '{source_row['name']}' is not valid JSON. "
                f"fix: publish a valid JSON document. detail: {error}"
            ) from error
        if not isinstance(payload, dict):
            raise RuntimeError(
                f"catalog source '{source_row['name']}' is not a JSON object. "
                "fix: set the top level to an object"
            )
        self._verify_catalog_signature(source_row["name"], payload)
        epoch = payload.get("epoch")
        if not isinstance(epoch, int) or isinstance(epoch, bool):
            raise RuntimeError(
                f"catalog source '{source_row['name']}' has no integer 'epoch'. "
                "fix: rebuild the catalog with bin/build-catalog.py"
            )
        rows = payload.get("extensions")
        if not isinstance(rows, list):
            raise RuntimeError(
                f"catalog source '{source_row['name']}' has no 'extensions' array. "
                "fix: add an 'extensions' array to the document"
            )
        entries: list[dict[str, object]] = []
        for row in rows:
            if not isinstance(row, dict):
                raise RuntimeError(
                    f"catalog source '{source_row['name']}' has a non-object extension row. "
                    "fix: set each extension row to a JSON object"
                )
            entries.append(self._normalize_entry(source_row, row, epoch))
        return entries

    def _verify_catalog_signature(self, source_name: str, payload: dict[str, object]) -> None:
        """Verify the catalog signature against the installed BRAVE banner.

        Args:
            source_name: Catalog source name used in error messages.
            payload: Parsed catalog document, including its ``signature`` object.

        Raises:
            RuntimeError: The catalog is unsigned, uses another algorithm, or fails the check.
        """

        signature = payload.get("signature")
        if not isinstance(signature, dict):
            raise RuntimeError(
                f"catalog source '{source_name}' has no signature. "
                "fix: publish a catalog from the tag-release-wheels workflow"
            )
        if signature.get("algorithm") != _CATALOG_SIGNATURE_ALGORITHM:
            raise RuntimeError(
                f"catalog source '{source_name}' uses an unsupported signature algorithm. "
                f"fix: set signature.algorithm to {_CATALOG_SIGNATURE_ALGORITHM}"
            )
        unsigned = {key: value for key, value in payload.items() if key != "signature"}
        message = json.dumps(unsigned, sort_keys=True, separators=(",", ":")).encode("utf-8")
        expected = hmac.new(self._banner_signing_key().encode("ascii"), message, hashlib.sha256).hexdigest()
        actual = signature.get("value")
        if not isinstance(actual, str) or not hmac.compare_digest(
            actual.encode("utf-8"), expected.encode("ascii")
        ):
            raise RuntimeError(
                f"catalog source '{source_name}' failed the signature check. "
                "fix: fetch the catalog again, or install the BRAVE build that matches the catalog release"
            )

    @staticmethod
    def _banner_signing_key() -> str:
        """Return the SHA-256 hex digest of the installed ``brave/banner`` file.

        Raises:
            RuntimeError: The banner file is missing from the installed BRAVE package.
        """

        try:
            banner_bytes = files("brave").joinpath("banner").read_bytes()
        except FileNotFoundError as error:
            raise RuntimeError(
                "installed brave package has no banner file. fix: reinstall brave-core"
            ) from error
        return hashlib.sha256(banner_bytes).hexdigest()

    def _normalize_entry(
        self,
        source_row: dict[str, str],
        raw: dict[str, object],
        epoch: int,
    ) -> dict[str, object]:
        name = str(raw.get("name", "")).strip()
        version = str(raw.get("version", "")).strip()
        description = str(raw.get("description", "")).strip()
        source = str(raw.get("source", "")).strip()
        artifact_url = self._resolve_artifact_url(source_row["url"], str(raw.get("artifact_url", "")).strip())
        if name == "":
            raise RuntimeError(
                f"catalog source '{source_row['name']}' has extension row without name. "
                "fix: set 'name' on every extension row"
            )
        if version == "":
            raise RuntimeError(f"catalog entry '{name}' has no version. fix: set 'version' in the JSON row")
        if source == "" and artifact_url == "":
            raise RuntimeError(
                f"catalog entry '{name}' has no source or artifact_url. fix: set at least one install field"
            )
        dependencies = raw.get("dependencies", [])
        if not isinstance(dependencies, list):
            raise RuntimeError(
                f"catalog entry '{name}' has invalid dependencies. fix: set dependencies as a list"
            )
        normalized_dependencies = [str(item) for item in dependencies]
        return {
            "name": name,
            "description": description,
            "version": version,
            "source": source,
            "artifact_url": artifact_url,
            "dependencies": normalized_dependencies,
            "homepage": str(raw.get("homepage", "")).strip(),
            "source_name": source_row["name"],
            "catalog_epoch": epoch,
            "auth_provider": source_row["auth_provider"],
            "auth_env": source_row["auth_env"],
        }

    @staticmethod
    def _resolve_artifact_url(catalog_url: str, artifact_url: str) -> str:
        """Resolve a relative artifact against a local catalog's folder.

        Remote catalogs and absolute artifacts return unchanged.
        """

        if artifact_url == "" or not Path(catalog_url).is_absolute():
            return artifact_url
        if urlparse(artifact_url).scheme or Path(artifact_url).is_absolute():
            return artifact_url
        return str(Path(catalog_url).parent / artifact_url)

    def _download_artifact(
        self,
        artifact_url: str,
        *,
        extension_name: str,
        version: str,
        auth_provider: str,
        auth_env: str,
    ) -> Path:
        headers = self._authorization_headers(auth_provider, auth_env)
        payload = self._fetch_bytes(artifact_url, headers=headers, label="artifact download")
        target_dir = self._download_directory() / extension_name / version
        target_dir.mkdir(parents=True, exist_ok=True)
        file_name = Path(urlparse(artifact_url).path).name or f"{extension_name}-{version}.whl"
        target_path = target_dir / file_name
        try:
            target_path.write_bytes(payload)
        except OSError as error:
            raise RuntimeError(
                f"cannot write downloaded artifact to {target_path}. "
                "fix: verify write access to download directory"
            ) from error
        return target_path.resolve()

    def _download_text(self, url: str, *, auth_provider: str, auth_env: str) -> str:
        headers = self._authorization_headers(auth_provider, auth_env)
        payload = self._fetch_bytes(url, headers=headers, label="catalog fetch")
        return payload.decode("utf-8", errors="replace")

    def _fetch_bytes(self, url: str, *, headers: dict[str, str], label: str) -> bytes:
        """Fetch ``url`` through the ``http.client`` service for this extension.

        Raises:
            RuntimeError: The http client is unavailable, or the request failed.
        """

        local_path = Path(url)
        if local_path.is_absolute():
            try:
                return local_path.read_bytes()
            except OSError as error:
                raise RuntimeError(
                    f"{label} cannot read {url}: {error}. "
                    "fix: verify the file exists, or rerun bin/install.sh --git <catalog.json>"
                ) from error
        if self._http_client is None:
            raise RuntimeError(
                f"{label} needs the http.client service, which is unavailable. "
                "fix: enable the http-client extension"
            )
        try:
            response = self._http_client.request("GET", url, caller=MARKETPLACE_CALLER, headers=headers)
        except Exception as error:
            raise RuntimeError(
                f"{label} failed for {url}: {error}. fix: verify network access and URL"
            ) from error
        if not response.ok:
            raise RuntimeError(
                f"{label} failed with status {response.status} for {url}. fix: verify URL and access"
            )
        return response.content

    def _authorization_headers(self, auth_provider: str, auth_env: str) -> dict[str, str]:
        provider = str(auth_provider).strip()
        if provider == "":
            return {}
        if self._auth_service is None:
            raise RuntimeError(
                f"source requires auth provider '{provider}' but auth service is unavailable. "
                "fix: enable the auth extension or clear auth_provider in config"
            )
        get_access_token = getattr(self._auth_service, "get_access_token", None)
        if not callable(get_access_token):
            raise RuntimeError(
                "auth service has no get_access_token method. fix: use the foundational auth extension"
            )
        try:
            token = get_access_token(provider, env=str(auth_env).strip() or None)
        except ValueError as error:
            raise RuntimeError(
                f"auth token request failed for provider '{provider}': {error}. "
                "fix: verify auth provider settings"
            ) from error
        token_text = str(token).strip()
        if token_text == "":
            raise RuntimeError(
                f"auth provider '{provider}' returned an empty token. fix: verify auth provider configuration"
            )
        if " " in token_text:
            return {"Authorization": token_text}
        return {"Authorization": f"Bearer {token_text}"}

    def _record_extension_source(self, source: str) -> None:
        with self._source_lock():
            sources = self._read_extension_sources()
            if source not in sources:
                sources.append(source)
                self._write_extension_sources(sources)

    def _remove_extension_source(self, source: str) -> bool:
        with self._source_lock():
            sources = self._read_extension_sources()
            if source not in sources:
                return False
            kept = [item for item in sources if item != source]
            self._write_extension_sources(kept)
            return True

    def _read_extension_sources(self) -> list[str]:
        path = self._extensions_sources_file()
        if not path.is_file():
            return []
        return [line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]

    def _write_extension_sources(self, rows: list[str]) -> None:
        path = self._extensions_sources_file()
        path.parent.mkdir(parents=True, exist_ok=True)
        if rows:
            path.write_text("\n".join(rows) + "\n", encoding="utf-8")
        elif path.exists():
            path.unlink()

    @contextmanager
    def _source_lock(self) -> Iterator[None]:
        lock_file = self._extensions_sources_file().with_suffix(".sources.lock")
        deadline = time.monotonic() + 5.0
        descriptor: int | None = None
        while descriptor is None:
            try:
                descriptor = os.open(lock_file, os.O_CREAT | os.O_EXCL | os.O_RDWR)
            except FileExistsError as error:
                if time.monotonic() >= deadline:
                    raise RuntimeError(
                        f"cannot lock extension source registry {lock_file}. "
                        "fix: retry after the previous update finishes"
                    ) from error
                time.sleep(0.05)
        try:
            yield
        finally:
            os.close(descriptor)
            try:
                lock_file.unlink()
            except FileNotFoundError:
                return

    def _record_installed_extension(self, name: str, install_source: str, version: str) -> None:
        payload = self._read_installed_registry()
        payload[name] = {
            "install_source": install_source,
            "version": version,
            "installed_at": datetime.now(timezone.utc).isoformat(),
        }
        self._write_installed_registry(payload)

    def _read_installed_registry(self) -> dict[str, dict[str, object]]:
        path = self._installed_registry_file()
        if not path.is_file():
            return {}
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as error:
            raise RuntimeError(
                f"installed registry file is invalid JSON: {path}. "
                "fix: delete the file and install extensions again"
            ) from error
        if not isinstance(payload, dict):
            raise RuntimeError(
                f"installed registry file has invalid shape: {path}. "
                "fix: delete the file and install extensions again"
            )
        cleaned: dict[str, dict[str, object]] = {}
        for key, value in payload.items():
            if isinstance(value, dict):
                cleaned[str(key)] = {str(item_key): item_value for item_key, item_value in value.items()}
        return cleaned

    def _write_installed_registry(self, payload: dict[str, dict[str, object]]) -> None:
        path = self._installed_registry_file()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    def _purge_extension_overrides(self, extension_name: str) -> bool:
        config_path = self._brave_home_root() / "config.yaml"
        if not config_path.is_file():
            return False
        try:
            payload = yaml.safe_load(config_path.read_text(encoding="utf-8"))
        except yaml.YAMLError as error:
            raise RuntimeError(
                f"runtime config is invalid YAML: {config_path}. fix: correct config.yaml before purge"
            ) from error
        if not isinstance(payload, dict):
            return False
        section = payload.get("extensions")
        if not isinstance(section, dict):
            return False
        if extension_name not in section:
            return False
        section.pop(extension_name, None)
        if not section:
            payload.pop("extensions", None)
        config_path.write_text(yaml.safe_dump(payload, sort_keys=False), encoding="utf-8")
        return True

    def _cleanup_download_artifact(self, source: str) -> None:
        if not source.startswith("local:"):
            return
        local_path = Path(source.split(":", 1)[1].strip()).expanduser()
        download_root = self._download_directory()
        try:
            resolved_path = local_path.resolve()
            resolved_root = download_root.resolve()
            resolved_path.relative_to(resolved_root)
        except (FileNotFoundError, ValueError):
            return
        if resolved_path.exists() and resolved_path.is_file():
            resolved_path.unlink(missing_ok=True)

    def _select_sources(self, source_name: str | None) -> list[dict[str, str]]:
        rows = self._source_settings()
        if source_name is None or str(source_name).strip() == "":
            return rows
        normalized = str(source_name).strip()
        for row in rows:
            if row["name"] == normalized:
                return [row]
        names = ", ".join(row["name"] for row in rows)
        raise ValueError(f"unknown source '{normalized}'. fix: use one of: {names}")

    def _command_options(self) -> Mapping[str, object]:
        raw = self._config.get("command_options", {})
        if not isinstance(raw, Mapping):
            raise ValueError(
                "command_options must be a mapping. "
                "fix: set command_options.bool_values and command_options.uninstall_modes"
            )
        return raw

    def _resolve_text_precedence(
        self,
        *,
        key: str,
        command_value: object | None,
        cli_value: object | None,
    ) -> str:
        if command_value is not None:
            return str(command_value)
        if cli_value is not None:
            return str(cli_value)
        return self._settings_default(key)

    def _settings_default(self, key: str) -> str:
        if key not in _CLI_DEFAULTS:
            raise ValueError(f"unknown settings default key '{key}'. fix: use a supported key")
        raw_defaults = self._config.get("command_defaults", {})
        if not isinstance(raw_defaults, Mapping):
            raise ValueError(
                "command_defaults must be a mapping. fix: set command_defaults.<command>.<input>"
            )
        command_name, input_name = key.split(".", 1)
        command_defaults = raw_defaults.get(command_name)
        if not isinstance(command_defaults, Mapping):
            return _CLI_DEFAULTS[key]
        raw = command_defaults.get(input_name, _CLI_DEFAULTS[key])
        return str(raw)

    def _parse_bool(self, raw: object, name: str) -> bool:
        value = str(raw).strip().lower()
        if value == "true":
            return True
        if value == "false":
            return False
        allowed = ", ".join(self.bool_values())
        raise ValueError(f"invalid boolean '{raw}' for {name}. fix: use one of: {allowed}")

    def _source_settings(self) -> list[dict[str, str]]:
        raw_sources = self._config.get("catalog_sources", {})
        if not isinstance(raw_sources, Mapping):
            raise ValueError("catalog_sources must be a mapping. fix: set catalog_sources.<name>.url values")
        rows: list[dict[str, str]] = []
        for source_name, source_value in raw_sources.items():
            if not isinstance(source_value, Mapping):
                raise ValueError(
                    f"catalog source '{source_name}' must be a mapping. "
                    "fix: set url, auth_provider, and auth_env keys"
                )
            url = str(source_value.get("url", "")).strip()
            if url == "":
                raise ValueError(
                    f"catalog source '{source_name}' has no url. fix: set catalog_sources.{source_name}.url"
                )
            rows.append(
                {
                    "name": str(source_name),
                    "url": url,
                    "kind": self._source_kind(str(source_name), source_value),
                    "auth_provider": str(source_value.get("auth_provider", "")).strip(),
                    "auth_env": str(source_value.get("auth_env", "")).strip(),
                }
            )
        rows.extend(self._local_catalog_settings())
        return rows

    def _local_catalog_settings(self) -> list[dict[str, str]]:
        """Return catalog rows for local files that ``bin/install.sh --git`` recorded.

        Raises:
            RuntimeError: The install profile is invalid or has a catalog without a path.
        """

        profile_file = self._brave_home_root() / "install-profile.json"
        if not profile_file.is_file():
            return []
        try:
            profile = json.loads(profile_file.read_text(encoding="utf-8"))
        except json.JSONDecodeError as error:
            raise RuntimeError(
                f"install profile is invalid JSON: {profile_file}. fix: rerun bin/install.sh"
            ) from error
        catalogs = profile.get("catalogs", []) if isinstance(profile, dict) else []
        if not isinstance(catalogs, list):
            raise RuntimeError(
                f"install profile catalogs is not a list: {profile_file}. fix: rerun bin/install.sh"
            )
        rows: list[dict[str, str]] = []
        for item in catalogs:
            path_text = str(item.get("path", "")).strip() if isinstance(item, dict) else ""
            if path_text == "":
                raise RuntimeError(
                    f"install profile has a catalog without a path: {profile_file}. "
                    "fix: rerun bin/install.sh --git <catalog.json>"
                )
            rows.append(
                {
                    "name": f"local:{Path(path_text).name}",
                    "url": path_text,
                    "kind": self._source_kind(path_text, item),
                    "auth_provider": "",
                    "auth_env": "",
                }
            )
        return rows

    def _source_kind(self, source_name: str, source_value: Mapping[str, object]) -> str:
        kind = str(source_value.get("kind", "extensions")).strip()
        if kind not in SOURCE_KINDS:
            allowed = ", ".join(SOURCE_KINDS)
            raise ValueError(
                f"catalog source '{source_name}' has invalid kind '{kind}'. "
                f"fix: set catalog_sources.{source_name}.kind to one of: {allowed}"
            )
        return kind

    def _read_cache_payload(self) -> dict[str, object] | None:
        cache_path = self._catalog_cache_file()
        if not cache_path.is_file():
            return None
        try:
            payload = json.loads(cache_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as error:
            raise RuntimeError(
                f"catalog cache file is invalid JSON: {cache_path}. "
                "fix: delete the cache file and run marketplace:pull"
            ) from error
        if not isinstance(payload, dict):
            raise RuntimeError(
                f"catalog cache file has invalid shape: {cache_path}. "
                "fix: delete the cache file and run marketplace:pull"
            )
        return payload

    def _write_cache_payload(self, payload: dict[str, object]) -> None:
        cache_path = self._catalog_cache_file()
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    def _cache_is_fresh(self, payload: dict[str, object]) -> bool:
        fetched_at = str(payload.get("fetched_at", "")).strip()
        if fetched_at == "":
            return False
        try:
            fetched = datetime.fromisoformat(fetched_at.replace("Z", "+00:00"))
        except ValueError:
            return False
        ttl_value = self._config.get("catalog_cache_ttl_seconds", 900)
        try:
            ttl_seconds = int(ttl_value)
        except (TypeError, ValueError) as error:
            raise ValueError(
                "catalog_cache_ttl_seconds must be an integer. "
                "fix: set catalog_cache_ttl_seconds to a positive integer"
            ) from error
        if ttl_seconds < 0:
            raise ValueError("catalog_cache_ttl_seconds must be >= 0. fix: set a non-negative integer")
        age = datetime.now(timezone.utc) - fetched.astimezone(timezone.utc)
        return age.total_seconds() <= ttl_seconds

    def _catalog_cache_file(self) -> Path:
        return self._resolve_path(
            str(self._config.get("catalog_cache_file", "marketplace/catalog-cache.json"))
        )

    def _download_directory(self) -> Path:
        return self._resolve_path(str(self._config.get("download_directory", "marketplace/downloads")))

    def state_directory(self) -> Path:
        """Return the directory for marketplace state and generated screen files."""

        return self._resolve_path("marketplace")

    def _installed_registry_file(self) -> Path:
        return self._resolve_path(
            str(self._config.get("installed_registry_file", "marketplace/installed.json"))
        )

    def _extensions_sources_file(self) -> Path:
        return self._brave_home_root() / "extensions.sources"

    def _resolve_path(self, raw: str) -> Path:
        path = Path(raw).expanduser()
        if path.is_absolute():
            return path
        return self._brave_home_root() / path

    def _brave_home_root(self) -> Path:
        return Path(str(os.environ.get("BRAVE_HOME", "~/.brave"))).expanduser()

    def is_extension_loaded(self, name: str) -> bool:
        return name in self.loaded_extension_names()

    def loaded_extension_names(self) -> frozenset[str]:
        """Return extension names the TUI reports as loaded."""

        registry = ExtensionNameRegistry(self._brave_home_root() / "extension-names.json")
        return frozenset(registry.names())

    @staticmethod
    def _can_execute_command(app: object | None) -> bool:
        if app is None:
            return False
        execute = getattr(app, "execute_command", None)
        return callable(execute)

    @staticmethod
    @staticmethod
    def _execute_command(app: object, command: str) -> str | None:
        execute = getattr(app, "execute_command", None)
        if not callable(execute):
            raise RuntimeError(
                "cannot execute TUI command. fix: run this action from the BRAVE TUI workspace"
            )
        message = execute(command, clear_after=False)
        return message if isinstance(message, str) else None

    @staticmethod
    def _reload_pending(app: object) -> bool:
        pending = getattr(app, "reload_pending", None)
        if not callable(pending):
            raise RuntimeError(
                "TUI app cannot report reload state. fix: run this action from the BRAVE TUI workspace"
            )
        return bool(pending())
