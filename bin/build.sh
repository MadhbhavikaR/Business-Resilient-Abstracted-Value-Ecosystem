#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
PYPROJECT_PATH="$ROOT_DIR/pyproject.toml"
EXTENSIONS_DIR="$ROOT_DIR/extensions"
OUTPUT_DIR="$ROOT_DIR/output"
TARGET="all"
SDK_PROJECT_DIR="$ROOT_DIR/packaging/brave-core-sdk"
TUI_SDK_PROJECT_DIR="$ROOT_DIR/packaging/brave-tui-sdk"
TUI_DEVTOOLS_SDK_PROJECT_DIR="$ROOT_DIR/packaging/brave-tui-devtools-sdk"
AGENTS_SDK_PROJECT_DIR="$ROOT_DIR/packaging/brave-agents-sdk"
CORE_PROJECT_DIR="$ROOT_DIR/packaging/brave-core"
STAGE_ROOT=""

run_uv() {
  uv --system-certs "$@"
}

run_uv_run() {
  run_uv run "$@"
}

usage() {
  cat <<'USAGE'
Usage: ./bin/build.sh [--target all|extensions|core] [--output-dir PATH] [--extensions-dir PATH]

Builds BRAVE distributables from one entrypoint:
- target=extensions: sync metadata and build one wheel per foundational/example extension
- target=core: build brave-core-sdk, brave-tui-sdk, brave-tui-devtools-sdk, brave-agents-sdk, and brave-core wheels
- target=all: run both extension and core build flows, then write the signed catalogs (default)

Before building, this script runs required checks:
- uv --system-certs run ruff check src tests extensions examples
- uv --system-certs run ruff format --check src tests extensions examples
- uv --system-certs run pytest -q

Build also regenerates API docs using Sphinx autodoc before build targets.
USAGE
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --target)
      TARGET="$2"
      shift 2
      ;;
    --output-dir)
      OUTPUT_DIR="$2"
      shift 2
      ;;
    --extensions-dir)
      EXTENSIONS_DIR="$2"
      shift 2
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "unknown argument: $1" >&2
      usage >&2
      exit 2
      ;;
  esac
done

case "$TARGET" in
  all|extensions|core)
    ;;
  *)
    echo "invalid target: $TARGET (expected all|extensions|core)" >&2
    exit 2
    ;;
esac

if [[ ! -d "$EXTENSIONS_DIR" ]]; then
  echo "extensions directory not found: $EXTENSIONS_DIR" >&2
  exit 1
fi

if [[ ! -f "$PYPROJECT_PATH" ]]; then
  echo "pyproject.toml not found at: $PYPROJECT_PATH" >&2
  exit 1
fi

regenerate_extension_authoring_docs() {
  echo "Generating API documentation with Sphinx autodoc"
  run_uv_run sphinx-build \
    -b html \
    "$ROOT_DIR/docs/sphinx" \
    "$ROOT_DIR/docs/sphinx/_build/html"
}

validate_sdk_docstrings() {
  echo "Checking SDK docstrings with Ruff pydocstyle rules"
  run_uv_run ruff check src/brave_core_sdk src/brave_tui_sdk src/brave_tui_devtools_sdk --select D
}

run_prerequisites() {
  echo "Running prerequisite lint checks"
  run_uv_run ruff check src tests extensions examples

  echo "Running prerequisite format checks"
  run_uv_run ruff format --check src tests extensions examples

  echo "Running prerequisite test suite"
  run_uv_run pytest -q

  echo "Running brave-mcp test suite with its declared dependencies"
  run_uv_run --project "$ROOT_DIR/extensions/brave-mcp" --group test pytest -q "$ROOT_DIR/extensions/brave-mcp/tests"
}

