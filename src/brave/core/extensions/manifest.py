"""Declarative description of an extension loaded from its config file."""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

import yaml
from packaging.specifiers import InvalidSpecifier, SpecifierSet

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
        "tui_sdk",
        "dependencies",
        "capabilities",
        "required_capabilities",
        "input_types",
        "output_types",
        "constraints",
        "import_paths",
        "workflows",
    }

    name: str
    description: str = ""
    version: str = "0.1.0"
    entry_point: str = ""
    sdk: str = ""
    tui_sdk: str = ""
    dependencies: tuple[str, ...] = ()
    dependency_specs: tuple[ExtensionDependency, ...] = ()
    capabilities: tuple[str, ...] = ()
    required_capabilities: tuple[str, ...] = ()
    input_types: tuple[str, ...] = ()
    output_types: tuple[str, ...] = ()
    constraints: dict[str, Any] = field(default_factory=dict)
    import_paths: tuple[str, ...] = ()
    workflows: tuple[str, ...] = ()
    source_path: Path | None = None

    def resource_root(self) -> Path | None:
        """Directory that holds the extension's resources/ folder.

        Source checkouts keep resources/ next to extension.yaml. Installed wheels
        keep extension.yaml inside brave_ext_meta_<name>/ and resources/ one level up.
        Returns None when neither location has resources/ or the manifest has no path.
        """
        if self.source_path is None:
            return None
        manifest_dir = self.source_path.parent
        if (manifest_dir / "resources").is_dir():
            return manifest_dir
        if (manifest_dir.parent / "resources").is_dir():
            return manifest_dir.parent
        return None

    def workflow_files(self) -> tuple[Path, ...]:
        """Absolute paths of the declared workflow files.

        Raises:
            InvalidManifestError: If the manifest has no source path to resolve against.
        """
        if not self.workflows:
            return ()
        if self.source_path is None:
            raise InvalidManifestError(
                f"extension '{self.name}' declares workflows but has no manifest path. "
                "fix: load the manifest from a file"
            )
        return tuple((self.source_path.parent / relative).resolve() for relative in self.workflows)

    @staticmethod
    def _check_workflow_paths(paths: tuple[str, ...]) -> None:
        for relative in paths:
            parts = Path(relative).parts
            valid = (
                not Path(relative).is_absolute()
                and len(parts) == 2
                and parts[0] == "workflows"
                and parts[1] not in ("", ".", "..")
                and Path(relative).suffix.lower() in (".yaml", ".yml")
            )
            if not valid:
                raise InvalidManifestError(
                    f"manifest 'workflows' entry '{relative}' must be a file directly under "
                    "'workflows/' with a .yaml or .yml suffix. "
                    "fix: use a path such as 'workflows/get-running.yaml'"
                )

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

        tui_sdk = data.get("tui_sdk", "")
        if not isinstance(tui_sdk, str):
            raise InvalidManifestError("manifest 'tui_sdk' must be a string")
        try:
            SpecifierSet(tui_sdk.strip())
        except InvalidSpecifier as exc:
            raise InvalidManifestError(
                f"manifest 'tui_sdk' is not a PEP 440 version range: {tui_sdk!r}. "
                'fix: use a range such as ">=0.1,<0.2"'
            ) from exc

        constraints = data.get("constraints") or {}
        if not isinstance(constraints, dict) or not all(isinstance(k, str) for k in constraints):
            raise InvalidManifestError("manifest 'constraints' must be a mapping with string keys")

        dependency_specs = cls._dependencies(data.get("dependencies"))
        workflows = cls._as_str_tuple(data.get("workflows"), "workflows")
        cls._check_workflow_paths(workflows)
        return cls(
            name=name,
            description=description.strip(),
            version=version,
            entry_point=entry_point,
            sdk=sdk.strip(),
            tui_sdk=tui_sdk.strip(),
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
            workflows=workflows,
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
        for relative in manifest.workflows:
            if not (file.parent / relative).is_file():
                raise InvalidManifestError(
                    f"manifest 'workflows' entry '{relative}' does not exist next to {file.name}. "
                    "fix: add the file or remove the entry"
                )
        return replace(manifest, source_path=file)

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "version": self.version,
            "entry_point": self.entry_point,
            **({"sdk": self.sdk} if self.sdk else {}),
            **({"tui_sdk": self.tui_sdk} if self.tui_sdk else {}),
            "dependencies": [dependency.as_dict() for dependency in self.dependency_specs],
            "capabilities": list(self.capabilities),
            "required_capabilities": list(self.required_capabilities),
            "input_types": list(self.input_types),
            "output_types": list(self.output_types),
            "constraints": dict(self.constraints),
            "import_paths": list(self.import_paths),
            **({"workflows": list(self.workflows)} if self.workflows else {}),
        }
