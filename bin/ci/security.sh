#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT_DIR"
usage() { echo "Usage: ./bin/ci/security.sh [-h|--help]"; }
if [[ "${1:-}" == "-h" || "${1:-}" == "--help" ]]; then usage; exit 0; fi
if [[ $# -ne 0 ]]; then echo "unknown argument: $1" >&2; usage >&2; exit 2; fi
uv run --system-certs --with pip-audit pip-audit --strict --skip-editable
uv run --system-certs --with bandit bandit -r src extensions -ll
