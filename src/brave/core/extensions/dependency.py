"""Version-pinned dependency declaration for one extension prerequisite."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
import re
from typing import Any

from brave.core.exceptions.invalid_manifest_error import InvalidManifestError

_ALLOWED_SCHEMES = ("local", "git", "pypi", "zip")
_EXACT_VERSION_RE = re.compile(r"^\d+(?:\.\d+){1,2}$")


@dataclass(frozen=True)
class ExtensionDependency:
    """One extension dependency with exact version and optional source ref."""

    name: str
    version: str
    source: str | None = None

    @classmethod
    def from_value(cls, value: Any) -> "ExtensionDependency":
        """Build from either ``name==version`` or mapping form.

        Accepted forms:
        - ``"auth==1.0"``
        - ``{"name": "auth", "version": "1.0", "source": "local:../auth"}``
        """
        if isinstance(value, str):
            return cls._from_string(value)
        if isinstance(value, Mapping):
            return cls._from_mapping(value)
        raise InvalidManifestError("manifest field 'dependencies' entries must be strings or mappings")

    @staticmethod
    def _from_string(text: str) -> "ExtensionDependency":
        raw = text.strip()
        if "==" not in raw:
            raise InvalidManifestError("dependency string must use exact pin format '<name>==<version>'")
        name, _, version = raw.partition("==")
        return ExtensionDependency._build(name=name, version=version, source=None)

    @staticmethod
    def _from_mapping(data: Mapping[str, Any]) -> "ExtensionDependency":
        unknown = sorted(set(data) - {"name", "version", "source"})
        if unknown:
            raise InvalidManifestError("dependency mapping contains unknown fields: " + ", ".join(unknown))
        name = data.get("name")
        version = data.get("version")
        source = data.get("source")
        if not isinstance(name, str) or not name.strip():
            raise InvalidManifestError("dependency mapping requires non-empty 'name'")
        if not isinstance(version, str):
            raise InvalidManifestError("dependency mapping requires string 'version'")
        if source is not None and (not isinstance(source, str) or not source.strip()):
            raise InvalidManifestError("dependency mapping 'source' must be a non-empty string")
        return ExtensionDependency._build(name=name, version=version, source=source)

    @staticmethod
    def _build(name: str, version: str, source: str | None) -> "ExtensionDependency":
        normalized_name = name.strip()
        if not normalized_name:
            raise InvalidManifestError(
                "dependency name must not be empty. fix: write the pin as '<name>==<version>', "
                "for example 'catalog==1.0.0'"
            )
        normalized_version = version.strip()
        if normalized_version.startswith("=="):
            normalized_version = normalized_version[2:].strip()
        if not _EXACT_VERSION_RE.fullmatch(normalized_version):
            raise InvalidManifestError(
                "dependency version must be an exact dotted numeric value (for example 1.0.0)"
            )
        normalized_source = None
        if source is not None:
            normalized_source = source.strip()
            scheme, _, payload = normalized_source.partition(":")
            if scheme not in _ALLOWED_SCHEMES or not payload.strip():
                raise InvalidManifestError(
                    "dependency source must use one of local:<path>, git:<repo>, pypi:<package>, zip:<path>"
                )
        return ExtensionDependency(
            name=normalized_name,
            version=normalized_version,
            source=normalized_source,
        )

    def as_dict(self) -> dict[str, str]:
        """Serialized mapping form for manifest exports."""
        result = {"name": self.name, "version": self.version}
        if self.source:
            result["source"] = self.source
        return result
