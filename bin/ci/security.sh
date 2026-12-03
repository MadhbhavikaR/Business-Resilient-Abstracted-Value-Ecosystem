#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT_DIR"
usage() { echo "Usage: ./bin/ci/security.sh [-h|--help]"; }
if [[ "${1:-}" == "-h" || "${1:-}" == "--help" ]]; then usage; exit 0; fi
if [[ $# -ne 0 ]]; then echo "unknown argument: $1" >&2; usage >&2; exit 2; fi

# Audit the locked third-party runtime dependencies, not the local editable
# project itself (which is not a published distribution and has no PyPI record).
requirements_file="$(mktemp)"
trap 'rm -f "$requirements_file"' EXIT
uv export --locked --no-dev --no-emit-project --format requirements-txt --output-file "$requirements_file"
uv run --system-certs --with pip-audit pip-audit --strict --requirement "$requirements_file"
uv run --system-certs --with bandit bandit -r src extensions -ll
