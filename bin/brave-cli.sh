#!/usr/bin/env bash
# BRAVE CLI launcher.
#   ./bin/brave-cli.sh
#   ./bin/brave-cli.sh extensions/http-client --config path/to/config.yaml
set -euo pipefail
cd "$(dirname "$0")/.."
exec uv run --system-certs brave "$@"
