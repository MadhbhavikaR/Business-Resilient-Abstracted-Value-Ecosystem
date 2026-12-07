#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT_DIR"
usage() { echo "Usage: ./bin/ci/test.sh [--mcp] [-h|--help]"; }
RUN_MCP="no"
while [[ $# -gt 0 ]]; do
  case "$1" in
    --mcp) RUN_MCP="yes"; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "unknown argument: $1" >&2; usage >&2; exit 2 ;;
  esac
done
uv run --system-certs pytest -q -n 4 --dist loadfile
if [[ "$RUN_MCP" == "yes" ]]; then
  uv run --system-certs --project extensions/brave-mcp --group test pytest -q -n 4 --dist loadfile extensions/brave-mcp/tests
fi
