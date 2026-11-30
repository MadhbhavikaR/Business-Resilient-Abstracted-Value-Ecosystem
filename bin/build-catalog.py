"""Write the signed BRAVE release catalogs for a folder of wheels.

Run from the repository root. The release workflow and developers both use this script.
The signing key is the SHA-256 hex text of src/brave/banner. The installer checks the same signature.
"""

from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import re
import sys
import time
from email import message_from_bytes
from pathlib import Path
from zipfile import ZipFile

SIGNATURE_ALGORITHM = "HMAC-SHA256"
SCHEMA_VERSION = "1.2"


def read_wheel_metadata(wheel_path: Path) -> dict[str, object]:
    with ZipFile(wheel_path) as archive:
        metadata_path = next(
            (name for name in archive.namelist() if name.endswith(".dist-info/METADATA")),
            "",
        )
        if metadata_path == "":
            raise RuntimeError(
                f"wheel '{wheel_path.name}' has no METADATA file. fix: ensure wheel build output is valid"
            )
        metadata = message_from_bytes(archive.read(metadata_path))
    package_name = str(metadata.get("Name", "")).strip()
    package_version = str(metadata.get("Version", "")).strip()
    if package_name == "" or package_version == "":
        raise RuntimeError(
            f"wheel '{wheel_path.name}' has no Name or Version metadata. "
            "fix: ensure wheel metadata contains Name and Version"
        )
    requires = []
    for requirement in metadata.get_all("Requires-Dist", []):
        clean_requirement = requirement.split(";", 1)[0].strip()
        if clean_requirement != "":
            requires.append(clean_requirement)
    return {
        "package_name": package_name,
        "package_version": package_version,
        "summary": str(metadata.get("Summary", "")).strip(),
        "homepage": str(metadata.get("Home-page", "")).strip(),
        "dependencies": requires,
    }


def build_row(wheel_path: Path, base_url: str, metadata: dict[str, object]) -> dict[str, object]:
    artifact_url = f"{base_url}{wheel_path.name}" if base_url else wheel_path.name
    row: dict[str, object] = {
        "name": str(metadata["package_name"]),
        "description": str(metadata["summary"]),
        "version": str(metadata["package_version"]),
        "artifact_url": artifact_url,
        "sha256": hashlib.sha256(wheel_path.read_bytes()).hexdigest(),
        "dependencies": list(metadata["dependencies"]),
    }
    homepage = str(metadata["homepage"])
    if homepage != "":
        row["homepage"] = homepage
    return row


def sign_document(document: dict[str, object], key: str) -> str:
    message = json.dumps(document, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hmac.new(key.encode("ascii"), message, hashlib.sha256).hexdigest()


def write_signed_catalog(
    out_dir: Path, file_name: str, kind: str, entries: list[dict[str, object]], epoch: int, key: str
) -> None:
    payload: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "epoch": epoch,
        "kind": kind,
        "extensions": entries,
    }
    payload["signature"] = {
        "algorithm": SIGNATURE_ALGORITHM,
        "value": sign_document(payload, key),
    }
    catalog_path = out_dir / file_name
    catalog_path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    written = json.loads(catalog_path.read_text(encoding="utf-8"))
    written_signature = written.pop("signature", {})
    if not hmac.compare_digest(str(written_signature.get("value", "")), sign_document(written, key)):
        raise RuntimeError(
            f"signature check failed for {catalog_path.name}. "
            "fix: confirm src/brave/banner is unchanged since the tag was created"
        )
    print(f"wrote signed {catalog_path} with {len(entries)} entries")


