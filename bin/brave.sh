#!/usr/bin/env bash
# BRAVE TUI launcher.
#   ./bin/brave.sh
#   ./bin/brave.sh -- --config a.yaml
set -euo pipefail
cd "$(dirname "$0")/.."

usage() {
  cat <<'USAGE'
Usage: ./bin/brave.sh [serve] [BRAVE args...] [-- BRAVE args...]
       ./bin/brave.sh -h | --help

Starts the BRAVE TUI with the foundational extensions.
Subcommands add, extension, serve, exec, and session run through bin/brave-cli.sh.

Arguments:
  serve          Start BRAVE serve. Arguments before -- go to serve. Arguments after -- go to BRAVE.
  BRAVE args     Pass to BRAVE. Use -- to separate them from serve arguments.

Options:
  -h, --help     Show this help. For the full CLI option list, run: uv run --system-certs brave --help
USAGE
}

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
  usage
  exit 0
fi

DEFAULT_EXTENSIONS=(
  extensions/brave-http-client
  extensions/brave-terminal
  extensions/brave-auth
  extensions/brave_tui
  extensions/brave-workflows
)

HARNESS_EXTENSIONS=()
INSTALLED_PYTHON="${BRAVE_HOME:-$HOME/.brave}/.venv/bin/python"
TUI_PYTHON=""
if [ -x "$INSTALLED_PYTHON" ]; then
  TUI_PYTHON="$INSTALLED_PYTHON"
fi

run_tui_python() {
  if [ -n "$TUI_PYTHON" ]; then
    "$TUI_PYTHON" "$@"
  else
    uv run --system-certs python "$@"
  fi
}

if run_tui_python -c "import brave_harness_copilot" >/dev/null 2>&1; then
  HARNESS_EXTENSIONS+=(extensions/brave-harness-copilot)
else
  echo "copilot harness is not installed for the TUI, so /copilot is unavailable. fix: rerun bin/install.sh with the copilot harness, or run uv pip install -e extensions/brave-harness-copilot for the repo env" >&2
fi
TUI_EXTENSIONS=("${DEFAULT_EXTENSIONS[@]}" ${HARNESS_EXTENSIONS[@]+"${HARNESS_EXTENSIONS[@]}"})

ensure_master_key() {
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
}

if [ "${1:-}" = "serve" ]; then
  shift
  SERVE_ARGS=()
  BRAVE_ARGS=()
  SEEN_SEPARATOR=0
  for arg in "$@"; do
    if [ "$SEEN_SEPARATOR" -eq 0 ] && [ "$arg" = "--" ]; then
      SEEN_SEPARATOR=1
    elif [ "$SEEN_SEPARATOR" -eq 1 ]; then
      BRAVE_ARGS+=("$arg")
    else
      SERVE_ARGS+=("$arg")
    fi
  done
  if [ "${#BRAVE_ARGS[@]}" -eq 0 ]; then
    BRAVE_ARGS=("${TUI_EXTENSIONS[@]}")
  fi
  BRAVE_ARGS=(--config bin/brave-serve.yaml "${BRAVE_ARGS[@]}")
  ensure_master_key
  exec ./bin/brave-cli.sh serve ${SERVE_ARGS[@]+"${SERVE_ARGS[@]}"} -- "${BRAVE_ARGS[@]}"
fi

run_tui() {
  ensure_master_key
  if [ -n "$TUI_PYTHON" ]; then
    exec "$TUI_PYTHON" -m brave.run "$@"
  fi
  exec ./bin/brave-cli.sh "$@"
}

ARGS=()
while [ "$#" -gt 0 ]; do
  case "$1" in
    --)
      shift
      while [ "$#" -gt 0 ]; do
        ARGS+=("$1")
        shift
      done
      ;;
    *)
      ARGS+=("$1")
      shift
      ;;
  esac
done

if [ "${#ARGS[@]}" -gt 0 ]; then
  case "${ARGS[0]}" in
    add|extension|serve|exec|session)
      exec ./bin/brave-cli.sh "${ARGS[@]}"
      ;;
  esac
  run_tui "${TUI_EXTENSIONS[@]}" "${ARGS[@]}"
fi

run_tui "${TUI_EXTENSIONS[@]}"
