"""Registry of discovered extension manifests."""

from __future__ import annotations

from brave.core.exceptions.extension_not_found_error import ExtensionNotFoundError
from brave.core.extensions.manifest import ExtensionManifest


class ExtensionRegistry:
    """Stores extension manifests and answers lookup queries.

    Manifests are registered by name; duplicates are rejected with
    ValueError. Lookup by unknown name raises ExtensionNotFoundError.
    ``with_capability`` returns the manifests providing a capability in
    registration order, and ``missing_dependencies`` reports which declared
    dependencies of an extension are not registered yet (declaration
    order).
    """

    def __init__(self) -> None:
        self._manifests: dict[str, ExtensionManifest] = {}

    def register(self, manifest: ExtensionManifest) -> None:
        """Store a manifest; duplicate names are rejected."""
        if not isinstance(manifest, ExtensionManifest):
            raise TypeError("manifest must be an instance of ExtensionManifest")
        if manifest.name in self._manifests:
            raise ValueError(f"extension '{manifest.name}' is already registered")
        self._manifests[manifest.name] = manifest

    def get(self, name: str) -> ExtensionManifest:
        """Manifest registered under the given name."""
        try:
            return self._manifests[name]
        except KeyError:
            raise ExtensionNotFoundError(f"extension '{name}' is not registered") from None

    def remove(self, name: str) -> bool:
        """Remove manifest by name; return True when one existed."""
        if name in self._manifests:
            self._manifests.pop(name)
            return True
        return False

    def has(self, name: str) -> bool:
        """Whether an extension with the given name is registered."""
        return name in self._manifests

    @property
    def names(self) -> tuple[str, ...]:
        """Registered extension names in registration order."""
        return tuple(self._manifests)

    def with_capability(self, capability: str) -> tuple[ExtensionManifest, ...]:
        """Manifests providing the given capability, in registration order."""
        return tuple(
            manifest for manifest in self._manifests.values() if capability in manifest.capabilities
        )

    def missing_dependencies(self, name: str) -> tuple[str, ...]:
        """Declared dependencies of an extension that are not registered yet."""
        manifest = self.get(name)
        return tuple(dep for dep in manifest.dependencies if dep not in self._manifests)