def normalize_name(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def read_extension_descriptions(extensions_dirs: list[Path]) -> dict[str, str]:
    """Map each normalized extension name to the description in its extension.yaml.

    Reads the top-level ``name`` and ``description`` lines only. The builder runs without the
    project environment, so it does not import PyYAML.
    """

    descriptions: dict[str, str] = {}
    manifests = [
        manifest for folder in extensions_dirs for manifest in sorted(folder.glob("*/extension.yaml"))
    ]
    for manifest in manifests:
        text = manifest.read_text(encoding="utf-8")
        name_match = re.search(r"^name:\s*(.+?)\s*$", text, re.MULTILINE)
        description_match = re.search(r"^description:\s*(.+?)\s*$", text, re.MULTILINE)
        if name_match is None or description_match is None:
            raise RuntimeError(
                f"'{manifest}' has no single-line name or description. "
                "fix: set top-level 'name' and 'description' keys"
            )
        description = description_match.group(1).strip().strip("\"'")
        descriptions[normalize_name(name_match.group(1).strip().strip("\"'"))] = description
    return descriptions


def build_catalogs(
    wheel_dir: Path,
    out_dir: Path,
    banner: Path,
    epoch: int,
    base_url: str,
    extension_packages: list[str],
    extensions_dirs: list[Path],
) -> None:
    if not banner.is_file():
        raise RuntimeError(f"banner file '{banner}' not found. fix: run this from the repository root")
    key = hashlib.sha256(banner.read_bytes()).hexdigest()
    named_extensions = {normalize_name(name) for name in extension_packages}
    descriptions = read_extension_descriptions(extensions_dirs)

    extension_entries: list[dict[str, object]] = []
    framework_entries: list[dict[str, object]] = []
    for wheel_path in sorted(wheel_dir.glob("*.whl")):
        metadata = read_wheel_metadata(wheel_path)
        row = build_row(wheel_path, base_url, metadata)
        package_name = str(metadata["package_name"])
        if package_name.startswith("brave-extension-"):
            row["name"] = package_name.removeprefix("brave-extension-")
            extension_entries.append(row)
        elif normalize_name(package_name) in named_extensions:
            extension_entries.append(row)
        else:
            framework_entries.append(row)

    for row in extension_entries:
        description = descriptions.get(normalize_name(str(row["name"])))
        if description is None:
            raise RuntimeError(
                f"no extension.yaml description for '{row['name']}' in {[str(d) for d in extensions_dirs]}. "
                "fix: add extensions/<name>/extension.yaml with a name and description"
            )
        row["description"] = description

    seen: dict[str, str] = {}
    for row in extension_entries + framework_entries:
        package_key = normalize_name(str(row["name"]).removeprefix("brave-extension-"))
        if package_key in seen:
            raise RuntimeError(
                f"two wheels for '{package_key}' in '{wheel_dir}': "
                f"{seen[package_key]} and {row['artifact_url']}. "
                "fix: delete the older wheel from the folder"
            )
        seen[package_key] = str(row["artifact_url"])

    if not extension_entries:
        raise RuntimeError(
            f"no extension wheels in '{wheel_dir}'. "
            "fix: build the wheels first with ./bin/build.sh --target all"
        )
    if not framework_entries:
        raise RuntimeError(
            f"no framework wheels in '{wheel_dir}'. fix: build brave-core and the SDK wheels first"
        )

    out_dir.mkdir(parents=True, exist_ok=True)
    write_signed_catalog(out_dir, "brave-marketplace.json", "extensions", extension_entries, epoch, key)
    write_signed_catalog(out_dir, "brave-framework.json", "framework", framework_entries, epoch, key)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Write the signed BRAVE catalogs for a folder of wheels.")
    parser.add_argument(
        "--wheel-dir", type=Path, default=Path("output"), help="Folder with the built wheels."
    )
    parser.add_argument(
        "--out-dir", type=Path, default=Path("output"), help="Folder for the two catalog files."
    )
    parser.add_argument("--epoch", type=int, default=int(time.time()), help="Catalog epoch. Default: now.")
    parser.add_argument(
        "--base-url",
        default="",
        help="Prefix for each artifact_url. Empty writes the bare wheel file name.",
    )
    parser.add_argument(
        "--banner", type=Path, default=Path("src/brave/banner"), help="Banner file that sets the key."
    )
    parser.add_argument(
        "--extensions-dir",
        action="append",
        type=Path,
        default=None,
        metavar="DIR",
        help="Folder with one sub-folder per extension, each holding an extension.yaml. "
        "Repeat for each folder. Default: extensions and examples/extensions.",
    )
    parser.add_argument(
        "--extension-package",
        action="append",
        default=[],
        metavar="NAME",
        help="Package name of an extension wheel without the brave-extension- prefix. Repeat for each one.",
    )
    args = parser.parse_args(argv)
    try:
        build_catalogs(
            args.wheel_dir,
            args.out_dir,
            args.banner,
            args.epoch,
            args.base_url,
            args.extension_package,
            args.extensions_dir or [Path("extensions"), Path("examples/extensions")],
        )
    except RuntimeError as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
