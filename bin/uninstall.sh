#!/usr/bin/env bash
# BRAVE release uninstall helper.
set -euo pipefail

PYTHON_BIN="${PYTHON_BIN:-}"
BRAVE_HOME_DIR="${BRAVE_HOME:-$HOME/.brave}"
VENV_PYTHON="$BRAVE_HOME_DIR/.venv/bin/python"
PURGE_SOURCES=false

usage() {
  cat <<'USAGE'
Usage: ./bin/uninstall.sh [--python /path/to/python] [--purge-sources]

Uninstalls BRAVE wheels previously installed by bin/install.sh.

Options:
  --python         Python 3.13+ executable to uninstall from (default: PYTHON_BIN, then the BRAVE venv at $BRAVE_HOME/.venv, then the Python 3.13+ that uv finds)
  --purge-sources  Remove foundational pypi extension source lines from ~/.brave/extensions.sources
USAGE
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --python)
      PYTHON_BIN="$2"
      shift 2
      ;;
    --purge-sources)
      PURGE_SOURCES=true
      shift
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

if [[ -z "$PYTHON_BIN" && -x "$VENV_PYTHON" ]]; then
  PYTHON_BIN="$VENV_PYTHON"
fi

if [[ -z "$PYTHON_BIN" ]]; then
  if ! command -v uv >/dev/null 2>&1; then
    echo "uv not found and no --python given." >&2
    echo "fix: rerun with --python /path/to/python3.13-or-newer" >&2
    exit 1
  fi
  if ! PYTHON_BIN="$(uv --system-certs python find ">=3.13")"; then
    echo "No Python >=3.13 found by uv." >&2
    echo "fix: run 'uv python install 3.13' and run this script again, or pass --python /path/to/python3.13-or-newer" >&2
    exit 1
  fi
fi

if ! command -v "$PYTHON_BIN" >/dev/null 2>&1; then
  echo "python executable not found: $PYTHON_BIN" >&2
  exit 1
fi

if ! "$PYTHON_BIN" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 13) else 1)'; then
  echo "$PYTHON_BIN is Python $("$PYTHON_BIN" -c 'import sys; print("%d.%d" % sys.version_info[:2])'); brave-core requires Python >=3.13." >&2
  echo "fix: rerun with a Python 3.13+ executable, for example: --python python3.13" >&2
  exit 1
fi

packages=(
  brave-core
  brave-core-sdk
  brave-tui-sdk
  brave-tui-devtools-sdk
  brave-extension-brave-http-client
  brave-extension-brave-auth
  brave-extension-brave-tui
  brave-extension-brave-terminal
  brave-extension-brave-workflows
  brave-agents-sdk
  brave-extension-brave-harness-copilot
  brave-extension-harness-pi
)

uninstall_with_uv() {
  uv --system-certs pip uninstall --python "$PYTHON_BIN" -y "$1" || true
}

uninstall_with_pip() {
  "$PYTHON_BIN" -m pip uninstall -y "$1" || true
}

if command -v uv >/dev/null 2>&1; then
  echo "Uninstalling BRAVE packages with uv pip"
  for package in "${packages[@]}"; do
    echo "- $package"
    uninstall_with_uv "$package"
  done
else
  echo "Uninstalling BRAVE packages with pip"
  for package in "${packages[@]}"; do
    echo "- $package"
    uninstall_with_pip "$package"
  done
fi

if [[ "$PURGE_SOURCES" == "true" ]]; then
  sources_file="${HOME}/.brave/extensions.sources"
  if [[ -f "$sources_file" ]]; then
    tmp_file="$(mktemp)"
    grep -Ev '^pypi:brave-extension-(brave-http-client|brave-auth|brave-tui)' "$sources_file" > "$tmp_file" || true
    mv "$tmp_file" "$sources_file"
    echo "Purged foundational pypi sources from $sources_file"
  fi
fi

echo "Uninstall complete."
