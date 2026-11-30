"""Managed extension source installer helpers for TUI runtime."""

from __future__ import annotations

from pathlib import Path
import re
import shutil
import subprocess
import zipfile

from brave.core.extensions import discover_extensions
from brave.core.extensions.managed_venv import ManagedExtensionVenv
from brave_tui.tui_runtime_pkg.brave_tui_core_bridge import RuntimeCoreBridge


class ExtensionSourceInstaller:
    """Installs extension sources into managed runtime directories."""

    def __init__(
        self,
        managed_extensions_root: Path,
        core_bridge: RuntimeCoreBridge | None = None,
    ) -> None:
        self._managed_extensions_root = managed_extensions_root
        self._core_bridge = core_bridge or RuntimeCoreBridge()

    def install(self, source: str) -> str:
        kind, payload = self._parse_install_source(source)
        if self._is_registry_source(kind):
            return self._install_registry_source(source)

        target_dir = self._prepare_managed_target_dir(kind, payload)
        self._reset_target_dir(target_dir)
        self._install_managed_source(kind, payload, target_dir)
        self._ensure_manifest_present(target_dir)
        return self._managed_source_reference(target_dir)

    def _parse_install_source(self, source: str) -> tuple[str, str]:
        if ":" not in source:
            raise ValueError("extension source must use one of: local:<path>, pypi:<package>, or git:<url>")
        scheme, payload = source.split(":", 1)
        normalized = scheme.strip().lower()
        if normalized not in {"local", "git", "pypi"}:
            raise ValueError(
                f"unsupported extension source scheme: {scheme.strip()}; use local:, pypi:, or git:"
            )
        return normalized, payload.strip()

    def _prepare_managed_target_dir(self, kind: str, payload: str) -> Path:
        root = self._managed_root_for_source_kind(kind)
        token = self._source_token(kind, payload)
        return root / token

    def _managed_root_for_source_kind(self, kind: str) -> Path:
        return self._managed_extensions_root / kind

    @staticmethod
    def _is_registry_source(kind: str) -> bool:
        return kind == "pypi"

    def _install_registry_source(self, source: str) -> str:
        # Registry sources are validated and installed by the core bridge.
        self._core_bridge.validate_registry_source(source)
        return source

    @staticmethod
    def _managed_source_reference(target_dir: Path) -> str:
        return f"local:{target_dir}"

    @staticmethod
    def _reset_target_dir(target_dir: Path) -> None:
        if target_dir.is_symlink():
            target_dir.unlink()
        elif target_dir.exists():
            shutil.rmtree(target_dir)
        target_dir.parent.mkdir(parents=True, exist_ok=True)

    def _install_managed_source(self, kind: str, payload: str, target_dir: Path) -> None:
        if kind == "git":
            self._clone_git_source(payload, target_dir)
            return
        self._link_local_source(payload, target_dir)

    @staticmethod
    def _ensure_manifest_present(target_dir: Path) -> None:
        manifests = discover_extensions([target_dir])
        if not manifests:
            raise ValueError("source contains no extension manifest")

    def _source_token(self, kind: str, payload: str) -> str:
        if kind == "local":
            candidate = Path(payload).expanduser()
            if candidate.name:
                return self._safe_token(candidate.stem)
        if kind == "git":
            repository, folder = self._split_git_source(payload)
            tail = repository.rstrip("/").split("/")[-1]
            if tail.endswith(".git"):
                tail = tail[:-4]
            if folder:
                tail = f"{tail}-{folder}"
            if tail:
                return self._safe_token(tail)
        return self._safe_token(payload)

    def _safe_token(self, raw: str) -> str:
        text = raw.strip()
        if not text:
            return "extension"
        token = re.sub(r"[^A-Za-z0-9_.-]+", "-", text).strip(".-")
        return token or "extension"

    def _link_local_source(self, payload: str, target_dir: Path) -> None:
        source_path = Path(payload).expanduser().resolve()
        if not source_path.exists():
            raise FileNotFoundError(f"extension source path does not exist: {source_path}")

        if source_path.is_file():
            if source_path.suffix.lower() not in {".whl", ".zip"}:
                raise ValueError(f"extension source is not a directory: {source_path}")
            self._extract_zip_source(payload, target_dir)
            if source_path.suffix.lower() == ".whl":
                # Wheel packages are importable only once installed into the managed venv.
                ManagedExtensionVenv().install_wheel(source_path.stem, source_path)
            return

        if not source_path.is_dir():
            raise ValueError(f"extension source is not a directory: {source_path}")
        # Link instead of copy: manifest import_paths such as ../../shared/src
        # resolve relative to the source tree, which a copy would not contain.
        target_dir.symlink_to(source_path, target_is_directory=True)

    def _clone_git_source(self, payload: str, target_dir: Path) -> None:
        repo, folder = self._split_git_source(payload)
        if not repo:
            raise ValueError("git source is missing repository URL")
        command_target = target_dir
        staging_dir: Path | None = None
        if folder:
            staging_dir = target_dir.with_name(f".{target_dir.name}.repo")
            command_target = staging_dir
        try:
            command = ["git", "clone", "--depth", "1", repo, str(command_target)]
            # Command is a fixed binary with an argument list. No shell is used.
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                check=False,
            )
            if result.returncode != 0:
                detail = (result.stderr or result.stdout or "git clone failed").strip()
                raise RuntimeError(f"failed to clone git source '{repo}': {detail}")
            if staging_dir is not None:
                selected = self._selected_git_folder(staging_dir, folder)
                shutil.copytree(selected, target_dir)
        finally:
            if staging_dir is not None:
                shutil.rmtree(staging_dir, ignore_errors=True)

    def _split_git_source(self, payload: str) -> tuple[str, str]:
        repository, separator, folder = payload.partition("#")
        return repository.strip(), folder.strip().strip("/") if separator else ""

    def _selected_git_folder(self, repository_dir: Path, folder: str) -> Path:
        relative = Path(folder)
        if relative.is_absolute() or ".." in relative.parts:
            raise ValueError("git extension folder must be a relative path inside the repository")
        selected = (repository_dir / relative).resolve()
        try:
            selected.relative_to(repository_dir.resolve())
        except ValueError as exc:
            raise ValueError("git extension folder must stay inside the repository") from exc
        if not selected.is_dir():
            raise ValueError(f"git extension folder does not exist: {folder}")
        manifests = ("extension.yaml", "extension.yml", "extension.json")
        if not any(selected.rglob(name) for name in manifests):
            raise ValueError(f"git extension folder contains no extension manifest: {folder}")
        return selected

    def _extract_zip_source(self, payload: str, target_dir: Path) -> None:
        archive = Path(payload).expanduser().resolve()
        if not archive.is_file():
            raise FileNotFoundError(f"zip source path does not exist: {archive}")
        target_dir.mkdir(parents=True, exist_ok=True)
        try:
            with zipfile.ZipFile(archive, "r") as zipped:
                self._validate_zip_members(zipped, target_dir)
                for member in zipped.infolist():
                    zipped.extract(member, target_dir)
        except zipfile.BadZipFile as exc:
            raise ValueError(f"invalid zip source '{archive}': {exc}") from exc

    def _validate_zip_members(self, zipped: zipfile.ZipFile, target_dir: Path) -> None:
        root = target_dir.resolve()
        for member in zipped.infolist():
            member_name = member.filename
            if not member_name:
                continue
            member_path = Path(member_name)
            if member_path.is_absolute() or ".." in member_path.parts:
                raise ValueError(f"zip source contains unsafe path entry: {member_name}")
            destination = (root / member_path).resolve()
            try:
                destination.relative_to(root)
            except ValueError as exc:
                raise ValueError(f"zip source entry escapes install root: {member_name}") from exc
