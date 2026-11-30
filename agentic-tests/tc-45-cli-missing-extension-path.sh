#!/usr/bin/env bash
# TC-45: A default run with a missing extension path exits 2 with a clean error and a fix line, not a traceback.
set -uo pipefail

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
  cat <<'USAGE'
Usage: bash agentic-tests/tc-45-cli-missing-extension-path.sh [-h|--help]

TC-45: A default run with a missing extension path exits 2 with a clean error and a fix line, not a traceback.

Options:
  -h, --help  Show this help. Runs no test.
USAGE
  exit 0
fi

TC_NAME="tc-45-cli-missing-extension-path"
REPO="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
redact_paths() {
  sed -e "s#$REPO/##g" -e "s#$REPO#.#g" -e "s#$HOME/#<HOME>/#g"
}
STAMP="$(date +%d%m%y%H%M%S)"
EVID="$REPO/agentic-tests/evidence/$TC_NAME/$STAMP"
SCRATCH="$REPO/agentic-tests/.scratch/45-$STAMP"
BH="$SCRATCH/home"
FAILS=0
RC=0
OUT=""
ERR=""

mkdir -p "$EVID/snapshots" "$BH"
LOG="$EVID/commands.log"
export BRAVE_HOME="$BH"
export BRAVE_MASTER_KEY="agentic-45-key-$STAMP"
export BRAVE_MASTER_KEY_MODE=env
cd "$REPO" || exit 1

run() {
  local snap="$1"
  shift
  printf '$ %s\n' "$*" | redact_paths >>"$LOG"
  OUT="$("$@" 2>"$SCRATCH/stderr.txt")"
  RC=$?
  ERR="$(cat "$SCRATCH/stderr.txt")"
  printf '%s\n[stderr] %s\n[exit %s]\n' "$OUT" "$ERR" "$RC" | redact_paths >>"$LOG"
  printf 'exit=%s\nstdout=%s\nstderr=%s\n' "$RC" "$OUT" "$ERR" | redact_paths >"$EVID/snapshots/$snap.txt"
}

check() {
  if [ "$2" = "$3" ]; then
    echo "  [PASS] $1 (got '$3')"
  else
    echo "  [FAIL] $1 (expected '$2', got '$3')"
    FAILS=$((FAILS + 1))
  fi
}

contains() {
  if printf '%s' "$OUT$ERR" | grep -q -F -- "$2"; then
    echo "  [PASS] $1"
  else
    echo "  [FAIL] $1 (missing '$2')"
    FAILS=$((FAILS + 1))
  fi
}

lacks() {
  if printf '%s' "$OUT$ERR" | grep -q -F -- "$2"; then
    echo "  [FAIL] $1 (found '$2')"
    FAILS=$((FAILS + 1))
  else
    echo "  [PASS] $1"
  fi
}

cleanup() {
  rm -rf "$SCRATCH"
}
trap cleanup EXIT

echo "INTENT: A missing extension source path is reported as a clean error, not a Python traceback."
echo "EXPECTATION: Exit 2, the path is named, a fix line is shown, and no traceback appears."
echo

echo "STEP 1: Run BRAVE with a source path that does not exist."
run "01-missing-source-path" ./bin/brave.sh does/not/exist-agentic-45
check "missing source path exit code" "2" "$RC"
contains "error names the missing path" "extension source path does not exist"
contains "error gives a fix line" "fix: pass an existing folder, archive, or local:<path> source"

echo "STEP 2: Confirm no Python traceback is printed."
lacks "no traceback in output" "Traceback (most recent call last)"

echo
if [ "$FAILS" -eq 0 ]; then
  echo "ACTUAL RESULT: All checks passed."
  echo "VERDICT: PASS"
  exit 0
fi
echo "ACTUAL RESULT: $FAILS check(s) failed."
echo "VERDICT: FAIL"
exit 1
