"""Check that top-level packages under src/ use the extension's name as a prefix."""

from __future__ import annotations

from pathlib import Path

from brave_core_sdk.extension_cli.diagnostic import ERROR, Diagnostic


class PackageNamespaceChecker:
    """Report top-level modules and packages whose names can collide with framework packages."""

    def check(self, root: Path, extension_name: str) -> list[Diagnostic]:
        """Return one error per top-level name that does not start with the extension name."""
        src = root / "src"
        if not src.is_dir() or not extension_name:
            return []
        prefix = extension_name.replace("-", "_")
        diagnostics: list[Diagnostic] = []
        for entry in sorted(src.iterdir()):
            if entry.name.endswith(".egg-info"):
                diagnostics.append(
                    Diagnostic(
                        severity=ERROR,
                        file=f"src/{entry.name}",
                        field="-",
                        message="build artefact *.egg-info must not be inside src/",
                        fix=f"Delete src/{entry.name}; it is created by the build, not by the author.",
                    )
                )
                continue
            name = self._top_level_name(entry)
            if name is None or self._uses_prefix(name, prefix):
                continue
            diagnostics.append(
                Diagnostic(
                    severity=ERROR,
                    file=f"src/{entry.name}",
                    field="-",
                    message=(
                        f"top-level name '{name}' does not start with '{prefix}'; "
                        "it can collide with framework packages"
                    ),
                    fix=(
                        f"Rename src/{entry.name} to '{prefix}' or '{prefix}_<part>', "
                        "then update entry_point in extension.yaml to match."
                    ),
                )
            )
        return diagnostics

    @staticmethod
    def _top_level_name(entry: Path) -> str | None:
        if entry.is_dir() and not entry.name.startswith((".", "__")):
            return entry.name
        if entry.is_file() and entry.suffix == ".py":
            return entry.stem
        return None

    @staticmethod
    def _uses_prefix(name: str, prefix: str) -> bool:
        return name == prefix or name.startswith(f"{prefix}_")
