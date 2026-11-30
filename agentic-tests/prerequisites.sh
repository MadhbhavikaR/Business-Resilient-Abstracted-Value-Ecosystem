#!/usr/bin/env bash
# Prerequisite checks for the agentic tests. Run this before any test case.
set -uo pipefail

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
  cat <<'USAGE'
Usage: bash agentic-tests/prerequisites.sh [-h|--help]

Prerequisite checks for the agentic tests. Run this before any test case.

Options:
  -h, --help  Show this help. Runs no test.
USAGE
  exit 0
fi

REPO="$(cd "$(dirname "$0")/.." && pwd)"
FAILS=0

ok() { echo "  [OK]   $1"; }
bad() { echo "  [MISS] $1"; FAILS=$((FAILS + 1)); }

echo "Checking prerequisites for the agentic tests."

if command -v herdr >/dev/null 2>&1; then
  ok "herdr installed: $(herdr --version 2>/dev/null | head -1)"
else
  bad "herdr not found on PATH. Install herdr, then run this script again."
fi

if command -v uv >/dev/null 2>&1; then
  ok "uv installed: $(uv --version)"
else
  bad "uv not found on PATH. Install uv, then run this script again."
fi

if command -v python3 >/dev/null 2>&1; then
  ok "python3 installed: $(python3 --version 2>&1)"
else
  bad "python3 not found on PATH."
fi

if [ -x "$REPO/bin/brave.sh" ]; then
  ok "bin/brave.sh is executable"
else
  bad "bin/brave.sh is missing or not executable. Run: chmod +x bin/brave.sh"
fi

if [ -f "$REPO/.github/skills/herdr/SKILL.md" ]; then
  ok "herdr skill present at .github/skills/herdr/SKILL.md"
else
  bad "herdr skill missing at .github/skills/herdr/SKILL.md"
fi

echo
if [ "$FAILS" -eq 0 ]; then
  echo "ACTUAL RESULT: All prerequisites are installed."
  echo "VERDICT: PASS"
  exit 0
fi
echo "ACTUAL RESULT: $FAILS prerequisite(s) missing."
echo "VERDICT: FAIL"
exit 1
