#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT_DIR"
usage() { echo "Usage: ./bin/ci/security.sh [-h|--help]"; }
if [[ "${1:-}" == "-h" || "${1:-}" == "--help" ]]; then usage; exit 0; fi
if [[ $# -ne 0 ]]; then echo "unknown argument: $1" >&2; usage >&2; exit 2; fi

# Audit the locked third-party dependencies that pip-audit can resolve from PyPI.
# The project also consumes serverlessworkflow-sdk from a GitHub release wheel;
# pip-audit cannot resolve that direct-URL distribution through its PyPI service.
# Exclude only that named package from this PyPI audit and keep the limitation
# explicit rather than weakening strict auditing for all other dependencies.
requirements_file="$(mktemp)"
trap 'rm -f "$requirements_file"' EXIT
uv export --locked --no-dev --no-emit-project --no-emit-package serverlessworkflow-sdk --format requirements-txt --output-file "$requirements_file"
uv run --system-certs --with pip-audit pip-audit --strict --requirement "$requirements_file"
uv run --system-certs --with bandit bandit -r src extensions -ll
