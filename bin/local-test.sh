#!/usr/bin/env bash
# Reset the local BRAVE home, install BRAVE from wheels, and start the TUI.
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BRAVE_HOME_DIR="${BRAVE_HOME:-$HOME/.brave}"
OUTPUT_DIR="$REPO_ROOT/output"
VENV_DIR="$BRAVE_HOME_DIR/.venv"
VENV_PYTHON="$VENV_DIR/bin/python"

usage() {
  cat <<'USAGE'
Usage: ./bin/local-test.sh [--git CATALOG]... [serve] [BRAVE args...]

Resets $BRAVE_HOME (default: ~/.brave), installs BRAVE, and starts the TUI.
With a terminal, asks about agentic support and the harness add-ons.
Without a terminal, keeps config.yaml and .venv.

Options:
  --git CATALOG  Install from a release catalog JSON file or URL. Repeat for each catalog.
                 Runs bin/install.sh with the catalogs.
  -h, --help     Show this help. Does not change anything.

Arguments:
  serve          Start BRAVE serve instead of the TUI.
  BRAVE args     Pass to the BRAVE TUI.

Environment:
  BRAVE_HOME        BRAVE home folder. Default: ~/.brave.
  BRAVE_MASTER_KEY  Master key. Asked for in a terminal when unset.
USAGE
}

GIT_ARGS=()
PASSTHROUGH_ARGS=()
while [ $# -gt 0 ]; do
  case "$1" in
    -h|--help)
      usage
      exit 0
      ;;
    --git)
      if [ $# -lt 2 ]; then
        echo "--git needs a catalog. fix: pass --git <catalog-json-or-url>" >&2
        exit 2
      fi
      GIT_ARGS+=(--git "$2")
      shift 2
      ;;
    *)
      PASSTHROUGH_ARGS+=("$1")
      shift
      ;;
  esac
done
set -- ${PASSTHROUGH_ARGS[@]+"${PASSTHROUGH_ARGS[@]}"}

REMOVE_CONFIG="no"
REMOVE_VENV="no"
if [ -t 0 ]; then
  read -r -p "Remove $BRAVE_HOME_DIR/config.yaml? [y/N] " answer
  case "$answer" in
    [yY]|[yY][eE][sS]) REMOVE_CONFIG="yes" ;;
  esac
  read -r -p "Remove $VENV_DIR? [y/N] " answer
  case "$answer" in
    [yY]|[yY][eE][sS]) REMOVE_VENV="yes" ;;
  esac
fi

echo "Cleaning $BRAVE_HOME_DIR (config.yaml: remove=$REMOVE_CONFIG, .venv: remove=$REMOVE_VENV)"
if [ -d "$BRAVE_HOME_DIR" ]; then
  find_args=(-mindepth 1)
  if [ "$REMOVE_CONFIG" != "yes" ]; then
    find_args+=(! -path "$BRAVE_HOME_DIR/config.yaml")
  fi
  if [ "$REMOVE_VENV" != "yes" ]; then
    find_args+=(! -path "$VENV_DIR" ! -path "$VENV_DIR/*")
  fi
  find "$BRAVE_HOME_DIR" "${find_args[@]}" -delete
fi

if ! compgen -G "$OUTPUT_DIR/brave_core-*.whl" > /dev/null; then
  echo "No wheels in $OUTPUT_DIR; running build.sh"
  "$REPO_ROOT/bin/build.sh"
fi

AGENTIC="no"
COPILOT_SELECTED="no"
HARNESS_NAMES=()
if [ -t 0 ]; then
  read -r -p "Install agentic support (brave-agents-sdk)? [y/N] " answer
  case "$answer" in
    [yY]|[yY][eE][sS]) AGENTIC="yes" ;;
  esac
fi
if [ "$AGENTIC" = "yes" ]; then
  AGENTIC_WHEEL_PREFIXES=(brave_agents_sdk)
  for harness in copilot; do
    if [ -t 0 ]; then
      read -r -p "Install the $harness harness add-on? [y/N] " answer
      case "$answer" in
        [yY]|[yY][eE][sS])
          AGENTIC_WHEEL_PREFIXES+=("brave_extension_brave_harness_$harness")
          HARNESS_NAMES+=("$harness")
          if [ "$harness" = "copilot" ]; then COPILOT_SELECTED="yes"; fi
          ;;
      esac
    fi
  done
fi

