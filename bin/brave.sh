#!/usr/bin/env bash
# BRAVE TUI launcher.
#   ./bin/brave.sh
#   ./bin/brave.sh -- --config a.yaml
set -euo pipefail
cd "$(dirname "$0")/.."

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
  exec ./bin/brave-cli.sh \
    extensions/http-client \
    extensions/auth \
    extensions/brave_tui \
    "${ARGS[@]}"
fi

exec ./bin/brave-cli.sh \
  extensions/http-client \
  extensions/auth \
  extensions/brave_tui
