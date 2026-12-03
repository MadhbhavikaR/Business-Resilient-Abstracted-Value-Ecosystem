#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT_DIR"
usage() { echo "Usage: ./bin/ci/build.sh [--target all|core|extensions] [-h|--help]"; }
TARGET="all"
while [[ $# -gt 0 ]]; do
  case "$1" in
    --target) [[ $# -ge 2 ]] || { echo "--target requires a value" >&2; exit 2; }; TARGET="$2"; shift 2 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "unknown argument: $1" >&2; usage >&2; exit 2 ;;
  esac
done
case "$TARGET" in
  core) bash ./bin/build.sh --target core ;;
  extensions) bash ./bin/build.sh --target extensions ;;
  all) bash ./bin/build.sh --target core; bash ./bin/build.sh --target extensions; bash ./bin/build-catalog.sh ;;
  *) echo "invalid target: $TARGET" >&2; usage >&2; exit 2 ;;
esac