build_extensions() {
  PYPROJECT_PATH="$PYPROJECT_PATH" \
  EXTENSIONS_DIR="$EXTENSIONS_DIR" \
  OUTPUT_DIR="$OUTPUT_DIR" \
  run_uv_run python - <<'PY'
from __future__ import annotations

import os
from pathlib import Path

start_marker = "# BEGIN AUTO-GENERATED: BRAVE extension wheels"
end_marker = "# END AUTO-GENERATED: BRAVE extension wheels"

pyproject_path = Path(os.environ["PYPROJECT_PATH"])
extensions_dir = Path(os.environ["EXTENSIONS_DIR"]).expanduser().resolve()
output_dir = Path(os.environ["OUTPUT_DIR"]).expanduser().resolve()
root_dir = pyproject_path.parent.resolve()

def rel_from_root(path: Path) -> str:
  return path.resolve().relative_to(root_dir).as_posix()

def extension_dirs(path: Path) -> list[Path]:
  if not path.is_dir():
    return []
  return sorted(
    child for child in path.iterdir() if child.is_dir() and (child / "extension.yaml").is_file()
  )

def assert_help_index(dirs: list[Path], label: str) -> None:
  missing: list[Path] = []
  for extension_dir in dirs:
    help_index = extension_dir / "resources" / "help" / "README.md"
    if not help_index.is_file():
      missing.append(help_index)
  if missing:
    rendered = "\n".join(f"- {path}" for path in missing)
    raise SystemExit(
      f"Missing mandatory help index README.md under resources/help for {label}:\n{rendered}"
    )

base_extensions = extension_dirs(extensions_dir)
example_extensions = extension_dirs(root_dir / "examples" / "extensions")

assert_help_index(base_extensions, "foundational extensions")
assert_help_index(example_extensions, "example extensions")

extension_paths = [rel_from_root(path) for path in base_extensions]
extension_paths.extend(rel_from_root(path) for path in example_extensions)
if not extension_paths:
  raise SystemExit(
    f"No extension directories found in {extensions_dir} or {root_dir / 'examples' / 'extensions'}"
  )

lines = [
  start_marker,
  "[tool.brave.extension_wheels]",
  f'extensions_dir = "{rel_from_root(extensions_dir)}"',
  f'output_dir = "{rel_from_root(output_dir)}"',
  "extension_paths = [",
]
for path in extension_paths:
  lines.append(f'    "{path}",')
lines.extend([
  "]",
  end_marker,
  "",
])
block = "\n".join(lines)

content = pyproject_path.read_text(encoding="utf-8")
if start_marker in content and end_marker in content:
  head, _, tail_after_start = content.partition(start_marker)
  _, _, tail = tail_after_start.partition(end_marker)
  new_content = f"{head}{block}{tail.lstrip()}"
else:
  stripped = content.rstrip() + "\n\n"
  new_content = stripped + block

pyproject_path.write_text(new_content, encoding="utf-8")
print("Synced [tool.brave.extension_wheels] with:")
for path in extension_paths:
  print(f"- {path}")
PY

  mkdir -p "$OUTPUT_DIR"

  echo "Building extension wheels from: $EXTENSIONS_DIR and examples/extensions"
  echo "Output directory: $OUTPUT_DIR"

  PYTHONPATH="$ROOT_DIR/src${PYTHONPATH:+:$PYTHONPATH}" \
  BRAVE_EXTENSIONS_DIR="$EXTENSIONS_DIR" \
  BRAVE_EXAMPLES_DIR="$ROOT_DIR/examples/extensions" \
  BRAVE_OUTPUT_DIR="$OUTPUT_DIR" \
  run_uv_run python - <<'PY'
from __future__ import annotations

import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from brave.core.extensions.manifest import ExtensionManifest
from brave_tui_sdk.app.builtin_components import create_default_registry
from brave_tui_sdk.parser.bsml_schema_validator import BsmlSchemaValidator
from brave_tui_sdk.parser.markup_error import MarkupError

DEPENDENCIES_BY_EXTENSION: dict[str, list[str]] = {
  "brave-http-client": [],
  "brave-terminal": ["pyte>=0.8.2"],
  "brave-auth": ["msal>=1.28,<3"],
  "brave_tui": ["textual>=8.2.8", "lark==1.3.1", "networkx==3.6.1"],
}


def _slug(text: str) -> str:
  value = re.sub(r"[^a-zA-Z0-9]+", "-", text.strip().lower()).strip("-")
  return value or "extension"


def _module_names(extension_dir: Path) -> list[str]:
  modules: list[str] = []
  for file_path in sorted(extension_dir.glob("*.py")):
    if file_path.name == "__init__.py":
      continue
    modules.append(file_path.stem)
  return modules


def _copy_agent_docs(source_dir: Path, target_dir: Path) -> None:
  target_dir.mkdir(parents=True, exist_ok=True)
  agents_file = source_dir / "AGENTS.md"
  if agents_file.is_file():
    shutil.copy2(agents_file, target_dir / "AGENTS.md")
  docs_dir = source_dir / "docs"
  if docs_dir.is_dir():
    shutil.copytree(docs_dir, target_dir / "docs", ignore=_skip_sphinx_build)


def _skip_sphinx_build(directory: str, names: list[str]) -> set[str]:
  if Path(directory).name == "sphinx" and "_build" in names:
    return {"_build"}
  return set()


def _write_meta_package(stage_dir: Path, extension_name: str) -> str:
  package_name = f"brave_ext_meta_{_slug(extension_name).replace('-', '_')}"
  package_dir = stage_dir / package_name
  package_dir.mkdir(parents=True, exist_ok=True)
  (package_dir / "__init__.py").write_text("", encoding="utf-8")

  manifest_file = stage_dir / "extension.yaml"
  config_file = stage_dir / "config.yaml"
  shutil.copy2(manifest_file, package_dir / "extension.yaml")
  if config_file.is_file():
    shutil.copy2(config_file, package_dir / "config.yaml")
  _copy_agent_docs(stage_dir, package_dir / "agent_docs")
  return package_name



def _ensure_resources_package(stage_dir: Path) -> None:
  resources_dir = stage_dir / "resources"
  if resources_dir.is_dir() and not (resources_dir / "__init__.py").exists():
    (resources_dir / "__init__.py").write_text("", encoding="utf-8")


def _format_toml_list(values: list[str]) -> str:
  if not values:
    return "[]"
  rendered = ",\n".join(f'  "{value}"' for value in values)
  return f"[\n{rendered}\n]"


def _build_pyproject(
  stage_dir: Path,
  manifest: ExtensionManifest,
  meta_package: str,
  source_packages: list[str],
) -> None:
  dist_name = f"brave-extension-{_slug(manifest.name)}"
  module_names = _module_names(stage_dir)
  dependencies = DEPENDENCIES_BY_EXTENSION.get(manifest.name, [])

  include_patterns = [meta_package, "resources", "tui_*", "tui_components*"]
  for package_name in source_packages:
    include_patterns.extend([package_name, f"{package_name}.*"])
  pyproject = (
    "[build-system]\n"
    "requires = [\"setuptools>=69\", \"wheel\"]\n"
    "build-backend = \"setuptools.build_meta\"\n\n"
    "[project]\n"
    f"name = \"{dist_name}\"\n"
    f"version = \"{manifest.version}\"\n"
    f"description = \"BRAVE extension wheel: {manifest.name}\"\n"
    "requires-python = \">=3.13\"\n"
    f"dependencies = {_format_toml_list(dependencies)}\n\n"
    "[tool.setuptools]\n"
    f"py-modules = {_format_toml_list(module_names)}\n\n"
    "[tool.setuptools.packages.find]\n"
    "where = [\".\"]\n"
    f"include = {_format_toml_list(include_patterns)}\n\n"
    "[tool.setuptools.package-data]\n"
    "\"*\" = [\"*.yaml\", \"*.yml\", \"*.json\", \"*.tcss\", \"*.md\", \"help/*.md\", \"screens/*.bsml\", \"screens/*.tcss\", \"**/*.bsml\", \"agent_docs/**/*\"]\n"
  )
  (stage_dir / "pyproject.toml").write_text(pyproject, encoding="utf-8")


def _promote_source_tree(stage_dir: Path) -> list[str]:
  source_dir = stage_dir / "src"
  if not source_dir.is_dir():
    raise SystemExit(f"extension missing required src/ directory: {stage_dir}")
  for item in source_dir.iterdir():
    target = stage_dir / item.name
    if target.exists():
      if item.is_dir() and target.is_dir():
        for nested in item.iterdir():
          nested_target = target / nested.name
          if nested_target.exists():
            raise SystemExit(
              f"conflicting source path while promoting src/: {nested_target}"
            )
          if nested.is_dir():
            shutil.copytree(nested, nested_target)
          else:
            shutil.copy2(nested, nested_target)
        continue
      raise SystemExit(f"conflicting source path while promoting src/: {target}")
    if item.is_dir():
      shutil.copytree(item, target)
    else:
      shutil.copy2(item, target)
  return sorted(item.name for item in source_dir.iterdir() if item.is_dir())


def _is_extension_dir(path: Path) -> bool:
  return path.is_dir() and (path / "extension.yaml").is_file()


def _wheel_pattern(extension_name: str, version: str) -> str:
  normalized = f"brave_extension_{_slug(extension_name).replace('-', '_')}"
  normalized_version = version.replace("-", "_")
  return f"{normalized}-{normalized_version}-*.whl"


def _validate_bsml_schema(stage_dir: Path) -> None:
  bsml_files = sorted(stage_dir.rglob("*.bsml"))
  if not bsml_files:
    return
  validator = BsmlSchemaValidator(create_default_registry())
  for bsml_file in bsml_files:
    relative = bsml_file.relative_to(stage_dir).as_posix()
    markup = bsml_file.read_text(encoding="utf-8")
    try:
      validator.validate_document(markup, source=relative)
    except MarkupError as exc:
      raise SystemExit(f"BSML schema validation failed in {stage_dir.name}/{relative}: {exc}") from exc


def main() -> int:
  extensions_dir = Path(os.environ["BRAVE_EXTENSIONS_DIR"]).expanduser().resolve()
  examples_dir = Path(os.environ["BRAVE_EXAMPLES_DIR"]).expanduser().resolve()
  output_dir = Path(os.environ["BRAVE_OUTPUT_DIR"]).expanduser().resolve()

  if not extensions_dir.is_dir():
    raise FileNotFoundError(f"extensions directory not found: {extensions_dir}")
  if not examples_dir.is_dir():
    raise FileNotFoundError(f"examples directory not found: {examples_dir}")
  output_dir.mkdir(parents=True, exist_ok=True)

  extension_dirs = [path for path in sorted(extensions_dir.iterdir()) if _is_extension_dir(path)]
  extension_dirs.extend(path for path in sorted(examples_dir.iterdir()) if _is_extension_dir(path))
  if not extension_dirs:
    raise RuntimeError(
      "no extension directories with extension.yaml found in: "
      f"{extensions_dir} and {examples_dir}"
    )

  built_wheels: list[Path] = []
  for extension_dir in extension_dirs:
    manifest = ExtensionManifest.from_file(extension_dir / "extension.yaml")
    with tempfile.TemporaryDirectory(prefix=f"brave-wheel-{manifest.name}-") as tmp:
      stage_dir = Path(tmp) / extension_dir.name
      shutil.copytree(
        extension_dir,
        stage_dir,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo"),
      )
      source_packages = _promote_source_tree(stage_dir)
      _validate_bsml_schema(stage_dir)
      _ensure_resources_package(stage_dir)
      meta_package = _write_meta_package(stage_dir, manifest.name)
      _build_pyproject(stage_dir, manifest, meta_package, source_packages)

      subprocess.run(
        [
          "uv",
          "--system-certs",
          "build",
          "--wheel",
          "--out-dir",
          str(output_dir),
          str(stage_dir),
        ],
        check=True,
      )

    wheels = sorted(output_dir.glob(_wheel_pattern(manifest.name, manifest.version)))
    if not wheels:
      raise RuntimeError(
        f"wheel build succeeded but no output wheel matched extension '{manifest.name}'"
      )
    built_wheels.append(wheels[-1])

  print("Built extension wheels:")
  for wheel in built_wheels:
    print(f"- {wheel}")
  return 0


if __name__ == "__main__":
  raise SystemExit(main())
PY
}

