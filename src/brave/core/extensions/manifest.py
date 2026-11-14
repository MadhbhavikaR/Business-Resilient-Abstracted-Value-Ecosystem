"""Declarative description of an extension loaded from its config file."""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

import yaml

from brave.core.exceptions.invalid_manifest_error import InvalidManifestError
from brave.core.extensions.dependency import ExtensionDependency


@dataclass(frozen=True)
class ExtensionManifest:
    """Parsed and validated declaration of one extension."""

    KNOWN_KEYS = {
        "name",
        "description",
        "version",
        "entry_point",
        "sdk",
        "dependencies",
        "capabilities",
        "required_capabilities",
        "input_types",
        "output_types",
        "constraints",
        "import_paths",
    }

    name: str
    description: str = ""
    version: str = "0.1.0"
    entry_point: str = ""
    sdk: str = ""
    dependencies: tuple[str, ...] = ()
    dependency_specs: tuple[ExtensionDependency, ...] = ()
    capabilities: tuple[str, ...] = ()
    required_capabilities: tuple[str, ...] = ()
    input_types: tuple[str, ...] = ()
    output_types: tuple[str, ...] = ()
    constraints: dict[str, Any] = field(default_factory=dict)
    import_paths: tuple[str, ...] = ()
    source_path: Path | None = None

    @staticmethod
    def _as_str_tuple(value: Any, key: str) -> tuple[str, ...]:
        if value is None:
            return ()
        items_ok = isinstance(value, (list, tuple)) and all(
            isinstance(item, str) and item.strip() for item in value
        )
        if not items_ok:
            raise InvalidManifestError(f"manifest field '{key}' must be a list of non-empty strings")
        return tuple(item.strip() for item in value)

    @staticmethod
    def _dependencies(value: Any) -> tuple[ExtensionDependency, ...]:
        if value is None:
            return ()
        if not isinstance(value, (list, tuple)):
            raise InvalidManifestError("manifest field 'dependencies' must be a list of dependency entries")
        return tuple(ExtensionDependency.from_value(item) for item in value)

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> ExtensionManifest:
        if not isinstance(data, dict):
            raise InvalidManifestError("manifest document must be a mapping")
        unknown = sorted(set(data) - cls.KNOWN_KEYS)
        if unknown:
            raise InvalidManifestError(f"unknown manifest fields: {', '.join(unknown)}")

        name = data.get("name")
        if not isinstance(name, str) or not name.strip():
            raise InvalidManifestError("manifest 'name' must be a non-empty string")

        description = data.get("description", "")
        if not isinstance(description, str):
            raise InvalidManifestError("manifest 'description' must be a string")

        version = data.get("version", "0.1.0")
        if not isinstance(version, str) or not version.strip():
            raise InvalidManifestError("manifest 'version' must be a non-empty string")

        entry_point = data.get("entry_point", "")
        if not isinstance(entry_point, str):
            raise InvalidManifestError("manifest 'entry_point' must be a string")

        sdk = data.get("sdk", "")
        if not isinstance(sdk, str):
            raise InvalidManifestError("manifest 'sdk' must be a string")

        constraints = data.get("constraints") or {}
        if not isinstance(constraints, dict) or not all(isinstance(k, str) for k in constraints):
            raise InvalidManifestError("manifest 'constraints' must be a mapping with string keys")

        dependency_specs = cls._dependencies(data.get("dependencies"))
        return cls(
            name=name,
            description=description.strip(),
            version=version,
            entry_point=entry_point,
            sdk=sdk.strip(),
            dependencies=tuple(dependency.name for dependency in dependency_specs),
            dependency_specs=dependency_specs,
            capabilities=cls._as_str_tuple(data.get("capabilities"), "capabilities"),
            required_capabilities=cls._as_str_tuple(
                data.get("required_capabilities"), "required_capabilities"
            ),
            input_types=cls._as_str_tuple(data.get("input_types"), "input_types"),
            output_types=cls._as_str_tuple(data.get("output_types"), "output_types"),
            constraints=dict(constraints),
            import_paths=cls._as_str_tuple(data.get("import_paths"), "import_paths"),
        )

    @classmethod
    def from_file(cls, path: str | Path) -> ExtensionManifest:
        file = Path(path)
        if not file.is_file():
            raise FileNotFoundError(f"manifest file not found: {file}")

        suffix = file.suffix.lower()
        text = file.read_text(encoding="utf-8")
        if suffix in (".yaml", ".yml"):
            data = yaml.safe_load(text)
        elif suffix == ".json":
            data = json.loads(text)
        else:
            raise InvalidManifestError(f"unsupported manifest format: {suffix}")

        if data is None:
            raise InvalidManifestError(f"manifest file is empty: {file}")
        manifest = cls.from_dict(data)
        return replace(manifest, source_path=file)

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "version": self.version,
            "entry_point": self.entry_point,
            **({"sdk": self.sdk} if self.sdk else {}),
            "dependencies": [dependency.as_dict() for dependency in self.dependency_specs],
            "capabilities": list(self.capabilities),
            "required_capabilities": list(self.required_capabilities),
            "input_types": list(self.input_types),
            "output_types": list(self.output_types),
            "constraints": dict(self.constraints),
            "import_paths": list(self.import_paths),
        }
