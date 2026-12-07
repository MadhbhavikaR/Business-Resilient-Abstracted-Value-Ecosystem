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
# Keep the suite parallel, but identify individual tests and fail boundedly
# when a worker gets stuck. The duration report highlights slow regressions.
PYTEST_DIAGNOSTICS=(-vv --tb=short --durations=25 --timeout=120)
uv run --system-certs pytest "${PYTEST_DIAGNOSTICS[@]}" -n 4 --dist loadfile
if [[ "$RUN_MCP" == "yes" ]]; then
  uv run --system-certs --project extensions/brave-mcp --group test pytest "${PYTEST_DIAGNOSTICS[@]}" -n 4 --dist loadfile extensions/brave-mcp/tests
fi
