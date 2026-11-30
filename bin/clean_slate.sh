#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'USAGE'
Usage: ./bin/clean_slate.sh [-h|--help]

Deletes everything in ~/.brave except config.yaml, then starts the TUI with bin/brave.sh.

Options:
  -h, --help  Show this help. Does not delete anything.
USAGE
}

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
  usage
  exit 0
fi

find ~/.brave -mindepth 1 ! -path "$HOME/.brave/config.yaml" -delete && bin/brave.sh