stage_agent_docs() {
  local target="$1"
  rm -rf "$target"
  mkdir -p "$target"
  (cd "$ROOT_DIR" && tar -cf - --exclude=docs/sphinx/_build AGENTS.md docs) | (cd "$target" && tar -xf -)
}

cleanup_stage_root() {
  if [[ -n "$STAGE_ROOT" ]]; then
    rm -rf "$STAGE_ROOT"
  fi
}

build_staged_wheel() {
  local project_dir="$1"
  local package_name="$2"
  local source_dir="$3"
  local stage_dir="$STAGE_ROOT/$(basename "$project_dir")"

  mkdir -p "$stage_dir/src"
  cp "$project_dir/pyproject.toml" "$project_dir/README.md" "$stage_dir/"
  # The SDK project points to the repository src/ tree when built in place.
  # In this isolated staging directory, the copied package lives under ./src.
  sed -i 's|"../../src"|"src"|g' "$stage_dir/pyproject.toml"
  cp -R "$source_dir" "$stage_dir/src/$package_name"
  if [[ "$package_name" == "brave" ]]; then
    stage_agent_docs "$stage_dir/src/brave/agent_docs"
  fi

  echo "Building wheel from: $project_dir"
  run_uv build --wheel "$stage_dir" --out-dir "$OUTPUT_DIR"
}

