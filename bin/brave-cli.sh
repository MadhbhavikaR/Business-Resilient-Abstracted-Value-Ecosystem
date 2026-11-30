#!/usr/bin/env bash
# BRAVE CLI launcher.
#   ./bin/brave-cli.sh
#   ./bin/brave-cli.sh extensions/brave-http-client --config path/to/config.yaml
set -euo pipefail
cd "$(dirname "$0")/.."

usage() {
  cat <<'USAGE'
Usage: ./bin/brave-cli.sh [extensions...] [--config FILE] [subcommand args...]
       ./bin/brave-cli.sh -h | --help

Runs the BRAVE CLI with uv. Arguments pass to the brave command.
Run ./bin/brave-cli.sh <subcommand> --help for help on one subcommand.
Run uv run --system-certs brave --help for the full CLI option list.

Options:
  -h, --help  Show this help. Only the first argument selects it.
USAGE
}

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
  usage
  exit 0
fi

exec uv run --system-certs brave "$@"
