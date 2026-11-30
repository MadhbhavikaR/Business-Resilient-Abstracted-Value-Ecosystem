#!/usr/bin/env bash
# TC-15: 'brave exec terminal:run' passes the shell exit code through, and it stops a command that runs past --timeout.
set -uo pipefail

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
  cat <<'USAGE'
Usage: bash agentic-tests/tc-15-exec-terminal-exit-and-timeout.sh [-h|--help]

TC-15: 'brave exec terminal:run' passes the shell exit code through, and it stops a command that runs past --timeout.

Options:
  -h, --help  Show this help. Runs no test.
USAGE
  exit 0
fi

TC_NAME="tc-15-exec-terminal-exit-and-timeout"
REPO="$(cd "$(dirname "$0")/.." && pwd)"
redact_paths() {
  sed -e "s#$REPO/##g" -e "s#$REPO#.#g" -e "s#$HOME/#<HOME>/#g"
}
STAMP="$(date +%d%m%y%H%M%S)"
EVID="$REPO/agentic-tests/evidence/$TC_NAME/$STAMP"
SCRATCH="$REPO/agentic-tests/.scratch/tc15-$STAMP"
BH="$SCRATCH/home"
FAILS=0
RC=0
OUT=""
ERR=""

LOG="$EVID/commands.log"
export BRAVE_HOME="$BH"
export BRAVE_MASTER_KEY="agentic-tc15-key-$STAMP"
export BRAVE_MASTER_KEY_MODE=env
cd "$REPO" || exit 1

EXT_ARGS="--extension extensions/brave-terminal --extension extensions/brave_tui"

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

cleanup() {
  echo "CLEANUP: Remove the scratch folder. Keep the evidence folder."
  rm -rf "$SCRATCH"
}
trap cleanup EXIT

echo "INTENT: Check that terminal:run returns the shell exit code and stops a command at --timeout."
echo "EXPECTATION: 'exit 3' makes exec exit 3. The JSON envelope holds exit_code 3 and timed_out false. A 4-second sleep with --timeout 1 exits 124 with timed_out true."
echo

echo "SETUP: Create the evidence folder and the scratch BRAVE_HOME. Check that bin/brave.sh is executable."
mkdir -p "$EVID/snapshots" "$BH"
if [ -d "$EVID/snapshots" ] && [ -x "$REPO/bin/brave.sh" ]; then
  echo "  [PASS] setup folders exist and bin/brave.sh is executable"
else
  echo "  [FAIL] setup: the evidence folder is missing or bin/brave.sh is not executable"
  echo "ACTUAL RESULT: Setup failed."
  echo "VERDICT: FAIL"
  exit 1
fi
echo

echo "STEP 1: Run a command that exits 3, as JSON."
run "01-exit-3-json" ./bin/brave.sh exec $EXT_ARGS --json terminal:run "exit 3"
check "exit code is passed through" "3" "$RC"
check "envelope exit_code is 3" "3" "$(printf '%s' "$OUT" | python3 -c 'import json,sys; print(json.load(sys.stdin)["data"]["exit_code"])' 2>/dev/null || echo invalid)"
check "envelope timed_out is false" "False" "$(printf '%s' "$OUT" | python3 -c 'import json,sys; print(json.load(sys.stdin)["data"]["timed_out"])' 2>/dev/null || echo invalid)"

echo "STEP 2: Run a 4-second sleep with --timeout 1."
run "02-timeout-json" ./bin/brave.sh exec $EXT_ARGS --json terminal:run --timeout 1 "sleep 4"
check "timeout exits 124" "124" "$RC"
check "envelope timed_out is true" "True" "$(printf '%s' "$OUT" | python3 -c 'import json,sys; print(json.load(sys.stdin)["data"]["timed_out"])' 2>/dev/null || echo invalid)"

echo "STEP 3: Run a successful command as text."
run "03-echo-text" ./bin/brave.sh exec $EXT_ARGS terminal:run "echo passthrough-ok"
check "successful command exits 0" "0" "$RC"
check "text output is the command output" "passthrough-ok" "$OUT"

echo
if [ "$FAILS" -eq 0 ]; then
  echo "ACTUAL RESULT: All checks passed."
  echo "VERDICT: PASS"
  exit 0
fi
echo "ACTUAL RESULT: $FAILS check(s) failed."
echo "VERDICT: FAIL"
exit 1