build_core_wheels() {
  mkdir -p "$OUTPUT_DIR"

  STAGE_ROOT="$(mktemp -d "${TMPDIR:-/tmp}/brave-core-wheels.XXXXXX")"
  trap cleanup_stage_root EXIT

  build_staged_wheel "$SDK_PROJECT_DIR" brave_core_sdk "$ROOT_DIR/src/brave_core_sdk"
  build_staged_wheel "$TUI_SDK_PROJECT_DIR" brave_tui_sdk "$ROOT_DIR/src/brave_tui_sdk"
  build_staged_wheel "$TUI_DEVTOOLS_SDK_PROJECT_DIR" brave_tui_devtools_sdk "$ROOT_DIR/src/brave_tui_devtools_sdk"
  build_staged_wheel "$AGENTS_SDK_PROJECT_DIR" brave_agents_sdk "$ROOT_DIR/src/brave_agents_sdk"
  build_staged_wheel "$CORE_PROJECT_DIR" brave "$ROOT_DIR/src/brave"

  echo "Built core/sdk wheels:"
  ls -1 \
    "$OUTPUT_DIR"/brave_core_sdk-*.whl \
    "$OUTPUT_DIR"/brave_tui_sdk-*.whl \
    "$OUTPUT_DIR"/brave_tui_devtools_sdk-*.whl \
    "$OUTPUT_DIR"/brave_agents_sdk-*.whl \
    "$OUTPUT_DIR"/brave_core-*.whl
}

run_extensions_target() {
  regenerate_extension_authoring_docs
  validate_sdk_docstrings
  build_extensions
}

run_core_target() {
  regenerate_extension_authoring_docs
  validate_sdk_docstrings
  build_core_wheels
}

build_catalogs() {
  echo "Building signed catalogs from $OUTPUT_DIR"
  run_uv_run python "$ROOT_DIR/bin/build-catalog.py" \
    --wheel-dir "$OUTPUT_DIR" \
    --out-dir "$OUTPUT_DIR"
}

run_all_target() {
  regenerate_extension_authoring_docs
  validate_sdk_docstrings
  build_extensions
  build_core_wheels
  build_catalogs
}

dispatch_target() {
  case "$TARGET" in
    extensions)
      run_extensions_target
      ;;
    core)
      run_core_target
      ;;
    all)
      run_all_target
      ;;
  esac
}

run_prerequisites
dispatch_target
