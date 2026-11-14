#!/usr/bin/env bash
# BRAVE TUI launcher.
#   ./bin/brave.sh
#   ./bin/brave.sh -- --config a.yaml
set -euo pipefail
cd "$(dirname "$0")/.."

DEFAULT_EXTENSIONS=(
  extensions/http-client
  extensions/terminal
  extensions/auth
  extensions/brave_tui
)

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
    BRAVE_ARGS=("${DEFAULT_EXTENSIONS[@]}")
  fi
  exec ./bin/brave-cli.sh serve ${SERVE_ARGS[@]+"${SERVE_ARGS[@]}"} -- "${BRAVE_ARGS[@]}"
fi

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
  exec ./bin/brave-cli.sh \
    extensions/http-client \
    extensions/terminal \
    extensions/auth \
    extensions/brave_tui \
    "${ARGS[@]}"
fi

exec ./bin/brave-cli.sh \
  extensions/http-client \
  extensions/terminal \
  extensions/auth \
  extensions/brave_tui
