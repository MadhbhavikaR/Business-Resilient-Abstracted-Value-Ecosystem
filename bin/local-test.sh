#!/usr/bin/env bash
# Reset the local BRAVE home, install BRAVE from wheels, and start the TUI.
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BRAVE_HOME_DIR="${BRAVE_HOME:-$HOME/.brave}"
OUTPUT_DIR="$REPO_ROOT/output"
VENV_DIR="$BRAVE_HOME_DIR/.venv"
VENV_PYTHON="$VENV_DIR/bin/python"

echo "Cleaning $BRAVE_HOME_DIR (keeping config.yaml and .venv)"
if [ -d "$BRAVE_HOME_DIR" ]; then
  find "$BRAVE_HOME_DIR" -mindepth 1 \
    ! -path "$BRAVE_HOME_DIR/config.yaml" \
    ! -path "$VENV_DIR" \
    ! -path "$VENV_DIR/*" \
    -delete
fi

if ! compgen -G "$OUTPUT_DIR/brave_core-*.whl" > /dev/null; then
  echo "No wheels in $OUTPUT_DIR; running build.sh"
  "$REPO_ROOT/bin/build.sh"
fi

MIN_PYTHON_VERSION="3.11"

venv_python_is_supported() {
  "$VENV_PYTHON" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)'
}

if [ -x "$VENV_PYTHON" ] && ! venv_python_is_supported; then
  echo "Existing $VENV_DIR uses Python $("$VENV_PYTHON" -c 'import sys; print("%d.%d" % sys.version_info[:2])')."
  echo "brave-core requires Python >=$MIN_PYTHON_VERSION. Recreating $VENV_DIR."
  rm -rf "$VENV_DIR"
fi

if [ ! -x "$VENV_PYTHON" ]; then
  if ! uv --system-certs python find ">=$MIN_PYTHON_VERSION" >/dev/null 2>&1; then
    echo "No Python >=$MIN_PYTHON_VERSION found by uv." >&2
    echo "fix: install Python $MIN_PYTHON_VERSION (for example: uv python install 3.11) and run again." >&2
    exit 1
  fi
  echo "Creating $VENV_DIR with Python >=$MIN_PYTHON_VERSION"
  uv --system-certs venv --python ">=$MIN_PYTHON_VERSION" "$VENV_DIR"
fi

echo "Installing BRAVE wheels from $OUTPUT_DIR"
uv --system-certs pip install --python "$VENV_PYTHON" \
  --find-links "$OUTPUT_DIR" \
  --reinstall-package brave-core \
  --reinstall-package brave-core-sdk \
  --reinstall-package brave-tui-sdk \
  --reinstall-package brave-tui-devtools-sdk \
  brave-core brave-core-sdk brave-tui-sdk brave-tui-devtools-sdk

if [ -z "${BRAVE_MASTER_KEY:-}" ]; then
  if [ ! -t 0 ]; then
    echo "BRAVE_MASTER_KEY is not set and no terminal is attached." >&2
    echo "fix: export BRAVE_MASTER_KEY='<your master key>' and run again." >&2
    exit 1
  fi
  read -r -s -p "BRAVE master key: " BRAVE_MASTER_KEY
  echo
  export BRAVE_MASTER_KEY
fi
export BRAVE_MASTER_KEY_MODE=env

cd "$REPO_ROOT"
if [ "${1:-}" = "serve" ]; then
  echo "Starting BRAVE serve"
  exec "$REPO_ROOT/bin/brave.sh" "$@"
fi
echo "Starting BRAVE TUI"
exec "$VENV_PYTHON" -m brave.run extensions/http-client extensions/terminal extensions/auth extensions/brave_tui "$@"
