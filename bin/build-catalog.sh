#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT_DIR"
usage() { echo "Usage: ./bin/build-catalog.sh [--epoch EPOCH] [--base-url URL] [-h|--help]"; }
EPOCH=""
BASE_URL=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --epoch) [[ $# -ge 2 ]] || { echo "--epoch requires a value" >&2; exit 2; }; EPOCH="$2"; shift 2 ;;
    --base-url) [[ $# -ge 2 ]] || { echo "--base-url requires a value" >&2; exit 2; }; BASE_URL="$2"; shift 2 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "unknown argument: $1" >&2; usage >&2; exit 2 ;;
  esac
done
args=(--wheel-dir output --out-dir output)
if [[ -n "$EPOCH" ]]; then args+=(--epoch "$EPOCH"); fi
if [[ -n "$BASE_URL" ]]; then args+=(--base-url "$BASE_URL"); fi
uv run --system-certs python bin/build-catalog.py "${args[@]}"