if [ ${#GIT_ARGS[@]} -gt 0 ]; then
  install_args=(--non-interactive --agentic "$AGENTIC")
  if [ ${#HARNESS_NAMES[@]} -gt 0 ]; then
    install_args+=(--harness "$(IFS=,; echo "${HARNESS_NAMES[*]}")")
  fi
  echo "Installing BRAVE from the catalogs with bin/install.sh"
  "$REPO_ROOT/bin/install.sh" "${install_args[@]}" "${GIT_ARGS[@]}"
else
  MIN_PYTHON_VERSION="3.13"

  venv_python_is_supported() {
    "$VENV_PYTHON" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)'
  }

  if [ -x "$VENV_PYTHON" ] && ! venv_python_is_supported; then
    echo "Existing $VENV_DIR uses Python $("$VENV_PYTHON" -c 'import sys; print("%d.%d" % sys.version_info[:2])')."
    echo "brave-core requires Python >=$MIN_PYTHON_VERSION. Recreating $VENV_DIR."
    rm -rf "$VENV_DIR"
  fi

  INDEX_INSTALL="no"
  if [ ! -x "$VENV_PYTHON" ]; then
    if ! uv --system-certs python find ">=$MIN_PYTHON_VERSION" >/dev/null 2>&1; then
      echo "No Python >=$MIN_PYTHON_VERSION found by uv." >&2
      echo "fix: install Python $MIN_PYTHON_VERSION (for example: uv python install 3.13) and run again." >&2
      exit 1
    fi
    echo "Creating $VENV_DIR with Python >=$MIN_PYTHON_VERSION"
    uv --system-certs venv --python ">=$MIN_PYTHON_VERSION" "$VENV_DIR"
    INDEX_INSTALL="yes"
  fi

  # Installs BRAVE wheels given their wheel prefixes (for example brave_core), from $OUTPUT_DIR.
  # A new venv (cleaned or recreated) installs the wheel files and takes third-party
  # dependencies from the package index. An existing venv installs only the wheel
  # files, offline. Already installed packages are not reinstalled.
  install_brave() {
    local prefix matches wheels=()
    for prefix in "$@"; do
      matches=("$OUTPUT_DIR/$prefix"-*.whl)
      if [ ! -e "${matches[0]}" ]; then
        echo "Missing $prefix wheel in $OUTPUT_DIR. fix: run bin/build.sh" >&2
        exit 1
      fi
      wheels+=("${matches[${#matches[@]}-1]}")
    done
    if [ "$INDEX_INSTALL" = "yes" ]; then
      echo "Installing BRAVE wheels from $OUTPUT_DIR (dependencies from the package index)"
      uv --system-certs pip install --python "$VENV_PYTHON" "${wheels[@]}"
    else
      echo "Installing missing BRAVE wheels from $OUTPUT_DIR (offline)"
      uv --system-certs pip install --python "$VENV_PYTHON" --offline "${wheels[@]}"
    fi
  }

  install_brave brave_core brave_core_sdk brave_tui_sdk brave_tui_devtools_sdk

  if [ "$AGENTIC" = "yes" ]; then
    install_brave "${AGENTIC_WHEEL_PREFIXES[@]}"
  fi
fi

if [ "$COPILOT_SELECTED" = "yes" ]; then
  COPILOT_HELPER="$REPO_ROOT/bin/harness/brave-harness-copilot.sh"
  if copilot_check="$("$COPILOT_HELPER" check 2>/dev/null)"; then
    echo "$copilot_check"
  elif [ -t 0 ]; then
    read -r -p "Download the Copilot CLI runtime from GitHub Releases into the SDK cache? [y/N] " answer
    case "$answer" in
      [yY]|[yY][eE][sS])
        "$COPILOT_HELPER" install --yes || echo "copilot: download failed. Read the error above. fix: $COPILOT_HELPER install --yes" >&2
        ;;
      *) echo "copilot: download skipped. fix: $COPILOT_HELPER install --yes" ;;
    esac
  else
    echo "copilot: runtime not found. fix: $COPILOT_HELPER install --yes" >&2
  fi
fi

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
LOCAL_EXTENSIONS=(extensions/brave-http-client extensions/brave-terminal extensions/brave-auth extensions/brave_tui extensions/brave-workflows)
if [ "$COPILOT_SELECTED" = "yes" ]; then
  LOCAL_EXTENSIONS+=(extensions/brave-harness-copilot)
fi
echo "Starting BRAVE TUI"
exec "$VENV_PYTHON" -m brave.run "${LOCAL_EXTENSIONS[@]}" "$@"
